"""Email templates render from a minimal context instead of raising."""

import pytest

from lcfs.web.api.email.schema import TEMPLATE_MAPPING
from lcfs.web.api.email.services import CHESEmailService

DEV_URL = "https://lcfs-dev.apps.silver.devops.gov.bc.ca"


@pytest.fixture
def service():
    return CHESEmailService()


@pytest.mark.parametrize("template_name", sorted(TEMPLATE_MAPPING))
def test_notification_template_renders_with_minimal_context(service, template_name):
    body = service._render_email_template(template_name, {"environment": "dev"})

    assert DEV_URL in body


@pytest.mark.parametrize(
    "template_file", ["account_change.html", "credit_market_report.html"]
)
def test_direct_template_renders_with_minimal_context(service, template_file):
    body = service.template_env.get_template(template_file).render(environment="dev")

    assert "lcfs@gov.bc.ca" in body


@pytest.mark.parametrize("message", [None, "not-a-mapping"])
def test_test_email_context_links_to_the_section(service, message):
    # The test-email endpoint sends a context with no message.
    context = {"environment": "dev", "subject": "Test Notification"}
    if message is not None:
        context["message"] = message

    body = service._render_email_template("BCEID__TRANSFER__DIRECTOR_DECISION", context)

    assert f'href="{DEV_URL}/transfers"' in body


@pytest.mark.parametrize(
    "template_name, message, expected_path",
    [
        (
            "BCEID__TRANSFER__DIRECTOR_DECISION",
            {"id": 42, "status": "Recorded"},
            "/transfers/42",
        ),
        (
            "BCEID__COMPLIANCE_REPORT__DIRECTOR_ASSESSMENT",
            {"id": 7, "compliancePeriod": "2025", "status": "Assessed"},
            "/compliance-reporting/2025/7",
        ),
        (
            "BCEID__COMPLIANCE_REPORT__DIRECTOR_ASSESSMENT",
            {"id": 7, "status": "Assessed"},
            "/compliance-reporting",
        ),
        (
            "IDIR_DIRECTOR__CI_APPLICATION__ANALYST_RECOMMENDATION",
            {},
            "/ci-applications",
        ),
    ],
)
def test_notification_link_goes_as_deep_as_the_message_allows(
    service, template_name, message, expected_path
):
    body = service._render_email_template(
        template_name, {"environment": "dev", "message": message}
    )

    assert f'href="{DEV_URL}{expected_path}"' in body


def test_credits_listed_for_sale_renders_the_listing(service):
    body = service._render_email_template(
        "BCEID__CREDIT_MARKET__CREDITS_LISTED_FOR_SALE",
        {
            "environment": "dev",
            "message": {"organizationName": "Seller <Org>", "creditsToSell": 150},
        },
    )

    assert "Seller &lt;Org&gt;" in body
    assert "150 compliance units" in body


def test_account_change_lists_roles_without_role_descriptions(service):
    body = service.template_env.get_template("account_change.html").render(
        environment="dev",
        roles_added=["Analyst"],
        roles_removed=["Director"],
        new_roles=["Analyst"],
    )

    assert "Roles added: Analyst." in body
    assert "<li>Analyst</li>" in body
    assert "<li>Director</li>" in body


def test_notification_link_escapes_message_values(service):
    body = service._render_email_template(
        "BCEID__TRANSFER__DIRECTOR_DECISION",
        {"environment": "dev", "message": {"id": '1"><script>x</script>'}},
    )

    assert "<script>" not in body
    assert f'href="{DEV_URL}/transfers/1&#34;&gt;&lt;script&gt;' in body
