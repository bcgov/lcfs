import json
from typing import Any, Dict, List, Optional
from lcfs.db.models.notification import (
    NotificationChannelSubscription,
    NotificationMessage,
    ChannelEnum,
)
from lcfs.web.api.base import (
    calculate_total_pages,
    AudienceType,
    NotificationTypeEnum,
    PaginationRequestSchema,
    PaginationResponseSchema,
)
from lcfs.db.models.user.Role import RoleEnum
from lcfs.web.api.email.services import CHESEmailService
from lcfs.web.api.notification.schema import (
    NotificationRequestSchema,
    NotificationsSchema,
    SubscriptionSchema,
    NotificationMessageSchema,
)
from lcfs.web.exception.exceptions import DataNotFoundException
import structlog
from fastapi import BackgroundTasks, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from lcfs.db.base import get_current_user
from lcfs.db.dependencies import set_user_context
from lcfs.web.api.notification.repo import NotificationRepository
from lcfs.web.core.decorators import service_handler

logger = structlog.get_logger(__name__)


class NotificationService:

    def __init__(
        self,
        repo: NotificationRepository = Depends(NotificationRepository),
        email_service: CHESEmailService = Depends(CHESEmailService),
        # Injected per request. Only send_role_notification needs it, so code
        # that builds this service outside a request can leave it out.
        background_tasks: BackgroundTasks = None,
    ) -> None:
        self.repo = repo
        self.email_service = email_service
        self.background_tasks = background_tasks

    @service_handler
    async def get_notification_messages_by_user_id(
        self, user_id: int, is_read: Optional[bool] = None
    ):
        """
        Retrieve all notifications for a given user.
        Optionally filter by read status.
        """
        notification_models = await self.repo.get_notification_messages_by_user(
            user_profile_id=user_id, is_read=is_read
        )

        return [
            NotificationMessageSchema.model_validate(message)
            for message in notification_models
        ]

    @service_handler
    async def get_paginated_notification_messages(
        self, user_id: int, pagination: PaginationRequestSchema
    ) -> NotificationsSchema:
        """
        Retrieve all notifications for a given user with pagination, filtering and sorting.
        """
        notifications, total_count = (
            await self.repo.get_paginated_notification_messages(user_id, pagination)
        )
        return NotificationsSchema(
            pagination=PaginationResponseSchema(
                total=total_count,
                page=pagination.page,
                size=pagination.size,
                total_pages=calculate_total_pages(total_count, pagination.size),
            ),
            notifications=[
                NotificationMessageSchema.model_validate(notification)
                for notification in notifications
            ],
        )

    @service_handler
    async def update_notification_messages(
        self, user_id: int, payload: dict
    ) -> list[int]:
        """
        Marks notifications as read.

        If 'applyToAll' is True, do them all;
        otherwise, do just the ones passed in 'notification_ids'.
        """

        if payload.get("applyToAll"):
            return await self.repo.mark_all_notifications_as_read_for_user(user_id)
        else:
            notification_ids = payload.get("notification_ids", [])
            return await self.repo.mark_notifications_as_read(user_id, notification_ids)

    @service_handler
    async def delete_notification_messages(
        self, user_id: int, payload: dict
    ) -> list[int]:
        """
        Deletes notifications.

        If 'applyToAll' is True, do them all;
        otherwise, do just the ones passed in 'notification_ids'.
        """
        if payload.get("applyToAll"):
            return await self.repo.delete_all_notifications_for_user(user_id)
        else:
            notification_ids = payload.get("notification_ids", [])
            return await self.repo.delete_notification_messages(
                user_id, notification_ids
            )

    @service_handler
    async def get_notification_message_by_id(self, notification_id: int):
        """
        Retrieve a specific notification by ID.
        """
        notification = await self.repo.get_notification_message_by_id(notification_id)

        return NotificationMessageSchema.model_validate(notification)

    @service_handler
    async def count_unread_notifications_by_user_id(self, user_id: int):
        """
        Retrieve notification count by user id
        """
        return await self.repo.get_unread_notification_message_count_by_user_id(
            user_id=user_id
        )

    @service_handler
    async def mark_notification_as_read(self, notification_id: int):
        """
        Mark a specific notification as read.
        """
        notification = await self.repo.mark_notification_as_read(notification_id)
        if not notification:
            raise DataNotFoundException(
                f"Notification with ID {notification_id} not found."
            )
        return notification

    @service_handler
    async def create_notification_message(
        self, notification_data: NotificationMessageSchema
    ):
        """
        Create a new notification message.
        """
        notification = NotificationMessage(
            **notification_data.model_dump(exclude={"deleted"})
        )
        return await self.repo.create_notification_message(notification)

    @service_handler
    async def create_notification_messages_for_organization(
        self,
        notification_data: NotificationMessageSchema,
        organization_id: Optional[int],
    ) -> int:
        """
        Create the same in-app notification for every active user in the target scope.
        """
        user_profile_ids = await self.repo.get_active_user_profile_ids_by_organization(
            organization_id
        )
        if not user_profile_ids:
            return 0

        notifications = [
            NotificationMessage(
                **notification_data.model_dump(
                    exclude={"deleted", "related_user_profile_id"}
                ),
                related_user_profile_id=user_profile_id,
            )
            for user_profile_id in user_profile_ids
        ]
        await self.repo.create_notification_messages(notifications)
        return len(notifications)

    @service_handler
    async def update_notification(self, notification_data: NotificationMessageSchema):
        """
        Update an existing notification.
        """
        notification = NotificationMessage(
            **notification_data.model_dump(exclude={"deleted"})
        )
        return await self.repo.update_notification_message(notification)

    @service_handler
    async def delete_notification_message(self, notification_id: int):
        """
        Delete a notification.
        """
        # Fetch the notification to confirm it exists
        notification = await self.repo.get_notification_message_by_id(notification_id)

        if notification:
            await self.repo.delete_notification_message(notification_id)
            logger.info(f"Notification with ID {notification_id} has been deleted.")
        else:
            raise DataNotFoundException(f"Notification with ID {notification_id}.")

    @service_handler
    async def get_notification_type_id_by_name(self, name: str) -> int:
        notification_type = await self.repo.get_notification_type_by_name(name)
        if not notification_type:
            raise ValueError(f"Invalid notification type name: {name}")
        return notification_type

    @service_handler
    async def get_notification_channel_id_by_name(self, name: ChannelEnum) -> int:
        notification_channel = await self.repo.get_notification_channel_by_name(name)
        if not notification_channel:
            raise ValueError(f"Invalid notification channel name: {name}")
        return notification_channel

    @service_handler
    async def create_notification_channel_subscription(
        self, subscription_data: SubscriptionSchema, user_profile_id: int
    ):
        channel_enum_name = ChannelEnum(subscription_data.notification_channel_name)
        notification_channel_id = await self.get_notification_channel_id_by_name(
            channel_enum_name
        )
        notification_type_id = await self.get_notification_type_id_by_name(
            subscription_data.notification_type_name
        )

        subscription = NotificationChannelSubscription(
            user_profile_id=user_profile_id,
            notification_channel_id=notification_channel_id,
            notification_type_id=notification_type_id,
            is_enabled=subscription_data.is_enabled,
        )
        created_subscription = await self.repo.create_notification_channel_subscription(
            subscription
        )
        return SubscriptionSchema.model_validate(created_subscription)

    @service_handler
    async def get_notification_channel_subscriptions_by_user_id(self, user_id: int):
        """
        Retrieve all notification channel subscriptions for a user.
        """
        subscriptions = await self.repo.get_notification_channel_subscriptions_by_user(
            user_id
        )

        subscriptions_with_names = [
            {
                "notification_channel_subscription_id": subscription.notification_channel_subscription_id,
                "is_enabled": subscription.is_enabled,
                "notification_channel_name": subscription.notification_channel.channel_name.name,
                "notification_type_name": subscription.notification_type.name,
            }
            for subscription in subscriptions
        ]

        return subscriptions_with_names

    @service_handler
    async def get_notification_channel_subscription_by_id(
        self, notification_channel_subscription_id: int
    ):
        """
        Retrieve a specific notification channel subscription by ID.
        """
        return await self.repo.get_notification_channel_subscription_by_id(
            notification_channel_subscription_id
        )

    @service_handler
    async def delete_notification_channel_subscription(
        self, subscription_id: int, user_profile_id: int
    ):
        subscription = await self.repo.get_notification_channel_subscription_by_id(
            subscription_id
        )
        if not subscription or subscription.user_profile_id != user_profile_id:
            raise DataNotFoundException(
                "Subscription not found or you are not authorized to delete it."
            )

        await self.repo.delete_notification_channel_subscription(subscription_id)
        logger.info(f"Deleted notification channel subscription {subscription_id}.")

    def determine_audience_type(
        self, notification_type: NotificationTypeEnum
    ) -> AudienceType:
        """
        Determine the target audience type based on the notification type.
        Business logic for notification audience determination is centralized here.
        """
        if (
            notification_type
            == NotificationTypeEnum.BCEID__CREDIT_MARKET__CREDITS_LISTED_FOR_SALE
        ):
            # For credit market notifications, notify OTHER organizations (not the posting org)
            # Exclude government users for this notification type
            return AudienceType.OTHER_ORGANIZATIONS
        else:
            # For all other notifications, use the original logic (notify the specific org + government)
            return AudienceType.SAME_ORGANIZATION

    @service_handler
    async def send_notification(self, notification: NotificationRequestSchema):
        """
        Send subscribed notifications to users.
        """
        # Prepare context once, outside the loop
        notification.notification_context.update(
            {
                "organization_id": notification.notification_data.related_organization_id,
                "message": json.loads(notification.notification_data.message),
            }
        )

        # Extract receiving org ID, service and status
        to_org_id = None
        service_val = ""
        status_val = ""
        if notification.notification_data and notification.notification_data.message:
            try:
                msg = json.loads(notification.notification_data.message)
                to_org_id = msg.get("toOrganizationId")
                service_val = msg.get("service", "").lower()
                status_val = msg.get("status", "").lower()
            except (ValueError, TypeError):
                pass

        # Decide if this is a Transfer that is Recorded/Refused
        is_recorded_or_refused = service_val == "transfer" and status_val in [
            "recorded",
            "refused",
        ]

        for notification_type in notification.notification_types:
            # Determine audience type based on notification type
            audience_type = self.determine_audience_type(notification_type)

            in_app_subscribed_users = await self.repo.get_subscribed_users_by_channel(
                notification_type,
                ChannelEnum.IN_APP,
                notification.notification_data.related_organization_id,
                audience_type,
            )

            # Skip sending to Analysts if the org is not the receiving org and status is Recorded/Refused
            final_subscriptions = []
            for sub in in_app_subscribed_users:
                skip = False

                if is_recorded_or_refused and sub.user_profile:
                    # Check if user is Analyst
                    roles = [ur.role.name for ur in sub.user_profile.user_roles]
                    if RoleEnum.ANALYST in roles:
                        org_we_are_notifying = (
                            notification.notification_data.related_organization_id
                        )
                        if to_org_id and org_we_are_notifying != to_org_id:
                            skip = True

                if not skip:
                    final_subscriptions.append(sub)

            in_app_subscribed_users = final_subscriptions

            # Batch create in-app notifications
            in_app_notifications = [
                NotificationMessage(
                    **notification.notification_data.model_dump(
                        exclude_unset=True, exclude={"deleted"}
                    ),
                    notification_type_id=subscription.notification_type_id,
                    related_user_profile_id=subscription.user_profile_id,
                )
                for subscription in in_app_subscribed_users
            ]
            if in_app_notifications:
                await self.repo.create_notification_messages(in_app_notifications)

            # Send any email notifications
            await self.email_service.send_notification_email(
                notification_type,
                notification.notification_context,
                notification.notification_data.related_organization_id,
                audience_type,
            )

    @service_handler
    async def send_mention_notification(
        self,
        recipient_user_profile_id: int,
        recipient_email: Optional[str],
        notification_data: NotificationMessageSchema,
        email_context: Dict[str, Any],
    ) -> None:
        """
        Directly notify one user that they were @mentioned: always creates the
        in-app message and sends the email, regardless of the recipient's
        notification channel subscriptions.
        """
        notification_type_id = await self.get_notification_type_id_by_name(
            NotificationTypeEnum.IDIR_ANY__INTERNAL_COMMENT__MENTION.value
        )

        message = NotificationMessage(
            **notification_data.model_dump(exclude_unset=True, exclude={"deleted"}),
            notification_type_id=notification_type_id,
            related_user_profile_id=recipient_user_profile_id,
        )
        await self.repo.create_notification_messages([message])

        if recipient_email:
            await self.email_service.send_mention_notification_email(
                recipient_email, email_context
            )

    @service_handler
    async def send_direct_notification(
        self,
        notification_type: NotificationTypeEnum,
        recipient_user_profile_id: int,
        recipient_email: Optional[str],
        notification_data: NotificationMessageSchema,
        email_context: Dict[str, Any],
    ) -> None:
        """
        Notify one named user of a workflow step addressed to them, such as a
        request for more information on their submission (#5545). Like an
        @mention, it always creates the in-app message and sends the email,
        regardless of channel subscriptions: the step is theirs to act on.
        """
        notification_type_id = await self.get_notification_type_id_by_name(
            notification_type.value
        )

        message = NotificationMessage(
            **notification_data.model_dump(exclude_unset=True, exclude={"deleted"}),
            notification_type_id=notification_type_id,
            related_user_profile_id=recipient_user_profile_id,
        )
        await self.repo.create_notification_messages([message])

        if recipient_email:
            await self.email_service.send_direct_notification_email(
                notification_type, recipient_email, email_context
            )

    async def send_role_notification(
        self,
        notification_type: NotificationTypeEnum,
        notification_data: NotificationMessageSchema,
        email_context: Dict[str, Any],
        assigned_user_id: Optional[int] = None,
    ) -> None:
        """
        Notify the active holders of the role a notification type belongs to,
        on the channels each has on in their settings (#5782). With
        ``assigned_user_id``, only that user is told, even if they have opted
        out; everyone is told when they no longer hold the role.

        It reports a step taken in this request, so it is sent only once that
        step is saved. Background tasks run after the response, which goes out
        after the request's transaction has committed (see
        get_async_db_session). If the commit fails, they never run.
        """
        self.background_tasks.add_task(
            self._deliver_role_notification,
            notification_type,
            notification_data,
            email_context,
            assigned_user_id,
        )

    async def _deliver_role_notification(
        self,
        notification_type: NotificationTypeEnum,
        notification_data: NotificationMessageSchema,
        email_context: Dict[str, Any],
        assigned_user_id: Optional[int],
    ) -> None:
        """
        Send a role notification, in a session of its own: the request's is
        closed by now. The step it reports is already saved, so a failure is
        only logged.
        """
        try:
            # create_savepoint only matters in tests, where the session is bound
            # to a connection that is already in a transaction.
            async with AsyncSession(
                self.repo.db.bind,
                expire_on_commit=False,
                join_transaction_mode="create_savepoint",
            ) as session, session.begin():
                await set_user_context(session, get_current_user())
                repo = NotificationRepository(session)
                holders = await repo.get_role_notification_holders(notification_type)
                assigned = [
                    holder
                    for holder in holders
                    if holder.user_profile_id == assigned_user_id
                ]
                recipients = assigned or holders
                messages = [
                    NotificationMessage(
                        **notification_data.model_dump(
                            exclude_unset=True, exclude={"deleted"}
                        ),
                        notification_type_id=holder.notification_type_id,
                        related_user_profile_id=holder.user_profile_id,
                    )
                    for holder in recipients
                    if ChannelEnum.IN_APP in holder.channels
                ]
                if messages:
                    await repo.create_notification_messages(messages)
            await self.email_service.send_role_notification_email(
                notification_type,
                [
                    holder.email
                    for holder in recipients
                    if ChannelEnum.EMAIL in holder.channels
                ],
                {**email_context, "manage_settings": True},
            )
        except Exception:
            logger.exception(
                "Role notification failed",
                notification_type=notification_type.value,
            )

    @service_handler
    async def delete_subscriptions_for_user_role(
        self, user_profile_id: int, role_id: int
    ):
        """
        Deletes all notification subscriptions for a user with a given role.
        """
        await self.repo.delete_subscriptions_for_user_role(user_profile_id, role_id)

    @service_handler
    async def add_subscriptions_for_user_role(
        self, user_profile_id: int, role_id: int, is_enabled: bool = True
    ):
        """
        Adds subscriptions for a user based on their role.

        Args:
            user_profile_id: The user to create subscriptions for.
            role_id: The role whose notification types to subscribe to.
            is_enabled: Whether the subscriptions should be enabled by default.
        """
        await self.repo.add_subscriptions_for_user_role(
            user_profile_id, role_id, is_enabled=is_enabled
        )

    @service_handler
    async def add_subscriptions_for_notification_types(
        self,
        user_profile_id: int,
        notification_types: List[NotificationTypeEnum],
        is_enabled: bool = True,
    ):
        """
        Adds subscriptions for a user based on specific notification types.
        """
        await self.repo.add_subscriptions_for_notification_types(
            user_profile_id, notification_types, is_enabled=is_enabled
        )

    @service_handler
    async def remove_subscriptions_for_user(self, user_profile_id: int) -> None:
        """
        Removes all notification channel subscriptions for this user.
        """
        await self.repo.delete_subscriptions_for_user(user_profile_id)
