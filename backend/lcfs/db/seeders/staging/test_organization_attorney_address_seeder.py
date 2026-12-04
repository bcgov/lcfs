import structlog
from sqlalchemy import select
from lcfs.db.models.organization.OrganizationAttorneyAddress import (
    OrganizationAttorneyAddress,
)

logger = structlog.get_logger(__name__)


async def seed_test_organization_attorney_addresses(session):
    """
    Seeds the organization attorney addresses into the database based on actual test data,
    if they do not already exist.

    Args:
        session: The database session for committing the new records.
    """

    organization_attorney_addresses_to_seed = [
        {
            "organization_attorney_address_id": 1,
            "name": "TFS1 Fuel Supplier",
            "street_address": "456 Blanshard St",
            "address_other": "Suite 101",
            "city": "Victoria",
            "province_state": "BC",
            "country": "Canada",
            "postalCode_zipCode": "V8X 1Y9",
        },
        {
            "organization_attorney_address_id": 2,
            "name": "TFS2 Fuel Supplier",
            "street_address": "781 112th Street",
            "address_other": "Floor 5, Unit B",
            "city": "Delta",
            "province_state": "BC",
            "country": "Canada",
            "postalCode_zipCode": "V4X 4Z7",
        },
        {
            "organization_attorney_address_id": 3,
            "name": "TFS3 Fuel Supplier",
            "street_address": "345 Radiant Road",
            "address_other": "",
            "city": "Kamloops",
            "province_state": "BC",
            "country": "Canada",
            "postalCode_zipCode": "V6M 2W8",
        },
        {
            "organization_attorney_address_id": 4,
            "name": "TFS4 Fuel Supplier",
            "street_address": "678 Hazle Boulevard",
            "address_other": "Unit 3A",
            "city": "Nanaimo",
            "province_state": "BC",
            "country": "Canada",
            "postalCode_zipCode": "S7K 5T1",
        },
        {
            "organization_attorney_address_id": 5,
            "name": "LCFS5",
            "street_address": "890 Nature Lane",
            "address_other": "Building 987",
            "city": "BioVista",
            "province_state": "BC",
            "country": "Canada",
            "postalCode_zipCode": "H1A 9B4",
        },
        {
            "organization_attorney_address_id": 6,
            "name": "LCFS6",
            "street_address": "1234 Volt Street",
            "address_other": "Floor 567",
            "city": "Electropolis",
            "province_state": "BC",
            "country": "Canada",
            "postalCode_zipCode": "V3S 8K6",
        },
        {
            "organization_attorney_address_id": 7,
            "name": "LCFS7",
            "street_address": "678 Combustion Road",
            "address_other": "",
            "city": "EnergySphere",
            "province_state": "BC",
            "country": "Canada",
            "postalCode_zipCode": "T2E 5G7",
        },
        {
            "organization_attorney_address_id": 8,
            "name": "TFS8 SIU",
            "street_address": "1011 Eco Drive",
            "address_other": "",
            "city": "Greenfield",
            "province_state": "BC",
            "country": "Canada",
            "postalCode_zipCode": "R1N 7L3",
        },
        {
            "organization_attorney_address_id": 9,
            "name": "TFS9 Fuel Producer",
            "street_address": "1122 Fusion Avenue",
            "address_other": "Suite 1213",
            "city": "Astrumtown",
            "province_state": "BC",
            "country": "Canada",
            "postalCode_zipCode": "M4L 3R9",
        },
        {
            "organization_attorney_address_id": 10,
            "name": "TFS10 Fuel Producer",
            "street_address": "1314 Power Lane",
            "address_other": "Unit 1415",
            "city": "Turbopolis",
            "province_state": "BC",
            "country": "Canada",
            "postalCode_zipCode": "T3E 4X8",
        },
    ]

    for organization_attorney_address_data in organization_attorney_addresses_to_seed:
        # Check if the organization attorney address already exists
        existing_attorney_address = await session.execute(
            select(OrganizationAttorneyAddress).where(
                OrganizationAttorneyAddress.organization_attorney_address_id
                == organization_attorney_address_data[
                    "organization_attorney_address_id"
                ]
            )
        )
        if existing_attorney_address.scalar():
            logger.info(
                f"Organization attorney address with ID {organization_attorney_address_data['organization_attorney_address_id']} already exists, skipping."
            )
            continue

        # Create and add the new organization attorney address
        organization_attorney_address = OrganizationAttorneyAddress(
            **organization_attorney_address_data
        )
        session.add(organization_attorney_address)

    await session.flush()
    logger.info(
        f"Seeded {len(organization_attorney_addresses_to_seed)} organization attorney addresses."
    )
