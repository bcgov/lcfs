import structlog
from sqlalchemy import select
from lcfs.db.models.organization.Organization import Organization

logger = structlog.get_logger(__name__)


async def seed_test_organizations(session):
    """
    Seeds the organizations into the database with comprehensive test data,
    if they do not already exist.

    Args:
        session: The database session for committing the new records.
    """

    # Define the organizations to seed based on actual test database
    organizations_to_seed = [
        {
            "organization_id": 1,
            "name": "TFS1 Fuel Supplier",
            "operating_name": "TFS1 Fuel Supplier",
            "email": "tfrs@gov.bc.ca",
            "phone": "604-567-8976",
            "edrms_record": "12345",
            "organization_status_id": 2,
            "organization_type_id": 1,
            "organization_address_id": 1,
            "organization_attorney_address_id": 1,
        },
        {
            "organization_id": 2,
            "name": "TFS2 Fuel Supplier",
            "operating_name": "TFS2 Fuel Supplier",
            "email": "tfrs@gov.bc.ca",
            "phone": "778-896-1198",
            "edrms_record": "897657",
            "organization_status_id": 2,
            "organization_type_id": 1,
            "organization_address_id": 2,
            "organization_attorney_address_id": 2,
        },
        {
            "organization_id": 3,
            "name": "TFS3 Fuel Supplier",
            "operating_name": "TFS3 Fuel Supplier",
            "email": "tfrs@gov.bc.ca",
            "phone": "250-765-9901",
            "edrms_record": "87651",
            "organization_status_id": 2,
            "organization_type_id": 1,
            "organization_address_id": 3,
            "organization_attorney_address_id": 3,
        },
        {
            "organization_id": 4,
            "name": "TFS4 Fuel Supplier",
            "operating_name": "TFS4 Fuel Supplier",
            "email": "tfrs@gov.bc.ca",
            "phone": "250-555-1122",
            "edrms_record": "14537",
            "organization_status_id": 2,
            "organization_type_id": 1,
            "organization_address_id": 4,
            "organization_attorney_address_id": 4,
        },
        {
            "organization_id": 5,
            "name": "TFS5 Fuel Supplier",
            "operating_name": "TFS5 Fuel Supplier",
            "email": "tfrs@gov.bc.ca",
            "phone": "000-555-1313",
            "edrms_record": "12345",
            "organization_status_id": 2,
            "organization_type_id": 1,
            "organization_address_id": 5,
            "organization_attorney_address_id": 5,
        },
        {
            "organization_id": 6,
            "name": "TFS6 SIU",
            "operating_name": "TFS6 SIU",
            "email": "tfrs@gov.bc.ca",
            "phone": "000-555-1414",
            "edrms_record": "12345",
            "organization_status_id": 2,
            "organization_type_id": 5,
            "organization_address_id": 6,
            "organization_attorney_address_id": 6,
        },
        {
            "organization_id": 7,
            "name": "TFS7 SIU",
            "operating_name": "TFS7 SIU",
            "email": "tfrs@gov.bc.ca",
            "phone": "000-555-1515",
            "edrms_record": "12345",
            "organization_status_id": 2,
            "organization_type_id": 7,
            "organization_address_id": 7,
            "organization_attorney_address_id": 7,
        },
        {
            "organization_id": 8,
            "name": "TFS8 SIU",
            "operating_name": "TFS8 SIU",
            "email": "tfrs@gov.bc.ca",
            "phone": "000-555-1616",
            "edrms_record": "12345",
            "organization_status_id": 2,
            "organization_type_id": 1,
            "organization_address_id": 8,
            "organization_attorney_address_id": 8,
        },
        {
            "organization_id": 9,
            "name": "TFS9 Fuel Producer",
            "operating_name": "TFS9 Fuel Producer",
            "email": "tfrs@gov.bc.ca",
            "phone": "000-555-1717",
            "edrms_record": "12345",
            "organization_status_id": 2,
            "organization_type_id": 1,
            "organization_address_id": 9,
            "organization_attorney_address_id": 9,
        },
        {
            "organization_id": 10,
            "name": "TFS10 Fuel Producer",
            "operating_name": "TFS10 Fuel Producer",
            "email": "tfrs@gov.bc.ca",
            "phone": "000-555-1818",
            "edrms_record": "12345",
            "organization_status_id": 2,
            "organization_type_id": 3,
            "organization_address_id": 10,
            "organization_attorney_address_id": 10,
        },
    ]

    for organization_data in organizations_to_seed:
        # Check if the organization already exists
        existing_organization = await session.execute(
            select(Organization).where(
                Organization.organization_id == organization_data["organization_id"]
            )
        )
        organization = existing_organization.scalar()
        if organization:
            # Keep names/types of already-seeded orgs in sync with the seed data.
            organization.name = organization_data["name"]
            organization.operating_name = organization_data["operating_name"]
            organization.organization_type_id = organization_data[
                "organization_type_id"
            ]
            continue

        # Create and add the new organization
        organization = Organization(**organization_data)
        session.add(organization)

    await session.flush()
    logger.info(f"Seeded {len(organizations_to_seed)} organizations.")
