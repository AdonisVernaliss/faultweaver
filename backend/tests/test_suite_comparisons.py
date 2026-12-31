import json
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from faultweaver.app import create_app
from faultweaver.config import Settings
from faultweaver.database import create_storage_engine
from faultweaver.http_traffic.models import HttpExchange
from faultweaver.migrations.runner import upgrade_database
from tests.test_authorization_suites import case, create_suite, run_input, workspace
from tests.test_replay_and_persistence import import_request


def record(client, url, release=None, reviews=None):
    preview = client.get(url).json()
    payload = run_input(preview, release_label=release, reviews=reviews or {})
    response = client.post(f"{url}/runs", json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def compare(client, url, baseline, current):
    return client.get(f"{url}/runs/{current['id']}/compare", params={"baseline_id": baseline["id"]})


def observation(client, original, identity, status, *, captured_at=None):
    with client.app.state.session_factory() as session:
        parent = session.get(HttpExchange, original)
        row = HttpExchange(
            engagement_id=parent.engagement_id,
            parent_exchange_id=original,
            identity_id=identity,
            source="replay",
            auth_source="identity",
            method=parent.method,
            url=parent.url,
            path=parent.path,
            host=parent.host,
            response_status=status,
            response_body="private-response",
            created_at=captured_at or datetime.now(UTC),
        )
        session.add(row)
        session.commit()
        return row.id


def test_release_comparison_matches_cells_across_reorders_and_survives_edits(make_client):
    with make_client() as client:
        base, first, user = workspace(client)
        engagement = base.split("/")[3]
        second, third, fourth, removed, added = [
            import_request(client, engagement, "/api/summary") for _ in range(5)
        ]
        before = [first, second, third, fourth, removed]
        after = [third, first, fourth, second, added]
        url, _ = create_suite(client, base, [case(key, user) for key in before])
        old_id = observation(client, first, user, 200)
        for key, status in [(second, 403), (third, 200), (fourth, 403)]:
            observation(client, key, user, status)
        baseline = record(client, url, "  1.20  ")
        assert baseline["release_label"] == "1.20"
        assert (
            client.put(
                url,
                json={"version": 1, "name": "Renamed", "cases": [case(key, user) for key in after]},
            ).status_code
            == 200
        )
        new_id = observation(client, first, user, 403)
        for key, status in [(second, 200), (third, 204), (fourth, 401), (added, 200)]:
            observation(client, key, user, status)
        current = record(client, url, "1.21-rc.2")
        result = compare(client, url, baseline, current)
        assert result.status_code == 200
        assert "private-" not in result.text
        data = result.json()
        assert data["baseline"]["release_label"] == "1.20"
        assert data["current"]["release_label"] == "1.21-rc.2"
        assert data["baseline"]["name"] == "Billing"
        assert data["current"]["name"] == "Renamed"
        assert "cases" not in data["baseline"]
        assert data["coverage_delta_pp"] == 20
        assert data["comparable"] == 4
        assert data["counts"]["regression"] == data["counts"]["recovered"] == 1
        assert sum(data["counts"].values()) == 6
        rows = {row["change"]: row for row in data["cases"]}
        assert set(rows) == {
            "regression",
            "recovered",
            "still_failing",
            "still_passing",
            "added",
            "removed",
        }
        assert rows["regression"]["baseline"]["evidence_request_id"] == old_id
        assert rows["regression"]["current"]["evidence_request_id"] == new_id
        assert rows["added"]["baseline"] is None
        assert rows["removed"]["current"] is None
        observation(client, first, user, 200)
        client.patch(url, json={"version": 2, "archived": True})
    with make_client() as client:
        assert compare(client, url, baseline, current).json() == data
        assert [r["release_label"] for r in client.get(url).json()["runs"]] == ["1.21-rc.2", "1.20"]


def test_policy_identity_reused_and_unresolved_cases_are_not_regressions(app_client):
    client = app_client
    base, first, user = workspace(client)
    engagement = base.split("/")[3]
    other = client.get(base.removesuffix("test-suites") + "identities").json()[0]["id"]
    second, third, fourth = [import_request(client, engagement, "/api/summary") for _ in range(3)]
    policies = [
        case(first, user, content_check="Check statement"),
        case(second, user),
        case(third, user),
        case(fourth, user, ownership="own"),
        case(first, other),
    ]
    url, _ = create_suite(client, base, policies)
    proof = observation(client, first, user, 200)
    for key in [second, third, fourth]:
        observation(client, key, user, 200)
    observation(client, first, other, 200)
    baseline = record(client, url, reviews={proof: "match"})
    assert baseline["release_label"] is None
    policies[1] = case(second, user, exact_status=201)
    policies[3] = case(fourth, user, ownership="shared")
    client.put(url, json={"version": 1, "name": "Billing", "cases": policies})
    observation(client, second, user, 200)
    observation(client, third, user, 503)
    current = record(client, url, "build #47", {proof: "mismatch"})
    data = compare(client, url, baseline, current).json()
    assert data["comparable"] == 0
    assert data["coverage_delta_pp"] == -20
    assert data["counts"]["regression"] == 0
    assert data["counts"]["no_new_evidence"] == 2
    assert data["counts"]["unresolved"] == 1
    assert data["counts"]["policy_changed"] == 2
    client.patch(
        f"/api/engagements/{engagement}/identities/{user}", json={"description": "Updated"}
    )
    observation(client, third, user, 403)
    changed = record(client, url)
    data = compare(client, url, baseline, changed).json()
    assert data["counts"]["identity_changed"] >= 1
    assert data["counts"]["regression"] == 0


def test_capture_before_the_baseline_was_saved_cannot_prove_a_regression(app_client):
    client = app_client
    base, original, user = workspace(client)
    url, _ = create_suite(client, base, [case(original, user)])
    observation(client, original, user, 200)
    earlier = datetime.now(UTC)
    baseline = record(client, url)
    observation(client, original, user, 403, captured_at=earlier)
    current = record(client, url)
    assert current["cases"][0]["result"] == "fail"
    assert compare(client, url, baseline, current).json()["counts"]["no_new_evidence"] == 1


def test_compare_rejects_different_suites_engagements_and_reversed_runs(app_client):
    client = app_client
    base, original, user = workspace(client)
    url, _ = create_suite(client, base, [case(original, user)])
    another, _ = create_suite(client, base, [case(original, user)])
    foreign, req, who = workspace(client)
    outside, _ = create_suite(client, foreign, [case(req, who)])
    first = record(client, url)
    second = record(client, url)
    for target in [another, outside]:
        alien = record(client, target)
        assert compare(client, url, alien, second).status_code == 404
        assert compare(client, url, first, alien).status_code == 404
    assert compare(client, url.replace(base, foreign), first, second).status_code == 404
    assert compare(client, url, first, first).status_code == 422
    assert compare(client, url, second, first).status_code == 422
    assert len(client.get(url).json()["runs"]) == 2


@pytest.mark.parametrize("label", ["bad\nlabel", "x" * 81, "https://fixture.test/?token=secret"])
def test_rejects_invalid_release_labels_without_echoing_them(app_client, label):
    base, req, user = workspace(app_client)
    url, suite = create_suite(app_client, base, [case(req, user)])
    response = app_client.post(url + "/runs", json=run_input(suite, release_label=label))
    assert response.status_code == 422
    assert label not in response.text
    assert app_client.get(url).json()["runs"] == []


def test_upgrade_preserves_engagement_and_pre_label_runs(tmp_path, isolated_storage_key):
    url = f"sqlite:///{tmp_path / 'upgrade.db'}"
    engine = create_storage_engine(url, isolated_storage_key.load())
    with engine.begin() as db:
        upgrade_database(url, "0008", connection=db)
        db.execute(
            text(
                "INSERT INTO engagements (id,name,description,status,created_at,updated_at) "
                "VALUES ('e','Legacy','','draft',CURRENT_TIMESTAMP,CURRENT_TIMESTAMP)"
            )
        )
    with engine.begin() as db:
        upgrade_database(url, "0009", connection=db)
        db.execute(
            text(
                "INSERT INTO test_suites (id,engagement_id,name,version,archived,cases,updated_at) "
                "VALUES ('s','e','Legacy',1,0,'[]',CURRENT_TIMESTAMP)"
            )
        )
        stored = {}
        for day, result, status in [(1, "pass", 200), (2, "fail", 403)]:
            snapshot = {
                **case("original", "member"),
                "identity_name": "Member",
                "host": "fixture.test",
                "method": "GET",
                "status": status,
                "evidence_request_id": f"response-{day}",
                "observed_at": f"2026-10-0{day}T08:00:00Z",
                "result": result,
                "reason": "status_match" if result == "pass" else "status_mismatch",
            }
            summary = dict(
                total=1,
                passed=int(day == 1),
                failed=int(day == 2),
                not_tested=0,
                inconclusive=0,
                coverage=100,
            )
            stored[str(day)] = json.dumps([snapshot])
            db.execute(
                text(
                    "INSERT INTO test_suite_runs "
                    "(id,suite_id,name,version,created_at,summary,cases) "
                    "VALUES (:id,'s','Legacy',1,:date,:summary,:cases)"
                ),
                dict(
                    id=str(day),
                    date=f"2026-10-0{day} 09:00:00",
                    summary=json.dumps(summary),
                    cases=stored[str(day)],
                ),
            )
    engine.dispose()
    with TestClient(create_app(Settings(database_url=url, allowed_origins=()))) as client:
        assert client.get("/api/engagements/e").json()["name"] == "Legacy"
        path = "/api/engagements/e/test-suites/s"
        assert [row["release_label"] for row in client.get(path).json()["runs"]] == [None, None]
        comparison = client.get(f"{path}/runs/2/compare?baseline_id=1")
        assert comparison.status_code == 200
        assert comparison.json()["counts"]["regression"] == 1
        with client.app.state.session_factory() as session:
            assert session.scalar(text("SELECT version_num FROM alembic_version")) == "0010"
            assert session.execute(text("PRAGMA foreign_key_check")).all() == []
            assert (
                dict(session.execute(text("SELECT id,cases FROM test_suite_runs")).all()) == stored
            )
