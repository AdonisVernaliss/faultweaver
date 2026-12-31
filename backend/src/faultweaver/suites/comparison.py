"""Release comparisons use only the two immutable suite snapshots."""

from datetime import datetime
from typing import get_args

from faultweaver.suites.schemas import (
    Case,
    CaseComparison,
    CaseResult,
    Change,
    RunComparison,
    RunDetail,
)


def _change(before: CaseResult | None, after: CaseResult | None, saved_at: datetime) -> Change:
    if before is None:
        return "added"
    if after is None:
        return "removed"
    policy = set(Case.model_fields)
    if before.model_dump(include=policy) != after.model_dump(include=policy):
        return "policy_changed"
    # Older snapshots only contain the identity name. A later edit also
    # invalidates a comparison against a pre-upgrade baseline.
    if (
        before.identity_name != after.identity_name
        or (after.identity_updated_at and after.identity_updated_at > saved_at)
        or (
            before.identity_updated_at
            and after.identity_updated_at
            and before.identity_updated_at != after.identity_updated_at
        )
    ):
        return "identity_changed"
    if before.result not in ("pass", "fail") or after.result not in ("pass", "fail"):
        return "unresolved"
    if (
        not before.evidence_request_id
        or not after.evidence_request_id
        or after.evidence_request_id == before.evidence_request_id
        or not after.observed_at
        or after.observed_at <= saved_at
    ):
        return "no_new_evidence"
    if before.result == "pass":
        return "regression" if after.result == "fail" else "still_passing"
    return "recovered" if after.result == "pass" else "still_failing"


def compare_runs(baseline: RunDetail, current: RunDetail) -> RunComparison:
    old = {(item.original_request_id, item.identity_id): item for item in baseline.cases}
    new = {(item.original_request_id, item.identity_id): item for item in current.cases}
    counts = dict.fromkeys(get_args(Change), 0)
    rows = []
    # Keep current suite order, then append cases that only existed in the baseline.
    for key in new | old:
        before, after = old.get(key), new.get(key)
        change = _change(before, after, baseline.created_at)
        counts[change] += 1
        rows.append(CaseComparison(baseline=before, current=after, change=change))
    return RunComparison(
        baseline=baseline,
        current=current,
        counts=counts,
        comparable=sum(
            counts[k] for k in ("regression", "recovered", "still_passing", "still_failing")
        ),
        coverage_delta_pp=round(current.summary.coverage - baseline.summary.coverage, 2),
        cases=rows,
    )
