"""The Director's approval and credit issuance view (#5017).

Live API tests: the designated actions forwarded for the Director, the
dashboard count that opens them, whether the analyst recommended them, and
where the issued credits appear: the transactions page and credit ledger.
"""

import pytest
from sqlalchemy import select, text

from lcfs.db.models.initiative_agreement.DesignatedActionHistory import (
    EVENT_CREDITS_ISSUED,
    DesignatedActionHistory,
)
from lcfs.db.models.transaction.CreditLedgerView import CreditLedgerView
from lcfs.db.models.transaction.TransactionView import TransactionView
from lcfs.tests.initiative_agreement.test_submission_review import ReviewScenario


@pytest.fixture
async def review(client, fastapi_app, set_mock_user, dbsession):
    return await ReviewScenario(client, fastapi_app, set_mock_user, dbsession).build()


async def _director_count(s):
    s.as_role("director")
    response = await s.client.get(s.app.url_path_for("get_director_review_counts"))
    assert response.status_code == 200, response.text
    return response.json()["designatedActions"]


async def _awaiting(s, agreement_only):
    """The rows forwarded to the Director, as the page asks for them."""
    s.as_role("director")
    url = (
        s.app.url_path_for(
            "get_designated_actions",
            initiative_agreement_id=s.agreement.initiative_agreement_id,
        )
        if agreement_only
        else s.app.url_path_for("get_all_designated_actions")
    )
    response = await s.client.post(
        url,
        json={
            "page": 1,
            "size": 200,
            "sortOrders": [],
            "filters": [
                {
                    "field": "currentStatus",
                    "filterType": "text",
                    "type": "equals",
                    "filter": "Recommended by manager",
                }
            ],
        },
    )
    assert response.status_code == 200, response.text
    return response.json()["designatedActions"]


async def _forward(s, first="recommend"):
    assert (await s.review("analyst", first)).status_code == 200
    assert (await s.review("manager", "recommend_to_director")).status_code == 200


@pytest.mark.anyio
async def test_forwarded_action_is_listed_and_counted_until_the_decision(review):
    s = review
    await s.make_reviewable(credits=400)
    before = await _director_count(s)
    assert await _awaiting(s, agreement_only=True) == []

    # A manager's step is not yet the Director's.
    assert (await s.review("analyst", "recommend")).status_code == 200
    assert await _director_count(s) == before

    assert (await s.review("manager", "recommend_to_director")).status_code == 200
    assert await _director_count(s) == before + 1
    [row] = await _awaiting(s, agreement_only=True)
    assert row["designatedActionId"] == s.action.designated_action_id
    assert row["recommendedCredits"] == 400
    assert row["submissionRecommended"] is True
    assert len(await _awaiting(s, agreement_only=False)) == before + 1

    assert (await s.review("director", "approve")).status_code == 200
    assert await _director_count(s) == before
    assert await _awaiting(s, agreement_only=True) == []


@pytest.mark.anyio
async def test_not_recommended_action_says_so_and_cannot_be_approved(review):
    s = review
    await s.make_reviewable(credits=400)
    await _forward(s, first="not_recommend")

    [row] = await _awaiting(s, agreement_only=True)
    assert row["submissionRecommended"] is False
    s.as_role("director")
    assert (await s.profile())["submissionRecommended"] is False
    assert (await s.review("director", "approve")).status_code == 409

    # The Director's return keeps the analyst's position; a fresh
    # recommendation replaces it.
    assert (await s.review("director", "return_to_manager")).status_code == 200
    assert (await s.profile())["submissionRecommended"] is False
    assert (await s.review("manager", "return_to_analyst")).status_code == 200
    assert (await s.profile())["submissionRecommended"] is None
    await _forward(s)
    assert (await s.profile())["submissionRecommended"] is True


@pytest.mark.anyio
@pytest.mark.parametrize("role", ["analyst", "manager"])
async def test_only_the_director_reads_the_review_counts(review, role):
    review.as_role(role)
    response = await review.client.get(
        review.app.url_path_for("get_director_review_counts")
    )
    assert response.status_code == 403


@pytest.mark.anyio
async def test_approved_credits_reach_the_transactions_page_and_ledger(review):
    """Issued to the agreement's organization, and linked to the designated
    action and its agreement."""
    s = review
    await s.make_reviewable(credits=400)
    await _forward(s)
    assert (await s.review("director", "approve")).status_code == 200

    issued = await s.db.scalar(
        select(DesignatedActionHistory).where(
            DesignatedActionHistory.designated_action_id
            == s.action.designated_action_id,
            DesignatedActionHistory.event == EVENT_CREDITS_ISSUED,
        )
    )
    await s.db.refresh(s.action)
    assert issued.snapshot["transaction_id"] == s.action.transaction_id
    assert (
        issued.snapshot["initiative_agreement_id"]
        == s.agreement.initiative_agreement_id
    )

    for view in ("mv_transaction_aggregate", "mv_credit_ledger"):
        await s.db.execute(text(f"REFRESH MATERIALIZED VIEW {view}"))
    # The views key an agreement's credits on the award record.
    award_id = issued.snapshot["credit_transaction_id"]
    listed = await s.db.scalar(
        select(TransactionView).where(
            TransactionView.transaction_id == award_id,
            TransactionView.transaction_type == "InitiativeAgreement",
        )
    )
    assert listed.status == "Approved"
    assert listed.quantity == 400
    assert listed.to_organization_id == s.agreement.to_organization_id
    ledger = await s.db.scalar(
        select(CreditLedgerView).where(
            CreditLedgerView.transaction_id == award_id,
            CreditLedgerView.transaction_type == "InitiativeAgreement",
        )
    )
    assert ledger.compliance_units == 400
    assert ledger.organization_id == s.agreement.to_organization_id


@pytest.mark.anyio
async def test_review_decisions_are_row_audited(review):
    """The generic audit log covers the submission and its history."""
    tables = set(
        (
            await review.db.scalars(
                text(
                    "SELECT c.relname FROM pg_trigger t "
                    "JOIN pg_class c ON c.oid = t.tgrelid "
                    "JOIN pg_proc p ON p.oid = t.tgfoid "
                    "WHERE p.proname = 'audit_trigger_func'"
                )
            )
        ).all()
    )
    assert {"da_eoc_submission", "da_eoc_submission_history"} <= tables
