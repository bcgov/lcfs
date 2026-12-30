from lcfs.db.base import BaseModel, Auditable
from sqlalchemy import Column, Integer, Text, String, ForeignKey
from sqlalchemy.orm import relationship


class NotificationType(BaseModel, Auditable):
    __tablename__ = "notification_type"
    __table_args__ = {"comment": "Represents a Notification type"}

    # Columns
    notification_type_id = Column(
        Integer,
        primary_key=True,
        autoincrement=True,
    )
    name = Column(
        String(255), nullable=False, comment=None
    )
    description = Column(
        Text, nullable=True, comment=None
    )
    email_content = Column(
        Text,
        nullable=True,
    )
    role_id = Column(
        Integer,
        ForeignKey("role.role_id", ondelete="SET NULL"),
        comment="Foreign key to the role table representing the required role for this notification type.",
    )

    # Relationships
    subscriptions = relationship(
        "NotificationChannelSubscription", back_populates="notification_type"
    )
    role = relationship("Role", back_populates="notification_type_roles")
