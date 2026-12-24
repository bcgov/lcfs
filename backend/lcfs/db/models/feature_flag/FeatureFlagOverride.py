from sqlalchemy import Boolean, Column, Integer, String

from lcfs.db.base import BaseModel, Auditable


class FeatureFlagOverride(BaseModel, Auditable):
    __tablename__ = "feature_flag_override"
    __table_args__ = {
        "comment": (
            "Stores System Admin overrides of LCFS application feature flags "
            "for this environment. A flag with no row here keeps the value "
            "from the deployment configuration."
        )
    }

    feature_flag_override_id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(
        String(100),
        nullable=False,
        unique=True,
        comment="Feature flag key as used by the frontend, e.g. 'ciApplications'",
    )
    enabled = Column(
        Boolean,
        nullable=False,
        comment="Whether the feature is turned on in this environment",
    )
