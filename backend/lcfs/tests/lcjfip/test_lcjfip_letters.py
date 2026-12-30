"""API tests for LCJFIP letters (#5284, #5285, #5286), against the migrated test DB."""

import pytest
from fastapi import FastAPI, status
from httpx import AsyncClient
from sqlalchemy import select, update

from lcfs.db.models.lcjfip import (
    LCJFIPApplication,
    LCJFIPApplicationStatus,
    LCJFIPIncentiveOption,
    LCJFIPLetter,
)
from lcfs.db.models.organization.Organization import Organization
from lcfs.db.models.organization.OrganizationAddress import OrganizationAddress
from lcfs.db.models.user.Role import RoleEnum
from lcfs.db.models.user.UserProfile import UserProfile
from lcfs.settings import settings
from lcfs.tests.lcjfip.test_lcjfip_api import (
    APPLICANT,
    CASH,
    CREDIT,
    CREDIT_TRANSFER,
    GOVERNMENT_USER,
    IDIR_IA_ANALYST,
    _complete_form,
    _create,
    _id,
    _open_period,
    _submit,
    _switch_user,
    _url,
)

IDIR_IA_MANAGER = [RoleEnum.IA_MANAGER, RoleEnum.GOVERNMENT]
LETTER_DATE = "2027-02-01"


@pytest.fixture(autouse=True)
def _signatory(monkeypatch):
    # The signatory is configured per environment; give the tests one.
    monkeypatch.setattr(settings, "lcjfip_letter_signatory_name", "Sam Signer")
    monkeypatch.setattr(settings, "lcjfip_letter_signatory_title", "Director")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


async def _give_address(dbsession, organization_id):
    address = OrganizationAddress(
        street_address="100 Runway Road",
        city="Richmond",
        province_state="BC",
        postalCode_zipCode="V7B 0A1",
        country="Canada",
    )
    dbsession.add(address)
    await dbsession.flush()
    await dbsession.execute(
        update(Organization)
        .where(Organization.organization_id == organization_id)
        .values(organization_address_id=address.organization_address_id)
    )
    await dbsession.flush()


async def _set_status(dbsession, application_id, status_name):
    status_id = (
        await dbsession.execute(
            select(LCJFIPApplicationStatus.lcjfip_application_status_id).where(
                LCJFIPApplicationStatus.status == status_name
            )
        )
    ).scalar_one()
    await dbsession.execute(
        update(LCJFIPApplication)
        .where(LCJFIPApplication.lcjfip_application_id == application_id)
        .values(status_id=status_id)
    )
    await dbsession.flush()
    dbsession.expire_all()


async def _application(
    client,
    fastapi_app,
    dbsession,
    option=CASH,
    organization_id=1,
    approve=True,
    **form,
):
    """Submit an application as organization *organization_id*'s applicant,
    approve it, and sign back in as an IDIR analyst."""
    _switch_user(fastapi_app, APPLICANT, {"organization_id": organization_id})
    created = await _create(
        client,
        fastapi_app,
        await _complete_form(
            dbsession,
            incentiveOptionId=await _id(dbsession, LCJFIPIncentiveOption, option),
            **form,
        ),
    )
    application_id = created["lcjfipApplicationId"]
    submitted = await _submit(client, fastapi_app, application_id)
    assert submitted.status_code == status.HTTP_200_OK, submitted.text
    if approve:
        await _set_status(dbsession, application_id, "Approved")
    _switch_user(fastapi_app, IDIR_IA_ANALYST, GOVERNMENT_USER)
    return application_id


@pytest.fixture
async def setup(fastapi_app, set_mock_user, dbsession):
    """Organization 1 has an address and an intake period is open."""
    set_mock_user(fastapi_app, APPLICANT)
    await _open_period(dbsession, description="2027 Intake")
    await _give_address(dbsession, 1)


async def _preview(client, fastapi_app, application_id, body):
    return await client.post(
        _url(fastapi_app, "preview_lcjfip_letter", application_id=application_id),
        json=body,
    )


async def _issue(client, fastapi_app, application_id, body):
    return await client.post(
        _url(fastapi_app, "issue_lcjfip_letter", application_id=application_id),
        json=body,
    )


async def _award(client, fastapi_app, application_id, amount=1_125_000, date=None):
    response = await _issue(
        client,
        fastapi_app,
        application_id,
        {
            "letterType": "Award",
            "reference": f"REF-{application_id}",
            "letterDate": date or "2027-01-05",
            "lines": [{"lcjfipApplicationId": application_id, "amount": amount}],
        },
    )
    assert response.status_code == status.HTTP_201_CREATED, response.text
    return response.json()


async def _contact_name(dbsession):
    contact = await dbsession.get(UserProfile, 1)
    return f"{contact.first_name} {contact.last_name}"


# ---------------------------------------------------------------------------
# Incentive Award Letter (#5284)
# ---------------------------------------------------------------------------


@pytest.mark.anyio
async def test_award_letter_preview_marks_missing_values_and_blocks_issue(
    client: AsyncClient, fastapi_app: FastAPI, setup, dbsession
):
    application_id = await _application(client, fastapi_app, dbsession)
    body = {"letterType": "Award", "letterDate": LETTER_DATE}

    preview = await _preview(client, fastapi_app, application_id, body)
    assert preview.status_code == status.HTTP_200_OK, preview.text
    result = preview.json()
    assert result["missingFields"] == ["Ref", "Incentive amount"]
    assert result["canIssue"] is False
    assert '<mark class="missing">[Ref]</mark>' in result["html"]
    assert '<mark class="missing">[Incentive amount]</mark>' in result["html"]

    issued = await _issue(client, fastapi_app, application_id, body)
    assert issued.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    assert issued.json()["missingFields"] == ["Ref", "Incentive amount"]
    letters = (await dbsession.execute(select(LCJFIPLetter))).scalars().all()
    assert letters == []


@pytest.mark.anyio
async def test_award_letter_populates_every_field_from_the_application(
    client: AsyncClient, fastapi_app: FastAPI, setup, dbsession
):
    application_id = await _application(client, fastapi_app, dbsession)
    organization = await dbsession.get(Organization, 1)
    body = {
        "letterType": "Award",
        "reference": "LCJF-0001",
        "letterDate": LETTER_DATE,
        "lines": [{"lcjfipApplicationId": application_id, "amount": 1_000_000}],
    }

    preview = (await _preview(client, fastapi_app, application_id, body)).json()
    assert preview["missingFields"] == []
    html = preview["html"]
    assert "mark class" not in html
    assert "Ref: LCJF-0001" in html
    assert LETTER_DATE in html
    assert f"Dear {await _contact_name(dbsession)}:" in html
    assert "100 Runway Road" in html and "Richmond, BC V7B 0A1" in html
    assert "2027 Intake" in html
    assert "$1,000,000.00" in html
    # The application number and airline name appear wherever the template
    # uses them, always with the same value.
    assert html.count(f"JF-{application_id}") == 4
    assert html.count(organization.name) == 5

    issued = await _issue(client, fastapi_app, application_id, body)
    assert issued.status_code == status.HTTP_201_CREATED, issued.text
    letter = issued.json()
    assert letter["title"] == "Incentive Award Letter"
    assert letter["applicationNumbers"] == [f"JF-{application_id}"]

    listed = await client.get(
        _url(fastapi_app, "list_lcjfip_letters", application_id=application_id)
    )
    assert [row["lcjfipLetterId"] for row in listed.json()] == [
        letter["lcjfipLetterId"]
    ]

    pdf = await client.get(
        _url(fastapi_app, "download_lcjfip_letter", letter_id=letter["lcjfipLetterId"])
    )
    assert pdf.status_code == status.HTTP_200_OK
    assert pdf.headers["content-type"] == "application/pdf"
    assert pdf.content.startswith(b"%PDF")
    assert (
        f"LCJFIP-Incentive-Award-Letter-JF-{application_id}-{LETTER_DATE}.pdf"
        in pdf.headers["content-disposition"]
    )

    # The index shows the award date once the letter is issued.
    page = await client.post(
        _url(fastapi_app, "list_lcjfip_applications"),
        json={"page": 1, "size": 10, "sortOrders": [], "filters": []},
    )
    row = next(
        r
        for r in page.json()["applications"]
        if r["lcjfipApplicationId"] == application_id
    )
    assert row["incentiveAwardDate"] == LETTER_DATE
    assert row["authorizedDisbursement"] is None


@pytest.mark.anyio
async def test_an_issued_letter_keeps_the_values_it_was_issued_with(
    client: AsyncClient, fastapi_app: FastAPI, setup, dbsession
):
    application_id = await _application(client, fastapi_app, dbsession)
    organization = await dbsession.get(Organization, 1)
    original_name = organization.name
    letter = await _award(client, fastapi_app, application_id)

    organization.name = "Renamed Airline"
    await dbsession.flush()

    stored = await dbsession.get(LCJFIPLetter, letter["lcjfipLetterId"])
    assert stored.merge_data["airline_name"] == original_name
    assert stored.template_version


@pytest.mark.anyio
async def test_letters_are_only_for_approved_applications(
    client: AsyncClient, fastapi_app: FastAPI, setup, dbsession
):
    application_id = await _application(client, fastapi_app, dbsession, approve=False)
    response = await _preview(
        client, fastapi_app, application_id, {"letterType": "Award"}
    )
    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    assert "approved" in response.json()["errors"][0]["message"]


@pytest.mark.anyio
async def test_only_government_previews_and_only_an_analyst_issues(
    client: AsyncClient, fastapi_app: FastAPI, setup, dbsession
):
    application_id = await _application(client, fastapi_app, dbsession)
    body = {
        "letterType": "Award",
        "reference": "R-1",
        "letterDate": LETTER_DATE,
        "lines": [{"lcjfipApplicationId": application_id, "amount": 10}],
    }

    _switch_user(fastapi_app, APPLICANT, {"organization_id": 1})
    assert (
        await _preview(client, fastapi_app, application_id, body)
    ).status_code == status.HTTP_403_FORBIDDEN
    assert (
        await client.get(
            _url(fastapi_app, "list_lcjfip_letters", application_id=application_id)
        )
    ).status_code == status.HTTP_403_FORBIDDEN

    _switch_user(fastapi_app, IDIR_IA_MANAGER, GOVERNMENT_USER)
    assert (
        await _preview(client, fastapi_app, application_id, body)
    ).status_code == status.HTTP_200_OK
    assert (
        await _issue(client, fastapi_app, application_id, body)
    ).status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.anyio
async def test_an_award_letter_covers_only_its_own_application(
    client: AsyncClient, fastapi_app: FastAPI, setup, dbsession
):
    first = await _application(client, fastapi_app, dbsession)
    second = await _application(client, fastapi_app, dbsession)
    response = await _preview(
        client,
        fastapi_app,
        first,
        {
            "letterType": "Award",
            "lines": [{"lcjfipApplicationId": second, "amount": 1}],
        },
    )
    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT


# ---------------------------------------------------------------------------
# Cash Incentive Disbursement Letter (#5285)
# ---------------------------------------------------------------------------


@pytest.mark.anyio
async def test_cash_disbursement_letter_lists_each_application_with_its_award_date(
    client: AsyncClient, fastapi_app: FastAPI, setup, dbsession
):
    first = await _application(client, fastapi_app, dbsession)
    second = await _application(client, fastapi_app, dbsession)
    await _award(client, fastapi_app, first, date="2027-01-05")
    await _award(client, fastapi_app, second, date="2027-01-12")

    body = {
        "letterType": "CashDisbursement",
        "letterDate": LETTER_DATE,
        "lines": [
            {"lcjfipApplicationId": first, "amount": 400_000},
            {"lcjfipApplicationId": second, "amount": "250000.50"},
        ],
    }
    preview = (await _preview(client, fastapi_app, first, body)).json()
    assert preview["missingFields"] == []
    html = preview["html"]
    # Each row holds its own application's award date and amount.
    first_row = html[html.index(f"<td>JF-{first}</td>") :]
    first_row = first_row[: first_row.index("</tr>")]
    second_row = html[html.index(f"<td>JF-{second}</td>") :]
    second_row = second_row[: second_row.index("</tr>")]
    assert "2027-01-05" in first_row and "$400,000.00" in first_row
    assert "2027-01-12" in second_row and "$250,000.50" in second_row
    # A cash incentive has no LCFS Portal organization.
    assert "<td>N/A</td>" in first_row
    assert "within 60 days of the Incentive Award Letter Date" in html
    # The cash template has no Ref placeholder.
    assert "Ref:" not in html

    issued = await _issue(client, fastapi_app, first, body)
    assert issued.status_code == status.HTTP_201_CREATED, issued.text
    assert issued.json()["applicationNumbers"] == [f"JF-{first}", f"JF-{second}"]

    # Both applications list the letter, and the index totals the disbursement.
    listed = await client.get(
        _url(fastapi_app, "list_lcjfip_letters", application_id=second)
    )
    assert [row["letterType"] for row in listed.json()] == [
        "CashDisbursement",
        "Award",
    ]
    page = await client.post(
        _url(fastapi_app, "list_lcjfip_applications"),
        json={"page": 1, "size": 10, "sortOrders": [], "filters": []},
    )
    totals = {
        r["lcjfipApplicationId"]: r["authorizedDisbursement"]
        for r in page.json()["applications"]
    }
    assert totals[first] == 400_000.0
    assert totals[second] == 250_000.5


@pytest.mark.anyio
async def test_a_disbursement_letter_needs_an_issued_award_letter(
    client: AsyncClient, fastapi_app: FastAPI, setup, dbsession
):
    application_id = await _application(client, fastapi_app, dbsession)
    body = {
        "letterType": "CashDisbursement",
        "letterDate": LETTER_DATE,
        "lines": [{"lcjfipApplicationId": application_id, "amount": 5}],
    }
    preview = (await _preview(client, fastapi_app, application_id, body)).json()
    assert preview["missingFields"] == [
        f"Incentive Award Letter Date (JF-{application_id})"
    ]
    issued = await _issue(client, fastapi_app, application_id, body)
    assert issued.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT


@pytest.mark.anyio
async def test_a_disbursement_letter_refuses_another_organizations_application(
    client: AsyncClient, fastapi_app: FastAPI, setup, dbsession
):
    ours = await _application(client, fastapi_app, dbsession)
    theirs = await _application(client, fastapi_app, dbsession, organization_id=2)
    response = await _preview(
        client,
        fastapi_app,
        ours,
        {
            "letterType": "CashDisbursement",
            "lines": [
                {"lcjfipApplicationId": ours, "amount": 1},
                {"lcjfipApplicationId": theirs, "amount": 1},
            ],
        },
    )
    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    assert "another organization" in response.json()["errors"][0]["message"]


@pytest.mark.anyio
async def test_a_disbursement_letter_refuses_an_unapproved_application(
    client: AsyncClient, fastapi_app: FastAPI, setup, dbsession
):
    approved = await _application(client, fastapi_app, dbsession)
    pending = await _application(client, fastapi_app, dbsession, approve=False)
    response = await _preview(
        client,
        fastapi_app,
        approved,
        {
            "letterType": "CashDisbursement",
            "lines": [
                {"lcjfipApplicationId": approved, "amount": 1},
                {"lcjfipApplicationId": pending, "amount": 1},
            ],
        },
    )
    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT


@pytest.mark.anyio
async def test_a_cash_letter_refuses_a_credit_application(
    client: AsyncClient, fastapi_app: FastAPI, setup, dbsession
):
    application_id = await _application(client, fastapi_app, dbsession, option=CREDIT)
    response = await _preview(
        client, fastapi_app, application_id, {"letterType": "CashDisbursement"}
    )
    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    assert "cash" in response.json()["errors"][0]["message"]


# ---------------------------------------------------------------------------
# Credit Incentive Disbursement Letter (#5286)
# ---------------------------------------------------------------------------


@pytest.mark.anyio
async def test_credit_disbursement_letter_names_the_portal_organization(
    client: AsyncClient, fastapi_app: FastAPI, setup, dbsession
):
    direct = await _application(client, fastapi_app, dbsession, option=CREDIT)
    transfer = await _application(
        client,
        fastapi_app,
        dbsession,
        option=CREDIT_TRANSFER,
        fuelSupplierOrganizationId=2,
        fuelSupplierContactFirstName="Sam",
        fuelSupplierContactLastName="Supplier",
        fuelSupplierContactEmail="sam@example.com",
    )
    await _award(client, fastapi_app, direct, amount=5000)
    await _award(client, fastapi_app, transfer, amount=3000)
    applicant = await dbsession.get(Organization, 1)
    supplier = await dbsession.get(Organization, 2)

    body = {
        "letterType": "CreditDisbursement",
        "reference": "CR-7",
        "letterDate": LETTER_DATE,
        "lines": [
            {"lcjfipApplicationId": direct, "amount": 5000},
            {"lcjfipApplicationId": transfer, "amount": 3000},
        ],
    }
    preview = (await _preview(client, fastapi_app, direct, body)).json()
    assert preview["missingFields"] == []
    html = preview["html"]
    direct_row = html[html.index(f"<td>JF-{direct}</td>") :]
    direct_row = direct_row[: direct_row.index("</tr>")]
    transfer_row = html[html.index(f"<td>JF-{transfer}</td>") :]
    transfer_row = transfer_row[: transfer_row.index("</tr>")]
    # Credits go to the applicant's own LCFS account, or to the named supplier.
    assert f"<td>{applicant.name}</td>" in direct_row.replace("</td>\n", "</td>")
    assert supplier.name in transfer_row
    assert "5,000 credits" in direct_row
    assert "3,000 credits" in transfer_row
    assert "Ref: CR-7" in html

    issued = await _issue(client, fastapi_app, direct, body)
    assert issued.status_code == status.HTTP_201_CREATED, issued.text


@pytest.mark.anyio
async def test_credit_letters_need_whole_credits_and_a_reference(
    client: AsyncClient, fastapi_app: FastAPI, setup, dbsession
):
    application_id = await _application(client, fastapi_app, dbsession, option=CREDIT)
    await _award(client, fastapi_app, application_id, amount=100)

    fractional = await _preview(
        client,
        fastapi_app,
        application_id,
        {
            "letterType": "CreditDisbursement",
            "lines": [{"lcjfipApplicationId": application_id, "amount": "10.5"}],
        },
    )
    assert fractional.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT

    preview = (
        await _preview(
            client,
            fastapi_app,
            application_id,
            {
                "letterType": "CreditDisbursement",
                "letterDate": LETTER_DATE,
                "lines": [{"lcjfipApplicationId": application_id, "amount": 10}],
            },
        )
    ).json()
    assert preview["missingFields"] == ["Ref"]
