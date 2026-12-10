from lcfs.web.api.fuel_code.schema import (
    AdditionalAttributeSchema,
    FuelCodeSchema,
)
from lcfs.web.api.ci_application.schema import PathwayInputSchema


def test_additional_attribute_schema_serializes_lookup_values():
    attribute = AdditionalAttributeSchema(
        additional_attribute_id=1,
        key="carbon_capture_and_storage",
        name="Carbon Capture and Storage (CCS)",
        active=True,
        display_order=1,
    )

    assert attribute.name == "Carbon Capture and Storage (CCS)"
    assert attribute.key == "carbon_capture_and_storage"


def test_fuel_code_schema_normalizes_association_links():
    class Attribute:
        additional_attribute_id = 1
        key = "carbon_capture_and_storage"
        name = "Carbon Capture and Storage (CCS)"
        active = True
        display_order = 1

    class Link:
        additional_attribute = Attribute()

    normalized = FuelCodeSchema.normalize_additional_attributes([Link()])

    assert normalized[0].additional_attribute_id == 1


def test_pathway_co_processed_defaults_to_no():
    assert (
        PathwayInputSchema.model_fields["co_processed"].default.value
        == "No"
    )
