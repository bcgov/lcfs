import datetime

import pytest
from fastapi import FastAPI, HTTPException, status
from httpx import AsyncClient
from unittest.mock import AsyncMock, MagicMock

from lcfs.db.models.user.Role import RoleEnum
from lcfs.db.models.initiative_agreement.InitiativeAgreement import (
    RECORD_KIND_AGREEMENT,
    RECORD_KIND_LEGACY_AWARD,
)
from lcfs.web.api.initiative_agreement.repo import InitiativeAgreementRepository
from lcfs.web.api.initiative_agreement.schema import (
    InitiativeAgreementCreateSchema,
    InitiativeAgreementSchema,
    InitiativeAgreementUpdateSchema,
)
from lcfs.web.api.initiative_agreement.services import InitiativeAgreementServices
from lcfs.web.api.initiative_agreement.validation import InitiativeAgreementValidation
from unittest.mock import patch


@pytest.fixture
def mock_initiative_agreement_services():
    return MagicMock(spec=InitiativeAgreementServices)


@pytest.fixture
def mock_initiative_agreement_repo():
    # validate_organization_access loads the agreement through the repository
    repo = MagicMock(spec=InitiativeAgreementRepository)
    repo.get_initiative_agreement_by_id = AsyncMock(
        return_value=MagicMock(record_kind=RECORD_KIND_LEGACY_AWARD)
    )
    return repo


@pytest.fixture
def mock_initiative_agreement_validation():
    validation = MagicMock(spec=InitiativeAgreementValidation)

    validation.validate_initiative_agreement_update.return_value = None
    validation.validate_initiative_agreement_create.return_value = None

    return validation


@pytest.mark.anyio
async def test_get_initiative_agreement(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_mock_user,
    mock_initiative_agreement_services,
    mock_initiative_agreement_repo,
):
    with patch(
        "lcfs.web.api.initiative_agreement.services.InitiativeAgreementServices",
        mock_initiative_agreement_services,
    ):
        set_mock_user(fastapi_app, [RoleEnum.IA_ANALYST])
        initiative_agreement_id = 1

        # Mock the service method
        mock_initiative_agreement_services.get_initiative_agreement.return_value = (
            InitiativeAgreementSchema(
                initiative_agreement_id=initiative_agreement_id,
                to_organization={"name": "name", "organizationId": 3},
                create_date=datetime.datetime.today().date().isoformat(),
                compliance_units=150,
                current_status={
                    "initiative_agreement_status_id": 1,
                    "status": "Updated",
                },
                to_organization_id=3,
                gov_comment="Updated initiative agreement.",
                history=[],
            )
        )

        # Use dependency override
        fastapi_app.dependency_overrides[InitiativeAgreementServices] = (
            lambda: mock_initiative_agreement_services
        )
        fastapi_app.dependency_overrides[InitiativeAgreementRepository] = (
            lambda: mock_initiative_agreement_repo
        )

        url = fastapi_app.url_path_for(
            "get_initiative_agreement", initiative_agreement_id=initiative_agreement_id
        )
        response = await client.get(url)
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["initiativeAgreementId"] == initiative_agreement_id


@pytest.mark.anyio
async def test_get_initiative_agreement_requires_ia_role_for_management_records(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_mock_user,
    mock_initiative_agreement_services,
    mock_initiative_agreement_repo,
):
    set_mock_user(fastapi_app, [RoleEnum.GOVERNMENT, RoleEnum.ANALYST])
    mock_initiative_agreement_repo.get_initiative_agreement_by_id.return_value = (
        MagicMock(record_kind=RECORD_KIND_AGREEMENT)
    )
    fastapi_app.dependency_overrides[InitiativeAgreementServices] = (
        lambda: mock_initiative_agreement_services
    )
    fastapi_app.dependency_overrides[InitiativeAgreementRepository] = (
        lambda: mock_initiative_agreement_repo
    )

    url = fastapi_app.url_path_for(
        "get_initiative_agreement", initiative_agreement_id=1
    )
    response = await client.get(url)

    assert response.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.anyio
async def test_get_management_initiative_agreement_for_ia_analyst(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_mock_user,
    mock_initiative_agreement_services,
    mock_initiative_agreement_validation,
):
    set_mock_user(fastapi_app, [RoleEnum.IA_ANALYST])
    mock_initiative_agreement_validation.validate_organization_access.return_value = (
        MagicMock(record_kind=RECORD_KIND_AGREEMENT)
    )
    mock_initiative_agreement_services.get_initiative_agreement.return_value = (
        InitiativeAgreementSchema(
            initiative_agreement_id=1,
            to_organization={"name": "name", "organizationId": 3},
            create_date=datetime.datetime.today().date().isoformat(),
            compliance_units=150,
            current_status={"initiative_agreement_status_id": 1, "status": "Draft"},
            to_organization_id=3,
            history=[],
        )
    )
    fastapi_app.dependency_overrides[InitiativeAgreementServices] = (
        lambda: mock_initiative_agreement_services
    )
    fastapi_app.dependency_overrides[InitiativeAgreementValidation] = (
        lambda: mock_initiative_agreement_validation
    )

    url = fastapi_app.url_path_for(
        "get_initiative_agreement", initiative_agreement_id=1
    )
    response = await client.get(url)

    assert response.status_code == status.HTTP_200_OK


@pytest.mark.anyio
async def test_create_initiative_agreement(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_mock_user,
    mock_initiative_agreement_services,
    mock_initiative_agreement_validation,
):
    set_mock_user(fastapi_app, [RoleEnum.IA_ANALYST])
    url = fastapi_app.url_path_for("create_initiative_agreement")
    initiative_agreement_payload = InitiativeAgreementCreateSchema(
        compliance_units=150,
        current_status="Draft",
        to_organization_id=3,
    )

    # Mock the service method
    mock_initiative_agreement_services.create_initiative_agreement.return_value = (
        InitiativeAgreementSchema(
            initiative_agreement_id=1,
            to_organization={"name": "name", "organizationId": 3},
            create_date=datetime.datetime.today().date().isoformat(),
            compliance_units=150,
            current_status={"initiative_agreement_status_id": 1, "status": "Updated"},
            to_organization_id=3,
            history=[],
        )
    )

    # Use dependency override
    fastapi_app.dependency_overrides[InitiativeAgreementServices] = (
        lambda: mock_initiative_agreement_services
    )
    fastapi_app.dependency_overrides[InitiativeAgreementValidation] = (
        lambda: mock_initiative_agreement_validation
    )

    data = initiative_agreement_payload.model_dump(by_alias=True)
    response = await client.post(url, json=data)
    assert response.status_code == status.HTTP_201_CREATED
    assert data["complianceUnits"] == 150


@pytest.mark.anyio
async def test_update_initiative_agreement(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_mock_user,
    mock_initiative_agreement_services,
    mock_initiative_agreement_validation,
):
    set_mock_user(fastapi_app, [RoleEnum.IA_ANALYST])
    initiative_agreement_id = 1
    url = fastapi_app.url_path_for("update_initiative_agreement")
    initiative_agreement_update_payload = InitiativeAgreementUpdateSchema(
        initiative_agreement_id=initiative_agreement_id,
        compliance_units=150,
        current_status="Draft",
        to_organization_id=3,
    )

    # Mock the service method
    mock_initiative_agreement_services.update_initiative_agreement.return_value = (
        InitiativeAgreementSchema(
            initiative_agreement_id=initiative_agreement_id,
            to_organization={"name": "name", "organizationId": 3},
            create_date=datetime.datetime.today().date().isoformat(),
            compliance_units=150,
            current_status={"initiative_agreement_status_id": 1, "status": "Updated"},
            to_organization_id=3,
            history=[],
        )
    )

    # Use dependency override
    fastapi_app.dependency_overrides[InitiativeAgreementServices] = (
        lambda: mock_initiative_agreement_services
    )
    fastapi_app.dependency_overrides[InitiativeAgreementValidation] = (
        lambda: mock_initiative_agreement_validation
    )

    response = await client.put(
        url, json=initiative_agreement_update_payload.model_dump(by_alias=True)
    )

    data = response.json()

    assert response.status_code == status.HTTP_200_OK
    assert data["complianceUnits"] == 150


@pytest.mark.anyio
async def test_create_initiative_agreement_rejects_approved_status():
    validation = InitiativeAgreementValidation()
    request = MagicMock(user=MagicMock(role_names={RoleEnum.ANALYST}))
    payload = InitiativeAgreementCreateSchema(
        compliance_units=150,
        current_status="Approved",
        to_organization_id=3,
    )

    with pytest.raises(HTTPException) as exc_info:
        await validation.validate_initiative_agreement_create(request, payload)

    assert exc_info.value.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.anyio
async def test_create_initiative_agreement_rejects_general_government_user(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user
):
    set_mock_user(fastapi_app, [RoleEnum.GOVERNMENT])
    url = fastapi_app.url_path_for("create_initiative_agreement")

    response = await client.post(
        url,
        json={
            "complianceUnits": 150,
            "currentStatus": "Draft",
            "toOrganizationId": 3,
        },
    )

    assert response.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.anyio
async def test_update_initiative_agreement_rejects_approved_record():
    service = MagicMock(spec=InitiativeAgreementServices)
    service.get_initiative_agreement = AsyncMock(
        return_value=MagicMock(current_status=MagicMock(status="Approved"))
    )
    validation = InitiativeAgreementValidation(service=service)
    request = MagicMock()
    payload = InitiativeAgreementUpdateSchema(
        initiative_agreement_id=1,
        compliance_units=150,
        current_status="Draft",
        to_organization_id=3,
    )

    with pytest.raises(HTTPException) as exc_info:
        await validation.validate_initiative_agreement_update(request, payload)

    assert exc_info.value.status_code == status.HTTP_403_FORBIDDEN
