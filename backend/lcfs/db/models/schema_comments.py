from lcfs.db.base import Base


NULL_COMMENT_COLUMNS = frozenset(
    {
        ("additional_attribute", "create_date"),
        ("additional_attribute", "create_user"),
        ("additional_attribute", "display_order"),
        ("additional_attribute", "update_date"),
        ("additional_attribute", "update_user"),
        ("allocation_agreement", "action_type"),
        ("allocation_agreement", "group_uuid"),
        ("allocation_agreement", "version"),
        ("category_carbon_intensity", "create_user"),
        ("category_carbon_intensity", "effective_date"),
        ("category_carbon_intensity", "expiration_date"),
        ("category_carbon_intensity", "update_user"),
        ("comment_category", "create_date"),
        ("comment_category", "update_date"),
        ("da_eoc_information_request", "create_date"),
        ("da_eoc_information_request", "create_user"),
        ("da_eoc_information_request", "update_date"),
        ("da_eoc_information_request", "update_user"),
        ("da_eoc_submission", "create_date"),
        ("da_eoc_submission", "create_user"),
        ("da_eoc_submission", "update_date"),
        ("da_eoc_submission", "update_user"),
        ("da_eoc_submission_history", "create_date"),
        ("da_eoc_submission_history", "create_user"),
        ("da_eoc_submission_history", "update_date"),
        ("da_eoc_submission_history", "update_user"),
        ("default_carbon_intensity", "create_user"),
        ("default_carbon_intensity", "effective_date"),
        ("default_carbon_intensity", "expiration_date"),
        ("default_carbon_intensity", "update_user"),
        ("document_folder", "create_date"),
        ("document_folder", "create_user"),
        ("document_folder", "update_date"),
        ("document_folder", "update_user"),
        ("document_folder_item", "create_date"),
        ("document_folder_item", "create_user"),
        ("document_folder_item", "update_date"),
        ("document_folder_item", "update_user"),
        ("fuel_code_additional_attribute", "create_date"),
        ("fuel_code_additional_attribute", "create_user"),
        ("fuel_code_additional_attribute", "update_date"),
        ("fuel_code_additional_attribute", "update_user"),
        ("fuel_production_facility", "create_user"),
        ("fuel_production_facility", "create_date"),
        ("fuel_production_facility", "update_date"),
        ("fuel_production_facility", "update_user"),
        ("initiative_agreement_note_designated_action", "create_date"),
        ("initiative_agreement_note_designated_action", "update_date"),
        ("login_bg_image", "create_date"),
        ("login_bg_image", "create_user"),
        ("login_bg_image", "update_date"),
        ("login_bg_image", "update_user"),
        ("pathway_additional_attribute", "create_date"),
        ("pathway_additional_attribute", "create_user"),
        ("pathway_additional_attribute", "update_date"),
        ("pathway_additional_attribute", "update_user"),
        ("penalty_log_internal_comment", "create_date"),
        ("penalty_log_internal_comment", "update_date"),
        ("release_note_override", "create_date"),
        ("release_note_override", "create_user"),
        ("release_note_override", "update_date"),
        ("release_note_override", "update_user"),
    }
)

COMMENTED_COLUMNS = {
    (
        "Date and time (UTC) when the physical record was updated in the database."
    ): {
        ("aggregator_issuance", "update_date"),
        ("ci_application_internal_comment", "update_date"),
        ("ci_application_status", "update_date"),
        ("compliance_report_penalty_status_history", "update_date"),
        ("organization_early_issuance_by_year", "update_date"),
        ("organization_internal_comment", "update_date"),
        ("pathway_application_type", "update_date"),
    },
    "Date and time (UTC) when the record was created in the database.": {
        ("charging_equipment", "create_date"),
        ("charging_equipment_status", "create_date"),
        ("charging_site", "create_date"),
        ("charging_site_status", "create_date"),
    },
    "Date and time (UTC) when the record was updated in the database.": {
        ("charging_equipment", "update_date"),
        ("charging_equipment_status", "update_date"),
        ("charging_power_output", "update_date"),
        ("charging_site", "update_date"),
        ("charging_site_status", "update_date"),
    },
    "Display order for the status": {
        ("charging_equipment_status", "display_order"),
        ("charging_site_status", "display_order"),
    },
    "Date and time (UTC) when the physical record was created.": {
        ("ci_application", "create_date"),
        ("ci_application_history", "create_date"),
        ("pathway", "create_date"),
        ("pathway_fuel_code_type", "create_date"),
    },
    "The user who created this record.": {
        ("ci_application", "create_user"),
        ("ci_application_history", "create_user"),
        ("pathway", "create_user"),
        ("pathway_fuel_code_type", "create_user"),
    },
    "Date and time (UTC) when the physical record was updated.": {
        ("ci_application", "update_date"),
        ("ci_application_history", "update_date"),
        ("pathway", "update_date"),
        ("pathway_fuel_code_type", "update_date"),
    },
    "The user who last updated this record.": {
        ("ci_application", "update_user"),
        ("ci_application_history", "update_user"),
        ("pathway", "update_user"),
        ("pathway_fuel_code_type", "update_user"),
    },
    "Date and time the record was created": {
        ("forms", "create_date"),
        ("organization_link_keys", "create_date"),
    },
    "Date and time the record was last updated": {
        ("forms", "update_date"),
        ("organization_link_keys", "update_date"),
    },
    "Timestamp for when this record was first created.": {
        ("transfer_comment", "create_date"),
    },
    "Username or identifier of the user who created this record.": {
        ("transfer_comment", "create_user"),
    },
    "Timestamp for the most recent update to this record.": {
        ("transfer_comment", "update_date"),
    },
    "Username or identifier of the user who last updated this record.": {
        ("transfer_comment", "update_user"),
    },
}

TABLE_COMMENTS = {
    "additional_carbon_intensity": (
        "Additional carbon intensity attributable to the use of fuel. UCIs are "
        "added to the recorded carbon intensity of the fuel to account for "
        "additional carbon intensity attributed to the use of the fuel."
    ),
    "charging_equipment_intended_user_association": (
        "Association table linking charging equipment to their intended user "
        "types (MURB, Fleet, Public, Employee)"
    ),
    "default_carbon_intensity": None,
    "designated_action_document_association": (
        "Associates documents with designated actions; documents attach to a "
        "concrete action row and follow the group across change orders in queries."
    ),
    "designated_action_status": (
        "Lookup table for designated action workflow statuses"
    ),
    "energy_density": "Represents Energy Density data table",
    "energy_effectiveness_ratio": "Energy effectiveness ratio (EERs)",
    "forms": "Stores dynamic form definitions and configurations",
    "initiative_agreement": (
        "Initiative agreements (s.15 Low Carbon Fuels Act): parent record for "
        "designated actions and evidence tracking. Also holds legacy credit-award "
        "records until the transaction-flow cutover; see record_kind."
    ),
    "internal_comment_document_association": (
        "Associates internal comments with their attached documents."
    ),
    "penalty_log_internal_comment": None,
    "release_note_override": (
        "Stores System Admin edits layered on top of the auto-generated release "
        "notes for a given release version."
    ),
}


def align_schema_comments() -> None:
    for table_name, comment in TABLE_COMMENTS.items():
        Base.metadata.tables[table_name].comment = comment

    for table_name, column_name in NULL_COMMENT_COLUMNS:
        Base.metadata.tables[table_name].c[column_name].comment = None

    for comment, columns in COMMENTED_COLUMNS.items():
        for table_name, column_name in columns:
            Base.metadata.tables[table_name].c[column_name].comment = comment
