from datetime import date

import pytest
from fastapi import FastAPI, status
from httpx import AsyncClient
from sqlalchemy import select, text

from lcfs.db.base import ActionTypeEnum
from lcfs.db.models.initiative_agreement import (
    DesignatedAction,
    DesignatedActionStatus,
    InitiativeAgreement,
    InitiativeAgreementLifecycleHistory,
    InitiativeAgreementLifecycleStatus,
)
from lcfs.db.models.initiative_agreement.InitiativeAgreement import (
    RECORD_KIND_AGREEMENT,
    RECORD_KIND_LEGACY_AWARD,
)
from lcfs.db.models.organization.Organization import Organization
from lcfs.db.models.user.Role import RoleEnum

# An IDIR IA analyst always carries GOVERNMENT alongside the IA role.
IDIR_IA_ANALYST = [RoleEnum.IA_ANALYST, RoleEnum.GOVERNMENT]

PAGINATION_BODY = {"page": 1, "size": 10, "sortOrders": [], "filters": []}


async def _lifecycle_status_id(dbsession, status):
    result = await dbsession.execute(
        select(InitiativeAgreementLifecycleStatus).where(
            InitiativeAgreementLifecycleStatus.status == status
        )
    )
    return result.scalars().first().initiative_agreement_lifecycle_status_id


async def _action_status_id(dbsession, status_name):
    result = await dbsession.execute(
        select(DesignatedActionStatus).where(
            DesignatedActionStatus.status == status_name
        )
    )
    return result.scalars().first().designated_action_status_id


async def _two_org_ids(dbsession):
    result = await dbsession.execute(
        select(Organization.organization_id).order_by(Organization.organization_id)
    )
    org_ids = result.scalars().all()
    assert len(org_ids) >= 2, "pytest seed data must include at least two orgs"
    await _make_ia_holder(dbsession, org_ids[0])
    await _make_ia_holder(dbsession, org_ids[1])
    return org_ids[0], org_ids[1]


async def _make_ia_holder(dbsession, org_id):
    """Give the organization the IA holder type, alongside its own."""
    await dbsession.execute(
        text(
            "INSERT INTO organization_type_association "
            "(organization_id, organization_type_id) "
            "SELECT :org_id, organization_type_id FROM organization_type "
            "WHERE org_type = 'initiative_agreement_holder' "
            "ON CONFLICT DO NOTHING"
        ),
        {"org_id": org_id},
    )
    await dbsession.flush()
    # org_types is loaded eagerly, so reload it.
    organization = await dbsession.get(Organization, org_id)
    await dbsession.refresh(organization, ["org_types"])


async def _seed_agreement(
    dbsession, org_id, ia_code, title="Test agreement", **overrides
):
    defaults = {
        "to_organization_id": org_id,
        "record_kind": RECORD_KIND_AGREEMENT,
        "lifecycle_status_id": await _lifecycle_status_id(dbsession, "Underway"),
        "ia_code": ia_code,
        "title": title,
    }
    defaults.update(overrides)
    agreement = InitiativeAgreement(**defaults)
    dbsession.add(agreement)
    await dbsession.flush()
    return agreement


@pytest.mark.anyio
async def test_list_agreements_for_government(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    org1, org2 = await _two_org_ids(dbsession)
    await _seed_agreement(dbsession, org1, "IA-26API1")
    await _seed_agreement(dbsession, org2, "IA-26API2")
    set_mock_user(fastapi_app, IDIR_IA_ANALYST)

    url = fastapi_app.url_path_for("get_initiative_agreements")
    response = await client.post(url, json=PAGINATION_BODY)

    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["pagination"]["total"] >= 2
    codes = {item["iaCode"] for item in data["initiativeAgreements"]}
    assert {"IA-26API1", "IA-26API2"} <= codes
    row = next(
        item for item in data["initiativeAgreements"] if item["iaCode"] == "IA-26API1"
    )
    assert row["lifecycleStatus"]["status"] == "Underway"
    assert row["organization"]["organizationId"] == org1
    assert "agreementType" not in row


@pytest.mark.anyio
async def test_list_agreements_filters_by_code(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    org1, org2 = await _two_org_ids(dbsession)
    await _seed_agreement(dbsession, org1, "IA-26FLT1")
    await _seed_agreement(dbsession, org2, "IA-26FLT2")
    set_mock_user(fastapi_app, IDIR_IA_ANALYST)

    url = fastapi_app.url_path_for("get_initiative_agreements")
    response = await client.post(
        url,
        json={
            **PAGINATION_BODY,
            "filters": [
                {
                    "field": "iaCode",
                    "filterType": "text",
                    "type": "contains",
                    "filter": "26FLT1",
                }
            ],
        },
    )

    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["pagination"]["total"] == 1
    assert data["initiativeAgreements"][0]["iaCode"] == "IA-26FLT1"


@pytest.mark.anyio
async def test_list_agreements_scoped_for_proponent(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    # The mock user belongs to organization 1
    org1, org2 = await _two_org_ids(dbsession)
    await _seed_agreement(dbsession, 1, "IA-26OWN1")
    other_org = org2 if org2 != 1 else org1
    await _seed_agreement(dbsession, other_org, "IA-26OTH1")
    set_mock_user(fastapi_app, [RoleEnum.IA_PROPONENT])

    url = fastapi_app.url_path_for("get_initiative_agreements")
    response = await client.post(url, json=PAGINATION_BODY)

    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    codes = {item["iaCode"] for item in data["initiativeAgreements"]}
    assert "IA-26OWN1" in codes
    assert "IA-26OTH1" not in codes
    org_ids = {
        item["organization"]["organizationId"] for item in data["initiativeAgreements"]
    }
    assert org_ids == {1}


@pytest.mark.anyio
async def test_profile_returns_designated_actions(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    org1, _ = await _two_org_ids(dbsession)
    agreement = await _seed_agreement(dbsession, org1, "IA-26PRF1")
    not_started_id = await _action_status_id(dbsession, "Not started")
    for number, name in ((2, "Fleet procurement"), (1, "Environmental permitting")):
        dbsession.add(
            DesignatedAction(
                initiative_agreement_id=agreement.initiative_agreement_id,
                action_number=number,
                name=name,
                credit_allocation=1000 * number,
                current_status_id=not_started_id,
            )
        )
    await dbsession.flush()
    set_mock_user(fastapi_app, IDIR_IA_ANALYST)

    url = fastapi_app.url_path_for(
        "get_initiative_agreement_profile",
        initiative_agreement_id=agreement.initiative_agreement_id,
    )
    response = await client.get(url)

    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["iaCode"] == "IA-26PRF1"
    actions = data["designatedActions"]
    assert [action["actionNumber"] for action in actions] == [1, 2]
    assert actions[0]["name"] == "Environmental permitting"
    assert actions[1]["creditAllocation"] == 2000
    assert actions[0]["currentStatus"]["status"] == "Not started"


@pytest.mark.anyio
async def test_profile_not_found(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user
):
    set_mock_user(fastapi_app, IDIR_IA_ANALYST)
    url = fastapi_app.url_path_for(
        "get_initiative_agreement_profile", initiative_agreement_id=999999
    )
    response = await client.get(url)
    assert response.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.anyio
async def test_list_excludes_legacy_award_records(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    """
    The table still holds one row per legacy credit award. Those are not
    agreements and must never reach the agreement grid.
    """
    org1, _ = await _two_org_ids(dbsession)
    await _seed_agreement(dbsession, org1, "IA-26REAL1")
    await _seed_agreement(
        dbsession,
        org1,
        None,
        title=None,
        record_kind=RECORD_KIND_LEGACY_AWARD,
        lifecycle_status_id=None,
        compliance_units=1500,
    )
    set_mock_user(fastapi_app, IDIR_IA_ANALYST)

    url = fastapi_app.url_path_for("get_initiative_agreements")
    response = await client.post(url, json=PAGINATION_BODY)

    assert response.status_code == status.HTTP_200_OK
    rows = response.json()["initiativeAgreements"]
    assert all(row["iaCode"] is not None for row in rows)
    assert "IA-26REAL1" in {row["iaCode"] for row in rows}


@pytest.mark.anyio
async def test_profile_returns_one_row_per_amended_action(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    """A change order appends a version; the detail page shows the current one."""
    org1, _ = await _two_org_ids(dbsession)
    agreement = await _seed_agreement(dbsession, org1, "IA-26AMEND")
    not_started = await _action_status_id(dbsession, "Not started")

    original = DesignatedAction(
        initiative_agreement_id=agreement.initiative_agreement_id,
        action_number=1,
        name="Original scope",
        credit_allocation=1000,
        current_status_id=not_started,
    )
    dbsession.add(original)
    await dbsession.flush()

    dbsession.add(
        DesignatedAction(
            initiative_agreement_id=agreement.initiative_agreement_id,
            action_number=1,
            name="Amended scope",
            credit_allocation=1500,
            current_status_id=not_started,
            group_uuid=original.group_uuid,
            version=1,
            action_type=ActionTypeEnum.UPDATE,
        )
    )
    await dbsession.flush()
    set_mock_user(fastapi_app, IDIR_IA_ANALYST)

    url = fastapi_app.url_path_for(
        "get_initiative_agreement_profile",
        initiative_agreement_id=agreement.initiative_agreement_id,
    )
    response = await client.get(url)

    assert response.status_code == status.HTTP_200_OK
    actions = response.json()["designatedActions"]
    assert len(actions) == 1
    assert actions[0]["name"] == "Amended scope"
    assert actions[0]["creditAllocation"] == 1500


@pytest.mark.anyio
async def test_lifecycle_statuses_endpoint(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user
):
    set_mock_user(fastapi_app, IDIR_IA_ANALYST)
    url = fastapi_app.url_path_for("get_initiative_agreement_statuses")
    response = await client.get(url)

    assert response.status_code == status.HTTP_200_OK
    statuses = [row["status"] for row in response.json()]
    # Government prepares drafts, so its filter offers them (#5553), and it
    # sees a change order draft by name (#5555).
    assert statuses == [
        "Draft",
        "Underway",
        "Change order draft",
        "Completed",
        "Terminated",
    ]


@pytest.mark.anyio
async def test_lifecycle_statuses_hide_draft_from_a_proponent(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user
):
    """A draft is government's preparation, which the organization does not
    see, so a proponent's filter does not offer it (#5553)."""
    set_mock_user(fastapi_app, [RoleEnum.IA_PROPONENT, RoleEnum.SUPPLIER])
    url = fastapi_app.url_path_for("get_initiative_agreement_statuses")
    response = await client.get(url)

    assert response.status_code == status.HTTP_200_OK
    statuses = [row["status"] for row in response.json()]
    assert statuses == ["Underway", "Completed", "Terminated"]


@pytest.mark.anyio
@pytest.mark.parametrize(
    "route_name", ["get_initiative_agreements", "get_initiative_agreement_statuses"]
)
async def test_agreement_endpoints_reject_unrelated_roles(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, route_name
):
    """A government role alone is every IDIR user; these routes are IA-scoped."""
    set_mock_user(fastapi_app, [RoleEnum.COMPLIANCE_MANAGER, RoleEnum.GOVERNMENT])
    url = fastapi_app.url_path_for(route_name)
    response = (
        await client.post(url, json=PAGINATION_BODY)
        if route_name == "get_initiative_agreements"
        else await client.get(url)
    )
    assert response.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.anyio
async def test_profile_of_an_agreement_without_an_organization(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    """An agreement can be saved before its organization is known (#5186),
    and government sees it."""
    agreement = await _seed_agreement(dbsession, None, "IA-26NOORG")
    set_mock_user(fastapi_app, IDIR_IA_ANALYST)

    response = await client.get(
        fastapi_app.url_path_for(
            "get_initiative_agreement_profile",
            initiative_agreement_id=agreement.initiative_agreement_id,
        )
    )

    assert response.status_code == status.HTTP_200_OK
    assert response.json()["organization"] is None
    assert response.json()["iaCode"] == "IA-26NOORG"


@pytest.mark.anyio
@pytest.mark.parametrize("organization_id", [1, None])
async def test_an_agreement_without_an_organization_is_closed_to_proponents(
    client: AsyncClient,
    fastapi_app: FastAPI,
    set_mock_user,
    dbsession,
    organization_id,
):
    """It belongs to no organization yet, so no proponent may open it, not
    even one with no organization of their own."""
    agreement = await _seed_agreement(dbsession, None, "IA-26NOORGP")
    set_mock_user(
        fastapi_app, [RoleEnum.IA_PROPONENT], {"organization_id": organization_id}
    )

    response = await client.get(
        fastapi_app.url_path_for(
            "get_initiative_agreement_profile",
            initiative_agreement_id=agreement.initiative_agreement_id,
        )
    )

    assert response.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.anyio
async def test_list_shows_an_agreement_without_an_organization(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    """The grid outer-joins the organization: an inner join dropped
    agreements saved before one was assigned (#5186)."""
    org1, _ = await _two_org_ids(dbsession)
    await _seed_agreement(dbsession, org1, "IA-26ORGD")
    await _seed_agreement(dbsession, None, "IA-26NOORGL")
    set_mock_user(fastapi_app, IDIR_IA_ANALYST)

    url = fastapi_app.url_path_for("get_initiative_agreements")
    response = await client.post(
        url,
        json={
            **PAGINATION_BODY,
            "size": 200,
            "sortOrders": [{"field": "organization.name", "direction": "asc"}],
        },
    )

    assert response.status_code == status.HTTP_200_OK
    rows = {r["iaCode"]: r for r in response.json()["initiativeAgreements"]}
    assert rows["IA-26NOORGL"]["organization"] is None
    assert rows["IA-26ORGD"]["organization"]["organizationId"] == org1


async def _seed_visible_and_draft(dbsession, fastapi_app, org_id):
    await _seed_agreement(dbsession, org_id, "IA-26VIS1")
    draft = await _seed_agreement(
        dbsession,
        org_id,
        "IA-26VIS2",
        lifecycle_status_id=await _lifecycle_status_id(dbsession, "Draft"),
    )
    list_url = fastapi_app.url_path_for("get_initiative_agreements")
    profile_url = fastapi_app.url_path_for(
        "get_initiative_agreement_profile",
        initiative_agreement_id=draft.initiative_agreement_id,
    )
    return list_url, profile_url


@pytest.mark.anyio
async def test_drafts_are_hidden_from_the_organization(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    """A draft is government's internal preparation. The organization's
    own proponents do not see it in the grid or on its page until it is
    Underway (#5553)."""
    org1, _ = await _two_org_ids(dbsession)
    list_url, profile_url = await _seed_visible_and_draft(dbsession, fastapi_app, org1)
    set_mock_user(fastapi_app, [RoleEnum.IA_PROPONENT], {"organization_id": org1})

    response = await client.post(list_url, json={**PAGINATION_BODY, "size": 200})
    codes = {r["iaCode"] for r in response.json()["initiativeAgreements"]}
    assert "IA-26VIS1" in codes
    assert "IA-26VIS2" not in codes
    # Asking for drafts by name finds none.
    response = await client.post(
        list_url,
        json={
            **PAGINATION_BODY,
            "filters": [
                {
                    "field": "lifecycleStatus.status",
                    "filterType": "text",
                    "type": "equals",
                    "filter": "Draft",
                }
            ],
        },
    )
    assert response.json()["initiativeAgreements"] == []
    assert (await client.get(profile_url)).status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.anyio
async def test_government_sees_drafts(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    """Government prepares the draft, so IDIR sees it (#5553)."""
    org1, _ = await _two_org_ids(dbsession)
    list_url, profile_url = await _seed_visible_and_draft(dbsession, fastapi_app, org1)
    set_mock_user(fastapi_app, IDIR_IA_ANALYST)

    response = await client.post(list_url, json={**PAGINATION_BODY, "size": 200})
    codes = {r["iaCode"] for r in response.json()["initiativeAgreements"]}
    assert "IA-26VIS2" in codes
    assert (await client.get(profile_url)).status_code == status.HTTP_200_OK


@pytest.mark.anyio
async def test_page_size_is_capped(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user
):
    set_mock_user(fastapi_app, IDIR_IA_ANALYST)
    url = fastapi_app.url_path_for("get_initiative_agreements")
    response = await client.post(url, json={**PAGINATION_BODY, "size": 100000})

    assert response.status_code == status.HTTP_200_OK
    assert response.json()["pagination"]["size"] == 200


async def _seed_comment(dbsession, agreement, author, text, visibility, minutes_ago):
    from datetime import datetime, timedelta, timezone

    from lcfs.db.models.comment.InitiativeAgreementInternalComment import (
        InitiativeAgreementInternalComment,
    )
    from lcfs.db.models.comment.InternalComment import InternalComment

    comment = InternalComment(
        comment=f"<p>{text}</p>",
        comment_search_text=text,
        visibility=visibility,
        create_user=author.keycloak_username,
        create_date=datetime.now(timezone.utc) - timedelta(minutes=minutes_ago),
    )
    dbsession.add(comment)
    await dbsession.flush()
    dbsession.add(
        InitiativeAgreementInternalComment(
            initiative_agreement_id=agreement.initiative_agreement_id,
            internal_comment_id=comment.internal_comment_id,
        )
    )
    await dbsession.flush()
    return comment


async def _any_user(dbsession):
    from lcfs.db.models.user.UserProfile import UserProfile

    result = await dbsession.execute(
        select(UserProfile).where(UserProfile.first_name.is_not(None)).limit(1)
    )
    return result.scalars().first()


@pytest.mark.anyio
async def test_last_comment_is_the_newest_one(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    org1, _ = await _two_org_ids(dbsession)
    agreement = await _seed_agreement(dbsession, org1, "IA-26LC1")
    author = await _any_user(dbsession)
    await _seed_comment(dbsession, agreement, author, "older note", "Internal", 60)
    await _seed_comment(dbsession, agreement, author, "newest note", "Internal", 1)
    set_mock_user(fastapi_app, IDIR_IA_ANALYST)

    url = fastapi_app.url_path_for("get_initiative_agreements")
    response = await client.post(url, json=PAGINATION_BODY)

    row = next(
        r for r in response.json()["initiativeAgreements"] if r["iaCode"] == "IA-26LC1"
    )
    assert row["lastComment"]["comment"] == "newest note"
    assert row["lastComment"]["fullName"] == (
        f"{author.first_name} {author.last_name}".strip()
    )


@pytest.mark.anyio
async def test_last_comment_is_null_without_comments(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    org1, _ = await _two_org_ids(dbsession)
    await _seed_agreement(dbsession, org1, "IA-26LC2")
    set_mock_user(fastapi_app, IDIR_IA_ANALYST)

    url = fastapi_app.url_path_for("get_initiative_agreements")
    response = await client.post(url, json=PAGINATION_BODY)

    row = next(
        r for r in response.json()["initiativeAgreements"] if r["iaCode"] == "IA-26LC2"
    )
    assert row["lastComment"] is None


@pytest.mark.anyio
async def test_proponent_gets_the_newest_public_comment_not_the_internal_one(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    """
    The newest comment overall is internal. A BCeID caller must receive the
    newest comment they may see, and never the internal text.
    """
    agreement = await _seed_agreement(dbsession, 1, "IA-26LC3")
    author = await _any_user(dbsession)
    await _seed_comment(dbsession, agreement, author, "public note", "Public", 30)
    await _seed_comment(
        dbsession, agreement, author, "secret internal note", "Internal", 1
    )
    set_mock_user(fastapi_app, [RoleEnum.IA_PROPONENT])

    url = fastapi_app.url_path_for("get_initiative_agreements")
    response = await client.post(url, json=PAGINATION_BODY)

    body = response.text
    row = next(
        r for r in response.json()["initiativeAgreements"] if r["iaCode"] == "IA-26LC3"
    )
    assert row["lastComment"]["comment"] == "public note"
    assert "secret internal note" not in body


@pytest.mark.anyio
async def test_proponent_gets_no_last_comment_when_all_are_internal(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    agreement = await _seed_agreement(dbsession, 1, "IA-26LC4")
    author = await _any_user(dbsession)
    await _seed_comment(
        dbsession, agreement, author, "internal only note", "Internal", 5
    )
    set_mock_user(fastapi_app, [RoleEnum.IA_PROPONENT])

    url = fastapi_app.url_path_for("get_initiative_agreements")
    response = await client.post(url, json=PAGINATION_BODY)

    row = next(
        r for r in response.json()["initiativeAgreements"] if r["iaCode"] == "IA-26LC4"
    )
    assert row["lastComment"] is None
    assert "internal only note" not in response.text


@pytest.mark.anyio
async def test_last_comment_is_plain_text(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    """The grid renders this in a tooltip; it should carry no markup."""
    org1, _ = await _two_org_ids(dbsession)
    agreement = await _seed_agreement(dbsession, org1, "IA-26LC5")
    author = await _any_user(dbsession)
    comment = await _seed_comment(
        dbsession, agreement, author, "plain words", "Internal", 2
    )
    comment.comment_search_text = None
    await dbsession.flush()
    set_mock_user(fastapi_app, IDIR_IA_ANALYST)

    url = fastapi_app.url_path_for("get_initiative_agreements")
    response = await client.post(url, json=PAGINATION_BODY)

    row = next(
        r for r in response.json()["initiativeAgreements"] if r["iaCode"] == "IA-26LC5"
    )
    assert row["lastComment"]["comment"] == "plain words"
    assert "<p>" not in row["lastComment"]["comment"]


@pytest.mark.anyio
async def test_profile_returns_the_organization_address_block(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    """The detail card renders the organization's address, phone and email."""
    from lcfs.db.models.organization.OrganizationAddress import OrganizationAddress

    address = OrganizationAddress(
        name="Addressed Fuels",
        street_address="697 Burrard Street",
        city="Vancouver",
        province_state="BC",
        country="Canada",
        postalCode_zipCode="V6G 2P3",
    )
    dbsession.add(address)
    await dbsession.flush()
    org = Organization(
        name="Addressed Fuels",
        operating_name="Addressed Fuels",
        organization_status_id=2,
        organization_type_id=1,
        organization_address_id=address.organization_address_id,
        phone="604-555-0100",
        email="contact@example.com",
    )
    dbsession.add(org)
    await dbsession.flush()

    agreement = await _seed_agreement(dbsession, org.organization_id, "IA-26ADDR")
    set_mock_user(fastapi_app, IDIR_IA_ANALYST)

    url = fastapi_app.url_path_for(
        "get_initiative_agreement_profile",
        initiative_agreement_id=agreement.initiative_agreement_id,
    )
    response = await client.get(url)

    assert response.status_code == status.HTTP_200_OK
    organization = response.json()["organization"]
    assert organization["organizationId"] == org.organization_id
    assert organization["name"] == "Addressed Fuels"
    assert "organizationCode" in organization
    assert organization["phone"] == "604-555-0100"
    assert organization["orgAddress"]["streetAddress"] == "697 Burrard Street"
    assert organization["orgAddress"]["city"] == "Vancouver"


@pytest.mark.anyio
async def test_profile_tolerates_an_organization_without_an_address(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    """An address gap must render an incomplete card, not fail the request."""
    org = Organization(
        name="No Address Holdings",
        operating_name="No Address Holdings",
        organization_status_id=2,
        organization_type_id=1,
    )
    dbsession.add(org)
    await dbsession.flush()

    agreement = await _seed_agreement(dbsession, org.organization_id, "IA-26NOADDR")
    set_mock_user(fastapi_app, IDIR_IA_ANALYST)

    url = fastapi_app.url_path_for(
        "get_initiative_agreement_profile",
        initiative_agreement_id=agreement.initiative_agreement_id,
    )
    response = await client.get(url)

    assert response.status_code == status.HTTP_200_OK
    assert response.json()["organization"]["orgAddress"] is None


@pytest.mark.anyio
async def test_agreement_documents_carry_the_uploading_organization_code(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    """The documents card shows which organization supplied each file;
    government uploads carry no code."""
    from lcfs.db.models.document import Document
    from lcfs.db.models.initiative_agreement.InitiativeAgreement import (
        initiative_agreement_document_association,
    )
    from lcfs.db.models.user.UserProfile import UserProfile

    org_id, _ = await _two_org_ids(dbsession)
    agreement = await _seed_agreement(dbsession, org_id, "IA-26DOCS")

    supplier = (
        (
            await dbsession.execute(
                select(UserProfile)
                .where(UserProfile.organization_id.isnot(None))
                .limit(1)
            )
        )
        .scalars()
        .one()
    )
    org_code = (
        await dbsession.execute(
            select(Organization.organization_code).where(
                Organization.organization_id == supplier.organization_id
            )
        )
    ).scalar_one()

    for name, uploader in (
        ("signed-agreement.pdf", supplier.keycloak_username),
        # No IDIR user carries an organization, so any government username
        # exercises the None branch.
        ("award-letter.pdf", "IDIRSTAFF"),
    ):
        document = Document(
            file_key=f"ia/{name}",
            file_name=name,
            file_size=2048,
            mime_type="application/pdf",
        )
        document.create_user = uploader
        dbsession.add(document)
        await dbsession.flush()
        await dbsession.execute(
            initiative_agreement_document_association.insert().values(
                initiative_agreement_id=agreement.initiative_agreement_id,
                document_id=document.document_id,
            )
        )

    set_mock_user(fastapi_app, IDIR_IA_ANALYST)
    url = fastapi_app.url_path_for(
        "get_all_documents",
        parent_type="initiativeAgreement",
        parent_id=agreement.initiative_agreement_id,
    )
    response = await client.get(url)

    assert response.status_code == status.HTTP_200_OK
    by_name = {row["fileName"]: row for row in response.json()}
    assert by_name["signed-agreement.pdf"]["uploadingOrganizationCode"] == org_code
    assert by_name["award-letter.pdf"]["uploadingOrganizationCode"] is None


@pytest.mark.anyio
async def test_dashboard_counts_cover_only_agreement_kind_rows(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    """The dashboard card counts lifecycle statuses of agreement-kind rows;
    legacy award rows must not inflate them (#4895)."""
    org_id, _ = await _two_org_ids(dbsession)
    await _seed_agreement(dbsession, org_id, "IA-26DSH1")
    await _seed_agreement(dbsession, org_id, "IA-26DSH2")
    await _seed_agreement(
        dbsession,
        org_id,
        "IA-26DSH3",
        lifecycle_status_id=await _lifecycle_status_id(dbsession, "Draft"),
    )
    # A legacy award row: no lifecycle status, legacy record kind.
    dbsession.add(
        InitiativeAgreement(
            to_organization_id=org_id,
            compliance_units=100,
        )
    )
    await dbsession.flush()

    set_mock_user(fastapi_app, [RoleEnum.DIRECTOR])
    response = await client.get("/api/dashboard/initiative-agreement-counts")

    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["underway"] == 2
    # The card shows agreements underway only; drafts are not counted.
    assert "draft" not in data


@pytest.mark.anyio
async def test_document_access_check_accepts_an_agreement_kind_record(dbsession):
    """Agreement-management records carry no award-era compliance_units or
    current_status. The document upload path read one through the legacy
    response schema, which requires both, so every upload to an agreement
    failed validation before it reached S3.

    The upload itself cannot run here (it needs object storage), so this
    exercises the check that broke.
    """
    from types import SimpleNamespace

    from lcfs.services.s3.client import DocumentService
    from lcfs.web.api.initiative_agreement.repo import InitiativeAgreementRepository

    org_id, _ = await _two_org_ids(dbsession)
    agreement = await _seed_agreement(dbsession, org_id, "IA-26UPLD")
    assert agreement.compliance_units is None
    assert agreement.current_status_id is None

    service = DocumentService(
        db=dbsession,
        clamav_service=None,
        s3_client=None,
        compliance_report_repo=None,
        fuel_supply_repo=None,
        admin_adjustment_service=None,
        initiative_agreement_service=None,
        charging_site_repo=None,
        initiative_agreement_repo=InitiativeAgreementRepository(dbsession),
    )
    government = SimpleNamespace(role_names=[RoleEnum.GOVERNMENT])

    # Raised a pydantic ValidationError before the fix.
    await service._verify_initiative_agreement_access(
        agreement.initiative_agreement_id, government
    )


@pytest.mark.anyio
async def test_document_access_check_still_refuses_a_missing_agreement(dbsession):
    from types import SimpleNamespace

    from fastapi import HTTPException

    from lcfs.services.s3.client import DocumentService
    from lcfs.web.api.initiative_agreement.repo import InitiativeAgreementRepository

    service = DocumentService(
        db=dbsession,
        clamav_service=None,
        s3_client=None,
        compliance_report_repo=None,
        fuel_supply_repo=None,
        admin_adjustment_service=None,
        initiative_agreement_service=None,
        charging_site_repo=None,
        initiative_agreement_repo=InitiativeAgreementRepository(dbsession),
    )
    government = SimpleNamespace(role_names=[RoleEnum.GOVERNMENT])

    with pytest.raises(HTTPException) as raised:
        await service._verify_initiative_agreement_access(999999, government)
    assert raised.value.status_code == 404


async def _lifecycle_history(dbsession, agreement_id):
    result = await dbsession.execute(
        select(InitiativeAgreementLifecycleHistory)
        .where(
            InitiativeAgreementLifecycleHistory.initiative_agreement_id == agreement_id
        )
        .order_by(
            InitiativeAgreementLifecycleHistory.initiative_agreement_lifecycle_history_id
        )
    )
    return list(result.scalars().all())


@pytest.mark.anyio
@pytest.mark.parametrize("idir_role", [RoleEnum.IA_ANALYST, RoleEnum.IA_MANAGER])
async def test_create_agreement_starts_as_a_draft(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession, idir_role
):
    """An agreement government enters starts as a Draft, its internal
    preparation, until a Director sets it Underway (#5553)."""
    org_id, _ = await _two_org_ids(dbsession)
    set_mock_user(fastapi_app, [idir_role, RoleEnum.GOVERNMENT])

    url = fastapi_app.url_path_for("create_agreement")
    code = f"IA-26NEW{idir_role.name[3]}"
    response = await client.post(
        url,
        json={
            "organizationId": org_id,
            "iaCode": code,
            "title": "A brand new agreement",
        },
    )

    assert response.status_code == status.HTTP_201_CREATED
    body = response.json()
    assert body["iaCode"] == code
    assert "agreementType" not in body
    assert body["lifecycleStatus"]["status"] == "Draft"
    assert body["organization"]["organizationId"] == org_id
    assert body["designatedActions"] == []
    # Entry date is stamped by the server, not taken from the caller.
    assert body["entryDate"] is not None

    # The status history starts with the status it was created in, and
    # says who set it.
    history = await _lifecycle_history(dbsession, body["initiativeAgreementId"])
    assert len(history) == 1
    assert history[0].lifecycle_status_id == await _lifecycle_status_id(
        dbsession, "Draft"
    )
    assert history[0].user_profile_id == 1
    assert history[0].display_name == "Test User"
    assert history[0].create_user == "mockuser"

    # The analyst who created it can find it in the grid.
    list_response = await client.post(
        fastapi_app.url_path_for("get_initiative_agreements"),
        json={
            **PAGINATION_BODY,
            "filters": [
                {
                    "field": "iaCode",
                    "filterType": "text",
                    "type": "equals",
                    "filter": code,
                }
            ],
        },
    )
    rows = list_response.json()["initiativeAgreements"]
    assert [r["lifecycleStatus"]["status"] for r in rows] == ["Draft"]


@pytest.mark.anyio
async def test_create_agreement_requires_an_organization(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user
):
    set_mock_user(fastapi_app, IDIR_IA_ANALYST)

    url = fastapi_app.url_path_for("create_agreement")
    response = await client.post(url, json={"iaCode": "IA-26NOORGC"})

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT


@pytest.mark.anyio
async def test_create_agreement_requires_an_ia_holder(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    """Only an organization of the IA holder type can have an agreement."""
    result = await dbsession.execute(
        text(
            "SELECT o.organization_id FROM organization o "
            "WHERE NOT EXISTS (SELECT 1 FROM organization_type_association a "
            "JOIN organization_type t USING (organization_type_id) "
            "WHERE a.organization_id = o.organization_id "
            "AND t.org_type = 'initiative_agreement_holder') LIMIT 1"
        )
    )
    other_org_id = result.scalar()
    assert other_org_id is not None
    set_mock_user(fastapi_app, IDIR_IA_ANALYST)

    url = fastapi_app.url_path_for("create_agreement")
    response = await client.post(
        url, json={"organizationId": other_org_id, "iaCode": "IA-26NOTIA"}
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "initiative agreement holder" in response.json()["detail"]


@pytest.mark.anyio
async def test_a_director_can_create_an_agreement(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    org_id, _ = await _two_org_ids(dbsession)
    set_mock_user(fastapi_app, [RoleEnum.DIRECTOR, RoleEnum.GOVERNMENT])

    url = fastapi_app.url_path_for("create_agreement")
    response = await client.post(
        url, json={"organizationId": org_id, "iaCode": "IA-26DIRC"}
    )

    assert response.status_code == status.HTTP_201_CREATED, response.text
    assert response.json()["lifecycleStatus"]["status"] == "Draft"


@pytest.mark.anyio
async def test_create_agreement_rejects_an_unknown_organization(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user
):
    set_mock_user(fastapi_app, IDIR_IA_ANALYST)

    url = fastapi_app.url_path_for("create_agreement")
    response = await client.post(
        url, json={"organizationId": 999999, "iaCode": "IA-26BADORG"}
    )

    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_initial_status_follows_who_creates_the_agreement():
    """Government's agreement starts as a draft (#5553). No rule covers
    anyone else, so nobody else can start one."""
    from types import SimpleNamespace

    from lcfs.web.api.initiative_agreement.workflow import (
        initial_lifecycle_status,
    )

    def user(*roles):
        return SimpleNamespace(role_names=list(roles))

    assert (
        initial_lifecycle_status(user(RoleEnum.GOVERNMENT, RoleEnum.IA_ANALYST))
        == "Draft"
    )
    assert (
        initial_lifecycle_status(user(RoleEnum.SUPPLIER, RoleEnum.IA_PROPONENT)) is None
    )
    assert initial_lifecycle_status(user(RoleEnum.IA_PROPONENT)) is None


def test_drafts_are_hidden_from_everyone_outside_government():
    """The organization does not see a draft, and neither does an unknown
    caller: the check fails closed (#5553)."""
    from types import SimpleNamespace

    from lcfs.web.api.initiative_agreement.workflow import is_hidden_from

    def agreement(lifecycle):
        return SimpleNamespace(lifecycle_status=SimpleNamespace(status=lifecycle))

    government = SimpleNamespace(role_names=[RoleEnum.GOVERNMENT, RoleEnum.DIRECTOR])
    proponent = SimpleNamespace(role_names=[RoleEnum.SUPPLIER, RoleEnum.IA_PROPONENT])

    assert not is_hidden_from(agreement("Draft"), government)
    assert is_hidden_from(agreement("Draft"), proponent)
    assert is_hidden_from(agreement("Draft"), None)
    for lifecycle in ("Underway", "Completed", "Terminated"):
        assert not is_hidden_from(agreement(lifecycle), government)
        assert not is_hidden_from(agreement(lifecycle), proponent)


@pytest.mark.anyio
async def test_a_proponent_cannot_start_an_agreement(dbsession):
    """The creation endpoint is closed to proponents, and the service
    refuses them too: no initial-status rule covers them (#5553)."""
    from types import SimpleNamespace

    from fastapi import HTTPException

    from lcfs.web.api.initiative_agreement.repo import InitiativeAgreementRepository
    from lcfs.web.api.initiative_agreement.schema import AgreementCreateSchema
    from lcfs.web.api.initiative_agreement.services import (
        InitiativeAgreementServices,
    )

    org_id, _ = await _two_org_ids(dbsession)
    service = InitiativeAgreementServices(
        repo=InitiativeAgreementRepository(dbsession),
        org_service=SimpleNamespace(
            get_organization=lambda organization_id: _async_value(
                SimpleNamespace(
                    org_types=[SimpleNamespace(org_type="initiative_agreement_holder")]
                )
            )
        ),
        internal_comment_service=None,
        notfn_service=None,
    )
    proponent = SimpleNamespace(
        role_names=[RoleEnum.SUPPLIER, RoleEnum.IA_PROPONENT],
        keycloak_username="proponent",
        user_profile_id=None,
        first_name="Pat",
        last_name="Proponent",
    )

    with pytest.raises(HTTPException) as error:
        await service.create_agreement(
            AgreementCreateSchema(organization_id=org_id, ia_code="IA-26BCEID"),
            proponent,
        )

    assert error.value.status_code == status.HTTP_403_FORBIDDEN
    assert (
        await InitiativeAgreementRepository(dbsession).get_agreement_by_ia_code(
            "IA-26BCEID"
        )
        is None
    )


async def _async_value(value):
    return value


@pytest.mark.anyio
async def test_create_agreement_rejects_a_duplicate_code(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    org_id, _ = await _two_org_ids(dbsession)
    await _seed_agreement(dbsession, org_id, "IA-26DUPE")
    set_mock_user(fastapi_app, IDIR_IA_ANALYST)

    url = fastapi_app.url_path_for("create_agreement")
    response = await client.post(
        url, json={"organizationId": org_id, "iaCode": "ia-26dupe"}
    )

    # Case-insensitively: the code is a business identifier, so two that
    # differ only in case are the same code to a reader.
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "already in use" in response.json()["detail"]


@pytest.mark.anyio
async def test_create_agreement_rejects_an_end_before_its_start(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    org_id, _ = await _two_org_ids(dbsession)
    set_mock_user(fastapi_app, IDIR_IA_ANALYST)

    url = fastapi_app.url_path_for("create_agreement")
    response = await client.post(
        url,
        json={
            "organizationId": org_id,
            "iaCode": "IA-26BADD",
            "agreementStartDate": "2026-09-01",
            "agreementEndDate": "2026-08-01",
        },
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "cannot precede" in response.json()["detail"]


@pytest.mark.anyio
async def test_create_agreement_is_closed_to_a_proponent(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    org_id, _ = await _two_org_ids(dbsession)
    set_mock_user(fastapi_app, [RoleEnum.IA_PROPONENT])

    url = fastapi_app.url_path_for("create_agreement")
    response = await client.post(
        url, json={"organizationId": org_id, "iaCode": "IA-26NOPE"}
    )

    assert response.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.anyio
@pytest.mark.usefixtures("underway_packages_editable")
async def test_update_agreement_edits_a_submitted_agreement(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    org_id, _ = await _two_org_ids(dbsession)
    agreement = await _seed_agreement(
        dbsession,
        org_id,
        "IA-26EDT1",
        project_location="Old place",
        lifecycle_status_id=await _lifecycle_status_id(dbsession, "Underway"),
    )
    set_mock_user(fastapi_app, IDIR_IA_ANALYST)

    url = fastapi_app.url_path_for(
        "update_agreement", initiative_agreement_id=agreement.initiative_agreement_id
    )
    response = await client.put(
        url,
        json={
            "iaCode": "IA-26EDT1-R",
            "title": "  Corrected title  ",
            "projectLocation": None,
            "projectDescription": "New description",
            "agreementStartDate": "2026-01-01",
            "agreementEndDate": "2026-12-31",
        },
    )

    assert response.status_code == status.HTTP_200_OK, response.text
    body = response.json()
    assert body["iaCode"] == "IA-26EDT1-R"
    assert body["title"] == "Corrected title"
    assert body["projectDescription"] == "New description"
    assert body["projectLocation"] is None
    assert body["agreementStartDate"] == "2026-01-01"
    assert body["agreementEndDate"] == "2026-12-31"
    assert body["lifecycleStatus"]["status"] == "Underway"


@pytest.mark.anyio
@pytest.mark.usefixtures("underway_packages_editable")
async def test_update_agreement_leaves_omitted_fields_alone(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    org_id, _ = await _two_org_ids(dbsession)
    agreement = await _seed_agreement(
        dbsession, org_id, "IA-26EDT2", title="Keep me", project_location="Here"
    )
    set_mock_user(fastapi_app, IDIR_IA_ANALYST)

    url = fastapi_app.url_path_for(
        "update_agreement", initiative_agreement_id=agreement.initiative_agreement_id
    )
    response = await client.put(url, json={"projectDescription": "Only this"})

    assert response.status_code == status.HTTP_200_OK, response.text
    body = response.json()
    assert body["projectDescription"] == "Only this"
    assert body["title"] == "Keep me"
    assert body["projectLocation"] == "Here"
    assert body["iaCode"] == "IA-26EDT2"


@pytest.mark.anyio
@pytest.mark.usefixtures("underway_packages_editable")
async def test_update_agreement_may_keep_its_own_code(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    org_id, _ = await _two_org_ids(dbsession)
    agreement = await _seed_agreement(dbsession, org_id, "IA-26EDT3")
    set_mock_user(fastapi_app, IDIR_IA_ANALYST)

    url = fastapi_app.url_path_for(
        "update_agreement", initiative_agreement_id=agreement.initiative_agreement_id
    )
    response = await client.put(url, json={"iaCode": "ia-26edt3"})

    assert response.status_code == status.HTTP_200_OK, response.text
    assert response.json()["iaCode"] == "ia-26edt3"


@pytest.mark.anyio
@pytest.mark.usefixtures("underway_packages_editable")
async def test_update_agreement_rejects_another_agreements_code(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    org_id, _ = await _two_org_ids(dbsession)
    await _seed_agreement(dbsession, org_id, "IA-26TAKEN")
    agreement = await _seed_agreement(dbsession, org_id, "IA-26EDT4")
    set_mock_user(fastapi_app, IDIR_IA_ANALYST)

    url = fastapi_app.url_path_for(
        "update_agreement", initiative_agreement_id=agreement.initiative_agreement_id
    )
    response = await client.put(url, json={"iaCode": "ia-26taken"})

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "already in use" in response.json()["detail"]


@pytest.mark.anyio
@pytest.mark.usefixtures("underway_packages_editable")
async def test_update_agreement_requires_a_code(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    org_id, _ = await _two_org_ids(dbsession)
    agreement = await _seed_agreement(dbsession, org_id, "IA-26EDT5")
    set_mock_user(fastapi_app, IDIR_IA_ANALYST)

    url = fastapi_app.url_path_for(
        "update_agreement", initiative_agreement_id=agreement.initiative_agreement_id
    )
    response = await client.put(url, json={"iaCode": "   "})

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "code is required" in response.json()["detail"]


@pytest.mark.anyio
async def test_update_agreement_rejects_a_code_longer_than_the_column(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    org_id, _ = await _two_org_ids(dbsession)
    agreement = await _seed_agreement(dbsession, org_id, "IA-26EDT9")
    set_mock_user(fastapi_app, IDIR_IA_ANALYST)

    url = fastapi_app.url_path_for(
        "update_agreement", initiative_agreement_id=agreement.initiative_agreement_id
    )
    response = await client.put(url, json={"iaCode": "X" * 51})

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT


@pytest.mark.anyio
@pytest.mark.usefixtures("underway_packages_editable")
async def test_update_agreement_rejects_an_end_before_its_start(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    org_id, _ = await _two_org_ids(dbsession)
    agreement = await _seed_agreement(
        dbsession, org_id, "IA-26EDT7", agreement_start_date=date(2026, 9, 1)
    )
    set_mock_user(fastapi_app, IDIR_IA_ANALYST)

    url = fastapi_app.url_path_for(
        "update_agreement", initiative_agreement_id=agreement.initiative_agreement_id
    )
    response = await client.put(url, json={"agreementEndDate": "2026-08-01"})

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "cannot precede" in response.json()["detail"]


@pytest.mark.anyio
async def test_update_agreement_404s_on_a_missing_agreement(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    set_mock_user(fastapi_app, IDIR_IA_ANALYST)

    url = fastapi_app.url_path_for("update_agreement", initiative_agreement_id=999999)
    response = await client.put(url, json={"title": "Nope"})

    assert response.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.anyio
async def test_update_agreement_edits_a_draft(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    """A draft is government's own preparation (#5553), so an analyst edits
    it like any agreement they can see."""
    org_id, _ = await _two_org_ids(dbsession)
    draft = await _seed_agreement(
        dbsession,
        org_id,
        "IA-26EDTD",
        title="First title",
        lifecycle_status_id=await _lifecycle_status_id(dbsession, "Draft"),
    )
    set_mock_user(fastapi_app, IDIR_IA_ANALYST)

    url = fastapi_app.url_path_for(
        "update_agreement", initiative_agreement_id=draft.initiative_agreement_id
    )
    response = await client.put(url, json={"title": "Changed by IDIR"})

    assert response.status_code == status.HTTP_200_OK, response.text
    await dbsession.refresh(draft)
    assert draft.title == "Changed by IDIR"


@pytest.mark.anyio
@pytest.mark.usefixtures("underway_packages_editable")
async def test_update_agreement_fills_in_a_missing_organization(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    """An agreement saved before its organization was known (#5186) gets
    one when it is edited."""
    org_id, _ = await _two_org_ids(dbsession)
    agreement = await _seed_agreement(dbsession, None, "IA-26EDTO")
    set_mock_user(fastapi_app, IDIR_IA_ANALYST)

    url = fastapi_app.url_path_for(
        "update_agreement", initiative_agreement_id=agreement.initiative_agreement_id
    )
    response = await client.put(url, json={"organizationId": org_id})

    assert response.status_code == status.HTTP_200_OK, response.text
    assert response.json()["organization"]["organizationId"] == org_id
    await dbsession.refresh(agreement)
    assert agreement.to_organization_id == org_id


@pytest.mark.anyio
@pytest.mark.usefixtures("underway_packages_editable")
async def test_update_agreement_cannot_change_or_clear_a_set_organization(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    """Credits the agreement issues go to its organization, so once set it
    stays. Sending the same organization back is not a change."""
    org1, org2 = await _two_org_ids(dbsession)
    agreement = await _seed_agreement(dbsession, org1, "IA-26EDTC")
    set_mock_user(fastapi_app, IDIR_IA_ANALYST)

    url = fastapi_app.url_path_for(
        "update_agreement", initiative_agreement_id=agreement.initiative_agreement_id
    )
    for organization_id in (org2, None):
        response = await client.put(url, json={"organizationId": organization_id})
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "cannot be changed" in response.json()["detail"]

    response = await client.put(
        url, json={"organizationId": org1, "title": "Same organization"}
    )
    assert response.status_code == status.HTTP_200_OK, response.text
    assert response.json()["title"] == "Same organization"
    await dbsession.refresh(agreement)
    assert agreement.to_organization_id == org1


@pytest.mark.anyio
@pytest.mark.usefixtures("underway_packages_editable")
async def test_update_agreement_refuses_an_unknown_organization(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    agreement = await _seed_agreement(dbsession, None, "IA-26EDTU")
    set_mock_user(fastapi_app, IDIR_IA_ANALYST)

    url = fastapi_app.url_path_for(
        "update_agreement", initiative_agreement_id=agreement.initiative_agreement_id
    )
    response = await client.put(url, json={"organizationId": 999999})

    assert response.status_code == status.HTTP_404_NOT_FOUND
    await dbsession.refresh(agreement)
    assert agreement.to_organization_id is None


@pytest.mark.anyio
async def test_the_legacy_read_cannot_reach_a_draft_from_the_organization(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    """The older by-id read is open to every role. A draft is hidden from
    the organization (#5553) there too: it reads as missing."""
    org_id, _ = await _two_org_ids(dbsession)
    draft = await _seed_agreement(
        dbsession,
        org_id,
        "IA-26LEGD",
        lifecycle_status_id=await _lifecycle_status_id(dbsession, "Draft"),
    )
    set_mock_user(fastapi_app, [RoleEnum.IA_PROPONENT], {"organization_id": org_id})

    response = await client.get(
        fastapi_app.url_path_for(
            "get_initiative_agreement",
            initiative_agreement_id=draft.initiative_agreement_id,
        )
    )

    assert response.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.anyio
async def test_update_agreement_refuses_a_legacy_credit_award(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    org_id, _ = await _two_org_ids(dbsession)
    award = InitiativeAgreement(to_organization_id=org_id, compliance_units=100)
    dbsession.add(award)
    await dbsession.flush()
    set_mock_user(fastapi_app, IDIR_IA_ANALYST)

    url = fastapi_app.url_path_for(
        "update_agreement", initiative_agreement_id=award.initiative_agreement_id
    )
    response = await client.put(url, json={"title": "Nope"})

    assert response.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.anyio
@pytest.mark.parametrize(
    "roles",
    [[RoleEnum.IA_PROPONENT], [RoleEnum.DIRECTOR, RoleEnum.GOVERNMENT]],
)
async def test_update_agreement_is_closed_to_proponents_and_directors(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession, roles
):
    org_id, _ = await _two_org_ids(dbsession)
    agreement = await _seed_agreement(dbsession, org_id, "IA-26EDT8")
    set_mock_user(fastapi_app, roles)

    url = fastapi_app.url_path_for(
        "update_agreement", initiative_agreement_id=agreement.initiative_agreement_id
    )
    response = await client.put(url, json={"title": "Nope"})

    assert response.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.anyio
async def test_a_legacy_credit_award_is_still_created_and_approved(
    client: AsyncClient, fastapi_app: FastAPI, set_mock_user, dbsession
):
    """The Transactions page's "initiative agreement" award flow shares this
    table with the module's agreements. Creating and approving an award
    through its own endpoints must work exactly as before: a legacy award
    row, no lifecycle, and a ledger transaction on approval."""
    from lcfs.db.models.transaction.Transaction import Transaction

    org1, _ = await _two_org_ids(dbsession)
    # One user for both steps: the mock user cannot change mid-test.
    set_mock_user(
        fastapi_app, [RoleEnum.GOVERNMENT, RoleEnum.ANALYST, RoleEnum.DIRECTOR]
    )

    created = await client.post(
        fastapi_app.url_path_for("create_initiative_agreement"),
        json={
            "complianceUnits": 500,
            "currentStatus": "Recommended",
            "toOrganizationId": org1,
            "govComment": "Award for the pilot project.",
        },
    )
    assert created.status_code == status.HTTP_201_CREATED, created.text
    award_id = created.json()["initiativeAgreementId"]

    approved = await client.put(
        fastapi_app.url_path_for("update_initiative_agreement"),
        json={
            "initiativeAgreementId": award_id,
            "complianceUnits": 500,
            "currentStatus": "Approved",
            "toOrganizationId": org1,
            "govComment": "Award for the pilot project.",
        },
    )
    assert approved.status_code == status.HTTP_200_OK, approved.text
    assert approved.json()["currentStatus"]["status"] == "Approved"

    award = await dbsession.get(InitiativeAgreement, award_id)
    await dbsession.refresh(award)
    assert award.record_kind == RECORD_KIND_LEGACY_AWARD
    assert award.lifecycle_status_id is None
    assert award.ia_code is None
    transaction = await dbsession.get(Transaction, award.transaction_id)
    assert transaction.compliance_units == 500
    assert transaction.organization_id == org1

    fetched = await client.get(
        fastapi_app.url_path_for(
            "get_initiative_agreement", initiative_agreement_id=award_id
        )
    )
    assert fetched.status_code == status.HTTP_200_OK
    assert fetched.json()["complianceUnits"] == 500
