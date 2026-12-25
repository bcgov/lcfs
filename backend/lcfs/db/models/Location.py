from sqlalchemy import Column, Integer, Numeric, String, UniqueConstraint

from lcfs.db.base import Base


class Location(Base):
    __tablename__ = "location"
    __table_args__ = (
        UniqueConstraint(
            "city",
            "province_state",
            "country",
            name="uniq_location",
        ),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    city = Column(String(1000), nullable=True)
    province_state = Column(String(1000), nullable=True)
    country = Column(String(1000), nullable=True)
    latitude = Column(Numeric(10, 6), nullable=True)
    longitude = Column(Numeric(10, 6), nullable=True)
