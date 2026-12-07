import structlog
from sqlalchemy import text

logger = structlog.get_logger(__name__)

# Role ids fixed by the role seed migrations:
# 8 TRANSFER, 9 COMPLIANCE_REPORTING, 12 CI_APPLICANT, 13 IA_PROPONENT,
# 17 IA_SIGNER, 18 LCJFIP_APPLICANT, 19 LCJFIP_ADMINISTRATOR
TYPE_DEFAULT_ROLES = [
    ("fuel_supplier", 9),
    ("fuel_supplier", 8),
    ("exempted_supplier", 9),
    ("credit_trader", 8),
    ("aggregator", 8),
    ("fuel_producer", 12),
    ("initiative_agreement_holder", 13),
    ("lcjfip", 18),
]

# Organization type ids (see the organization_type migrations):
# 1 fuel_supplier, 3 fuel_producer, 5 initiative_agreement_holder,
# 6 credit_trader ("Credit transfer"), 7 lcjfip
#
# Test-site orgs 1-10 (dev + staging seeds; NOT the pytest seed), per #5614:
#   TFS1-TFS5   Fuel Supplier  - C&E team testing
#   TFS6-TFS8   SIU            - SIU team testing
#   TFS9-TFS10  Fuel Producer  - Engineering team testing
# The first entry is the primary type (organization.organization_type_id) and
# must match the "organization_type_id" in the dev/staging organization seeders.
TEST_SITE_ORG_TYPE_IDS = {
    1: [1, 6, 3, 5],  # supplier, credit transfer, producer, IA holder
    2: [1, 6],  # supplier, credit transfer
    3: [1],  # supplier
    4: [1],  # supplier
    5: [1, 6],  # supplier, credit transfer
    6: [5, 7],  # IA holder, LCJFIP
    7: [7],  # LCJFIP
    8: [1, 3, 5],  # supplier, producer, IA holder
    9: [1, 3],  # supplier, producer
    10: [3],  # producer
}


async def seed_test_site_org_types_and_roles(session):
    """
    Make the organization types and available roles of test-site orgs 1-10
    match TEST_SITE_ORG_TYPE_IDS exactly (also when re-seeding a database that
    already holds older assignments), then run the shared association seeding.
    Idempotent. Call after the organizations and users are seeded; it replaces
    the plain seed_org_type_and_available_role_associations call.
    """
    try:
        org_ids = ", ".join(str(i) for i in TEST_SITE_ORG_TYPE_IDS)
        pairs = ", ".join(
            f"({org_id}, {type_id})"
            for org_id, type_ids in TEST_SITE_ORG_TYPE_IDS.items()
            for type_id in type_ids
        )
        role_values = ", ".join(f"('{t}', {r})" for t, r in TYPE_DEFAULT_ROLES)

        delete_associations = (
            "DELETE FROM organization_type_association "
            f"WHERE organization_id IN ({org_ids});"
        )
        delete_available_roles = (
            "DELETE FROM organization_available_role "
            f"WHERE organization_id IN ({org_ids});"
        )
        insert_associations = (
            "INSERT INTO organization_type_association "
            "(organization_id, organization_type_id) "
            f"VALUES {pairs} ON CONFLICT DO NOTHING;"
        )
        insert_available_roles = (
            "INSERT INTO organization_available_role (organization_id, role_id) "
            "SELECT ota.organization_id, m.role_id "
            "FROM organization_type_association ota "
            "JOIN organization_type ot "
            "ON ot.organization_type_id = ota.organization_type_id "
            f"JOIN (VALUES {role_values}) AS m(org_type, role_id) "
            "ON m.org_type = ot.org_type "
            f"WHERE ota.organization_id IN ({org_ids}) "
            "ON CONFLICT DO NOTHING;"
        )
        for statement in (
            delete_associations,
            delete_available_roles,
            insert_associations,
            insert_available_roles,
        ):
            await session.execute(text(statement))

        # Adds the roles the seeded users already hold (and their parent
        # roles) on top of the type defaults above.
        await seed_org_type_and_available_role_associations(session)
    except Exception as e:
        logger.error(
            "Error occurred while seeding test-site organization types",
            error=str(e),
            exc_info=e,
        )
        raise


async def seed_org_type_and_available_role_associations(session):
    """
    Mirror the #4565 migration backfill for seeded organizations: give each
    organization its legacy single type as an association row, and derive
    available roles from per-type defaults plus the controllable roles its
    seeded users already hold. Idempotent — safe to re-run.
    """
    try:
        await session.execute(
            text(
                """
                INSERT INTO organization_type_association
                    (organization_id, organization_type_id)
                SELECT organization_id, organization_type_id
                FROM organization
                WHERE organization_type_id IS NOT NULL
                ON CONFLICT DO NOTHING;
                """
            )
        )

        values = ", ".join(f"('{t}', {r})" for t, r in TYPE_DEFAULT_ROLES)
        await session.execute(
            text(
                f"""
                INSERT INTO organization_available_role (organization_id, role_id)
                SELECT o.organization_id, m.role_id
                FROM organization o
                JOIN organization_type ot
                    ON ot.organization_type_id = o.organization_type_id
                JOIN (VALUES {values}) AS m(org_type, role_id)
                    ON m.org_type = ot.org_type
                ON CONFLICT DO NOTHING;
                """
            )
        )

        await session.execute(
            text(
                """
                INSERT INTO organization_available_role (organization_id, role_id)
                SELECT DISTINCT up.organization_id, ur.role_id
                FROM user_role ur
                JOIN user_profile up ON up.user_profile_id = ur.user_profile_id
                WHERE up.organization_id IS NOT NULL
                  AND ur.role_id IN (8, 9, 12, 13, 18)
                ON CONFLICT DO NOTHING;
                """
            )
        )

        # Dependent-role holders imply parent availability (see migrations):
        # IA Signer (17) -> IA Proponent (13), LCJFIP Administrator (19) ->
        # LCJFIP Applicant (18)
        await session.execute(
            text(
                """
                INSERT INTO organization_available_role (organization_id, role_id)
                SELECT DISTINCT up.organization_id, m.parent_role_id
                FROM user_role ur
                JOIN user_profile up ON up.user_profile_id = ur.user_profile_id
                JOIN (VALUES (17, 13), (19, 18)) AS m(role_id, parent_role_id)
                    ON m.role_id = ur.role_id
                WHERE up.organization_id IS NOT NULL
                ON CONFLICT DO NOTHING;
                """
            )
        )
    except Exception as e:
        logger.error(
            "Error occurred while seeding organization type/role associations",
            error=str(e),
            exc_info=e,
        )
        raise
