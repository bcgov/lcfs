from unittest.mock import patch

import pytest
from fastapi import HTTPException
from sqlalchemy import Column, ForeignKey, Integer, String, select
from sqlalchemy.orm import declarative_base, relationship

from lcfs.web.api import base
from lcfs.web.api.base import (
    FilterModel,
    PaginatedQueryBuilder,
    PaginationRequestSchema,
    SortOrder,
)

Base = declarative_base()


class Gadget(Base):
    __tablename__ = "gadgets"

    id = Column(Integer, primary_key=True)
    name = Column(String)
    secret_note = Column(String)
    owner_id = Column(Integer, ForeignKey("owners.id"))
    owner = relationship("Owner")

    @property
    def display_name(self):
        return self.name.upper()

    def describe(self):
        return self.name


class Owner(Base):
    __tablename__ = "owners"

    id = Column(Integer, primary_key=True)
    email = Column(String)


# Names a client could send that are not columns of Gadget.
NOT_COLUMNS = [
    "owner",  # relationship
    "display_name",  # Python property
    "describe",  # method
    "metadata",
    "registry",
    "__table__",
    "_sa_class_manager",
    "no_such_field",
    "",
]


def make_filter(field, value="x", type="equals", filter_type="text"):
    return FilterModel(field=field, filter=value, type=type, filter_type=filter_type)


def assert_unsupported(exc_info, field):
    assert exc_info.value.status_code == 400
    assert exc_info.value.detail == f"Unsupported filter field: {field}"


@pytest.mark.parametrize("field", NOT_COLUMNS)
def test_get_field_for_filter_rejects_non_columns_with_400(field):
    with pytest.raises(HTTPException) as exc_info:
        base.get_field_for_filter(Gadget, field)

    assert_unsupported(exc_info, field)


def test_get_field_for_filter_resolves_columns():
    assert base.get_field_for_filter(Gadget, "name") is Gadget.__table__.c.name


def test_get_field_for_filter_on_subquery_columns():
    columns = select(Gadget.id, Gadget.name).subquery().c

    assert base.get_field_for_filter(columns, "name") is columns.name
    with pytest.raises(HTTPException) as exc_info:
        base.get_field_for_filter(columns, "secret_note")
    assert_unsupported(exc_info, "secret_note")


@pytest.mark.parametrize("field", NOT_COLUMNS)
def test_builder_skips_filters_on_non_columns(field):
    builder = PaginatedQueryBuilder(Gadget)

    assert builder.build_conditions([make_filter(field)]) == []


@pytest.mark.parametrize("field", NOT_COLUMNS)
def test_builder_skips_sorts_on_non_columns(field):
    builder = PaginatedQueryBuilder(Gadget)

    query = builder.apply_sorting(
        select(Gadget), [SortOrder(field=field, direction="asc")]
    )

    assert "ORDER BY" not in str(query)


def test_builder_allowed_fields_skips_and_logs_hidden_column_filter():
    builder = PaginatedQueryBuilder(Gadget, allowed_fields={"name"})

    with patch.object(base, "logger") as logger:
        conditions = builder.build_conditions(
            [make_filter("name"), make_filter("secret_note")]
        )

    assert len(conditions) == 1
    assert "secret_note" not in str(conditions[0])
    logger.warning.assert_called_once_with(
        "Ignoring filter on unsupported field", field="secret_note"
    )


def test_builder_allowed_fields_skips_hidden_column_sort():
    builder = PaginatedQueryBuilder(Gadget, allowed_fields={"name"})

    query = builder.apply_sorting(
        select(Gadget),
        [
            SortOrder(field="secret_note", direction="asc"),
            SortOrder(field="name", direction="desc"),
        ],
    )

    order_by = str(query).split("ORDER BY")[1]
    assert "secret_note" not in order_by
    assert "gadgets.name DESC" in order_by


def test_builder_allowed_fields_also_gates_custom_and_default_filters():
    builder = PaginatedQueryBuilder(
        Gadget,
        allowed_fields={"name"},
        default_filter=lambda f: Gadget.secret_note == f.filter,
    )

    assert builder.build_conditions([make_filter("secret_note")]) == []


def test_drop_unsupported_filters_returns_a_copy_without_them():
    pagination = PaginationRequestSchema(
        page=1, size=10, filters=[make_filter("name"), make_filter("owner")]
    )

    with patch.object(base, "logger") as logger:
        kept = base.drop_unsupported_filters(pagination, {"name"})

    assert [f.field for f in kept.filters] == ["name"]
    # The caller's request is left untouched.
    assert [f.field for f in pagination.filters] == ["name", "owner"]
    logger.warning.assert_called_once_with(
        "Ignoring filter on unsupported field", field="owner"
    )


def test_drop_unsupported_filters_keeps_an_all_allowed_request_as_is():
    pagination = PaginationRequestSchema(page=1, size=10, filters=[make_filter("name")])

    assert base.drop_unsupported_filters(pagination, {"name"}) is pagination


def test_invalid_filter_type_is_a_400_not_a_500():
    with pytest.raises(HTTPException) as exc_info:
        base.apply_filter_conditions(Gadget.name, "x", "equals", "bogus")

    assert exc_info.value.status_code == 400
    assert exc_info.value.detail == "Invalid filter type: bogus"
