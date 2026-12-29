from lcfs.web.api.base import AudienceType, NotificationTypeEnum
import pytest
import requests
from unittest.mock import AsyncMock, MagicMock, patch
from lcfs.web.api.email.repo import CHESEmailRepository
from lcfs.web.api.email.services import CHESEmailService


@pytest.fixture
def mock_email_repo():
    return AsyncMock(spec=CHESEmailRepository)


@pytest.fixture
def mock_environment_vars():
    with patch("lcfs.web.api.email.services.settings") as mock_settings:
        mock_settings.ches_auth_url = "http://mock_auth_url"
        mock_settings.ches_email_url = "http://mock_email_url"
        mock_settings.ches_client_id = "mock_client_id"
        mock_settings.ches_client_secret = "mock_client_secret"
        mock_settings.ches_sender_email = "noreply@gov.bc.ca"
        mock_settings.ches_sender_name = "Mock Notification System"
        mock_settings.ches_enabled = True
        mock_settings.environment = "test"
        yield mock_settings


@pytest.mark.anyio
async def test_send_notification_email_success(mock_email_repo, mock_environment_vars):
    # Arrange
    notification_type = (
        NotificationTypeEnum.BCEID__COMPLIANCE_REPORT__DIRECTOR_ASSESSMENT
    )
    notification_context = {
        "subject": "Test Notification",
        "user_name": "John Doe",
        "message_body": "Test message content",
    }
    organization_id = 1

    # Setup mock repo and service
    mock_email_repo.get_subscribed_user_emails.return_value = ["user@example.com"]
    service = CHESEmailService(repo=mock_email_repo)

    # Mock internal methods
    service._render_email_template = MagicMock(return_value="Rendered HTML Content")
    service.send_email = AsyncMock(return_value=True)

    # Act
    result = await service.send_notification_email(
        notification_type, notification_context, organization_id
    )

    # Assert
    assert result is True
    mock_email_repo.get_subscribed_user_emails.assert_called_once_with(
        notification_type.value,
        organization_id,
        AudienceType.SAME_ORGANIZATION,  # Ensure value is passed with audience type
    )
    service._render_email_template.assert_called_once_with(
        notification_type.value, notification_context
    )
    service.send_email.assert_called_once()


@pytest.mark.anyio
async def test_send_notification_email_no_recipients(
    mock_email_repo, mock_environment_vars
):
    # Arrange
    notification_type = NotificationTypeEnum.BCEID__TRANSFER__PARTNER_ACTIONS
    notification_context = {
        "subject": "Test Notification",
        "user_name": "John Doe",
        "message_body": "Test message content",
    }
    organization_id = 1

    # Setup mock repo and service
    mock_email_repo.get_subscribed_user_emails.return_value = []
    service = CHESEmailService(repo=mock_email_repo)

    # Act
    result = await service.send_notification_email(
        notification_type, notification_context, organization_id
    )

    # Assert
    assert result is False
    mock_email_repo.get_subscribed_user_emails.assert_called_once_with(
        notification_type.value,
        organization_id,
        AudienceType.SAME_ORGANIZATION,  # Ensure value is passed with audience type
    )


@pytest.mark.anyio
async def test_get_ches_token_success(mock_environment_vars):
    # Arrange
    mock_token = "mock_access_token"
    with patch("requests.post") as mock_post:
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "access_token": mock_token,
            "expires_in": 3600,
        }
        mock_post.return_value = mock_response

        service = CHESEmailService()

        # Act
        token = await service._get_ches_token()

        # Assert
        assert token == mock_token
        mock_post.assert_called_once()


@pytest.mark.anyio
async def test_send_fuel_code_expiry_notifications_success(
    mock_email_repo, mock_environment_vars
):
    # Arrange
    notification_type = (
        NotificationTypeEnum.IDIR_ANALYST__FUEL_CODE__EXPIRY_NOTIFICATION
    )
    email = "user@example.com"
    notification_context = {
        "subject": "Fuel Code Expiry Notification",
        "user_name": "John Doe",
        "message_body": "Your fuel code is expiring soon",
    }

    service = CHESEmailService(repo=mock_email_repo)
    service._render_email_template = MagicMock(return_value="Rendered HTML Content")
    service.send_email = AsyncMock(return_value=True)

    # Act
    result = await service.send_fuel_code_expiry_notifications(
        notification_type, email, notification_context
    )

    # Assert
    assert result is True
    service._render_email_template.assert_called_once_with(
        notification_type.value, notification_context
    )
    service.send_email.assert_called_once()


@pytest.mark.anyio
async def test_get_ches_token_cached(mock_environment_vars):
    # Arrange
    with patch("requests.post") as mock_post:
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "access_token": "initial_token",
            "expires_in": 3600,
        }
        mock_post.return_value = mock_response

        service = CHESEmailService()

        # First call to get token
        first_token = await service._get_ches_token()

        # Reset mock to ensure no second call is made
        mock_post.reset_mock()

        # Act: Second call should return cached token
        second_token = await service._get_ches_token()

        # Assert
        assert first_token == second_token
        mock_post.assert_not_called()


def test_build_email_payload_includes_attachments(
    mock_email_repo, mock_environment_vars
):
    service = CHESEmailService(repo=mock_email_repo)
    attachment = {
        "filename": "credit-market-report.xlsx",
        "contentType": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "encoding": "base64",
        "content": "ZmFrZQ==",
    }

    payload = service._build_email_payload(
        recipients=["user@example.com"],
        context={"subject": "Credit Market Report"},
        body="<p>Report</p>",
        attachments=[attachment],
    )

    assert payload["attachments"] == [attachment]
    assert payload["bcc"] == ["user@example.com"]


@pytest.fixture
def account_change_context():
    return {
        "subject": "LCFS account change notification",
        "user_name": "Affected User",
        "changed_by": "Administrator <admin>",
        "changed_at": "2026-10-16 05:00:00 PDT",
        "status_changed": True,
        "old_status": "Active",
        "new_status": "Inactive",
        "roles_added": [],
        "roles_removed": ["Analyst"],
        "new_roles": ["Government"],
        "role_descriptions": {"Analyst": "Assess compliance reports"},
        "preferences_changed": True,
        "notifications_removed": ["Compliance Report: Submitted For Review (Email)"],
        "notifications_added": [],
        "preferences_removed": ["Compliance Report: Submitted For Review (Email)"],
        "preferences_added": [],
        "assigned_work": {"Compliance reports": 2, "CI applications": 1},
        "loses_assigned_work_access": True,
    }


@pytest.mark.anyio
async def test_account_change_email_bypasses_subscriptions_and_renders_impacts(
    mock_email_repo, mock_environment_vars, account_change_context
):
    mock_environment_vars.environment = "test"
    service = CHESEmailService(repo=mock_email_repo)
    service.send_email = AsyncMock(return_value=True)
    result = await service.send_account_change_email(
        "user@example.com", account_change_context
    )
    assert result is True
    mock_email_repo.get_subscribed_user_emails.assert_not_awaited()
    service.send_email.assert_awaited_once()
    payload = service.send_email.call_args.args[0]
    assert payload["bcc"] == ["user@example.com"]
    body = payload["body"]
    assert "Administrator &lt;admin&gt;" in body
    assert "2026-10-16 05:00:00 PDT" in body
    assert "Active → Inactive" in body
    assert "Roles removed: Analyst" in body
    assert "Assess compliance reports" in body
    assert "Compliance Report: Submitted For Review (Email)" in body
    assert "Compliance reports: 2" in body
    assert "CI applications: 1" in body
    assert "Reassignment is not automatic" in body
    assert "Previous preferences are not automatically restored" in body
    assert "mailto:lcfs@gov.bc.ca" in body
    assert "lcfs-test.apps.silver.devops.gov.bc.ca" in body


@pytest.mark.anyio
async def test_account_change_email_reports_ches_rejection(
    mock_email_repo, mock_environment_vars, account_change_context
):
    service = CHESEmailService(repo=mock_email_repo)
    service.send_email = AsyncMock(return_value=False)
    assert (
        await service.send_account_change_email(
            "user@example.com", account_change_context
        )
        is False
    )
    service.send_email.assert_awaited_once()


@pytest.mark.anyio
@pytest.mark.parametrize("configuration", ["disabled", "missing"])
async def test_account_change_email_reports_unavailable_email_service(
    mock_email_repo, mock_environment_vars, account_change_context, configuration
):
    if configuration == "disabled":
        mock_environment_vars.ches_enabled = False
    else:
        mock_environment_vars.ches_client_id = ""
    service = CHESEmailService(repo=mock_email_repo)
    service.send_email = AsyncMock()
    assert (
        await service.send_account_change_email(
            "user@example.com", account_change_context
        )
        is False
    )
    service.send_email.assert_not_awaited()


@pytest.mark.anyio
async def test_account_change_email_reports_template_failure(
    mock_email_repo, mock_environment_vars, account_change_context
):
    service = CHESEmailService(repo=mock_email_repo)
    service.template_env.get_template = MagicMock(
        side_effect=ValueError("Missing template")
    )
    service.send_email = AsyncMock()
    with pytest.raises(ValueError, match="Missing template"):
        await service.send_account_change_email(
            "user@example.com", account_change_context
        )
    service.send_email.assert_not_awaited()


@pytest.mark.anyio
async def test_reactivation_email_has_secure_settings_link_and_no_reassignment_warning(
    mock_email_repo, mock_environment_vars, account_change_context
):
    mock_environment_vars.environment = "test"
    context = {
        **account_change_context,
        "old_status": "Inactive",
        "new_status": "Active",
        "roles_removed": [],
        "roles_added": ["Analyst"],
        "notifications_removed": [],
        "preferences_removed": [],
        "preferences_added": [
            "Compliance Report: Submitted For Review (Email): disabled"
        ],
        "assigned_work": {},
        "loses_assigned_work_access": False,
    }
    service = CHESEmailService(repo=mock_email_repo)
    service.send_email = AsyncMock(return_value=True)
    await service.send_account_change_email("user@example.com", context)
    body = service.send_email.call_args.args[0]["body"]
    assert "Inactive → Active" in body
    assert "Roles added: Analyst" in body
    assert "Notification preferences added" in body
    assert "Compliance Report: Submitted For Review (Email): disabled" in body
    assert (
        "https://lcfs-test.apps.silver.devops.gov.bc.ca/notifications/configure" in body
    )
    assert "Reassignment is not automatic" not in body


MENTION_CONTEXT = {
    "subject": "You were mentioned in a comment on a transfer",
    "commenter_name": "Gov User",
    "comment_text": "Heads up @Jane Doe",
    "entity_label": "a transfer",
    "link_path": "/transfers/123",
}


@pytest.mark.anyio
async def test_send_mention_notification_email_sends_to_recipient(
    mock_email_repo, mock_environment_vars
):
    service = CHESEmailService(repo=mock_email_repo)
    service.send_email = AsyncMock(return_value=True)

    result = await service.send_mention_notification_email(
        "jane.doe@gov.bc.ca", dict(MENTION_CONTEXT)
    )

    assert result is True
    payload = service.send_email.await_args.args[0]
    assert payload["bcc"] == ["jane.doe@gov.bc.ca"]
    assert "/transfers/123" in payload["body"]
    # Sent directly: no subscription lookup.
    mock_email_repo.get_subscribed_user_emails.assert_not_called()


@pytest.mark.anyio
async def test_send_mention_notification_email_requires_recipient_email(
    mock_email_repo, mock_environment_vars
):
    service = CHESEmailService(repo=mock_email_repo)
    service.send_email = AsyncMock(return_value=True)

    assert await service.send_mention_notification_email("", MENTION_CONTEXT) is False
    service.send_email.assert_not_awaited()


@pytest.mark.anyio
async def test_send_mention_notification_email_skipped_when_ches_disabled(
    mock_email_repo, mock_environment_vars
):
    mock_environment_vars.ches_enabled = False
    service = CHESEmailService(repo=mock_email_repo)
    service.send_email = AsyncMock(return_value=True)

    result = await service.send_mention_notification_email(
        "jane.doe@gov.bc.ca", MENTION_CONTEXT
    )

    assert result is False
    service.send_email.assert_not_awaited()


def test_mention_email_template_escapes_comment_text():
    service = CHESEmailService()
    body = service._render_email_template(
        NotificationTypeEnum.IDIR_ANY__INTERNAL_COMMENT__MENTION.value,
        {
            **MENTION_CONTEXT,
            "comment_text": "<script>alert(1)</script>",
            "environment": "dev",
        },
    )

    assert "<script>" not in body
    assert "Gov User mentioned you in a comment on" in body


EOC_INFORMATION_CONTEXT = {
    "subject": "Additional information requested for DA1-IA2",
    "action_label": "DA1-IA2",
    "action_name": "Install <equipment>",
    "requirement_number": 3,
    "link_path": "/initiative-agreements/2/designated-actions/9",
}


@pytest.mark.anyio
@pytest.mark.parametrize(
    "notification_type",
    [
        NotificationTypeEnum.BCEID__INITIATIVE_AGREEMENT__EOC_INFORMATION_REQUESTED,
        NotificationTypeEnum.IDIR_ANALYST__INITIATIVE_AGREEMENT__EOC_INFORMATION_SUBMITTED,
    ],
)
async def test_send_direct_notification_email_sends_to_recipient(
    mock_email_repo, mock_environment_vars, notification_type
):
    """#5545: one recipient, no subscription lookup, link to the DA."""
    service = CHESEmailService(repo=mock_email_repo)
    service.send_email = AsyncMock(return_value=True)

    result = await service.send_direct_notification_email(
        notification_type, "proponent@example.com", dict(EOC_INFORMATION_CONTEXT)
    )

    assert result is True
    payload = service.send_email.await_args.args[0]
    assert payload["bcc"] == ["proponent@example.com"]
    assert payload["subject"] == EOC_INFORMATION_CONTEXT["subject"]
    assert "/initiative-agreements/2/designated-actions/9" in payload["body"]
    assert "evidence of completion item 3" in payload["body"]
    # Escaped, not rendered as markup.
    assert "Install &lt;equipment&gt;" in payload["body"]
    mock_email_repo.get_subscribed_user_emails.assert_not_called()


@pytest.mark.anyio
async def test_send_direct_notification_email_needs_an_address_and_ches(
    mock_email_repo, mock_environment_vars
):
    service = CHESEmailService(repo=mock_email_repo)
    service.send_email = AsyncMock(return_value=True)
    notification_type = (
        NotificationTypeEnum.BCEID__INITIATIVE_AGREEMENT__EOC_INFORMATION_REQUESTED
    )

    assert (
        await service.send_direct_notification_email(
            notification_type, "", dict(EOC_INFORMATION_CONTEXT)
        )
        is False
    )
    mock_environment_vars.ches_enabled = False
    assert (
        await service.send_direct_notification_email(
            notification_type, "proponent@example.com", dict(EOC_INFORMATION_CONTEXT)
        )
        is False
    )
    service.send_email.assert_not_awaited()


@pytest.mark.anyio
@pytest.mark.parametrize(
    "error", [requests.exceptions.Timeout("timed out"), requests.ConnectionError()]
)
async def test_send_email_reports_failure_when_ches_never_answers(
    mock_email_repo, mock_environment_vars, error
):
    """There is no response to log on a timeout. The send must still return
    False: raising would undo the change the email reports."""
    service = CHESEmailService(repo=mock_email_repo)
    service._get_ches_token = AsyncMock(return_value="token")

    with (
        patch("lcfs.web.api.email.services.requests.post", side_effect=error),
        patch("lcfs.web.api.email.services.logger") as logger,
    ):
        assert await service.send_email({"subject": "Test"}) is False

    assert "Response: none" in logger.error.call_args.args[0]


@pytest.mark.anyio
async def test_send_email_logs_the_response_when_ches_refuses(
    mock_email_repo, mock_environment_vars
):
    service = CHESEmailService(repo=mock_email_repo)
    service._get_ches_token = AsyncMock(return_value="token")
    response = MagicMock(text="mailbox unavailable")
    response.raise_for_status.side_effect = requests.HTTPError("422")

    with (
        patch("lcfs.web.api.email.services.requests.post", return_value=response),
        patch("lcfs.web.api.email.services.logger") as logger,
    ):
        assert await service.send_email({"subject": "Test"}) is False

    assert "mailbox unavailable" in logger.error.call_args.args[0]


@pytest.mark.anyio
async def test_send_role_notification_email_sends_one_email_to_all(
    mock_email_repo, mock_environment_vars
):
    service = CHESEmailService(repo=mock_email_repo)
    service.send_email = AsyncMock(return_value=True)
    context = {
        "subject": "Submission returned to the analyst for DA1-IA2",
        "action_label": "DA1-IA2",
        "action_name": "Equipment",
        "requirement_number": None,
        "link_path": "/initiative-agreements/2/designated-actions/1",
        "manage_settings": True,
    }

    sent = await service.send_role_notification_email(
        NotificationTypeEnum.IDIR_IA_ANALYST__INITIATIVE_AGREEMENT__SUBMISSION_RETURNED,
        ["one@example.com", None, "two@example.com"],
        context,
    )

    assert sent is True
    [payload] = service.send_email.await_args.args
    # Blind copies, so recipients do not see each other.
    assert payload["bcc"] == ["one@example.com", "two@example.com"]
    assert "example.com" not in str(payload["to"])
    assert "/notifications/configure" in payload["body"]
    assert "addressed to you" not in payload["body"]


@pytest.mark.anyio
async def test_send_role_notification_email_skips_when_nobody_wants_it(
    mock_email_repo, mock_environment_vars
):
    service = CHESEmailService(repo=mock_email_repo)
    service.send_email = AsyncMock()

    assert (
        await service.send_role_notification_email(
            NotificationTypeEnum.IDIR_IA_ANALYST__INITIATIVE_AGREEMENT__SUBMISSION_RETURNED,
            [],
            {},
        )
        is False
    )
    service.send_email.assert_not_awaited()
