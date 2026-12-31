from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session, load_only

from faultweaver.database import get_session
from faultweaver.engagements.router import get_engagement_or_404
from faultweaver.suites.comparison import compare_runs
from faultweaver.suites.evaluation import evaluate, summarize
from faultweaver.suites.models import Suite, SuiteRun
from faultweaver.suites.schemas import (
    ArchiveUpdate,
    Case,
    RunComparison,
    RunDetail,
    RunInput,
    RunSummary,
    SuiteDetail,
    SuiteInput,
    SuiteSummary,
    SuiteUpdate,
)

router = APIRouter(prefix="/api/engagements/{engagement_id}/test-suites", tags=["test suites"])
SessionDep = Annotated[Session, Depends(get_session)]


def _begin(session: Session, write: bool) -> None:
    # Keep version checks, observations and the saved snapshot in one SQLite transaction.
    connection = session.connection()
    if not connection.connection.driver_connection.in_transaction:
        connection.exec_driver_sql("BEGIN IMMEDIATE" if write else "BEGIN")


def _suite(
    session: Session, engagement_id: str, suite_id: str, version: int | None = None
) -> Suite:
    _begin(session, version is not None)
    suite = session.scalar(
        select(Suite).where(Suite.engagement_id == engagement_id, Suite.id == suite_id)
    )
    if not suite:
        raise HTTPException(404, "Test suite not found")
    if version is not None and version != suite.version:
        raise HTTPException(409, "The suite has changed. Refresh before continuing.")
    return suite


def _detail(session: Session, suite: Suite, *, previous: list[dict] | None = None) -> SuiteDetail:
    results = evaluate(
        session,
        suite.engagement_id,
        [Case(**case) for case in suite.cases],
    )
    # An identity can be archived after a suite is saved. Allow unchanged cases
    # to remain until removed, without accepting new references to that identity.
    if previous is not None:
        for case, result in zip(suite.cases, results, strict=True):
            if (
                result.reason in ("identity_unavailable", "request_unavailable")
                and case not in previous
            ):
                raise HTTPException(
                    422, "Choose an original request and active identity in this engagement"
                )
    history = session.scalars(
        select(SuiteRun)
        .where(SuiteRun.suite_id == suite.id)
        .options(
            load_only(*(getattr(SuiteRun, key) for key in RunSummary.model_fields), raiseload=True)
        )
        .order_by(SuiteRun.created_at.desc(), SuiteRun.id.desc())
    )
    return SuiteDetail(
        id=suite.id,
        name=suite.name,
        version=suite.version,
        archived=suite.archived,
        case_count=len(results),
        cases=results,
        summary=summarize(results),
        runs=list(history),
    )


@router.get("", response_model=list[SuiteSummary])
def list_suites(engagement_id: str, session: SessionDep):
    get_engagement_or_404(session, engagement_id)
    return (
        session.execute(
            select(
                Suite.id,
                Suite.name,
                Suite.version,
                Suite.archived,
                func.json_array_length(Suite.cases).label("case_count"),
            )
            .where(Suite.engagement_id == engagement_id)
            .order_by(Suite.archived, Suite.updated_at.desc(), Suite.id)
        )
        .mappings()
        .all()
    )


@router.post("", response_model=SuiteDetail, status_code=201)
def create_suite(engagement_id: str, payload: SuiteInput, session: SessionDep):
    _begin(session, True)
    get_engagement_or_404(session, engagement_id)
    suite = Suite(engagement_id=engagement_id, **payload.model_dump())
    session.add(suite)
    session.flush()
    detail = _detail(session, suite, previous=[])
    session.commit()
    return detail


@router.get("/{suite_id}", response_model=SuiteDetail)
def get_suite(engagement_id: str, suite_id: str, session: SessionDep):
    return _detail(session, _suite(session, engagement_id, suite_id))


@router.put("/{suite_id}", response_model=SuiteDetail)
def update_suite(engagement_id: str, suite_id: str, payload: SuiteUpdate, session: SessionDep):
    suite = _suite(session, engagement_id, suite_id, payload.version)
    if suite.archived:
        raise HTTPException(409, "Restore the archived suite before editing")
    previous = suite.cases
    suite.name = payload.name
    suite.cases = [case.model_dump() for case in payload.cases]
    suite.version += 1
    detail = _detail(session, suite, previous=previous)
    session.commit()
    return detail


@router.patch("/{suite_id}", response_model=SuiteDetail)
def archive_suite(engagement_id: str, suite_id: str, payload: ArchiveUpdate, session: SessionDep):
    suite = _suite(session, engagement_id, suite_id, payload.version)
    suite.archived = payload.archived
    suite.version += 1
    detail = _detail(session, suite)
    session.commit()
    return detail


@router.post("/{suite_id}/runs", response_model=RunDetail, status_code=201)
def record_run(engagement_id: str, suite_id: str, payload: RunInput, session: SessionDep):
    suite = _suite(session, engagement_id, suite_id, payload.version)
    if suite.archived:
        raise HTTPException(409, "Restore the archived suite before recording a run")
    if not suite.cases:
        raise HTTPException(422, "Add at least one test case before recording a run")
    results = evaluate(
        session, engagement_id, [Case(**item) for item in suite.cases], reviews=payload.reviews
    )
    if [row.evidence_request_id for row in results] != payload.evidence_ids:
        raise HTTPException(
            409, "Recorded responses changed. Refresh and review the latest results."
        )
    if set(payload.reviews) != {row.evidence_request_id for row in results if row.review}:
        raise HTTPException(422, "Review only responses that require a content check")
    run = SuiteRun(
        suite_id=suite.id,
        name=suite.name,
        release_label=payload.release_label,
        version=suite.version,
        summary=summarize(results).model_dump(),
        cases=[item.model_dump(mode="json") for item in results],
    )
    session.add(run)
    session.flush()
    result = RunDetail.model_validate(run)
    session.commit()
    return result


@router.get("/{suite_id}/runs/{run_id}", response_model=RunDetail)
def get_run(engagement_id: str, suite_id: str, run_id: str, session: SessionDep):
    run = session.scalar(
        select(SuiteRun)
        .join(Suite)
        .where(
            Suite.engagement_id == engagement_id,
            Suite.id == suite_id,
            SuiteRun.id == run_id,
        )
    )
    if not run:
        raise HTTPException(404, "Test run not found")
    return run


@router.get("/{suite_id}/runs/{run_id}/compare", response_model=RunComparison)
def compare_saved_runs(
    engagement_id: str, suite_id: str, run_id: str, baseline_id: str, session: SessionDep
):
    baseline = get_run(engagement_id, suite_id, baseline_id, session)
    current = get_run(engagement_id, suite_id, run_id, session)
    if (baseline.created_at, baseline.id) >= (current.created_at, current.id):
        raise HTTPException(422, "Choose an earlier run as the baseline")
    return compare_runs(RunDetail.model_validate(baseline), RunDetail.model_validate(current))
