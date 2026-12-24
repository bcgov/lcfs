from typing import Optional, cast
from unittest.mock import AsyncMock, MagicMock

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from lcfs.db.models.user.Role import RoleEnum
from lcfs.db.models.user.UserProfile import UserProfile
from lcfs.web.api.search.entities.base import EntitySearch, SearchContext
from lcfs.web.api.search.schema import SearchResultItem
from lcfs.web.api.search.services import SearchService


def _result(entity_type: str, entity_id: int) -> SearchResultItem:
    return SearchResultItem(
        entity_type=entity_type,
        entity_id=entity_id,
        title=f"Result {entity_id}",
        subtitle="",
        route=f"/{entity_type}/{entity_id}",
    )


def _user(
    organization_id: Optional[int] = None,
    role_names: Optional[list[RoleEnum]] = None,
) -> UserProfile:
    user = MagicMock(spec=UserProfile)
    user.organization_id = organization_id
    user.role_names = role_names or []
    return cast(UserProfile, user)


@pytest.mark.anyio
async def test_empty_query_does_not_execute_entity_searches(monkeypatch):
    handler = AsyncMock(return_value=[_result("organization", 1)])
    monkeypatch.setattr(
        "lcfs.web.api.search.services.SEARCH_ENTITIES",
        (EntitySearch("organization", "Organizations", handler),),
    )
    service = SearchService(AsyncMock(spec=AsyncSession))

    response = await service.search("   ", _user())

    assert response.query == "   "
    assert response.groups == []
    assert response.total == 0
    assert response.applied_filters == {}
    handler.assert_not_awaited()


@pytest.mark.anyio
async def test_search_preserves_registry_order_and_omits_empty_groups(monkeypatch):
    first_handler = AsyncMock(return_value=[_result("organization", 1)])
    empty_handler = AsyncMock(return_value=[])
    last_handler = AsyncMock(return_value=[_result("user", 2), _result("user", 3)])
    monkeypatch.setattr(
        "lcfs.web.api.search.services.SEARCH_ENTITIES",
        (
            EntitySearch("organization", "Organizations", first_handler),
            EntitySearch("transfer", "Transfers", empty_handler),
            EntitySearch("user", "Users", last_handler),
        ),
    )
    db = AsyncMock(spec=AsyncSession)
    service = SearchService(db)

    response = await service.search(
        "parkland active",
        _user(42, [RoleEnum.GOVERNMENT, RoleEnum.ANALYST]),
    )

    assert [group.entity_type for group in response.groups] == [
        "organization",
        "user",
    ]
    assert response.total == 3
    assert response.applied_filters == {"status": "active"}
    for handler in (first_handler, empty_handler, last_handler):
        handler.assert_awaited_once()
        called_db, context = handler.await_args.args
        assert called_db is db
        assert isinstance(context, SearchContext)
        assert context.is_government
        assert context.organization_id is None
        assert context.query.text == "parkland"
        assert not context.can_search_idir_users


@pytest.mark.anyio
async def test_search_context_allows_idir_user_profiles_for_administrators(monkeypatch):
    contexts: list[SearchContext] = []

    async def capture_context(
        _db: AsyncSession, context: SearchContext
    ) -> list[SearchResultItem]:
        contexts.append(context)
        return []

    monkeypatch.setattr(
        "lcfs.web.api.search.services.SEARCH_ENTITIES",
        (EntitySearch("user", "Users", capture_context),),
    )
    service = SearchService(AsyncMock(spec=AsyncSession))

    await service.search(
        "example", _user(None, [RoleEnum.GOVERNMENT, RoleEnum.ADMINISTRATOR])
    )

    assert contexts[0].can_search_idir_users


@pytest.mark.anyio
async def test_transfer_search_propagates_the_suppliers_organization(monkeypatch):
    contexts: list[SearchContext] = []

    async def capture_context(
        _db: AsyncSession, context: SearchContext
    ) -> list[SearchResultItem]:
        contexts.append(context)
        return []

    monkeypatch.setattr(
        "lcfs.web.api.search.services.SEARCH_ENTITIES",
        (EntitySearch("transfer", "Transfers", capture_context),),
    )
    service = SearchService(AsyncMock(spec=AsyncSession))

    await service.search("transfers", _user(17, [RoleEnum.SUPPLIER, RoleEnum.TRANSFER]))

    assert len(contexts) == 1
    assert not contexts[0].is_government
    assert contexts[0].organization_id == 17


@pytest.mark.anyio
async def test_signing_authority_can_search_transfers(monkeypatch):
    handler = AsyncMock(return_value=[_result("transfer", 9)])
    monkeypatch.setattr(
        "lcfs.web.api.search.services.SEARCH_ENTITIES",
        (EntitySearch("transfer", "Transfers", handler),),
    )
    service = SearchService(AsyncMock(spec=AsyncSession))

    response = await service.search(
        "draft transfer",
        _user(17, [RoleEnum.SUPPLIER, RoleEnum.SIGNING_AUTHORITY]),
    )

    assert [group.entity_type for group in response.groups] == ["transfer"]
    _, context = handler.await_args.args
    assert context.organization_id == 17
    assert not context.is_government


@pytest.mark.anyio
async def test_ci_applicant_can_search_fuel_codes_in_organization_scope(monkeypatch):
    fuel_code_handler = AsyncMock(return_value=[_result("fuel_code", 42)])
    transfer_handler = AsyncMock(return_value=[_result("transfer", 9)])
    monkeypatch.setattr(
        "lcfs.web.api.search.services.SEARCH_ENTITIES",
        (
            EntitySearch("fuel_code", "Fuel codes", fuel_code_handler),
            EntitySearch("transfer", "Transfers", transfer_handler),
        ),
    )
    service = SearchService(AsyncMock(spec=AsyncSession))

    response = await service.search("BCLCF", _user(17, [RoleEnum.CI_APPLICANT]))

    assert [group.entity_type for group in response.groups] == ["fuel_code"]
    fuel_code_handler.assert_awaited_once()
    transfer_handler.assert_not_awaited()
    _, context = fuel_code_handler.await_args.args
    assert context.organization_id == 17
    assert not context.is_government
    assert context.is_ci_applicant


@pytest.mark.anyio
async def test_compliance_reporter_can_search_fuel_codes(monkeypatch):
    fuel_code_handler = AsyncMock(return_value=[_result("fuel_code", 42)])
    monkeypatch.setattr(
        "lcfs.web.api.search.services.SEARCH_ENTITIES",
        (EntitySearch("fuel_code", "Fuel codes", fuel_code_handler),),
    )
    service = SearchService(AsyncMock(spec=AsyncSession))

    response = await service.search(
        "BCLCF", _user(17, [RoleEnum.SUPPLIER, RoleEnum.COMPLIANCE_REPORTING])
    )

    assert [group.entity_type for group in response.groups] == ["fuel_code"]
    fuel_code_handler.assert_awaited_once()
    _, context = fuel_code_handler.await_args.args
    assert context.organization_id == 17
    assert not context.is_government
    assert not context.is_ci_applicant


@pytest.mark.anyio
async def test_ci_applicant_with_other_fuel_code_role_gets_broader_search_context(
    monkeypatch,
):
    contexts: list[SearchContext] = []

    async def capture_context(
        _db: AsyncSession, context: SearchContext
    ) -> list[SearchResultItem]:
        contexts.append(context)
        return []

    monkeypatch.setattr(
        "lcfs.web.api.search.services.SEARCH_ENTITIES",
        (EntitySearch("fuel_code", "Fuel codes", capture_context),),
    )
    service = SearchService(AsyncMock(spec=AsyncSession))

    await service.search(
        "BCLCF",
        _user(
            17,
            [
                RoleEnum.SUPPLIER,
                RoleEnum.CI_APPLICANT,
                RoleEnum.COMPLIANCE_REPORTING,
            ],
        ),
    )

    assert len(contexts) == 1
    assert contexts[0].organization_id == 17
    assert not contexts[0].is_ci_applicant


@pytest.mark.anyio
async def test_supplier_search_skips_feature_results_the_user_cannot_open(monkeypatch):
    report_handler = AsyncMock(return_value=[_result("report", 4)])
    user_handler = AsyncMock(return_value=[_result("user", 7)])
    monkeypatch.setattr(
        "lcfs.web.api.search.services.SEARCH_ENTITIES",
        (
            EntitySearch("report", "Reports", report_handler),
            EntitySearch("user", "Users", user_handler),
        ),
    )
    service = SearchService(AsyncMock(spec=AsyncSession))

    response = await service.search("example", _user(17, [RoleEnum.SUPPLIER]))

    assert [group.entity_type for group in response.groups] == ["user"]
    report_handler.assert_not_awaited()
    user_handler.assert_awaited_once()


@pytest.mark.anyio
async def test_ia_staff_searches_only_initiative_agreements(monkeypatch):
    agreement_handler = AsyncMock(return_value=[_result("initiative_agreement", 4)])
    ci_handler = AsyncMock(return_value=[_result("ci_application", 7)])
    monkeypatch.setattr(
        "lcfs.web.api.search.services.SEARCH_ENTITIES",
        (
            EntitySearch("initiative_agreement", "Agreements", agreement_handler),
            EntitySearch("ci_application", "CI Applications", ci_handler),
        ),
    )
    service = SearchService(AsyncMock(spec=AsyncSession))

    response = await service.search(
        "agreement", _user(None, [RoleEnum.GOVERNMENT, RoleEnum.IA_ANALYST])
    )

    assert [group.entity_type for group in response.groups] == ["initiative_agreement"]
    agreement_handler.assert_awaited_once()
    ci_handler.assert_not_awaited()
    _, context = agreement_handler.await_args.args
    assert context.is_government
