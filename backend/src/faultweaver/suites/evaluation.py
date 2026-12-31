"""Evaluate declared policies over recorded matrix cells without sending traffic."""

from collections import Counter
from datetime import UTC

from sqlalchemy import select
from sqlalchemy.orm import Session

from faultweaver.analysis.observations import latest_observations
from faultweaver.http_traffic.models import HttpExchange
from faultweaver.identities.models import Identity
from faultweaver.reports.builder import safe_text
from faultweaver.suites.schemas import Case, CaseResult, Review, Summary


def summarize(cases: list[CaseResult]) -> Summary:
    counts = Counter(item.result for item in cases)
    decided = counts["pass"] + counts["fail"]
    return Summary(
        total=len(cases),
        passed=counts["pass"],
        failed=counts["fail"],
        not_tested=counts["not_tested"],
        inconclusive=counts["inconclusive"],
        coverage=round(100 * decided / len(cases), 2) if cases else 0,
    )


def _outcome(case, original, identity, replay, review):
    if not original:
        return "not_tested", "request_unavailable"
    if not identity or identity.archived_at:
        return "not_tested", "identity_unavailable"
    if not replay:
        return "not_tested", "no_observation"
    if replay.created_at < identity.updated_at:
        return "inconclusive", "identity_changed"
    if replay.operator_modified:
        return "inconclusive", "modified_request"
    if replay.redirected:
        return "inconclusive", "redirected"
    status = replay.response_status
    if status is None:
        return "inconclusive", "missing_response"
    if replay.response_truncated:
        return "inconclusive", "truncated"
    if not (200 <= status < 300 or status in (401, 403) or status == case.exact_status):
        return "inconclusive", "unexpected_status"
    matches = (
        status == case.exact_status
        if case.exact_status is not None
        else (200 <= status < 300) == (case.expected == "allow")
    )
    if not matches:
        return "fail", "status_mismatch"
    if case.ownership != "any" or case.content_check:
        if not review:
            return "inconclusive", "review_required"
        if review == "mismatch":
            return "fail", "review_mismatch"
        return "pass", "review_match"
    return "pass", "status_match"


def evaluate(
    session: Session,
    engagement_id: str,
    cases: list[Case],
    *,
    reviews: dict[str, Review] | None = None,
) -> list[CaseResult]:
    if not cases:
        return []
    pairs = [(case.original_request_id, case.identity_id) for case in cases]
    originals = {
        row.id: row
        for row in session.execute(
            select(HttpExchange.id, HttpExchange.method, HttpExchange.host).where(
                HttpExchange.id.in_({pair[0] for pair in pairs}),
                HttpExchange.engagement_id == engagement_id,
                HttpExchange.parent_exchange_id.is_(None),
            )
        )
    }
    identities = {
        row.id: row
        for row in session.execute(
            select(Identity.id, Identity.name, Identity.archived_at, Identity.updated_at).where(
                Identity.id.in_({pair[1] for pair in pairs}),
                Identity.engagement_id == engagement_id,
            )
        )
    }
    latest = latest_observations(session, engagement_id, pairs)
    results = []
    for case, pair in zip(cases, pairs, strict=True):
        original = originals.get(case.original_request_id)
        identity = identities.get(case.identity_id)
        replay = latest.get(pair)
        review = reviews.get(replay.id) if reviews and replay else None
        result, reason = _outcome(case, original, identity, replay, review)
        results.append(
            CaseResult(
                **case.model_dump(),
                identity_name=safe_text(identity.name) if identity else "Unavailable",
                identity_updated_at=identity.updated_at.replace(tzinfo=UTC) if identity else None,
                method=original.method if original else "",
                host=original.host if original else "",
                evidence_request_id=replay.id if replay else None,
                status=replay.response_status if replay else None,
                observed_at=replay.created_at.replace(tzinfo=UTC) if replay else None,
                review=review if reason in ("review_match", "review_mismatch") else None,
                result=result,
                reason=reason,
            )
        )
    return results
