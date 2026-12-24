from lcfs.db.models.notification import (
    NotificationChannelSubscription,
    NotificationMessage,
    NotificationChannel,
    NotificationType,
    ChannelEnum,
)
from lcfs.db.models.organization import Organization
from lcfs.db.models.user.Role import Role, RoleEnum
from lcfs.db.models.user.UserRole import UserRole
from lcfs.web.api.base import (
    AudienceType,
    NotificationTypeEnum,
    PaginationRequestSchema,
    PaginatedQueryBuilder,
    apply_filter_conditions,
    get_field_for_filter,
    validate_pagination,
)
import structlog

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Set
from fastapi import Depends
from lcfs.db.dependencies import get_async_db_session
from lcfs.web.exception.exceptions import DataNotFoundException

from sqlalchemy import delete, or_, select, func, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload, joinedload, aliased

from lcfs.web.core.decorators import repo_handler
from sqlalchemy import and_

logger = structlog.get_logger(__name__)


@dataclass
class RoleNotificationHolder:
    """An active holder of a notification type's role, and the channels they
    have on for it."""

    notification_type_id: int
    user_profile_id: int
    email: Optional[str]
    channels: Set[ChannelEnum] = field(default_factory=set)


class NotificationRepository:
    def __init__(
        self, db: AsyncSession = Depends(get_async_db_session, scope="function")
    ):
        self.db = db

    @repo_handler
    async def create_notification_message(
        self, notification_message: NotificationMessage
    ) -> NotificationMessage:
        """
        Create a new notification message
        """
        self.db.add(notification_message)
        await self.db.flush()
        await self.db.refresh(
            notification_message,
            [
                "related_organization",
                "origin_user_profile_id",
                "related_user_profile_id",
                "notification_type",
            ],
        )
        # await self.db.refresh(notification_message)
        return notification_message

    @repo_handler
    async def create_notification_messages(
        self, notification_messages: List[NotificationMessage]
    ) -> None:
        """
        Create bulk notification messages
        """
        self.db.add_all(notification_messages)
        await self.db.flush()

    @repo_handler
    async def get_active_user_profile_ids_by_organization(
        self, organization_id: Optional[int]
    ) -> list[int]:
        """
        Return active user ids for a supplier organization or the government cohort.
        """
        from lcfs.db.models.user.UserProfile import UserProfile

        query = select(UserProfile.user_profile_id).where(
            UserProfile.is_active.is_(True)
        )

        if organization_id is None:
            query = query.where(UserProfile.organization_id.is_(None))
        else:
            query = query.where(UserProfile.organization_id == organization_id)

        result = await self.db.execute(query)
        return list(result.scalars().all())

    @repo_handler
    async def get_notification_messages_by_user(
        self, user_profile_id: int, is_read: Optional[bool] = None
    ) -> list[NotificationMessage]:
        """
        Retrieve all notification messages for a user
        """
        # Start building the query
        # Import locally to avoid circular import
        from lcfs.db.models.user.UserProfile import UserProfile
        from lcfs.db.models.user.UserRole import UserRole

        query = (
            select(NotificationMessage)
            .options(
                joinedload(NotificationMessage.related_organization),
                selectinload(NotificationMessage.origin_user_profile)
                .selectinload(UserProfile.user_roles)
                .joinedload(UserRole.role),
            )
            .where(NotificationMessage.related_user_profile_id == user_profile_id)
        )

        # Apply additional filter for `is_read` if provided
        if is_read is not None:
            query = query.where(NotificationMessage.is_read == is_read)

        # Execute the query and retrieve the results
        result = await self.db.execute(query)
        return result.unique().scalars().all()

    def _apply_notification_filters(
        self, pagination: PaginationRequestSchema, conditions: List
    ):
        # Import locally to avoid circular import
        from lcfs.db.models.user.UserProfile import UserProfile

        def _date_filter(filter_model):
            field = get_field_for_filter(NotificationMessage, "create_date")
            return apply_filter_conditions(
                field,
                filter_model.date_from,
                filter_model.type,
                filter_model.filter_type,
            )

        def _user_filter(filter_model):
            return NotificationMessage.origin_user_profile.has(
                UserProfile.first_name.like(f"%{filter_model.filter}%")
            )

        def _organization_filter(filter_model):
            return NotificationMessage.related_organization.has(
                Organization.name.like(f"%{filter_model.filter}%")
            )

        builder = PaginatedQueryBuilder(
            NotificationMessage,
            field_map={"transaction_id": "related_transaction_id"},
            custom_filters={
                "date": _date_filter,
                "user": _user_filter,
                "organization": _organization_filter,
            },
        )
        conditions.extend(builder.build_conditions(pagination.filters))
        return conditions

    @repo_handler
    async def get_paginated_notification_messages(
        self, user_id, pagination: PaginationRequestSchema
    ) -> tuple[Sequence[NotificationMessage], int]:
        """
        Queries notification messages from the database with optional filters. Supports pagination and sorting.

        Args:
            pagination (dict): Pagination and sorting parameters.

        Returns:
            List[NotificationSchema]: A list of notification messages matching the query.
        """
        # Import locally to avoid circular import
        from lcfs.db.models.user.UserProfile import UserProfile
        from lcfs.db.models.user.UserRole import UserRole

        conditions = [NotificationMessage.related_user_profile_id == user_id]
        pagination = validate_pagination(pagination)

        if pagination.filters:
            self._apply_notification_filters(pagination, conditions)

        offset = 0 if (pagination.page < 1) else (pagination.page - 1) * pagination.size
        limit = pagination.size

        # Create aliases for proper sorting
        org_alias = aliased(Organization)
        user_alias = aliased(UserProfile)

        # Start building the query
        query = (
            select(NotificationMessage)
            .options(
                joinedload(NotificationMessage.related_organization),
                selectinload(NotificationMessage.origin_user_profile)
                .selectinload(UserProfile.user_roles)
                .joinedload(UserRole.role),
            )
            .outerjoin(
                org_alias,
                NotificationMessage.related_organization_id
                == org_alias.organization_id,
            )
            .outerjoin(
                user_alias,
                NotificationMessage.origin_user_profile_id
                == user_alias.user_profile_id,
            )
            .where(and_(*conditions))
        )

        sort_builder = PaginatedQueryBuilder(
            NotificationMessage,
            field_map={"transaction_id": "related_transaction_id"},
            custom_sorts={
                "date": NotificationMessage.create_date,
                "user": user_alias.first_name,
                "organization": org_alias.name,
                "action": lambda order: None,  # not sortable
            },
        )
        query = sort_builder.apply_sorting(
            query, pagination.sort_orders, default_field="create_date"
        )

        # Execute the count query to get the total count
        count_query = query.with_only_columns(func.count()).order_by(None)
        total_count = (await self.db.execute(count_query)).scalar()

        # Execute the main query to retrieve all notification_messages
        result = await self.db.execute(query.offset(offset).limit(limit))
        notification_messages = result.unique().scalars().all()
        return notification_messages, total_count

    @repo_handler
    async def get_notification_message_by_id(
        self, notification_id: int
    ) -> Optional[NotificationMessage]:
        """
        Retrieve notification message by id
        """
        query = select(NotificationMessage).where(
            (NotificationMessage.notification_message_id == notification_id)
        )
        result = await self.db.execute(query)
        notification = result.scalar_one_or_none()

        if not notification:
            raise DataNotFoundException(
                f"notification id '{notification_id}' not found"
            )

        return notification

    @repo_handler
    async def get_unread_notification_message_count_by_user_id(
        self, user_id: int
    ) -> int:
        """
        Retrieve count of unread notification message by user id
        """
        query = select(func.count(NotificationMessage.notification_message_id)).where(
            NotificationMessage.related_user_profile_id == user_id,
            NotificationMessage.is_read.is_(False),
        )

        result = await self.db.execute(query)
        count = result.scalar_one()

        return count

    @repo_handler
    async def update_notification_message(self, notification) -> NotificationMessage:
        """
        Update a notification message
        """
        merged_notification = await self.db.merge(notification)
        await self.db.flush()

        return merged_notification

    @repo_handler
    async def delete_notification_message(self, notification_id: int):
        """
        Delete a notification_message by id
        """
        query = delete(NotificationMessage).where(
            NotificationMessage.notification_message_id == notification_id
        )
        await self.db.execute(query)
        await self.db.flush()

    @repo_handler
    async def delete_notification_messages(self, user_id, notification_ids: List[int]):
        """
        Delete a notification_message by id
        """
        stmt = (
            delete(NotificationMessage)
            .where(
                NotificationMessage.notification_message_id.in_(notification_ids),
                NotificationMessage.related_user_profile_id == user_id,
            )
            .returning(NotificationMessage.notification_message_id)
        )
        result = await self.db.execute(stmt)
        await self.db.flush()

        deleted_ids = result.scalars().all()
        return deleted_ids or []

    @repo_handler
    async def delete_all_notifications_for_user(self, user_id: int) -> list[int]:
        """
        Deletes ALL notifications for a user.
        Returns the IDs of the notifications that were deleted.
        """
        stmt = (
            delete(NotificationMessage)
            .where(NotificationMessage.related_user_profile_id == user_id)
            .returning(NotificationMessage.notification_message_id)
        )
        result = await self.db.execute(stmt)
        await self.db.flush()

        deleted_ids = result.scalars().all()
        return deleted_ids

    @repo_handler
    async def mark_notification_as_read(
        self, notification_id
    ) -> Optional[NotificationMessage]:
        """
        Mark a notification message as read
        """
        query = select(NotificationMessage).where(
            NotificationMessage.notification_message_id == notification_id
        )
        result = await self.db.execute(query)
        notification = result.scalar_one_or_none()

        if notification:
            notification.is_read = True
            await self.db.commit()
            await self.db.refresh(notification)

        return notification

    @repo_handler
    async def mark_notifications_as_read(
        self, user_id: int, notification_ids: List[int]
    ):
        """
        Mark notification messages as read for a user
        """
        if not notification_ids:
            return []

        stmt = (
            update(NotificationMessage)
            .where(
                and_(
                    NotificationMessage.notification_message_id.in_(notification_ids),
                    NotificationMessage.related_user_profile_id == user_id,
                )
            )
            .values(is_read=True)
        )
        await self.db.execute(stmt)
        await self.db.flush()

        return notification_ids

    @repo_handler
    async def mark_all_notifications_as_read_for_user(self, user_id: int) -> list[int]:
        """
        Marks ALL notifications as read for a user.
        Returns the IDs of the notifications that were updated.
        """
        stmt = (
            update(NotificationMessage)
            .where(NotificationMessage.related_user_profile_id == user_id)
            .values(is_read=True)
            .returning(NotificationMessage.notification_message_id)
        )
        result = await self.db.execute(stmt)
        await self.db.flush()

        updated_ids = result.scalars().all()
        return updated_ids

    @repo_handler
    async def create_notification_channel_subscription(
        self, notification_channel_subscription: NotificationChannelSubscription
    ) -> NotificationChannelSubscription:
        """
        Create a new notification channel subscription
        """
        self.db.add(notification_channel_subscription)
        await self.db.flush()
        await self.db.refresh(
            notification_channel_subscription,
            ["notification_type", "user_profile", "notification_channel"],
        )
        return notification_channel_subscription

    @repo_handler
    async def get_notification_channel_subscriptions_by_user(
        self, user_profile_id: int
    ) -> List[NotificationChannelSubscription]:
        """
        Retrieve channel subscriptions for a user, including channel name and notification type name.
        """
        query = (
            select(NotificationChannelSubscription)
            .options(
                selectinload(NotificationChannelSubscription.notification_channel),
                selectinload(NotificationChannelSubscription.notification_type),
            )
            .where(NotificationChannelSubscription.user_profile_id == user_profile_id)
        )
        result = await self.db.execute(query)
        subscriptions = result.scalars().all()

        return subscriptions

    @repo_handler
    async def get_notification_channel_subscription_by_id(
        self, notification_channel_subscription_id: int
    ) -> Optional[NotificationChannelSubscription]:
        """
        Retrieve a channel subscription by id
        """
        query = select(NotificationChannelSubscription).where(
            (
                NotificationChannelSubscription.notification_channel_subscription_id
                == notification_channel_subscription_id
            )
        )
        result = await self.db.execute(query)
        subscription = result.scalar_one()

        if not subscription:
            raise DataNotFoundException(
                f"Channel subscription with id '{notification_channel_subscription_id}'not found."
            )

        return subscription

    @repo_handler
    async def delete_notification_channel_subscription(
        self, notification_channel_subscription_id: int
    ):
        """
        Delete a channel subscription by id
        """
        query = delete(NotificationChannelSubscription).where(
            NotificationChannelSubscription.notification_channel_subscription_id
            == notification_channel_subscription_id
        )
        await self.db.execute(query)
        await self.db.flush()

    @repo_handler
    async def get_notification_type_by_name(self, name: str) -> Optional[int]:
        """
        Retrieve a NotificationType by its name
        """
        query = select(NotificationType.notification_type_id).where(
            NotificationType.name == name
        )
        result = await self.db.execute(query)
        x = result.scalars().first()
        return x

    @repo_handler
    async def get_notification_channel_by_name(
        self, name: ChannelEnum
    ) -> Optional[int]:
        """
        Retrieve a NotificationChannel by its name
        """
        query = select(NotificationChannel.notification_channel_id).where(
            NotificationChannel.channel_name == name.value
        )
        result = await self.db.execute(query)
        return result.scalars().first()

    @repo_handler
    async def get_subscribed_users_by_channel(
        self,
        notification_type: NotificationTypeEnum,
        channel: ChannelEnum,
        organization_id: int = None,
        audience_type: AudienceType = AudienceType.SAME_ORGANIZATION,
    ) -> List[int]:
        """
        Retrieve a list of user ids subscribed to a notification type
        """
        # Import locally to avoid circular import
        from lcfs.db.models.user.UserProfile import UserProfile

        query = (
            select(NotificationChannelSubscription)
            .options(
                selectinload(NotificationChannelSubscription.user_profile)
                .selectinload(UserProfile.user_roles)
                .joinedload(UserRole.role)
            )
            .join(
                NotificationType,
                NotificationType.notification_type_id
                == NotificationChannelSubscription.notification_type_id,
            )
            .join(
                NotificationChannel,
                NotificationChannel.notification_channel_id
                == NotificationChannelSubscription.notification_channel_id,
            )
            .join(
                UserProfile,
                UserProfile.user_profile_id
                == NotificationChannelSubscription.user_profile_id,
            )
            .filter(
                NotificationType.name == notification_type.value,
                NotificationChannelSubscription.is_enabled.is_(True),
                NotificationChannel.channel_name == channel.value,
            )
        )

        # Apply organization filtering based on audience type
        if organization_id is not None:
            if audience_type == AudienceType.OTHER_ORGANIZATIONS:
                # Notify all other organizations (exclude posting org + government)
                query = query.filter(
                    and_(
                        UserProfile.organization_id
                        != organization_id,  # Exclude posting org
                        UserProfile.organization_id.is_not(
                            None
                        ),  # Exclude government users
                    )
                )
            elif audience_type == AudienceType.GOVERNMENT_ONLY:
                # Notify only government users
                query = query.filter(UserProfile.organization_id.is_(None))
            elif audience_type == AudienceType.ALL_EXCEPT_POSTING_ORG:
                # Notify everyone except the posting organization
                query = query.filter(UserProfile.organization_id != organization_id)
            else:  # AudienceType.SAME_ORGANIZATION (default)
                # Notify the specific organization + government users
                query = query.filter(
                    or_(
                        UserProfile.organization_id == organization_id,
                        UserProfile.organization_id.is_(None),
                    )
                )
        result = await self.db.execute(query)
        return result.scalars().all()

    @repo_handler
    async def get_role_notification_holders(
        self, notification_type: NotificationTypeEnum
    ) -> List[RoleNotificationHolder]:
        """
        Every active government user holding the role the notification type
        belongs to, with the channels they have on for it. A holder who has
        opted out is included with no channels, so a caller can tell an
        opted-out user from one who no longer holds the role.
        """
        # Import locally to avoid circular import
        from lcfs.db.models.user.UserProfile import UserProfile

        result = await self.db.execute(
            select(
                NotificationType.notification_type_id,
                UserProfile.user_profile_id,
                UserProfile.email,
                NotificationChannel.channel_name,
            )
            .select_from(NotificationType)
            .join(UserRole, UserRole.role_id == NotificationType.role_id)
            .join(UserProfile, UserProfile.user_profile_id == UserRole.user_profile_id)
            .outerjoin(
                NotificationChannelSubscription,
                and_(
                    NotificationChannelSubscription.user_profile_id
                    == UserProfile.user_profile_id,
                    NotificationChannelSubscription.notification_type_id
                    == NotificationType.notification_type_id,
                    NotificationChannelSubscription.is_enabled.is_(True),
                ),
            )
            .outerjoin(
                NotificationChannel,
                and_(
                    NotificationChannel.notification_channel_id
                    == NotificationChannelSubscription.notification_channel_id,
                    NotificationChannel.enabled.is_(True),
                ),
            )
            .where(
                NotificationType.name == notification_type.value,
                UserProfile.is_active.is_(True),
                UserProfile.organization_id.is_(None),
            )
            .order_by(UserProfile.user_profile_id)
        )
        holders: Dict[int, RoleNotificationHolder] = {}
        for type_id, user_profile_id, email, channel in result.all():
            holder = holders.setdefault(
                user_profile_id,
                RoleNotificationHolder(type_id, user_profile_id, email),
            )
            if channel is not None:
                holder.channels.add(channel)
        return list(holders.values())

    @repo_handler
    async def delete_subscriptions_for_user_role(
        self, user_profile_id: int, role: RoleEnum
    ) -> None:
        """
        Deletes all subscriptions for a user based on the role provided.
        """
        # Get the role id
        role_obj_stmt = select(Role).where(Role.name == role)
        role_obj_result = await self.db.execute(role_obj_stmt)
        role_obj = role_obj_result.scalar_one_or_none()

        if not role_obj:
            # If the RoleEnum has no matching row in the DB, skip or raise an error
            logger.warning(
                f"Role '{role.value}' not found in the DB. No subscriptions deleted."
            )
            return

        # Find all notification type ids matching that role id
        subquery = select(NotificationType.notification_type_id).where(
            NotificationType.role_id == role_obj.role_id
        )

        # Delete all subscriptions for those notification type ids
        stmt = (
            delete(NotificationChannelSubscription)
            .where(NotificationChannelSubscription.user_profile_id == user_profile_id)
            .where(NotificationChannelSubscription.notification_type_id.in_(subquery))
        )

        await self.db.execute(stmt)
        await self.db.flush()

    @repo_handler
    async def add_subscriptions_for_user_role(
        self, user_profile_id: int, role: RoleEnum, is_enabled: bool = True
    ) -> None:
        """
        Adds subscriptions for a user based on the role provided.

        Args:
            user_profile_id: The user to create subscriptions for.
            role: The role whose notification types to subscribe to.
            is_enabled: Whether the subscriptions should be enabled by default.
        """
        # Get the role id
        role_obj_stmt = select(Role).where(Role.name == role)
        role_obj_result = await self.db.execute(role_obj_stmt)
        role_obj = role_obj_result.scalar_one_or_none()

        if not role_obj:
            logger.warning(
                f"Role '{role.value}' not found in the DB. Cannot add subscriptions."
            )
            return

        # Get all channels that are enabled & set to subscribe by default
        channels_stmt = select(NotificationChannel.notification_channel_id).where(
            NotificationChannel.enabled.is_(True),
            NotificationChannel.subscribe_by_default.is_(True),
        )
        channels_result = await self.db.execute(channels_stmt)
        channel_ids = channels_result.scalars().all()

        if not channel_ids:
            logger.info("No enabled notification channels found.")
            return

        # Get all notification types with that role_id
        notif_type_stmt = select(NotificationType).where(
            NotificationType.role_id == role_obj.role_id
        )
        types_result = await self.db.execute(notif_type_stmt)
        matching_types = types_result.scalars().all()

        if not matching_types:
            logger.info(f"No notification types found for role_id={role_obj.role_id}")
            return

        # For each matching notification_type & each channel, insert if missing
        for nt in matching_types:
            for ch_id in channel_ids:
                # Check if there's already a subscription for (user, type, channel)
                sub_exists_query = select(NotificationChannelSubscription).where(
                    NotificationChannelSubscription.user_profile_id == user_profile_id,
                    NotificationChannelSubscription.notification_type_id
                    == nt.notification_type_id,
                    NotificationChannelSubscription.notification_channel_id == ch_id,
                )
                existing_sub_result = await self.db.execute(sub_exists_query)
                existing_sub = existing_sub_result.scalar_one_or_none()

                if not existing_sub:
                    new_sub = NotificationChannelSubscription(
                        user_profile_id=user_profile_id,
                        notification_type_id=nt.notification_type_id,
                        notification_channel_id=ch_id,
                        is_enabled=is_enabled,
                    )
                    self.db.add(new_sub)

        await self.db.flush()

    @repo_handler
    async def add_subscriptions_for_notification_types(
        self,
        user_profile_id: int,
        notification_types: List[NotificationTypeEnum],
        is_enabled: bool = True,
    ) -> None:
        """
        Adds subscriptions for a user based on specific notification types.
        """
        if not notification_types:
            return

        type_names = [
            nt.value if isinstance(nt, NotificationTypeEnum) else str(nt)
            for nt in notification_types
        ]

        channels_stmt = select(NotificationChannel.notification_channel_id).where(
            NotificationChannel.enabled.is_(True),
            NotificationChannel.subscribe_by_default.is_(True),
        )
        channels_result = await self.db.execute(channels_stmt)
        channel_ids = channels_result.scalars().all()

        if not channel_ids:
            logger.info("No enabled notification channels found.")
            return

        notif_type_stmt = select(NotificationType).where(
            NotificationType.name.in_(type_names)
        )
        types_result = await self.db.execute(notif_type_stmt)
        matching_types = types_result.scalars().all()

        if not matching_types:
            logger.info("No notification types found for names=%s", type_names)
            return

        for nt in matching_types:
            for ch_id in channel_ids:
                sub_exists_query = select(NotificationChannelSubscription).where(
                    NotificationChannelSubscription.user_profile_id == user_profile_id,
                    NotificationChannelSubscription.notification_type_id
                    == nt.notification_type_id,
                    NotificationChannelSubscription.notification_channel_id == ch_id,
                )
                existing_sub_result = await self.db.execute(sub_exists_query)
                existing_sub = existing_sub_result.scalar_one_or_none()

                if not existing_sub:
                    new_sub = NotificationChannelSubscription(
                        user_profile_id=user_profile_id,
                        notification_type_id=nt.notification_type_id,
                        notification_channel_id=ch_id,
                        is_enabled=is_enabled,
                    )
                    self.db.add(new_sub)

        await self.db.flush()

    @repo_handler
    async def delete_subscriptions_for_user(self, user_profile_id: int):
        """
        Delete all NotificationChannelSubscription rows referencing the user.
        """
        await self.db.execute(
            delete(NotificationChannelSubscription).where(
                NotificationChannelSubscription.user_profile_id == user_profile_id
            )
        )
        await self.db.flush()
