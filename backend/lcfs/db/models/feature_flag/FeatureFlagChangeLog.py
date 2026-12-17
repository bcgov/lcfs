from sqlalchemy import Boolean, Column, Index, Integer, String

from lcfs.db.base import BaseModel, Auditable


class FeatureFlagChangeLog(BaseModel, Auditable):
    __tablename__ = "feature_flag_change_log"
    __table_args__ = (
        Index(
            "ix_feature_flag_change_log_name_create_date",
            "name",
            "create_date",
        ),
        {
            "comment": (
                "One row per System Admin change to a feature flag: who "
                "changed it, when, and to what. Read by the flag's history "
                "on the admin page."
            )
        },
    )

    feature_flag_change_log_id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(
        String(100),
        nullable=False,
        comment="Feature flag key as used by the frontend, e.g. 'ciApplications'",
    )
    enabled = Column(
        Boolean,
        nullable=True,
        comment=(
            "The value the flag was set to; NULL when it was reset to the "
            "deployment default"
        ),
    )
