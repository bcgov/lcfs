"""Notices about DA/EOC submissions, and who receives them (#5782).

Each review step tells the people it is now waiting on, chosen by role and
by their own notification settings, in-app and by email. Granting or
removing a role updates those settings.
"""

from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest
from sqlalchemy import delete, event, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from lcfs.db.dependencies import get_async_db_session
from lcfs.db.models.notification.NotificationChannel import (
    ChannelEnum,
    NotificationChannel,
)
from lcfs.db.models.notification.NotificationChannelSubscription import (
    NotificationChannelSubscription,
)
from lcfs.db.models.notification.NotificationMessage import NotificationMessage
from lcfs.db.models.notification.NotificationType import NotificationType
from lcfs.db.models.user.Role import Role, RoleEnum
from lcfs.db.models.user.UserProfile import UserProfile
from lcfs.db.models.user.UserRole import UserRole
from lcfs.tests.initiative_agreement.test_designated_actions_api import (
    IDIR_IA_MANAGER,
    _seed_ia_analyst,
)
from lcfs.tests.initiative_agreement.test_eoc_information_request_api import _response
from lcfs.tests.initiative_agreement.test_submission_review import ReviewScenario
from lcfs.web.api.base import NotificationTypeEnum
from lcfs.web.api.email.services import CHESEmailService
from lcfs.web.api.notification.repo import NotificationRepository
from lcfs.web.api.notification.services import NotificationService
from lcfs.web.api.user.repo import UserRepository
from lcfs.web.api.user.schema import UserCreateSchema
from lcfs.web.api.user.services import SUBMISSION_NOTIFICATIONS_BY_ROLE, UserServices

EOC_SUBMITTED = "IDIR_ANALYST__INITIATIVE_AGREEMENT__EOC_SUBMITTED"
ANSWERED = "IDIR_ANALYST__INITIATIVE_AGREEMENT__EOC_INFORMATION_SUBMITTED"
ANSWERED_MANAGER = "IDIR_IA_MANAGER__INITIATIVE_AGREEMENT__EOC_INFORMATION_SUBMITTED"
RECOMMENDATION = "IDIR_IA_MANAGER__INITIATIVE_AGREEMENT__ANALYST_RECOMMENDATION"
TO_DIRECTOR = "IDIR_DIRECTOR__INITIATIVE_AGREEMENT__MANAGER_RECOMMENDATION"
RETURNED_ANALYST = "IDIR_IA_ANALYST__INITIATIVE_AGREEMENT__SUBMISSION_RETURNED"
RETURNED_MANAGER = "IDIR_IA_MANAGER__INITIATIVE_AGREEMENT__SUBMISSION_RETURNED"


class NoticeScenario(ReviewScenario):
    """A submitted DA/EOC with two people in each role, and the emails sent."""

    async def build(self, *, submit=True):
        await super().build(submit=False)
        self.analyst2 = await _seed_ia_analyst(self.db, "ia.analyst5782", "An", "Two")
        self.manager2 = await _seed_ia_analyst(
            self.db, "ia.manager5782", "Ma", "Two", RoleEnum.IA_MANAGER
        )
        self.director2 = await _seed_ia_analyst(
            self.db, "director5782", "Di", "Two", RoleEnum.DIRECTOR
        )
        self.seeded = {
            getattr(self, name).user_profile_id: name
            for name in (
                "analyst",
                "analyst2",
                "manager",
                "manager2",
                "director",
                "director2",
                "signer",
            )
        }
        self.emails = []
        if submit:
            await self.submit()
            await self.clear()
        return self

    async def submit(self):
        self.as_signer()
        submitted = await self.client.post(
            f"{self.eoc_url}/submit",
            json={"evidenceResponses": self.original, "declarationAccepted": True},
        )
        assert submitted.status_code == 200, submitted.text

    async def clear(self):
        await self.db.execute(delete(NotificationMessage))
        self.emails.clear()

    async def assign(self, person):
        self.action.assigned_analyst_id = person.user_profile_id if person else None
        await self.db.flush()

    async def opt_out(self, person, type_name, *channels):
        for channel in channels:
            await self.db.execute(
                delete(NotificationChannelSubscription).where(
                    NotificationChannelSubscription.user_profile_id
                    == person.user_profile_id,
                    NotificationChannelSubscription.notification_type_id
                    == select(NotificationType.notification_type_id)
                    .where(NotificationType.name == type_name)
                    .scalar_subquery(),
                    NotificationChannelSubscription.notification_channel_id
                    == select(NotificationChannel.notification_channel_id)
                    .where(NotificationChannel.channel_name == channel)
                    .scalar_subquery(),
                )
            )

    async def in_app(self):
        """Every in-app notice sent, as {type: [person, ...]}."""
        rows = await self.db.execute(
            select(NotificationType.name, NotificationMessage.related_user_profile_id)
            .join(
                NotificationType,
                NotificationType.notification_type_id
                == NotificationMessage.notification_type_id,
            )
            .order_by(NotificationMessage.notification_message_id)
        )
        sent = {}
        for type_name, user_id in rows.all():
            sent.setdefault(type_name, []).append(self.seeded.get(user_id, user_id))
        return {name: sorted(people, key=str) for name, people in sent.items()}

    def emailed(self):
        """Every email sent, as {type: [person, ...]}."""
        by_email = {
            f"{getattr(self, name).email}": name for name in self.seeded.values()
        }
        return {
            type_name: sorted(by_email.get(email, email) for email in emails)
            for type_name, emails, _ in self.emails
            if emails
        }


@pytest.fixture
async def notices(client, fastapi_app, set_mock_user, dbsession, monkeypatch):
    # The seeded users' own settings are not part of these tests.
    await dbsession.execute(text("UPDATE user_profile SET is_active = false"))
    scenario = NoticeScenario(client, fastapi_app, set_mock_user, dbsession)

    async def record(self, notification_type, emails, context):
        scenario.emails.append((notification_type.value, list(emails), context))
        return True

    monkeypatch.setattr(CHESEmailService, "send_role_notification_email", record)
    monkeypatch.setattr(
        CHESEmailService,
        "send_direct_notification_email",
        AsyncMock(side_effect=AssertionError("an ungated email was sent")),
    )
    await scenario.build()
    # _ensure_author_profile's signer is used only as an organization user.
    return scenario


# --- Each review step ---------------------------------------------------------


@pytest.mark.anyio
@pytest.mark.parametrize(
    "role,action,from_status,expected,subject",
    [
        (
            "analyst",
            "recommend",
            "Submitted",
            {RECOMMENDATION: ["manager", "manager2"]},
            "Submission recommended by the analyst for {label}",
        ),
        (
            "analyst",
            "not_recommend",
            "Submitted",
            {RECOMMENDATION: ["manager", "manager2"]},
            "Submission not recommended by the analyst for {label}",
        ),
        (
            "manager",
            "recommend_to_director",
            "Recommended by analyst",
            {TO_DIRECTOR: ["director", "director2"]},
            "Submission recommended by the manager for {label}",
        ),
        (
            "manager",
            "return_to_analyst",
            "Recommended by analyst",
            {RETURNED_ANALYST: ["analyst2"]},
            "Submission returned to the analyst for {label}",
        ),
        (
            "director",
            "return_to_manager",
            "Recommended by manager",
            {
                RETURNED_ANALYST: ["analyst2"],
                RETURNED_MANAGER: ["manager", "manager2"],
            },
            "Submission returned to the manager by the director for {label}",
        ),
        ("director", "approve", "Recommended by manager", {}, None),
        ("director", "reject", "Recommended by manager", {}, None),
    ],
)
async def test_each_step_tells_the_people_it_waits_on(
    notices, role, action, from_status, expected, subject
):
    s = notices
    await s.assign(s.analyst2)
    await s.make_reviewable()
    await s.set_status(from_status)

    response = await s.review(role, action)

    assert response.status_code == 200, response.text
    # Exactly these people: not the other analyst, and no organization user.
    assert await s.in_app() == expected
    assert s.emailed() == expected
    label = f"DA{s.action.action_number}-IA{s.agreement.initiative_agreement_id}"
    path = (
        f"/initiative-agreements/{s.agreement.initiative_agreement_id}"
        f"/designated-actions/{s.action.designated_action_id}"
    )
    for _, _, context in s.emails:
        assert context["subject"] == subject.format(label=label)
        assert context["link_path"] == path
        assert context["manage_settings"] is True
    for message in (await s.db.scalars(select(NotificationMessage))).all():
        assert path in message.message
        assert message.related_transaction_id == label
        assert message.origin_user_profile_id == s.people[role].user_profile_id


@pytest.mark.anyio
@pytest.mark.parametrize(
    "role,action,from_status",
    [
        ("manager", "return_to_analyst", "Recommended by analyst"),
        ("director", "return_to_manager", "Recommended by manager"),
    ],
)
async def test_a_return_tells_every_analyst_when_none_is_assigned(
    notices, role, action, from_status
):
    s = notices
    await s.set_status(from_status)

    assert (await s.review(role, action)).status_code == 200

    assert (await s.in_app())[RETURNED_ANALYST] == ["analyst", "analyst2"]
    assert s.emailed()[RETURNED_ANALYST] == ["analyst", "analyst2"]


@pytest.mark.anyio
async def test_a_refused_step_tells_nobody(notices):
    s = notices
    assert (await s.review("manager", "recommend")).status_code == 403
    assert (await s.review("manager", "recommend_to_director")).status_code == 409
    assert await s.in_app() == {}
    assert s.emails == []


# --- Recipients by role ---------------------------------------------------------


@pytest.mark.anyio
async def test_only_active_holders_of_the_role_are_told(notices):
    s = notices
    s.manager2.is_active = False
    # A setting left on by someone who does not hold the role.
    await NotificationRepository(s.db).add_subscriptions_for_notification_types(
        s.analyst2.user_profile_id,
        [NotificationTypeEnum[RECOMMENDATION]],
    )

    assert (await s.review("analyst", "not_recommend")).status_code == 200

    assert await s.in_app() == {RECOMMENDATION: ["manager"]}
    assert s.emailed() == {RECOMMENDATION: ["manager"]}


@pytest.mark.anyio
async def test_an_assigned_analyst_who_lost_the_role_is_replaced_by_the_others(
    notices,
):
    s = notices
    await s.assign(s.analyst2)
    await s.db.execute(
        delete(UserRole).where(UserRole.user_profile_id == s.analyst2.user_profile_id)
    )
    await s.set_status("Recommended by analyst")

    assert (await s.review("manager", "return_to_analyst")).status_code == 200

    assert await s.in_app() == {RETURNED_ANALYST: ["analyst"]}


# --- Opting out -----------------------------------------------------------------


STEPS_BY_TYPE = [
    ("analyst", "not_recommend", "Submitted", RECOMMENDATION, "manager"),
    (
        "manager",
        "recommend_to_director",
        "Recommended by analyst",
        TO_DIRECTOR,
        "director",
    ),
    (
        "manager",
        "return_to_analyst",
        "Recommended by analyst",
        RETURNED_ANALYST,
        "analyst",
    ),
    (
        "director",
        "return_to_manager",
        "Recommended by manager",
        RETURNED_ANALYST,
        "analyst",
    ),
    (
        "director",
        "return_to_manager",
        "Recommended by manager",
        RETURNED_MANAGER,
        "manager",
    ),
]


@pytest.mark.anyio
@pytest.mark.parametrize("channel", list(ChannelEnum))
@pytest.mark.parametrize("role,action,from_status,type_name,person", STEPS_BY_TYPE)
async def test_each_review_notice_can_be_turned_off_per_channel(
    notices, role, action, from_status, type_name, person, channel
):
    s = notices
    await s.opt_out(getattr(s, person), type_name, channel)
    await s.set_status(from_status)

    assert (await s.review(role, action)).status_code == 200

    both, other = [person, f"{person}2"], [f"{person}2"]
    in_app_off = channel is ChannelEnum.IN_APP
    assert (await s.in_app())[type_name] == (other if in_app_off else both)
    assert s.emailed()[type_name] == (both if in_app_off else other)


@pytest.mark.anyio
async def test_an_assigned_analyst_who_opted_out_is_not_replaced(notices):
    s = notices
    await s.assign(s.analyst2)
    await s.opt_out(s.analyst2, RETURNED_ANALYST, *ChannelEnum)
    await s.set_status("Recommended by analyst")

    assert (await s.review("manager", "return_to_analyst")).status_code == 200

    assert await s.in_app() == {}
    assert s.emailed() == {}


@pytest.mark.anyio
async def test_a_manager_turns_a_notice_off_through_the_settings_api(notices):
    s = notices
    s.as_analyst(s.manager, roles=IDIR_IA_MANAGER)
    url = str(s.app.url_path_for("get_notifications_channel_subscriptions_by_user_id"))
    save_url = str(s.app.url_path_for("save_subscription"))
    settings = [
        row
        for row in (await s.client.get(url)).json()
        if row["notificationTypeName"] == RECOMMENDATION
    ]
    assert {row["notificationChannelName"] for row in settings} == {"EMAIL", "IN_APP"}
    for row in settings:
        saved = await s.client.post(
            save_url,
            json={
                "notificationChannelSubscriptionId": row[
                    "notificationChannelSubscriptionId"
                ],
                "deleted": True,
            },
        )
        assert saved.status_code == 200, saved.text

    assert (await s.review("analyst", "not_recommend")).status_code == 200
    assert await s.in_app() == {RECOMMENDATION: ["manager2"]}
    assert s.emailed() == {RECOMMENDATION: ["manager2"]}

    # And back on.
    s.as_analyst(s.manager, roles=IDIR_IA_MANAGER)
    saved = await s.client.post(
        save_url,
        json={
            "notificationTypeName": RECOMMENDATION,
            "notificationChannelName": "IN_APP",
            "isEnabled": True,
        },
    )
    assert saved.status_code == 200, saved.text
    await s.clear()
    await s.set_status("Submitted")
    assert (await s.review("analyst", "not_recommend")).status_code == 200
    assert await s.in_app() == {RECOMMENDATION: ["manager", "manager2"]}


# --- The two notices that already existed -----------------------------------------


@pytest.mark.anyio
async def test_eoc_submitted_respects_the_settings(notices):
    s = notices
    await s.opt_out(s.analyst, EOC_SUBMITTED, ChannelEnum.EMAIL)
    await s.opt_out(s.analyst2, EOC_SUBMITTED, ChannelEnum.IN_APP)
    submission = await s.submission()
    await s.db.execute(
        text("DELETE FROM da_eoc_submission_history WHERE da_eoc_submission_id = :id"),
        {"id": submission.da_eoc_submission_id},
    )
    await s.db.delete(submission)
    await s.db.flush()

    await s.submit()

    assert await s.in_app() == {EOC_SUBMITTED: ["analyst"]}
    assert s.emailed() == {EOC_SUBMITTED: ["analyst2"]}


async def _answer(s, asker, roles):
    """The asker requests information on the first EOC; the signer answers."""
    s.as_analyst(asker, roles=roles)
    asked = await s.client.post(
        s.request_url(s.eoc1), json={"missingInformation": "<p>Invoices</p>"}
    )
    assert asked.status_code == 201, asked.text
    request_id = asked.json()["informationRequests"][0]["id"]
    with patch.object(NotificationService, "send_direct_notification", AsyncMock()):
        s.as_signer()
        answered = await s.client.post(
            f"{s.response_url(request_id)}/submit", json=_response("<p>Here</p>")
        )
    assert answered.status_code == 200, answered.text


@pytest.fixture
def quiet_proponent(monkeypatch):
    """The organization's own notice is unchanged and tested elsewhere."""
    monkeypatch.setattr(
        "lcfs.web.api.initiative_agreement.eoc_information_request."
        "EocInformationRequestService._notify_proponent",
        AsyncMock(),
    )


@pytest.mark.anyio
@pytest.mark.parametrize(
    "asker,roles,assigned,type_name,expected",
    [
        # The analyst who asked, when none is assigned.
        ("analyst", None, None, ANSWERED, ["analyst"]),
        # The assigned analyst, whoever asked.
        ("analyst", None, "analyst2", ANSWERED, ["analyst2"]),
        ("manager", IDIR_IA_MANAGER, "analyst2", ANSWERED, ["analyst2"]),
        # A manager who asked, under a setting of their own.
        ("manager", IDIR_IA_MANAGER, None, ANSWERED_MANAGER, ["manager"]),
    ],
)
@pytest.mark.parametrize("opted_out", [False, True])
async def test_information_submitted_respects_the_settings(
    notices, quiet_proponent, asker, roles, assigned, type_name, expected, opted_out
):
    s = notices
    if assigned:
        await s.assign(getattr(s, assigned))
    if opted_out:
        await s.opt_out(getattr(s, expected[0]), type_name, *ChannelEnum)

    await _answer(
        s, getattr(s, asker), roles or [RoleEnum.IA_ANALYST, RoleEnum.GOVERNMENT]
    )

    sent = {} if opted_out else {type_name: expected}
    assert await s.in_app() == sent
    assert s.emailed() == sent


# --- A failed notice never undoes the step ------------------------------------------


@pytest.mark.anyio
async def test_a_failed_in_app_notice_leaves_the_step_saved(notices, monkeypatch):
    s = notices

    async def broken(self, messages):
        # A real database error, which would abort the transaction.
        await self.db.execute(text("SELECT * FROM no_such_table"))

    monkeypatch.setattr(NotificationRepository, "create_notification_messages", broken)

    response = await s.review("analyst", "not_recommend")

    assert response.status_code == 200, response.text
    assert response.json()["submissionStatus"] == "Recommended by analyst"
    submission = await s.submission()
    await s.db.refresh(submission)
    assert submission.status == "Recommended by analyst"
    assert await s.in_app() == {}


@pytest.mark.anyio
async def test_a_failed_email_leaves_the_step_and_in_app_notice_saved(
    notices, monkeypatch
):
    s = notices
    monkeypatch.setattr(
        CHESEmailService,
        "send_role_notification_email",
        AsyncMock(side_effect=RuntimeError("CHES is down")),
    )

    assert (await s.review("analyst", "not_recommend")).status_code == 200

    submission = await s.submission()
    await s.db.refresh(submission)
    assert submission.status == "Recommended by analyst"
    assert await s.in_app() == {RECOMMENDATION: ["manager", "manager2"]}


# --- Notices wait for the save --------------------------------------------------------


class SaveFailed(Exception):
    pass


@pytest.fixture
async def real_save(notices, monkeypatch):
    """Run requests through the app's own session dependency, commit included,
    on the test's connection. ``fail`` makes the commit fail; ``saved`` records
    each commit alongside the emails sent."""
    s = notices
    connection = await s.db.connection()
    state = SimpleNamespace(fail=False, events=[])

    def new_session(_engine):
        session = AsyncSession(
            bind=connection, join_transaction_mode="create_savepoint"
        )

        def before_commit(sync_session):
            if state.fail and not sync_session.in_nested_transaction():
                raise SaveFailed()

        def after_commit(sync_session):
            if not sync_session.in_nested_transaction():
                state.events.append("saved")

        event.listen(session.sync_session, "before_commit", before_commit)
        event.listen(session.sync_session, "after_commit", after_commit)
        return session

    async def record(self, notification_type, emails, context):
        s.emails.append((notification_type.value, list(emails), context))
        state.events.append("emailed")
        return True

    monkeypatch.setattr(CHESEmailService, "send_role_notification_email", record)
    monkeypatch.setattr("lcfs.db.dependencies.AsyncSession", new_session)
    monkeypatch.delitem(s.app.dependency_overrides, get_async_db_session)
    return state


async def _saved_status(s):
    submission = await s.submission()
    await s.db.refresh(submission)
    return submission.status


@pytest.mark.anyio
async def test_a_failed_save_sends_no_notice(notices, real_save):
    s = notices
    await s.db.flush()
    real_save.fail = True

    with pytest.raises(SaveFailed):
        await s.review("analyst", "not_recommend")

    assert await _saved_status(s) == "Submitted"
    assert await s.in_app() == {}
    assert s.emails == []


@pytest.mark.anyio
async def test_a_notice_is_sent_after_the_save(notices, real_save):
    s = notices
    await s.db.flush()

    assert (await s.review("analyst", "not_recommend")).status_code == 200

    assert await _saved_status(s) == "Recommended by analyst"
    assert await s.in_app() == {RECOMMENDATION: ["manager", "manager2"]}
    assert real_save.events == ["saved", "emailed"]


# --- Role changes --------------------------------------------------------------------


def _user_service(db):
    notification_repo = NotificationRepository(db)
    return UserServices(
        request=SimpleNamespace(
            user=SimpleNamespace(
                user_profile_id=0,
                is_government=True,
                role_names=[
                    RoleEnum.GOVERNMENT,
                    RoleEnum.ADMINISTRATOR,
                    RoleEnum.SYSTEM_ADMIN,
                ],
            )
        ),
        repo=UserRepository(db),
        session=db,
        notification_service=NotificationService(repo=notification_repo),
    )


def _payload(*roles, is_active=True):
    return UserCreateSchema(
        title="Officer",
        keycloak_username="role.change5782",
        keycloak_email="role.change5782@gov.bc.ca",
        email="role.change5782@gov.bc.ca",
        first_name="Role",
        last_name="Change",
        is_active=is_active,
        # Lower case, as the user form sends them.
        roles=[role.value.lower() for role in (RoleEnum.GOVERNMENT, *roles)],
    )


async def _submission_settings(db, user_id):
    """The submission notices a user has on, as {(type, channel), ...}."""
    ours = [
        t.value for types in SUBMISSION_NOTIFICATIONS_BY_ROLE.values() for t in types
    ]
    rows = await db.execute(
        select(NotificationType.name, NotificationChannel.channel_name)
        .select_from(NotificationChannelSubscription)
        .join(NotificationType)
        .join(NotificationChannel)
        .where(
            NotificationChannelSubscription.user_profile_id == user_id,
            NotificationChannelSubscription.is_enabled.is_(True),
            NotificationType.name.in_(ours),
        )
    )
    return {tuple(row) for row in rows.all()}


def _all_on(role):
    return {
        (t.value, channel)
        for t in SUBMISSION_NOTIFICATIONS_BY_ROLE[role]
        for channel in ChannelEnum
    }


@pytest.fixture
def no_cache():
    with patch("lcfs.web.api.user.services.FastAPICache.clear", AsyncMock()):
        yield


@pytest.mark.anyio
async def test_settings_follow_role_changes(dbsession, no_cache):
    service = _user_service(dbsession)

    await service.create_user(_payload(RoleEnum.IA_ANALYST))
    user_id = await dbsession.scalar(
        select(UserProfile.user_profile_id).where(
            UserProfile.keycloak_username == "role.change5782"
        )
    )
    assert await _submission_settings(dbsession, user_id) == _all_on(
        RoleEnum.IA_ANALYST
    )

    # An opt-out survives an unrelated role being added.
    row = await dbsession.scalar(
        select(NotificationChannelSubscription)
        .join(NotificationType)
        .where(
            NotificationChannelSubscription.user_profile_id == user_id,
            NotificationType.name == EOC_SUBMITTED,
        )
        .limit(1)
    )
    await dbsession.delete(row)
    await dbsession.flush()
    await service.update_user(
        _payload(RoleEnum.IA_ANALYST, RoleEnum.ADMINISTRATOR), user_id
    )
    assert len(await _submission_settings(dbsession, user_id)) == (
        len(_all_on(RoleEnum.IA_ANALYST)) - 1
    )

    # Analyst to manager, to Director, to neither.
    for role in (RoleEnum.IA_MANAGER, RoleEnum.DIRECTOR):
        await service.update_user(_payload(role), user_id)
        assert await _submission_settings(dbsession, user_id) == _all_on(role)
    await service.update_user(_payload(RoleEnum.ADMINISTRATOR), user_id)
    assert await _submission_settings(dbsession, user_id) == set()

    # Off with the account, and back on with it.
    await service.update_user(_payload(RoleEnum.IA_MANAGER), user_id)
    await service.update_user(_payload(RoleEnum.IA_MANAGER, is_active=False), user_id)
    assert await _submission_settings(dbsession, user_id) == set()
    await service.update_user(_payload(RoleEnum.IA_MANAGER), user_id)
    assert await _submission_settings(dbsession, user_id) == _all_on(
        RoleEnum.IA_MANAGER
    )


@pytest.mark.anyio
async def test_every_default_notice_belongs_to_the_role_that_gets_it(dbsession):
    """A role's settings are added by name but removed by the type's role, so
    the two must agree."""
    owners = dict(
        (
            await dbsession.execute(
                select(NotificationType.name, Role.name).join(NotificationType.role)
            )
        ).all()
    )
    for role, types in SUBMISSION_NOTIFICATIONS_BY_ROLE.items():
        for notification_type in types:
            assert owners[notification_type.value] is role
