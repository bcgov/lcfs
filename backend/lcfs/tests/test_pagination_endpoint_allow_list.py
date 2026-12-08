"""
Every paginated list endpoint rejects a filter on a field outside its
allow-list with a 400, instead of resolving it against the model (and leaking
hidden columns), silently ignoring it, or failing with a 500.
"""

from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import FastAPI, HTTPException, status
from httpx import AsyncClient

from lcfs.db.models.user.Role import RoleEnum
from lcfs.web.api.allocation_agreement.repo import AllocationAgreementRepository
from lcfs.web.api.base import FilterModel, PaginationRequestSchema
from lcfs.web.api.charging_site.repo import ChargingSiteRepository
from lcfs.web.api.final_supply_equipment.repo import FinalSupplyEquipmentRepository
from lcfs.web.api.fuel_export.repo import FuelExportRepository
from lcfs.web.api.fuel_supply.repo import FuelSupplyRepository
from lcfs.web.api.initiative_agreement.repo import InitiativeAgreementRepository
from lcfs.web.api.notional_transfer.repo import NotionalTransferRepository
from lcfs.web.api.other_uses.repo import OtherUsesRepository

GOV = [RoleEnum.GOVERNMENT, RoleEnum.ANALYST]
ADMIN = [RoleEnum.GOVERNMENT, RoleEnum.ADMINISTRATOR]
SUPPLIER = [
    RoleEnum.SUPPLIER,
    RoleEnum.COMPLIANCE_REPORTING,
    RoleEnum.SIGNING_AUTHORITY,
    RoleEnum.TRANSFER,
    RoleEnum.MANAGE_USERS,
]
IA = [RoleEnum.GOVERNMENT, RoleEnum.IA_ANALYST]

# (path, roles, filter field). Fields that are real but hidden columns are
# used where the model has them, since those are the ones worth probing.
ENDPOINTS = [
    ("/api/transactions/", GOV, "fromOrgComment"),
    ("/api/transactions/1", GOV, "governmentComment"),
    ("/api/organization/transactions", SUPPLIER, "toOrgComment"),
    ("/api/users/list", GOV, "keycloakUsername"),
    ("/api/organization/1/users/list", SUPPLIER, "keycloakEmail"),
    ("/api/users/1/activity", ADMIN, "noSuchField"),
    ("/api/users/activities/all", ADMIN, "noSuchField"),
    ("/api/users/login-history", ADMIN, "noSuchField"),
    ("/api/notifications/list", GOV, "noSuchField"),
    ("/api/organizations/", GOV, "noSuchField"),
    ("/api/organizations/credit-market-audit-logs/list", GOV, "noSuchField"),
    ("/api/organizations/1/penalties/logs/list", GOV, "noSuchField"),
    ("/api/organization/1/reports/list", SUPPLIER, "assignedAnalystId"),
    ("/api/reports/list", GOV, "noSuchField"),
    ("/api/fuel-codes/list", GOV, "noSuchField"),
    ("/api/fuel-codes/my-list", [RoleEnum.CI_APPLICANT], "noSuchField"),
    ("/api/fuel-codes/bulletins?bulletinType=current", GOV, "noSuchField"),
    (
        "/api/fuel-codes/government/bulletins?bulletinType=current",
        GOV,
        "noSuchField",
    ),
    ("/api/ci-applications/list", GOV, "noSuchField"),
    ("/api/initiative-agreements/list", IA, "noSuchField"),
    ("/api/initiative-agreements/designated-actions/list", IA, "noSuchField"),
    ("/api/lcjfip/applications/list", IA, "noSuchField"),
    ("/api/fuel-supply/organization/1", GOV, "noSuchField"),
    ("/api/audit-log/list", ADMIN, "noSuchField"),
    ("/api/credit-ledger/organization/1", GOV, "noSuchField"),
    ("/api/charging-equipment/list", SUPPLIER, "noSuchField"),
    ("/api/charging-sites/list-all", GOV, "noSuchField"),
    ("/api/allocation-agreement/index", GOV, "noSuchField"),
]


@pytest.mark.anyio
@pytest.mark.parametrize(
    "path, roles, field", ENDPOINTS, ids=[path for path, _, _ in ENDPOINTS]
)
async def test_non_allow_listed_filter_returns_400(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_mock_user,
    path,
    roles,
    field,
) -> None:
    set_mock_user(fastapi_app, roles)

    response = await client.post(
        path,
        json={
            "page": 1,
            "size": 10,
            "sortOrders": [],
            "filters": [
                {
                    "filterType": "text",
                    "type": "contains",
                    "filter": "x",
                    "field": field,
                }
            ],
        },
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST, response.text
    assert response.json()["detail"].startswith("Unsupported")


def _pagination(field):
    return PaginationRequestSchema(
        page=1,
        size=10,
        filters=[
            FilterModel(filter_type="text", type="contains", filter="x", field=field)
        ],
    )


# Endpoints scoped to a compliance report, charging site or agreement validate
# the parent record before paging, so their list queries are exercised directly.
# Each rejects the filter before touching the database.
REPO_CALLS = {
    "fuel_supply": lambda db, p: FuelSupplyRepository(db).get_fuel_supplies_paginated(
        p, 1
    ),
    "fuel_export": lambda db, p: FuelExportRepository(db).get_fuel_exports_paginated(
        p, 1
    ),
    "notional_transfer": lambda db, p: NotionalTransferRepository(
        db, MagicMock()
    ).get_notional_transfers_paginated(p, 1),
    "other_uses": lambda db, p: OtherUsesRepository(
        db, MagicMock()
    ).get_other_uses_paginated(p, 1),
    "allocation_agreement": lambda db, p: AllocationAgreementRepository(
        db, MagicMock()
    ).get_allocation_agreements_paginated(p, 1),
    "final_supply_equipment": lambda db, p: FinalSupplyEquipmentRepository(
        db
    ).get_fse_paginated(p, 1),
    "fse_reporting": lambda db, p: FinalSupplyEquipmentRepository(
        db
    ).get_fse_reporting_list_paginated(1, p, 1),
    "charging_site_equipment": lambda db, p: ChargingSiteRepository(
        db
    ).get_equipment_for_charging_site_paginated(1, p),
    "charging_site_equipment_history": lambda db, p: ChargingSiteRepository(
        db
    ).get_equipment_history_for_charging_site_paginated(1, p),
    "designated_actions": lambda db, p: InitiativeAgreementRepository(
        db
    ).get_designated_actions_paginated(1, p),
}


@pytest.mark.anyio
@pytest.mark.parametrize("name", REPO_CALLS)
async def test_scoped_list_rejects_non_allow_listed_filter(name) -> None:
    db = AsyncMock()

    with pytest.raises(HTTPException) as exc_info:
        await REPO_CALLS[name](db, _pagination("createUser"))

    assert exc_info.value.status_code == status.HTTP_400_BAD_REQUEST
    db.execute.assert_not_called()
