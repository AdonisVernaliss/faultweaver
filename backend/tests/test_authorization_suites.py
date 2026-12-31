import httpx
import pytest

from faultweaver.http_traffic.models import HttpExchange
from tests.test_differential_analysis import create_identity
from tests.test_engagements_and_scope import create_engagement
from tests.test_http_import import authorize
from tests.test_replay_and_persistence import import_request


def workspace(client):
    engagement = create_engagement(client)
    authorize(client, engagement)
    original = import_request(client, engagement, "/api/summary?token=private-query")
    user = create_identity(client, engagement, "Member", "private-credential")
    return f"/api/engagements/{engagement}/test-suites", original, user


def case(original, user, expected="allow", **kwargs):
    return dict(original_request_id=original, identity_id=user, expected=expected, **kwargs)


def create_suite(client, base, cases):
    response = client.post(base, json={"name": "  Billing  ", "cases": cases})
    assert response.status_code == 201, response.text
    suite = response.json()
    return f"{base}/{suite['id']}", suite


def captured(client, original, user, **kwargs):
    response = client.post(f"/api/requests/{original}/replay", json={"identity_id": user, **kwargs})
    assert response.status_code == 201
    return response.json()["id"]


def run_input(suite, **kwargs):
    return {
        "version": suite["version"],
        "evidence_ids": [item["evidence_request_id"] for item in suite["cases"]],
        **kwargs,
    }


def test_offline_results_coverage_and_immutable_history_survive_restart(make_client):
    requests = []

    def synthetic_response(request):
        requests.append(request.url)
        return httpx.Response(200, json={"summary": "private-body"})

    with make_client(httpx.MockTransport(synthetic_response)) as client:
        base, original, user = workspace(client)
        engagement = base.split("/")[3]
        other = create_identity(client, engagement, "Other", "other-synthetic")
        anonymous = client.get(f"/api/engagements/{engagement}/identities").json()[0]["id"]
        first = captured(client, original, user)
        second = captured(client, original, other)
        url, suite = create_suite(
            client,
            base,
            [
                case(original, user),
                case(original, other, "deny"),
                case(original, anonymous, "deny"),
            ],
        )
        assert suite["name"] == "Billing"
        assert client.get(base).json()[0]["case_count"] == 3
        assert [row["result"] for row in suite["cases"]] == ["pass", "fail", "not_tested"]
        assert suite["summary"] == {
            "total": 3,
            "passed": 1,
            "failed": 1,
            "not_tested": 1,
            "inconclusive": 0,
            "coverage": 66.67,
        }
        response = client.post(url + "/runs", json=run_input(suite))
        assert response.status_code == 201
        run = response.json()
        assert [row["evidence_request_id"] for row in run["cases"]] == [first, second, None]
        assert run["cases"][0]["identity_name"] == "Member"
        assert run["cases"][0]["status"] == 200
        assert run["summary"] == suite["summary"]
        assert "private-" not in response.text
        assert len(requests) == 2
        assert client.get(f"/api/engagements/{engagement}/candidates").json() == []
        latest = captured(client, original, user)
        assert client.post(url + "/runs", json=run_input(suite)).status_code == 409
        update = {"name": "Edited", "version": 1, "cases": [case(original, user, "deny")]}
        changed = client.put(url, json=update).json()
        assert changed["version"] == 2
        assert changed["cases"][0]["evidence_request_id"] == latest
        assert client.put(url, json=update).status_code == 409
        assert client.post(url + "/runs", json=run_input(suite)).status_code == 409
        assert client.patch(url, json={"version": 2, "archived": True}).status_code == 200

    with make_client() as client:
        history = client.get(url).json()
        assert history["archived"]
        assert [item["id"] for item in history["runs"]] == [run["id"]]
        assert client.get(url + "/runs/" + run["id"]).json() == run
        assert client.post(url + "/runs", json=run_input(history)).status_code == 409
        assert client.put(url, json={**update, "version": 3}).status_code == 409
        assert client.patch(url, json={"version": 3, "archived": False}).status_code == 200


def test_ownership_and_content_reviews_require_matching_saved_evidence(app_client):
    client = app_client
    base, original, user = workspace(client)
    evidence = captured(client, original, user)
    url, suite = create_suite(
        client, base, [case(original, user, ownership="own", content_check="Only own records")]
    )
    assert suite["cases"][0]["reason"] == "review_required"
    assert suite["summary"]["coverage"] == 0
    assert suite["summary"]["inconclusive"] == 1
    for review, expected in [("match", "pass"), ("mismatch", "fail")]:
        payload = run_input(suite, reviews={evidence: review})
        saved = client.post(url + "/runs", json=payload)
        assert saved.status_code == 201
        assert saved.json()["cases"][0]["result"] == expected
        assert saved.json()["cases"][0]["review"] == review
        assert saved.json()["summary"]["coverage"] == 100
    assert client.get(url).json()["cases"][0]["reason"] == "review_required"
    assert (
        client.post(url + "/runs", json=run_input(suite, reviews={original: "match"})).status_code
        == 422
    )
    captured(client, original, user)
    assert client.post(url + "/runs", json=payload).status_code == 409


@pytest.mark.parametrize(
    ("status", "expected", "exact", "result"),
    [
        (204, "allow", None, "pass"),
        (204, "allow", 200, "fail"),
        (401, "allow", None, "fail"),
        (403, "deny", None, "pass"),
        (401, "deny", 403, "fail"),
        (404, "deny", 404, "pass"),
        (404, "deny", None, "inconclusive"),
        (429, "deny", None, "inconclusive"),
        (503, "allow", None, "inconclusive"),
        (302, "allow", None, "inconclusive"),
    ],
)
def test_http_expectations_are_explicit(make_client, status, expected, exact, result):
    with make_client(httpx.MockTransport(lambda _: httpx.Response(status))) as client:
        base, original, user = workspace(client)
        captured(client, original, user)
        _, suite = create_suite(client, base, [case(original, user, expected, exact_status=exact)])
        assert suite["cases"][0]["result"] == result


def test_noncomparable_or_outdated_responses_cannot_pass(app_client):
    client = app_client
    base, original, user = workspace(client)
    captured(client, original, user, method="POST")
    url, suite = create_suite(client, base, [case(original, user)])
    assert suite["cases"][0]["reason"] == "modified_request"
    for changes, reason in [
        ({"redirect_chain": ["http://app.test/api/elsewhere"]}, "redirected"),
        ({"response_status": None}, "missing_response"),
        ({"response_truncated": True}, "truncated"),
    ]:
        evidence = captured(client, original, user)
        with client.app.state.session_factory() as session:
            row = session.get(HttpExchange, evidence)
            for field, value in changes.items():
                setattr(row, field, value)
            session.commit()
        live = client.get(url).json()
        assert live["cases"][0]["reason"] == reason
        assert live["summary"]["coverage"] == 0
    captured(client, original, user)
    identity_url = base.removesuffix("test-suites") + "identities/" + user
    client.patch(identity_url, json={"name": "Edited"})
    assert client.get(url).json()["cases"][0]["reason"] == "identity_changed"
    client.delete(identity_url)
    assert client.get(url).json()["cases"][0]["reason"] == "identity_unavailable"


def test_suites_reject_foreign_references_duplicates_and_invalid_expectations(app_client):
    client = app_client
    base, original, user = workspace(client)
    foreign, other_original, other_user = workspace(client)
    replay = captured(client, original, user)
    valid = case(original, user)
    for cases in [
        [case(other_original, user)],
        [case(original, other_user)],
        [case(replay, user)],
        [case(original, user, "unknown")],
        [case(original, user, exact_status=403)],
        [case(original, user, "deny", exact_status=200)],
        [case(original, user, result="pass")],
        [valid, valid],
        [valid] * 201,
    ]:
        assert client.post(base, json={"name": "Bad", "cases": cases}).status_code == 422
    assert client.post(base, json={"name": "  "}).status_code == 422
    assert client.get(base).json() == []
    url, suite = create_suite(client, base, [])
    assert client.post(url + "/runs", json=run_input(suite)).status_code == 422
    assert client.get(url.replace(base, foreign)).status_code == 404
    assert (
        client.put(
            url, json={"name": "Bad", "version": 1, "cases": [case(original, other_user)]}
        ).status_code
        == 422
    )
    assert client.get(url).json()["version"] == 1
    current, definition = create_suite(client, base, [valid])
    run = client.post(current + "/runs", json=run_input(definition)).json()
    assert client.get(url + "/runs/" + run["id"]).status_code == 404
    assert client.get(current.replace(base, foreign) + "/runs/" + run["id"]).status_code == 404


def test_archived_identity_cases_can_be_removed_individually_but_not_reintroduced(app_client):
    client = app_client
    base, original, user = workspace(client)
    engagement = base.split("/")[3]
    another = import_request(client, engagement, "/api/summary")
    cases = [case(original, user), case(another, user)]
    url, suite = create_suite(client, base, cases)
    run = client.post(url + "/runs", json=run_input(suite)).json()
    assert client.delete(f"/api/engagements/{engagement}/identities/{user}").status_code == 204
    saved = client.put(url, json={"version": 1, "name": "Remaining", "cases": cases[1:]})
    assert saved.status_code == 200
    assert saved.json()["cases"][0]["reason"] == "identity_unavailable"
    invalid = client.put(url, json={"version": 2, "name": "Restored", "cases": cases})
    assert invalid.status_code == 422
    assert client.get(url + "/runs/" + run["id"]).json() == run


def test_matrix_and_suite_use_the_same_observation_for_equal_timestamps(app_client):
    client = app_client
    base, original, user = workspace(client)
    first = captured(client, original, user)
    second = captured(client, original, user)
    with client.app.state.session_factory() as session:
        row = session.get(HttpExchange, first)
        row.id = "a-first"
        later = session.get(HttpExchange, second)
        later.created_at = row.created_at
        later.id = "z-second"
        later.response_status = 403
        session.commit()
    _, suite = create_suite(client, base, [case(original, user)])
    matrix = client.get(base.removesuffix("test-suites") + "authorization-matrix").json()
    cell = matrix["rows"][0]["cells"][user]
    assert suite["cases"][0]["evidence_request_id"] == cell["evidence_request_id"] == "z-second"
    assert suite["cases"][0]["status"] == cell["status"] == 403


def test_both_views_read_only_metadata_without_a_query_for_every_request(app_client):
    from sqlalchemy import event

    client = app_client
    base, original, user = workspace(client)
    captured(client, original, user)
    cases = [case(original, user)]
    for i in range(8):
        cases.append(case(import_request(client, base.split("/")[3], f"/api/fixture/{i}"), user))
    url, suite = create_suite(client, base, cases)
    statements = []
    engine = client.app.state.session_factory.kw["bind"]

    def observe(connection, cursor, statement, parameters, context, executemany):
        if statement.startswith("SELECT"):
            statements.append(statement)

    event.listen(engine, "before_cursor_execute", observe)
    try:
        for target in (base.removesuffix("test-suites") + "authorization-matrix", url):
            statements.clear()
            assert client.get(target).status_code == 200
            assert len(statements) < len(cases)
            for field in (
                "request_body",
                "response_body",
                "request_headers",
                "response_headers",
                "bearer_token",
            ):
                assert all(field not in statement for statement in statements)
    finally:
        event.remove(engine, "before_cursor_execute", observe)


def test_identity_edited_during_capture_cannot_receive_a_pass(make_client):
    from faultweaver.identities.models import Identity

    def response(_):
        with client.app.state.session_factory() as session:
            identity = session.get(Identity, user)
            identity.bearer_token = "synthetic-replacement"
            session.commit()
        return httpx.Response(200)

    with make_client(httpx.MockTransport(response)) as client:
        base, original, user = workspace(client)
        captured(client, original, user)
        _, suite = create_suite(client, base, [case(original, user)])
        assert suite["cases"][0]["reason"] == "identity_changed"
        assert suite["summary"]["coverage"] == 0


def test_suite_records_keep_references_without_copying_private_url_segments(app_client):
    from faultweaver.suites.models import SuiteRun

    client = app_client
    base, _, user = workspace(client)
    request_id = import_request(client, base.split("/")[3], "/api/private-credential")
    evidence = captured(client, request_id, user)
    url, suite = create_suite(client, base, [case(request_id, user)])
    response = client.post(url + "/runs", json=run_input(suite))
    assert response.status_code == 201
    assert response.json()["cases"][0]["evidence_request_id"] == evidence
    assert "private-credential" not in response.text
    assert "private-credential" not in client.get(url).text
    with client.app.state.session_factory() as session:
        assert "private-credential" not in str(session.get(SuiteRun, response.json()["id"]).cases)
