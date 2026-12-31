from datetime import UTC, datetime
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from faultweaver.reports.builder import safe_text

MAX_CASES = 200
Reference = Annotated[str, Field(min_length=1, max_length=36)]
Review = Literal["match", "mismatch"]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", from_attributes=True, str_strip_whitespace=True)


class Case(StrictModel):
    original_request_id: Reference
    identity_id: Reference
    expected: Literal["allow", "deny"]
    exact_status: int | None = Field(default=None, strict=True)
    ownership: Literal["any", "own", "other", "shared"] = "any"
    content_check: str = Field(default="", max_length=400)

    @model_validator(mode="after")
    def consistent_status(self) -> Self:
        if self.exact_status is not None:
            valid = (
                200 <= self.exact_status < 300
                if self.expected == "allow"
                else self.exact_status in (401, 403, 404)
            )
            if not valid:
                raise ValueError("Status conflicts with expected access")
        return self


class SuiteInput(StrictModel):
    name: str = Field(min_length=1, max_length=160)
    cases: list[Case] = Field(default_factory=list, max_length=MAX_CASES)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        return safe_text(value)[:160]

    @field_validator("cases")
    @classmethod
    def distinct_pairs(cls, cases: list[Case]) -> list[Case]:
        if len({(case.original_request_id, case.identity_id) for case in cases}) != len(cases):
            raise ValueError("Use one expectation per matrix cell")
        for case in cases:
            case.content_check = safe_text(case.content_check)[:400]
        return cases


class SuiteUpdate(SuiteInput):
    version: int = Field(ge=1, strict=True)
    cases: list[Case] = Field(max_length=MAX_CASES)


class ArchiveUpdate(StrictModel):
    version: int = Field(ge=1, strict=True)
    archived: bool = Field(strict=True)


class RunInput(StrictModel):
    version: int = Field(ge=1, strict=True)
    release_label: str | None = Field(
        default=None, min_length=1, max_length=80, pattern=r"^[\p{L}\p{M}\p{N}._+#/() -]+$"
    )
    evidence_ids: list[Reference | None] = Field(max_length=MAX_CASES)
    reviews: dict[Reference, Review] = Field(default_factory=dict, max_length=MAX_CASES)


class CaseResult(Case):
    identity_name: str
    identity_updated_at: datetime | None = None
    method: str
    host: str
    evidence_request_id: str | None
    status: int | None
    observed_at: datetime | None
    review: Review | None = None
    result: Literal["pass", "fail", "inconclusive", "not_tested"]
    reason: str


class Summary(StrictModel):
    total: int
    passed: int
    failed: int
    not_tested: int
    inconclusive: int
    coverage: float


class RunSummary(StrictModel):
    id: str
    name: str
    release_label: str | None = None
    version: int
    created_at: datetime
    summary: Summary

    @field_validator("created_at")
    @classmethod
    def utc_timestamp(cls, value: datetime) -> datetime:
        return value.replace(tzinfo=UTC)


class RunDetail(RunSummary):
    cases: list[CaseResult]


Change = Literal[
    "regression",
    "recovered",
    "still_failing",
    "still_passing",
    "policy_changed",
    "identity_changed",
    "no_new_evidence",
    "unresolved",
    "added",
    "removed",
]


class CaseComparison(StrictModel):
    baseline: CaseResult | None
    current: CaseResult | None
    change: Change


class RunComparison(StrictModel):
    baseline: RunSummary
    current: RunSummary
    counts: dict[Change, int]
    comparable: int
    coverage_delta_pp: float
    cases: list[CaseComparison]


class SuiteSummary(StrictModel):
    id: str
    name: str
    version: int
    archived: bool
    case_count: int


class SuiteDetail(SuiteSummary):
    cases: list[CaseResult]
    summary: Summary
    runs: list[RunSummary]
