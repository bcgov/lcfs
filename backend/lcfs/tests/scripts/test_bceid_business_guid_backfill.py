"""Tests for the BCeID business GUID backfill script (#5526).

All GUIDs and names here are made up.
"""

import csv
from argparse import Namespace
from pathlib import Path

import httpx
import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from lcfs.db.models.organization.Organization import Organization
from lcfs.scripts import bceid_business_guid_backfill as backfill

BUSINESS_A = "A" * 32
BUSINESS_B = "B" * 32
BUSINESS_C = "C" * 32
EXPORT_FIELDS = [
    "organization_id",
    "organization_name",
    "organization_status",
    "current_business_guid",
    "user_profile_id",
    "is_active",
    "keycloak_user_id",
    "captured_business_guid",
    "captured_business_name",
    "captured_at",
    "last_login_at",
]


def user_guid(n: int) -> str:
    return f"{n:032x}"


def export_row(
    organization_id,
    user_profile_id=None,
    *,
    user=None,
    active=True,
    captured=None,
    captured_name="Business Name",
    current=None,
    name=None,
    keycloak_user_id=None,
):
    if keycloak_user_id is None and user is not None:
        keycloak_user_id = f"{user_guid(user)}@bceidbusiness"
    return {
        "organization_id": organization_id,
        "organization_name": name or f"Organization {organization_id}",
        "organization_status": "Registered",
        "current_business_guid": current or "",
        "user_profile_id": user_profile_id or "",
        "is_active": "t" if active else "f",
        "keycloak_user_id": keycloak_user_id or "",
        "captured_business_guid": captured or "",
        "captured_business_name": captured_name if captured else "",
        "captured_at": "2026-12-01 10:00:00+00" if captured else "",
        "last_login_at": "2026-12-01 10:00:00+00" if user else "",
    }


def write_export(path: Path, rows) -> Path:
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=EXPORT_FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    return path


def cache_entry(status, business_guid="", business_name=""):
    return {
        "environment": "dev",
        "status": status,
        "business_guid": business_guid,
        "business_name": business_name,
    }


def plans_by_id(rows, tmp_path, cache=None):
    organizations = backfill.read_export(write_export(tmp_path / "users.csv", rows))
    plans = backfill.build_plans(organizations, cache or {})
    return {plan.organization.organization_id: plan for plan in plans}


# --------------------------------------------------------------------------
# Export parsing
# --------------------------------------------------------------------------


def test_user_guid_from_keycloak_id():
    assert backfill.user_guid_from_keycloak_id("ABC123@BCeIDBusiness") == "abc123"
    assert backfill.user_guid_from_keycloak_id("abc123@idir") is None
    assert backfill.user_guid_from_keycloak_id(None) is None
    assert backfill.user_guid_from_keycloak_id("@bceidbusiness") is None


def test_read_export_groups_users_and_normalizes(tmp_path):
    rows = [
        export_row(1, 10, user=1, captured=f" {BUSINESS_A.lower()} "),
        export_row(1, 11, keycloak_user_id=""),
        export_row(2),
    ]
    organizations = backfill.read_export(write_export(tmp_path / "users.csv", rows))

    assert sorted(organizations) == [1, 2]
    first, unbound = organizations[1].users
    assert first.captured_guid == BUSINESS_A
    assert first.user_guid == user_guid(1)
    assert unbound.user_guid is None
    assert organizations[2].users == []


def test_read_export_rejects_other_files(tmp_path):
    path = tmp_path / "users.csv"
    path.write_text("organization_id,name\n1,x\n", encoding="utf-8")
    with pytest.raises(ValueError, match="missing columns"):
        backfill.read_export(path)


# --------------------------------------------------------------------------
# Planning
# --------------------------------------------------------------------------


def test_single_business_from_login_capture_is_patched(tmp_path):
    plan = plans_by_id([export_row(1, 10, user=1, captured=BUSINESS_A)], tmp_path)[1]
    assert plan.outcome == backfill.PATCH
    assert plan.proposed_guid == BUSINESS_A
    assert plan.proposed_name == "Business Name"
    assert plan.resolutions[0].source == "login"


def test_single_business_from_css_is_patched(tmp_path):
    cache = {user_guid(1): cache_entry("found", BUSINESS_A.lower(), "From CSS")}
    plan = plans_by_id([export_row(1, 10, user=1)], tmp_path, cache)[1]
    assert plan.outcome == backfill.PATCH
    assert plan.proposed_guid == BUSINESS_A
    assert plan.proposed_name == "From CSS"
    assert plan.resolutions[0].source == "css"


@pytest.mark.parametrize(
    "current, expected",
    [(BUSINESS_A, backfill.ALREADY_SET), (BUSINESS_B, backfill.CONFLICT)],
)
def test_organization_with_a_guid_is_not_patched(tmp_path, current, expected):
    plan = plans_by_id(
        [export_row(1, 10, user=1, captured=BUSINESS_A, current=current)], tmp_path
    )[1]
    assert plan.outcome == expected


def test_two_active_businesses_are_ambiguous(tmp_path):
    plan = plans_by_id(
        [
            export_row(1, 10, user=1, captured=BUSINESS_A),
            export_row(1, 11, user=2, captured=BUSINESS_B),
        ],
        tmp_path,
    )[1]
    assert plan.outcome == backfill.AMBIGUOUS
    assert plan.proposed_guid is None


def test_inactive_user_from_another_business_does_not_block(tmp_path):
    plan = plans_by_id(
        [
            export_row(1, 10, user=1, captured=BUSINESS_A),
            export_row(1, 11, user=2, captured=BUSINESS_B, active=False),
        ],
        tmp_path,
    )[1]
    assert plan.outcome == backfill.PATCH
    assert plan.proposed_guid == BUSINESS_A


def test_only_inactive_users_resolved(tmp_path):
    plan = plans_by_id(
        [export_row(1, 10, user=1, captured=BUSINESS_A, active=False)], tmp_path
    )[1]
    assert plan.outcome == backfill.INACTIVE_ONLY


@pytest.mark.parametrize("cached", [None, cache_entry("error")])
def test_active_user_not_looked_up_yet_blocks_the_patch(tmp_path, cached):
    cache = {user_guid(2): cached} if cached else {}
    plan = plans_by_id(
        [
            export_row(1, 10, user=1, captured=BUSINESS_A),
            export_row(1, 11, user=2),
        ],
        tmp_path,
        cache,
    )[1]
    assert plan.outcome == backfill.INCOMPLETE
    assert plan.proposed_guid == BUSINESS_A


def test_user_not_found_in_css_does_not_block(tmp_path):
    cache = {user_guid(2): cache_entry("not_found")}
    plan = plans_by_id(
        [
            export_row(1, 10, user=1, captured=BUSINESS_A),
            export_row(1, 11, user=2),
        ],
        tmp_path,
        cache,
    )[1]
    assert plan.outcome == backfill.PATCH


def test_login_capture_and_css_disagree(tmp_path):
    cache = {user_guid(1): cache_entry("found", BUSINESS_B)}
    plan = plans_by_id(
        [export_row(1, 10, user=1, captured=BUSINESS_A)], tmp_path, cache
    )[1]
    assert plan.outcome == backfill.INCOMPLETE
    assert plan.resolutions[0].state == backfill.SOURCES_DIFFER


def test_no_business_found_for_any_user(tmp_path):
    cache = {user_guid(1): cache_entry("no_business")}
    plan = plans_by_id([export_row(1, 10, user=1)], tmp_path, cache)[1]
    assert plan.outcome == backfill.UNRESOLVED


def test_organization_without_bound_users(tmp_path):
    plans = plans_by_id(
        [export_row(1), export_row(2, 20, keycloak_user_id="")], tmp_path
    )
    assert plans[1].outcome == backfill.NO_BOUND_USERS
    assert plans[2].outcome == backfill.NO_BOUND_USERS


def test_guid_that_is_not_32_hex_characters_is_not_patched(tmp_path):
    plan = plans_by_id([export_row(1, 10, user=1, captured="not-a-guid")], tmp_path)[1]
    assert plan.outcome == backfill.INVALID_GUID


def test_shared_guid_is_reported(tmp_path):
    plans = plans_by_id(
        [
            export_row(1, 10, user=1, captured=BUSINESS_A),
            export_row(2, 20, user=2, captured=BUSINESS_A),
            export_row(3, 30, user=3, captured=BUSINESS_C),
        ],
        tmp_path,
    )
    assert plans[1].guid_shared_with == [2]
    assert plans[2].guid_shared_with == [1]
    assert plans[3].guid_shared_with == []


# --------------------------------------------------------------------------
# CSS API client
# --------------------------------------------------------------------------


def css_client(handler, **kwargs):
    return backfill.CssApiClient(
        "client-id",
        "client-secret",
        "1234",
        "test",
        http=httpx.Client(transport=httpx.MockTransport(handler)),
        token_url="https://sso.example/token",
        base_url="https://css.example/api/v1",
        sleep=lambda seconds: None,
        **kwargs,
    )


def css_user(guid, business_guid=BUSINESS_A.lower(), business_name="CSS Business"):
    attributes = {"bceid_user_guid": [guid]}
    if business_guid:
        attributes["bceid_business_guid"] = [business_guid]
        attributes["bceid_business_name"] = [business_name]
    return {"username": f"{guid}@bceidbusiness", "attributes": attributes}


def test_css_lookup_matches_the_exact_username():
    calls = []

    def handler(request: httpx.Request):
        calls.append(request)
        if request.url.path == "/token":
            assert request.headers["Authorization"].startswith("Basic ")
            return httpx.Response(200, json={"access_token": "t", "expires_in": 300})
        assert request.url.path == "/api/v1/integrations/1234/test/bceid/users"
        assert request.url.params["bceidType"] == "business"
        assert request.url.params["guid"] == user_guid(1)
        assert request.headers["Authorization"] == "Bearer t"
        return httpx.Response(
            200,
            json={
                "data": [
                    css_user(user_guid(1) + "ff", BUSINESS_B.lower()),
                    css_user(user_guid(1)),
                ]
            },
        )

    result = css_client(handler).lookup(user_guid(1))

    assert result.status == backfill.LOOKUP_FOUND
    assert result.business_guid == BUSINESS_A
    assert result.business_name == "CSS Business"
    assert len(calls) == 2


@pytest.mark.parametrize(
    "data, expected",
    [
        ([], backfill.LOOKUP_NOT_FOUND),
        ([css_user(user_guid(1) + "ff")], backfill.LOOKUP_NOT_FOUND),
        ([css_user(user_guid(1), business_guid=None)], backfill.LOOKUP_NO_BUSINESS),
    ],
)
def test_css_lookup_without_a_business(data, expected):
    def handler(request: httpx.Request):
        if request.url.path == "/token":
            return httpx.Response(200, json={"access_token": "t"})
        return httpx.Response(200, json={"data": data})

    assert css_client(handler).lookup(user_guid(1)).status == expected


def test_css_lookup_refreshes_an_expired_token_and_retries_server_errors():
    tokens = iter(["first", "second"])
    responses = iter(
        [
            httpx.Response(401),
            httpx.Response(503),
            httpx.Response(200, json={"data": [css_user(user_guid(1))]}),
        ]
    )
    seen_tokens = []

    def handler(request: httpx.Request):
        if request.url.path == "/token":
            return httpx.Response(200, json={"access_token": next(tokens)})
        seen_tokens.append(request.headers["Authorization"])
        return next(responses)

    result = css_client(handler).lookup(user_guid(1))

    assert result.status == backfill.LOOKUP_FOUND
    assert seen_tokens == ["Bearer first", "Bearer second", "Bearer second"]


def test_css_lookup_reports_persistent_errors():
    def handler(request: httpx.Request):
        if request.url.path == "/token":
            return httpx.Response(200, json={"access_token": "t"})
        return httpx.Response(500)

    result = css_client(handler, max_attempts=2).lookup(user_guid(1))

    assert result.status == backfill.LOOKUP_ERROR
    assert result.detail == "HTTP 500"


def test_css_lookup_stops_on_bad_credentials_without_showing_them():
    def handler(request: httpx.Request):
        return httpx.Response(401, json={"error": "invalid_client"})

    with pytest.raises(backfill.CssApiError) as exc_info:
        css_client(handler).lookup(user_guid(1))

    assert "HTTP 401" in str(exc_info.value)
    assert "client-secret" not in str(exc_info.value)


def test_missing_credentials_are_named(monkeypatch):
    for name in backfill.CREDENTIAL_VARIABLES:
        monkeypatch.delenv(name, raising=False)
    with pytest.raises(backfill.CssApiError, match="CSS_API_CLIENT_SECRET"):
        backfill.client_from_environment("dev")


# --------------------------------------------------------------------------
# Commands
# --------------------------------------------------------------------------


class FakeClient:
    def __init__(self, results):
        self.results = results
        self.looked_up = []

    def lookup(self, guid):
        self.looked_up.append(guid)
        return self.results[guid]


def test_lookup_skips_captured_and_cached_users(tmp_path):
    users = write_export(
        tmp_path / "users.csv",
        [
            export_row(1, 10, user=1, captured=BUSINESS_A),
            export_row(1, 11, user=2),
            export_row(2, 20, user=3),
        ],
    )
    out = tmp_path / "out"
    args = Namespace(
        env="dev",
        users=str(users),
        out=str(out),
        all_users=False,
        refresh=False,
        delay=0,
    )
    client = FakeClient(
        {
            user_guid(2): backfill.LookupResult(
                backfill.LOOKUP_FOUND, BUSINESS_A, "CSS Business"
            ),
            user_guid(3): backfill.LookupResult(backfill.LOOKUP_ERROR, detail="x"),
        }
    )

    assert backfill.run_lookup(args, client_factory=lambda env: client) == 0
    assert client.looked_up == [user_guid(2), user_guid(3)]

    # A second run retries only the error.
    client.looked_up.clear()
    backfill.run_lookup(args, client_factory=lambda env: client)
    assert client.looked_up == [user_guid(3)]

    cache = backfill.read_cache(out / "css_lookups.csv", "dev")
    assert cache[user_guid(2)]["status"] == backfill.LOOKUP_FOUND
    with pytest.raises(ValueError, match="one output folder per environment"):
        backfill.read_cache(out / "css_lookups.csv", "prod")


def test_plan_writes_review_and_sql(tmp_path, capsys):
    users = write_export(
        tmp_path / "users.csv",
        [
            export_row(
                1, 10, user=1, captured=BUSINESS_A, captured_name="Quote's Test Ltd."
            ),
            export_row(2, 20, user=2, captured=BUSINESS_B, current=BUSINESS_B),
            export_row(3),
        ],
    )
    out = tmp_path / "out"

    assert backfill.run_plan(Namespace(env="dev", users=str(users), out=str(out))) == 0

    with open(out / "review.csv", newline="", encoding="utf-8") as handle:
        review = {row["organization_id"]: row for row in csv.DictReader(handle)}
    assert review["1"]["outcome"] == backfill.PATCH
    assert review["2"]["outcome"] == backfill.ALREADY_SET
    assert review["3"]["outcome"] == backfill.NO_BOUND_USERS
    assert (out / "users_review.csv").exists()

    patch = (out / "patch.sql").read_text(encoding="utf-8")
    assert patch.startswith("-- BCeID business GUID backfill\n")
    assert "\\set ON_ERROR_STOP on" in patch
    assert f"(1, '{BUSINESS_A}', 'Quote''s Test Ltd.')" in patch
    assert BUSINESS_B not in patch
    assert patch.rstrip().endswith("ROLLBACK;")
    assert (
        (out / "rollback.sql")
        .read_text(encoding="utf-8")
        .rstrip()
        .endswith("ROLLBACK;")
    )
    assert "patch: 1" in capsys.readouterr().out


def test_plan_with_nothing_to_patch_removes_old_sql(tmp_path):
    users = write_export(tmp_path / "users.csv", [export_row(1)])
    out = tmp_path / "out"
    out.mkdir()
    (out / "patch.sql").write_text("old", encoding="utf-8")

    backfill.run_plan(Namespace(env="dev", users=str(users), out=str(out)))

    assert not (out / "patch.sql").exists()


def test_output_inside_the_repository_is_refused(tmp_path):
    repository_root = Path(backfill.__file__).resolve().parents[3]
    with pytest.raises(ValueError, match="inside the repository"):
        backfill.check_output_dir(repository_root / "backend" / "bceid-out")
    assert backfill.check_output_dir(tmp_path / "out").is_dir()


def test_main_reports_errors_without_a_traceback(tmp_path, capsys):
    exit_code = backfill.main(
        [
            "plan",
            "--env",
            "dev",
            "--users",
            str(tmp_path / "missing.csv"),
            "--out",
            str(tmp_path / "out"),
        ]
    )
    assert exit_code == 1
    assert capsys.readouterr().err.startswith("error:")


# --------------------------------------------------------------------------
# Generated SQL against the database
# --------------------------------------------------------------------------


def patch_plan(organization_id, guid, name):
    organization = backfill.ExportedOrganization(
        organization_id, f"Organization {organization_id}", "Registered", None
    )
    return backfill.OrganizationPlan(organization, backfill.PATCH, guid, name)


async def run_statements(dbsession, statements):
    for statement in statements:
        await dbsession.execute(text(statement))


async def organization_guids(dbsession, organization_ids):
    result = await dbsession.execute(
        text(
            "SELECT organization_id, bceid_business_guid, bceid_business_name, "
            "update_user FROM organization WHERE organization_id = ANY(:ids) "
            "ORDER BY organization_id"
        ),
        {"ids": organization_ids},
    )
    return [tuple(row) for row in result]


@pytest.fixture
async def backfill_organizations(add_models):
    organizations = [
        Organization(
            organization_id=organization_id,
            name=f"Backfill Test Organization {organization_id}",
            organization_type_id=1,
        )
        for organization_id in (9101, 9102, 9103)
    ]
    await add_models(organizations)
    return organizations


@pytest.mark.anyio
async def test_patch_and_rollback_sql_on_the_database(
    dbsession, backfill_organizations
):
    plans = [
        patch_plan(9101, BUSINESS_A, "Quote's Test Ltd."),
        patch_plan(9102, BUSINESS_B, None),
        # Not planned: 9103 keeps whatever it has.
        backfill.OrganizationPlan(
            backfill.ExportedOrganization(9103, "Organization 9103", None, None),
            backfill.AMBIGUOUS,
        ),
    ]
    await dbsession.execute(
        text(
            "UPDATE organization SET bceid_business_guid = :guid "
            "WHERE organization_id = 9103"
        ),
        {"guid": BUSINESS_C},
    )

    await run_statements(dbsession, backfill.patch_statements(plans))

    patched = await organization_guids(dbsession, [9101, 9102, 9103])
    assert patched[:2] == [
        (9101, BUSINESS_A, "Quote's Test Ltd.", backfill.AUDIT_USERNAME),
        (9102, BUSINESS_B, None, backfill.AUDIT_USERNAME),
    ]
    assert patched[2][1:3] == (BUSINESS_C, None)
    audited = await dbsession.execute(
        text(
            "SELECT count(*) FROM audit_log WHERE table_name = 'organization' "
            "AND create_user = :user AND new_values ->> 'bceid_business_guid' "
            "IS NOT NULL"
        ),
        {"user": backfill.AUDIT_USERNAME},
    )
    assert audited.scalar_one() == 2

    # Re-running the same patch is a no-op that still verifies.
    await dbsession.execute(text(f"DROP TABLE {backfill.TEMP_TABLE}"))
    await run_statements(dbsession, backfill.patch_statements(plans))

    await dbsession.execute(text(f"DROP TABLE {backfill.TEMP_TABLE}"))
    await run_statements(dbsession, backfill.rollback_statements(plans))

    rolled_back = await organization_guids(dbsession, [9101, 9102, 9103])
    assert [row[1:3] for row in rolled_back] == [
        (None, None),
        (None, None),
        (BUSINESS_C, None),
    ]


@pytest.mark.anyio
async def test_patch_sql_fails_when_an_organization_changed_since_planning(
    dbsession, backfill_organizations
):
    await dbsession.execute(
        text(
            "UPDATE organization SET bceid_business_guid = :guid "
            "WHERE organization_id = 9101"
        ),
        {"guid": BUSINESS_C},
    )
    plans = [
        patch_plan(9101, BUSINESS_A, "Business A"),
        patch_plan(9102, BUSINESS_B, "Business B"),
    ]

    with pytest.raises(DBAPIError, match="1 of 2 planned organizations"):
        async with dbsession.begin_nested():
            await run_statements(dbsession, backfill.patch_statements(plans))

    assert [row[1] for row in await organization_guids(dbsession, [9101, 9102])] == [
        BUSINESS_C,
        None,
    ]
