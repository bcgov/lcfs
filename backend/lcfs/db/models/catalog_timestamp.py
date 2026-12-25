from sqlalchemy import TIMESTAMP, cast, type_coerce
from sqlalchemy.types import TypeDecorator


class CatalogTimestamp(TypeDecorator):
    """Reflect a timezone-naive catalog column with legacy bind semantics."""

    impl = TIMESTAMP
    cache_ok = True

    def __init__(self):
        super().__init__(timezone=False)

    def bind_expression(self, bindvalue):
        bind_type = TIMESTAMP(timezone=True)
        return cast(type_coerce(bindvalue, bind_type), bind_type)
