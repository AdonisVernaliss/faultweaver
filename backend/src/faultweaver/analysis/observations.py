"""Shared saved observations for the authorization matrix and test suites."""

from sqlalchemy import Row, func, select, tuple_
from sqlalchemy.orm import Session

from faultweaver.http_traffic.models import HttpExchange


def latest_observations(
    session: Session, engagement_id: str, pairs: list[tuple[str, str]] | None = None
) -> dict[tuple[str, str], Row]:
    # Select only the latest matching record per cell. Never load credentials or payloads.
    filters = [
        HttpExchange.engagement_id == engagement_id,
        HttpExchange.parent_exchange_id.is_not(None),
        HttpExchange.identity_id.is_not(None),
    ]
    if pairs is not None:
        filters.append(tuple_(HttpExchange.parent_exchange_id, HttpExchange.identity_id).in_(pairs))
    ranked = (
        select(
            HttpExchange.id,
            HttpExchange.parent_exchange_id,
            HttpExchange.identity_id,
            HttpExchange.response_status,
            HttpExchange.created_at,
            HttpExchange.operator_modified,
            HttpExchange.response_truncated,
            func.json_array_length(HttpExchange.redirect_chain).label("redirected"),
            func.row_number()
            .over(
                partition_by=(HttpExchange.parent_exchange_id, HttpExchange.identity_id),
                order_by=(HttpExchange.created_at.desc(), HttpExchange.id.desc()),
            )
            .label("rank"),
        )
        .where(*filters)
        .subquery()
    )
    return {
        (row.parent_exchange_id, row.identity_id): row
        for row in session.execute(select(ranked).where(ranked.c.rank == 1))
    }
