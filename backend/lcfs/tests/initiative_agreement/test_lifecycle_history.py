"""The package status history an IDIR user reads (#5759)."""

from datetime import date

import pytest
from sqlalchemy import select

from lcfs.db.models.initiative_agreement.InitiativeAgreementChangeOrder import (
    InitiativeAgreementChangeOrder,
)
from lcfs.db.models.initiative_agreement.InitiativeAgreementLifecycleHistory import (
    InitiativeAgreementLifecycleHistory,
)
from lcfs.db.models.user.Role import RoleEnum
from lcfs.tests.initiative_agreement.test_change_orders import (
    ANALYST,
    DIRECTOR,
    MANAGER,
    _accept,
    _package,
    _service,
    _start,
)
from lcfs.tests.initiative_agreement.test_initiative_agreement_api import (
    _lifecycle_status_id,
)

DRAFT, UNDERWAY, CHANGE_ORDER = "Draft", "Underway", "Change order draft"


def _url(app, agreement_id):
    return str(
        app.url_path_for("get_lifecycle_history", initiative_agreement_id=agreement_id)
    )


async def _history(dbsession, agreement_id):
    return await _service(dbsession, DIRECTOR).get_lifecycle_history(
        agreement_id, DIRECTOR
    )


@pytest.mark.anyio
@pytest.mark.parametrize(
    "roles",
    [
        [RoleEnum.IA_ANALYST, RoleEnum.GOVERNMENT],
        [RoleEnum.IA_MANAGER, RoleEnum.GOVERNMENT],
        [RoleEnum.DIRECTOR, RoleEnum.GOVERNMENT],
    ],
)
async def test_idir_reads_every_change_newest_first(
    client, fastapi_app, set_mock_user, dbsession, roles
):
    package = await _package(dbsession, "IA-26HIST1")
    agreement_id = package.agreement.initiative_agreement_id
    package.agreement.lifecycle_status_id = await _lifecycle_status_id(dbsession, DRAFT)
    dbsession.add(
        InitiativeAgreementLifecycleHistory(
            initiative_agreement_id=agreement_id,
            lifecycle_status_id=package.agreement.lifecycle_status_id,
            display_name="Ana Analyst",
        )
    )
    await dbsession.flush()
    await dbsession.refresh(package.agreement)
    director = _service(dbsession, DIRECTOR)
    await director.set_agreement_underway(agreement_id, DIRECTOR)
    await _start(dbsession, package, user=ANALYST)
    await _accept(dbsession, package)
    await _start(dbsession, package, user=MANAGER)
    await _service(dbsession, MANAGER).discard_change_order(agreement_id, MANAGER)
    await director.cancel_agreement(agreement_id, "The project ended.", DIRECTOR)

    set_mock_user(fastapi_app, roles)
    response = await client.get(_url(fastapi_app, agreement_id))

    assert response.status_code == 200, response.text
    rows = response.json()
    assert [
        (
            row["fromStatus"],
            row["toStatus"],
            row["displayName"],
            row["changeOrderNumber"],
            row["reason"],
        )
        for row in rows
    ] == [
        (UNDERWAY, "Canceled", "Dee Director", None, "The project ended."),
        (CHANGE_ORDER, UNDERWAY, "Max Manager", 2, None),
        (UNDERWAY, CHANGE_ORDER, "Max Manager", 2, None),
        (CHANGE_ORDER, UNDERWAY, "Dee Director", 1, None),
        (UNDERWAY, CHANGE_ORDER, "Ana Analyst", 1, None),
        (DRAFT, UNDERWAY, "Dee Director", None, None),
        (None, DRAFT, "Ana Analyst", None, None),
    ]
    assert all(row["createDate"] for row in rows)


@pytest.mark.anyio
@pytest.mark.parametrize(
    "roles",
    [
        [RoleEnum.SUPPLIER, RoleEnum.IA_PROPONENT],
        [RoleEnum.SUPPLIER, RoleEnum.IA_SIGNER],
        [RoleEnum.SUPPLIER],
        [RoleEnum.GOVERNMENT, RoleEnum.ANALYST],
        [RoleEnum.GOVERNMENT, RoleEnum.COMPLIANCE_MANAGER],
        [RoleEnum.GOVERNMENT, RoleEnum.ADMINISTRATOR],
    ],
)
async def test_other_roles_are_refused(
    client, fastapi_app, set_mock_user, dbsession, roles
):
    package = await _package(dbsession, "IA-26HIST2")
    # An organization user of the agreement's own organization.
    details = {"organization_id": package.org_id} if RoleEnum.SUPPLIER in roles else {}
    set_mock_user(fastapi_app, roles, details)

    response = await client.get(
        _url(fastapi_app, package.agreement.initiative_agreement_id)
    )

    assert response.status_code == 403


@pytest.mark.anyio
async def test_a_missing_agreement_is_not_found(client, fastapi_app, set_mock_user):
    set_mock_user(fastapi_app, [RoleEnum.DIRECTOR, RoleEnum.GOVERNMENT])
    assert (await client.get(_url(fastapi_app, 99999999))).status_code == 404


@pytest.mark.anyio
async def test_histories_of_two_agreements_do_not_mix(dbsession):
    first = await _package(dbsession, "IA-26HIST3")
    second = await _package(dbsession, "IA-26HIST4")
    await _start(dbsession, first)
    await _start(dbsession, second)
    await _accept(dbsession, first, date(2026, 1, 15))

    rows = await _history(dbsession, first.agreement.initiative_agreement_id)
    assert [(r.from_status, r.to_status) for r in rows] == [
        (CHANGE_ORDER, UNDERWAY),
        (None, CHANGE_ORDER),
    ]
    [only] = await _history(dbsession, second.agreement.initiative_agreement_id)
    assert (only.from_status, only.to_status) == (None, CHANGE_ORDER)


@pytest.mark.anyio
async def test_each_change_order_step_stores_its_change_order(dbsession):
    package = await _package(dbsession, "IA-26HIST5")
    agreement_id = package.agreement.initiative_agreement_id
    await _start(dbsession, package)
    await _accept(dbsession, package)

    change_order_id = await dbsession.scalar(
        select(
            InitiativeAgreementChangeOrder.initiative_agreement_change_order_id
        ).where(InitiativeAgreementChangeOrder.initiative_agreement_id == agreement_id)
    )
    stored = await dbsession.scalars(
        select(InitiativeAgreementLifecycleHistory.change_order_id).where(
            InitiativeAgreementLifecycleHistory.initiative_agreement_id == agreement_id
        )
    )
    assert stored.all() == [change_order_id, change_order_id]
