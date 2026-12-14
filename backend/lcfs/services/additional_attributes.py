from typing import Any, Iterable, List

from fastapi import HTTPException, status

from lcfs.db.models.fuel.AdditionalAttribute import AdditionalAttribute


def resolve_additional_attributes(
    attribute_ids: Iterable[int],
    active_attributes: Iterable[AdditionalAttribute],
    error_detail: str = "Invalid additional attribute.",
) -> List[AdditionalAttribute]:
    """
    Map submitted additional attribute IDs to their active lookup rows, in
    submission order and without duplicates. Unknown or inactive IDs are
    rejected with a 400.
    """
    by_id = {
        attribute.additional_attribute_id: attribute for attribute in active_attributes
    }
    unique_ids = list(dict.fromkeys(attribute_ids))
    if any(attribute_id not in by_id for attribute_id in unique_ids):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=error_detail
        )
    return [by_id[attribute_id] for attribute_id in unique_ids]


def new_additional_attribute_link(link_model: Any, attribute: Any) -> Any:
    """
    Build an association row for ``attribute``. The lookup row is attached
    as well as its ID so the association can be serialized right after a
    flush without a lazy load (which fails in an async session).
    """
    link = link_model(additional_attribute_id=attribute.additional_attribute_id)
    link.additional_attribute = attribute
    return link


def selectable_additional_attributes(
    active_attributes: Iterable[AdditionalAttribute], links: Iterable[Any]
) -> List[AdditionalAttribute]:
    """
    Attributes an update may keep: the active ones plus any already linked to
    the record, so retiring an attribute doesn't block saving a record that
    still carries it.
    """
    linked = [
        link.additional_attribute
        for link in links or []
        if getattr(link, "additional_attribute", None) is not None
    ]
    return [*active_attributes, *linked]


def copy_additional_attribute_link(link_model: Any, link: Any) -> Any:
    """Copy an existing association row onto another owner."""
    attribute = getattr(link, "additional_attribute", None)
    if attribute is not None:
        return new_additional_attribute_link(link_model, attribute)
    return link_model(additional_attribute_id=link.additional_attribute_id)


def sync_additional_attribute_links(
    links: List[Any],
    attributes: List[AdditionalAttribute],
    link_model: Any,
) -> None:
    """
    Make an association collection match ``attributes``: keep rows that are
    still selected, add new ones and drop the rest. An empty list clears it.
    """
    existing_by_id = {link.additional_attribute_id: link for link in links}
    links[:] = [
        existing_by_id.get(attribute.additional_attribute_id)
        or new_additional_attribute_link(link_model, attribute)
        for attribute in attributes
    ]
