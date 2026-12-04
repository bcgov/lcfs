"""Who may edit an initiative agreement package (#5552).

Analysts, managers and Directors can edit it while the agreement is a Draft.
Once it is Underway the package is read-only (#5554): the Director is refused
for their role (403), analysts and managers for the agreement's state (409).
"""

import pytest
from fastapi import FastAPI, status
from httpx import AsyncClient

from lcfs.tests.initiative_agreement.test_designated_actions_api import (
    IDIR_DIRECTOR,
    IDIR_IA_MANAGER,
)
from lcfs.tests.initiative_agreement.test_initiative_agreement_api import (
    IDIR_IA_ANALYST,
    _lifecycle_status_id,
)
from lcfs.tests.initiative_agreement.test_set_underway import (
    PROPONENT,
    _seed_draft_package,
)

AUTHORING_ROLES = [IDIR_IA_ANALYST, IDIR_IA_MANAGER, IDIR_DIRECTOR]


async def _set_lifecycle(dbsession, agreement, status_name):
    agreement.lifecycle_status_id = await _lifecycle_status_id(dbsession, status_name)
    await dbsession.flush()


def _requests(fastapi_app, package):
    """One authoring request for each part of the package: (method, url, body)."""
    agreement_id = package.agreement.initiative_agreement_id
    path = fastapi_app.url_path_for
    return {
        "edit agreement": (
            "put",
            path("update_agreement", initiative_agreement_id=agreement_id),
            {"title": "Prepared in draft"},
        ),
        "add designated action": (
            "post",
            path("create_designated_action", initiative_agreement_id=agreement_id),
            {"name": "A new action"},
        ),
        "edit designated action": (
            "put",
            path(
                "update_designated_action",
                designated_action_id=package.action.designated_action_id,
            ),
            {"name": "Renamed action"},
        ),
        "add evidence requirement": (
            "post",
            path(
                "create_evidence_requirement",
                designated_action_id=package.action.designated_action_id,
            ),
            {"title": "Insurance", "description": "Proof of insurance"},
        ),
        "edit evidence requirement": (
            "put",
            path(
                "update_evidence_requirement",
                evidence_requirement_id=package.requirement.evidence_requirement_id,
            ),
            {"title": "Permits (revised)"},
        ),
        "remove evidence requirement": (
            "delete",
            path(
                "deactivate_evidence_requirement",
                evidence_requirement_id=package.requirement.evidence_requirement_id,
            ),
            None,
        ),
        "add note": (
            "post",
            path("create_note", initiative_agreement_id=agreement_id),
            {"noteText": "<p>Another note</p>"},
        ),
        "edit note": (
            "put",
            path(
                "update_note",
                initiative_agreement_id=agreement_id,
                note_id=package.note.initiative_agreement_note_id,
            ),
            {"noteNumber": 1, "noteText": "<p>Edited note</p>"},
        ),
        "delete note": (
            "delete",
            path(
                "delete_note",
                initiative_agreement_id=agreement_id,
                note_id=package.note.initiative_agreement_note_id,
            ),
            None,
        ),
    }


async def _send(client, request):
    method, url, body = request
    if body is None:
        return await getattr(client, method)(url)
    return await getattr(client, method)(url, json=body)


@pytest.mark.anyio
@pytest.mark.parametrize("roles", AUTHORING_ROLES)
async def test_idir_ia_roles_can_prepare_a_draft_package(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession, roles
):
    package = await _seed_draft_package(dbsession, "IA-26AUTH1")
    set_mock_user(fastapi_app, roles)

    for name, request in _requests(fastapi_app, package).items():
        response = await _send(client, request)
        assert response.status_code < 300, f"{name}: {response.text}"


@pytest.mark.anyio
async def test_a_director_cannot_author_the_package_once_it_is_underway(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    package = await _seed_draft_package(dbsession, "IA-26AUTH2")
    await _set_lifecycle(dbsession, package.agreement, "Underway")
    set_mock_user(fastapi_app, IDIR_DIRECTOR)

    for name, request in _requests(fastapi_app, package).items():
        response = await _send(client, request)
        assert response.status_code == status.HTTP_403_FORBIDDEN, name


@pytest.mark.anyio
@pytest.mark.parametrize("roles", [IDIR_IA_ANALYST, IDIR_IA_MANAGER])
async def test_analysts_and_managers_meet_the_underway_lock(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession, roles
):
    """Their role still allows the edit; the package lock refuses it."""
    package = await _seed_draft_package(dbsession, "IA-26AUTH3")
    await _set_lifecycle(dbsession, package.agreement, "Underway")
    set_mock_user(fastapi_app, roles)

    for name, request in _requests(fastapi_app, package).items():
        response = await _send(client, request)
        assert response.status_code == status.HTTP_409_CONFLICT, name


@pytest.mark.anyio
@pytest.mark.parametrize("lifecycle", ["Draft", "Underway"])
async def test_a_proponent_cannot_author_the_package(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession, lifecycle
):
    package = await _seed_draft_package(dbsession, "IA-26AUTH4")
    await _set_lifecycle(dbsession, package.agreement, lifecycle)
    set_mock_user(fastapi_app, PROPONENT)

    for name, request in _requests(fastapi_app, package).items():
        response = await _send(client, request)
        assert response.status_code == status.HTTP_403_FORBIDDEN, name


@pytest.mark.anyio
@pytest.mark.parametrize(
    "roles, lifecycle, expected",
    [
        (IDIR_DIRECTOR, "Draft", True),
        (IDIR_DIRECTOR, "Underway", False),
        (IDIR_IA_ANALYST, "Draft", True),
        (IDIR_IA_ANALYST, "Underway", True),
        (IDIR_IA_MANAGER, "Underway", True),
    ],
)
async def test_the_profiles_say_whether_the_caller_may_edit_the_package(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_mock_user,
    dbsession,
    roles,
    lifecycle,
    expected,
):
    """The page reads this flag rather than guessing from roles. It answers
    for the caller's role; whether the package is open to edits at all is
    packageEditable (#5554)."""
    package = await _seed_draft_package(dbsession, "IA-26AUTH5")
    await _set_lifecycle(dbsession, package.agreement, lifecycle)
    set_mock_user(fastapi_app, roles)

    agreement_response = await client.get(
        fastapi_app.url_path_for(
            "get_initiative_agreement_profile",
            initiative_agreement_id=package.agreement.initiative_agreement_id,
        )
    )
    action_response = await client.get(
        fastapi_app.url_path_for(
            "get_designated_action_profile",
            designated_action_id=package.action.designated_action_id,
        )
    )

    assert agreement_response.json()["canEditPackage"] is expected
    assert action_response.json()["canEditPackage"] is expected
