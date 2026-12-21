from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import List, Dict, Any, Union, Optional, Sequence

from lcfs.db.models.compliance import (
    AllocationAgreement,
    ComplianceReport,
    FuelExport,
    FuelSupply,
    OtherUses,
)
import structlog
from fastapi import Depends, HTTPException
from fastapi.exceptions import RequestValidationError
from sqlalchemy import (
    BigInteger,
    and_,
    case,
    exists,
    literal,
    or_,
    select,
    func,
    cast,
    Integer,
    String,
    update,
    distinct,
    desc,
    asc,
    union_all,
)
from sqlalchemy.sql.functions import coalesce
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload, contains_eager, selectinload

from lcfs.db.dependencies import get_async_db_session
from lcfs.db.models.compliance.CompliancePeriod import CompliancePeriod
from lcfs.db.models.compliance.ComplianceReportStatus import (
    ComplianceReportStatus,
    ComplianceReportStatusEnum,
)
from lcfs.db.models.ci_application import (
    CIApplication,
    CIApplicationFuelCodeAssociation,
    CIApplicationStatus,
)
from lcfs.db.models.fuel import (
    CategoryCarbonIntensity,
    DefaultCarbonIntensity,
    FuelCodeHistory,
)
from lcfs.db.models.fuel.AdditionalCarbonIntensity import AdditionalCarbonIntensity
from lcfs.db.models.fuel.EnergyDensity import EnergyDensity
from lcfs.db.models.fuel.EndUseType import EndUseType
from lcfs.db.models.fuel.EnergyEffectivenessRatio import EnergyEffectivenessRatio
from lcfs.db.models.fuel.ExpectedUseType import ExpectedUseType
from lcfs.db.models.fuel.FeedstockFuelTransportMode import FeedstockFuelTransportMode
from lcfs.db.models.fuel.FinishedFuelTransportMode import FinishedFuelTransportMode
from lcfs.db.models.fuel.FuelCategory import FuelCategory
from lcfs.db.models.fuel.FuelCode import FuelCode
from lcfs.db.models.fuel.FuelProductionFacility import FuelProductionFacility
from lcfs.db.models.fuel.FuelCodePrefix import FuelCodePrefix
from lcfs.db.models.fuel.FuelCodeStatus import FuelCodeStatus, FuelCodeStatusEnum
from lcfs.db.models.fuel.FuelInstance import FuelInstance
from lcfs.db.models.fuel.FuelType import FuelType
from lcfs.db.models.fuel.ProvisionOfTheAct import ProvisionOfTheAct
from lcfs.db.models.fuel.TargetCarbonIntensity import TargetCarbonIntensity
from lcfs.db.models.fuel.TransportMode import TransportMode
from lcfs.db.models.fuel.UnitOfMeasure import UnitOfMeasure
from lcfs.db.models.fuel.FuelCodeListView import FuelCodeListView
from lcfs.db.models.fuel.AdditionalAttribute import AdditionalAttribute
from lcfs.db.models.organization.Organization import Organization
from lcfs.web.api.base import (
    PaginationRequestSchema,
    get_field_for_filter,
    apply_filter_conditions,
    log_unsupported_filter,
    PaginatedQueryBuilder,
    resolve_column,
)
from lcfs.web.api.fuel_code.schema import (
    FuelCodeCloneSchema,
    FuelCodeSchema,
    FuelCodeBaseSchema,
)
from lcfs.web.core.decorators import repo_handler
from lcfs.utils.constants import LCFS_Constants
from lcfs.web.utils.schema_validators import MAX_FUEL_SUFFIX_MAIN_DIGITS

logger = structlog.get_logger(__name__)
MAX_FUEL_CODE_MAIN_NUMBER = 10**MAX_FUEL_SUFFIX_MAIN_DIGITS - 1


@dataclass
class CarbonIntensityResult:
    effective_carbon_intensity: float
    target_ci: float | None
    eer: float
    energy_density: float | None
    uci: float | None
    unrecognized: bool = False

    def reported_energy_density(self, sent: float | None) -> float | None:
        """The energy density a schedule row is calculated with.

        The standard value for the fuel type and year wins. A value sent with
        the row is used only for an unrecognized ("Other") fuel, which has no
        standard value; validation bounds it before it gets here.
        """
        if self.energy_density is not None:
            return self.energy_density
        return sent if self.unrecognized else None


def fuel_code_validation_error(problem: str) -> RequestValidationError:
    """The 422 a schedule save gets for a fuel code it may not use."""
    return RequestValidationError(
        [{"loc": ("fuelCode",), "msg": problem, "type": "value_error"}]
    )


def _row_mapping(row: Any) -> dict[str, Any]:
    return {key: value for key, value in row._mapping.items() if key != "_wf_total"}


def _numeric_fuel_suffix_sort_fields(fuel_suffix):
    """Return the main number and iteration as integer sort expressions."""
    return [
        cast(func.split_part(fuel_suffix, ".", 1), BigInteger),
        cast(func.split_part(fuel_suffix, ".", 2), Integer),
    ]


def _format_main_fuel_suffix(
    main_number: int, prefix: str, return_none_if_exhausted: bool = False
) -> Optional[str]:
    if main_number > MAX_FUEL_CODE_MAIN_NUMBER:
        if return_none_if_exhausted:
            return None
        raise HTTPException(
            status_code=409,
            detail=(
                f"No further {prefix} fuel code numbers fit the supported "
                "fuel suffix length."
            ),
        )
    return f"{main_number:03d}.0"


class FuelCodeRepository:
    def __init__(
        self, db: AsyncSession = Depends(get_async_db_session, scope="function")
    ):
        self.db = db

    def get_fuel_code_bulletin_pagination_params(
        self, pagination: PaginationRequestSchema, *, include_internal: bool = False
    ) -> tuple[list, list]:
        conditions = []
        filter_field_map = {
            "fuel_code": func.concat(
                FuelCodeListView.prefix, cast(FuelCodeListView.fuel_suffix, String)
            ),
            "fuel": FuelCodeListView.fuel_type,
            "company": FuelCodeListView.company,
            "carbon_intensity": FuelCodeListView.carbon_intensity,
            "effective_date": FuelCodeListView.effective_date,
            "expiry_date": FuelCodeListView.expiration_date,
        }

        for filter in pagination.filters:
            filter_value = filter.filter

            if filter.filter_type == "set":
                filter_value = filter.values or []
            elif filter.filter_type == "date":
                if filter.type == "inRange":
                    filter_value = [filter.date_from, filter.date_to]
                else:
                    filter_value = filter.date_from

            filter_option = filter.type
            filter_type = filter.filter_type
            if not include_internal and filter.field not in filter_field_map:
                raise HTTPException(
                    status_code=400, detail="Unsupported public bulletin filter"
                )
            if filter.field in filter_field_map:
                field = filter_field_map[filter.field]
            else:
                field = resolve_column(FuelCodeListView, filter.field)
                if field is None:
                    log_unsupported_filter(filter.field)
                    continue
            conditions.append(
                apply_filter_conditions(field, filter_value, filter_option, filter_type)
            )

        return conditions, pagination.sort_orders or []

    @repo_handler
    async def get_fuel_code_bulletin_rows(
        self,
        compliance_period_start: date,
        bulletin_type: str,
        offset: int = 0,
        limit: Optional[int] = None,
        conditions: Optional[list] = None,
        sort_orders: Optional[list] = None,
        include_internal: bool = False,
    ):
        """
        Returns paginated approved fuel code bulletin rows.

        bulletin_type: 'current' or 'archived'
        Current:
          - Approved fuel codes
          - Not expired before the current reporting year, including future-effective codes

        Archived:
          - Approved fuel codes expired before the current reporting year
        """
        columns = [
            func.concat(FuelCodeListView.prefix, FuelCodeListView.fuel_suffix).label(
                "fuel_code"
            ),
            FuelCodeListView.fuel_type.label("fuel"),
            FuelCodeListView.company,
            FuelCodeListView.carbon_intensity,
            FuelCodeListView.effective_date,
            FuelCodeListView.expiration_date.label("expiry_date"),
        ]
        if include_internal:
            columns.extend(
                [
                    FuelCodeListView.fuel_code_id,
                    FuelCodeListView.prefix,
                    FuelCodeListView.fuel_suffix,
                    FuelCodeListView.status,
                    FuelCodeListView.edrms,
                    FuelCodeListView.contact_name,
                    FuelCodeListView.contact_email,
                    FuelCodeListView.application_date,
                    FuelCodeListView.approval_date,
                    FuelCodeListView.feedstock,
                    FuelCodeListView.feedstock_location,
                    FuelCodeListView.feedstock_misc,
                    FuelCodeListView.co_processed,
                    FuelCodeListView.fuel_production_facility_city,
                    FuelCodeListView.fuel_production_facility_province_state,
                    FuelCodeListView.fuel_production_facility_country,
                    FuelCodeListView.facility_nameplate_capacity,
                    FuelCodeListView.facility_nameplate_capacity_unit,
                    FuelCodeListView.feedstock_fuel_transport_modes,
                    FuelCodeListView.finished_fuel_transport_modes,
                    FuelCodeListView.former_company,
                    FuelCodeListView.notes,
                ]
            )
        query = select(*columns).where(
            cast(FuelCodeListView.status, String) == FuelCodeStatusEnum.Approved.value
        )
        count_query = (
            select(func.count())
            .select_from(FuelCodeListView)
            .where(
                cast(FuelCodeListView.status, String)
                == FuelCodeStatusEnum.Approved.value
            )
        )

        expiration_cutoff = date(compliance_period_start.year, 1, 1)
        current_conditions = or_(
            FuelCodeListView.expiration_date.is_(None),
            FuelCodeListView.expiration_date >= expiration_cutoff,
        )

        # Apply bulletin type filter
        if bulletin_type == "current":
            type_conditions = current_conditions
        else:  # archived
            type_conditions = ~current_conditions

        query = query.where(type_conditions)
        count_query = count_query.where(type_conditions)

        # Apply additional filter conditions
        if conditions:
            query = query.where(and_(*conditions))
            count_query = count_query.where(and_(*conditions))

        # Apply sorting
        sort_map = {
            "fuel_code": [
                FuelCodeListView.prefix,
                *_numeric_fuel_suffix_sort_fields(FuelCodeListView.fuel_suffix),
            ],
            "fuelCode": [
                FuelCodeListView.prefix,
                *_numeric_fuel_suffix_sort_fields(FuelCodeListView.fuel_suffix),
            ],
            "fuel_suffix": _numeric_fuel_suffix_sort_fields(
                FuelCodeListView.fuel_suffix
            ),
            "fuel": FuelCodeListView.fuel_type,
            "company": FuelCodeListView.company,
            "carbon_intensity": FuelCodeListView.carbon_intensity,
            "carbonIntensity": FuelCodeListView.carbon_intensity,
            "effective_date": FuelCodeListView.effective_date,
            "effectiveDate": FuelCodeListView.effective_date,
            "expiry_date": FuelCodeListView.expiration_date,
            "expiryDate": FuelCodeListView.expiration_date,
        }

        order_by_clauses = []
        for sort in sort_orders or []:
            sort_fields = sort_map.get(sort.field)
            if not sort_fields:
                continue
            if not isinstance(sort_fields, (list, tuple)):
                sort_fields = [sort_fields]
            sort_method = asc if sort.direction == "asc" else desc
            order_by_clauses.extend(sort_method(field) for field in sort_fields)

        if not order_by_clauses:
            order_by_clauses = [
                asc(FuelCodeListView.prefix),
                *_numeric_fuel_suffix_sort_fields(FuelCodeListView.fuel_suffix),
                desc(FuelCodeListView.effective_date),
            ]

        query = query.order_by(*order_by_clauses)
        if offset:
            query = query.offset(offset)
        if limit is not None:
            query = query.limit(limit)

        result = await self.db.execute(query)
        total = await self.db.scalar(count_query)
        rows = result.all()

        formatted_rows = []
        for row in rows:
            formatted_rows.append(
                {
                    key: value.date() if isinstance(value, datetime) else value
                    for key, value in row._mapping.items()
                }
            )

        return formatted_rows, (total or 0)

    @repo_handler
    async def get_fuel_code_group_detail(self, fuel_code_id: int) -> tuple:
        """
        Returns all iterations (same prefix + base suffix) for a fuel code group,
        the full details of the latest iteration, and volume-over-time data.
        """
        # Get the source fuel code to find prefix_id and base suffix
        source_fc = await self.db.scalar(
            select(FuelCode).where(FuelCode.fuel_code_id == fuel_code_id)
        )
        if not source_fc:
            return None, [], []

        base_suffix = source_fc.fuel_suffix.split(".")[0]
        prefix_id = source_fc.prefix_id

        # Find all fuel code IDs in this group (same prefix + base number in suffix)
        group_id_subquery = select(FuelCode.fuel_code_id).where(
            and_(
                FuelCode.prefix_id == prefix_id,
                FuelCode.fuel_suffix.like(f"{base_suffix}.%"),
            )
        )

        # Get all iterations from the view (sorted descending by suffix for latest first)
        fuel_suffix_main_version = cast(
            func.split_part(FuelCodeListView.fuel_suffix, ".", 1), BigInteger
        )
        fuel_suffix_sub_version = cast(
            func.split_part(FuelCodeListView.fuel_suffix, ".", 2), Integer
        )
        iterations_result = await self.db.execute(
            select(FuelCodeListView)
            .where(FuelCodeListView.fuel_code_id.in_(group_id_subquery))
            .order_by(
                asc(FuelCodeListView.prefix),
                desc(fuel_suffix_main_version),
                desc(fuel_suffix_sub_version),
            )
        )
        iteration_rows = iterations_result.unique().scalars().all()

        # Find the latest approved iteration, falling back to the highest suffix
        latest_row = None
        for row in iteration_rows:
            if row.status == FuelCodeStatusEnum.Approved.value:
                latest_row = row
                break
        if latest_row is None and iteration_rows:
            latest_row = iteration_rows[0]

        # Get full fuel code detail for the latest iteration
        latest_fc = None
        if latest_row is not None:
            latest_fc = await self.db.scalar(
                select(FuelCode)
                .options(
                    selectinload(FuelCode.feedstock_fuel_transport_modes).joinedload(
                        FeedstockFuelTransportMode.feedstock_fuel_transport_mode
                    ),
                    selectinload(FuelCode.finished_fuel_transport_modes).joinedload(
                        FinishedFuelTransportMode.finished_fuel_transport_mode
                    ),
                    joinedload(FuelCode.fuel_type).joinedload(FuelType.provision_1),
                    joinedload(FuelCode.fuel_type).joinedload(FuelType.provision_2),
                    selectinload(FuelCode.fuel_production_facility).selectinload(
                        FuelProductionFacility.fuel_codes
                    ),
                )
                .where(FuelCode.fuel_code_id == latest_row.fuel_code_id)
            )

        # Aggregate volumes per compliance year across all iterations
        volume_result = await self.db.execute(
            select(
                CompliancePeriod.description.label("year"),
                func.sum(
                    case(
                        (FuelSupply.quantity.isnot(None), FuelSupply.quantity),
                        else_=(
                            coalesce(FuelSupply.q1_quantity, 0)
                            + coalesce(FuelSupply.q2_quantity, 0)
                            + coalesce(FuelSupply.q3_quantity, 0)
                            + coalesce(FuelSupply.q4_quantity, 0)
                        ),
                    )
                ).label("total_volume"),
                func.sum(coalesce(FuelSupply.compliance_units, 0)).label(
                    "total_compliance_units"
                ),
            )
            .join(
                ComplianceReport,
                FuelSupply.compliance_report_id
                == ComplianceReport.compliance_report_id,
            )
            .join(
                CompliancePeriod,
                ComplianceReport.compliance_period_id
                == CompliancePeriod.compliance_period_id,
            )
            .join(
                ComplianceReportStatus,
                ComplianceReport.current_status_id
                == ComplianceReportStatus.compliance_report_status_id,
            )
            .where(FuelSupply.fuel_code_id.in_(group_id_subquery))
            .where(
                ComplianceReportStatus.status
                != ComplianceReportStatusEnum.Draft
            )
            .group_by(CompliancePeriod.description)
            .order_by(CompliancePeriod.description)
        )
        volume_rows = volume_result.all()

        return latest_fc, iteration_rows, volume_rows

    @repo_handler
    async def get_fuel_types(self, include_legacy=False) -> List[FuelType]:
        stmt = select(FuelType).options(
            joinedload(FuelType.provision_1),
            joinedload(FuelType.provision_2),
        )

        # Conditionally add the legacy filter
        if not include_legacy:
            stmt = stmt.where(FuelType.is_legacy == False)

        result = await self.db.execute(stmt)
        return result.scalars().all()

    @repo_handler
    async def get_compliance_period_id(self, compliance_period: str) -> int:
        stmt = select(CompliancePeriod.compliance_period_id).where(
            CompliancePeriod.description == compliance_period
        )
        result = await self.db.execute(stmt)
        row = result.scalar_one_or_none()
        if not row:
            raise ValueError(f"No compliance period found: {compliance_period}")
        return row

    @repo_handler
    async def get_formatted_fuel_types(
        self, include_legacy=False, compliance_period: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Get all fuel type options with their associated fuel categories and fuel codes"""
        # Get compliance period ID if provided
        compliance_period_id = None
        if compliance_period:
            compliance_period_id = await self.get_compliance_period_id(
                compliance_period
            )

        # Define the filtering conditions for fuel codes
        current_date = date.today()
        fuel_code_filters = or_(
            FuelCode.effective_date == None, FuelCode.effective_date <= current_date
        ) & or_(
            FuelCode.expiration_date == None, FuelCode.expiration_date > current_date
        )

        conditions = [fuel_code_filters]

        # If we don't want to include legacy fuel types, filter them out
        if not include_legacy:
            conditions.append(FuelType.is_legacy == False)
        else:
            # Exclude 2024-era "Other" fuel types from legacy reports
            conditions.append(
                FuelType.fuel_type.notin_(LCFS_Constants.LEGACY_EXCLUDED_FUEL_TYPES)
            )

        # Build the query with filtered fuel_codes and compliance period joins
        query = (
            select(FuelType)
            .outerjoin(FuelType.fuel_instances)
            .outerjoin(FuelInstance.fuel_category)
            .outerjoin(FuelType.fuel_codes)
        )

        # Add compliance period dependent joins if period is provided
        if compliance_period_id:
            query = (
                query.outerjoin(
                    EnergyDensity,
                    and_(
                        EnergyDensity.fuel_type_id == FuelType.fuel_type_id,
                        EnergyDensity.compliance_period_id == compliance_period_id,
                    ),
                )
                .outerjoin(
                    EnergyEffectivenessRatio,
                    and_(
                        EnergyEffectivenessRatio.fuel_type_id == FuelType.fuel_type_id,
                        EnergyEffectivenessRatio.compliance_period_id
                        == compliance_period_id,
                        EnergyEffectivenessRatio.fuel_category_id
                        == FuelCategory.fuel_category_id,
                    ),
                )
                .outerjoin(
                    DefaultCarbonIntensity,
                    and_(
                        DefaultCarbonIntensity.fuel_type_id == FuelType.fuel_type_id,
                        DefaultCarbonIntensity.compliance_period_id
                        == compliance_period_id,
                    ),
                )
            )

        query = query.where(and_(*conditions)).options(
            contains_eager(FuelType.fuel_instances).contains_eager(
                FuelInstance.fuel_category
            ),
            contains_eager(FuelType.fuel_codes),
            joinedload(FuelType.provision_1),
            joinedload(FuelType.provision_2),
            joinedload(FuelType.default_carbon_intensities),
        )

        result = await self.db.execute(query)
        fuel_types = result.unique().scalars().all()

        # Prepare the data in the format matching your schema
        formatted_fuel_types = []
        for fuel_type in fuel_types:
            formatted_fuel_type = {
                "fuel_type_id": fuel_type.fuel_type_id,
                "fuel_type": fuel_type.fuel_type,
                "default_carbon_intensity": fuel_type.default_carbon_intensity,
                "units": fuel_type.units if fuel_type.units else None,
                "unrecognized": fuel_type.unrecognized,
                "fuel_categories": [
                    {
                        "fuel_category_id": fc.fuel_category.fuel_category_id,
                        "category": fc.fuel_category.category,
                    }
                    for fc in fuel_type.fuel_instances
                ],
                "fuel_codes": [
                    {
                        "fuel_code_id": fc.fuel_code_id,
                        "fuel_code": fc.fuel_code,
                        "carbon_intensity": fc.carbon_intensity,
                        "fuel_production_facility_country": fc.fuel_production_facility_country,
                    }
                    for fc in fuel_type.fuel_codes
                ],
                "provision_of_the_act": [],
            }

            if fuel_type.provision_1:
                formatted_fuel_type["provision_of_the_act"].append(
                    {
                        "provision_of_the_act_id": fuel_type.provision_1_id,
                        "name": fuel_type.provision_1.name,
                    }
                )

            if fuel_type.provision_2:
                formatted_fuel_type["provision_of_the_act"].append(
                    {
                        "provision_of_the_act_id": fuel_type.provision_2_id,
                        "name": fuel_type.provision_2.name,
                    }
                )
            formatted_fuel_types.append(formatted_fuel_type)

        return formatted_fuel_types

    @repo_handler
    async def get_fuel_type_by_name(self, fuel_type_name: str) -> FuelType:
        """Get fuel type by name"""
        stmt = select(FuelType).where(FuelType.fuel_type == fuel_type_name)
        result = await self.db.execute(stmt)
        fuel_type = result.scalars().first()
        if not fuel_type:
            # Let decorator wrap into DatabaseException
            raise Exception(f"Fuel type '{fuel_type_name}' not found")
        return fuel_type

    @repo_handler
    async def get_fuel_type_by_id(self, fuel_type_id: int) -> FuelType:
        """Get fuel type by ID"""
        result = await self.db.get_one(
            FuelType,
            fuel_type_id,
            options=[
                joinedload(FuelType.energy_density),
                joinedload(FuelType.energy_effectiveness_ratio),
            ],
        )
        if not result:
            # Let decorator wrap into DatabaseException
            raise Exception(f"Fuel type with ID '{fuel_type_id}' not found")
        return result

    @repo_handler
    async def get_fuel_categories(self) -> List[FuelCategory]:
        """Get all fuel category options"""
        return (await self.db.execute(select(FuelCategory))).scalars().all()

    @repo_handler
    async def get_fuel_category_by(self, **filters: Any) -> FuelCategory:
        """Get a fuel category by any filters"""
        result = await self.db.execute(select(FuelCategory).filter_by(**filters))
        return result.scalar_one_or_none()

    @repo_handler
    async def get_transport_modes(self) -> List[TransportMode]:
        """Get all transport mode options"""
        return (await self.db.execute(select(TransportMode))).scalars().all()

    @repo_handler
    async def get_additional_attributes(self) -> List[AdditionalAttribute]:
        """Get active additional attribute options."""
        return (
            (
                await self.db.execute(
                    select(AdditionalAttribute)
                    .where(AdditionalAttribute.active.is_(True))
                    .order_by(
                        AdditionalAttribute.display_order,
                        AdditionalAttribute.name,
                    )
                )
            )
            .scalars()
            .all()
        )

    @repo_handler
    async def get_transport_mode(self, transport_mode_id: int) -> TransportMode:
        return await self.db.scalar(
            select(TransportMode).where(
                TransportMode.transport_mode_id == transport_mode_id
            )
        )

    @repo_handler
    async def get_transport_mode_by_name(self, mode_name: str) -> TransportMode:
        query = select(TransportMode).where(TransportMode.transport_mode == mode_name)
        result = await self.db.execute(query)
        transport_mode = result.scalar_one()

        return transport_mode

    @repo_handler
    async def get_fuel_code_prefixes(self) -> List[FuelCodePrefix]:
        """Get all fuel code prefix options"""
        return (await self.db.execute(select(FuelCodePrefix))).scalars().all()

    @repo_handler
    async def get_fuel_code_prefix(self, prefix_id: int) -> FuelCodePrefix:
        """Get fuel code prefix"""
        return await self.db.get_one(FuelCodePrefix, prefix_id)

    @repo_handler
    async def get_fuel_status_by_status(
        self, status: Union[str, FuelCodeStatusEnum]
    ) -> FuelCodeStatus:
        """Get fuel status by name"""
        return (
            await self.db.execute(select(FuelCodeStatus).filter_by(status=status))
        ).scalar()

    @repo_handler
    async def get_energy_densities(self) -> List[EnergyDensity]:
        """Get all energy densities"""
        return (
            (
                await self.db.execute(
                    select(EnergyDensity).options(
                        joinedload(EnergyDensity.fuel_type),
                        joinedload(EnergyDensity.uom),
                    )
                )
            )
            .scalars()
            .all()
        )

    @repo_handler
    async def get_energy_density(
        self, fuel_type_id: int, compliance_period_id: int
    ) -> EnergyDensity:
        """Get the energy density for the specified fuel_type_id"""
        stmt = (
            select(EnergyDensity)
            .where(
                and_(
                    EnergyDensity.fuel_type_id == fuel_type_id,
                    EnergyDensity.compliance_period_id <= compliance_period_id,
                )
            )
            .order_by(desc(EnergyDensity.compliance_period_id))
            .limit(1)
        )
        result = await self.db.execute(stmt)
        energy_density = result.scalars().first()

        return energy_density

    @repo_handler
    async def get_energy_effectiveness_ratios(self) -> List[EnergyEffectivenessRatio]:
        """Get all energy effectiveness ratios"""
        return (
            (
                await self.db.execute(
                    select(EnergyEffectivenessRatio).options(
                        joinedload(EnergyEffectivenessRatio.fuel_category),
                        joinedload(EnergyEffectivenessRatio.fuel_type),
                        joinedload(EnergyEffectivenessRatio.end_use_type),
                    )
                )
            )
            .scalars()
            .all()
        )

    @repo_handler
    async def get_units_of_measure(self) -> List[UnitOfMeasure]:
        """Get all unit of measure options"""
        return (await self.db.execute(select(UnitOfMeasure))).scalars().all()

    @repo_handler
    async def get_expected_use_types(self) -> List[ExpectedUseType]:
        """Get all expected use options"""
        return (await self.db.execute(select(ExpectedUseType))).scalars().all()

    @repo_handler
    async def get_expected_use_type_by_name(self, name: str) -> ExpectedUseType:
        """Get a expected use by its name"""
        result = await self.db.execute(select(ExpectedUseType).filter_by(name=name))
        return result.scalar_one_or_none()

    @repo_handler
    async def get_fuel_codes_paginated(
        self,
        pagination: PaginationRequestSchema,
        organization_id: Optional[int] = None,
        exclude_archived: bool = False,
        compliance_period_start: Optional[date] = None,
    ) -> tuple[Sequence[FuelCode], int]:
        """
        Queries fuel codes from the database with optional filters, pagination, and sorting.

        When ``organization_id`` is supplied the result is scoped to that
        organisation's Approved fuel codes (used by "My fuel codes").

        When exclude_archived is True, Approved fuel codes outside the current compliance
        period are omitted. Non-Approved codes (Draft, Recommended, Deleted) are unaffected.
        """
        conditions = []

        if exclude_archived and compliance_period_start is not None:
            compliance_period_end = date(compliance_period_start.year + 1, 3, 31)
            is_current_approved = and_(
                FuelCodeListView.effective_date < compliance_period_end,
                or_(
                    FuelCodeListView.expiration_date.is_(None),
                    FuelCodeListView.expiration_date > compliance_period_start,
                ),
            )
            conditions.append(
                or_(
                    cast(FuelCodeListView.status, String)
                    != FuelCodeStatusEnum.Approved.value,
                    is_current_approved,
                )
            )

        query = select(FuelCodeListView)

        if organization_id is not None:
            conditions.append(
                cast(FuelCodeListView.status, String)
                == FuelCodeStatusEnum.Approved.value
            )
            # The view doesn't expose organization_id; subquery against the
            # underlying table so we filter on the FK rather than on the
            # brittle company text column.
            conditions.append(
                FuelCodeListView.fuel_code_id.in_(
                    select(FuelCode.fuel_code_id).where(
                        FuelCode.organization_id == organization_id
                    )
                )
            )

        def _transport_mode_filter(filter_model):
            # Array fields in the view - use ANY() instead of equality/like.
            filter_value = filter_model.filter
            if filter_model.filter_type == "date":
                filter_value = (
                    [filter_model.date_from, filter_model.date_to]
                    if filter_model.type == "inRange"
                    else filter_model.date_from
                )
            return get_field_for_filter(FuelCodeListView, filter_model.field).any(
                filter_value
            )

        builder = PaginatedQueryBuilder(
            FuelCodeListView,
            custom_filters={
                "feedstock_fuel_transport_modes": _transport_mode_filter,
                "finished_fuel_transport_modes": _transport_mode_filter,
            },
            custom_sorts={
                "fuel_suffix": lambda _: _numeric_fuel_suffix_sort_fields(
                    FuelCodeListView.fuel_suffix
                ),
                "fuelSuffix": lambda _: _numeric_fuel_suffix_sort_fields(
                    FuelCodeListView.fuel_suffix
                ),
            },
        )
        conditions.extend(builder.build_conditions(pagination.filters))

        base_query = query.where(and_(*conditions))
        base_query = builder.apply_sorting(
            base_query, pagination.sort_orders, secondary_field="last_updated"
        )

        fuel_codes, total_count = await builder.paginate(
            self.db, base_query, pagination
        )
        fuel_codes = await self._with_transport_mode_distances(fuel_codes)
        return fuel_codes, total_count

    async def _with_transport_mode_distances(self, fuel_codes: Sequence[Any]):
        fuel_code_rows = [_row_mapping(row) for row in fuel_codes]
        fuel_code_ids = [row["fuel_code_id"] for row in fuel_code_rows]
        if not fuel_code_ids:
            return fuel_code_rows

        feedstock_rows = await self.db.execute(
            select(
                FeedstockFuelTransportMode.fuel_code_id,
                TransportMode.transport_mode,
                FeedstockFuelTransportMode.distance,
            )
            .join(
                TransportMode,
                FeedstockFuelTransportMode.transport_mode_id
                == TransportMode.transport_mode_id,
            )
            .where(FeedstockFuelTransportMode.fuel_code_id.in_(fuel_code_ids))
            .order_by(TransportMode.transport_mode)
        )
        finished_rows = await self.db.execute(
            select(
                FinishedFuelTransportMode.fuel_code_id,
                TransportMode.transport_mode,
                FinishedFuelTransportMode.distance,
            )
            .join(
                TransportMode,
                FinishedFuelTransportMode.transport_mode_id
                == TransportMode.transport_mode_id,
            )
            .where(FinishedFuelTransportMode.fuel_code_id.in_(fuel_code_ids))
            .order_by(TransportMode.transport_mode)
        )

        feedstock_by_fuel_code: dict[int, list[dict[str, Any]]] = {}
        for fuel_code_id, transport_mode, distance in feedstock_rows.all():
            feedstock_by_fuel_code.setdefault(fuel_code_id, []).append(
                {"transport_mode": transport_mode, "distance": distance}
            )

        finished_by_fuel_code: dict[int, list[dict[str, Any]]] = {}
        for fuel_code_id, transport_mode, distance in finished_rows.all():
            finished_by_fuel_code.setdefault(fuel_code_id, []).append(
                {"transport_mode": transport_mode, "distance": distance}
            )

        for row in fuel_code_rows:
            fuel_code_id = row["fuel_code_id"]
            row["feedstock_fuel_transport_modes"] = feedstock_by_fuel_code.get(
                fuel_code_id,
                row.get("feedstock_fuel_transport_modes") or [],
            )
            row["finished_fuel_transport_modes"] = finished_by_fuel_code.get(
                fuel_code_id,
                row.get("finished_fuel_transport_modes") or [],
            )

        return fuel_code_rows

    @repo_handler
    async def get_fuel_code_statuses(self):
        query = select(FuelCodeStatus).order_by(asc(FuelCodeStatus.display_order))
        status_results = await self.db.execute(query)
        return status_results.scalars().all()

    @repo_handler
    async def create_fuel_code(self, fuel_code: FuelCode) -> FuelCode:
        """
        Saves a new fuel code to the database.

        Args:
            fuel_code (FuelCodeSchema): A fuel code to be saved.
        """
        self.db.add(fuel_code)
        await self.db.flush()
        result = await self.get_fuel_code(fuel_code.fuel_code_id)
        return result

    @repo_handler
    async def get_fuel_code_history(
        self, fuel_code_id: int, version=0
    ) -> Optional[FuelCodeHistory]:
        """
        gets history entry for the fuel code
        """
        query = select(FuelCodeHistory).where(
            and_(
                FuelCodeHistory.fuel_code_id == fuel_code_id,
                FuelCodeHistory.version == version,
            )
        )
        return (await self.db.execute(query)).scalar_one_or_none()

    @repo_handler
    async def create_fuel_code_history(
        self, history: FuelCodeHistory
    ) -> FuelCodeHistory:
        """
        Updates the fuel code entry to history table
        """
        self.db.add(history)
        await self.db.flush()
        return True

    @repo_handler
    async def update_fuel_code_history(
        self, history: FuelCodeHistory
    ) -> FuelCodeHistory:
        """
        Audits the fuel code entry to history table
        """
        await self.db.flush()
        await self.db.refresh(history)
        return True

    @repo_handler
    async def get_fuel_code(self, fuel_code_id: int) -> FuelCode:
        return await self.db.scalar(
            select(FuelCode)
            .options(
                selectinload(FuelCode.feedstock_fuel_transport_modes).joinedload(
                    FeedstockFuelTransportMode.feedstock_fuel_transport_mode
                ),
                selectinload(FuelCode.finished_fuel_transport_modes).joinedload(
                    FinishedFuelTransportMode.finished_fuel_transport_mode
                ),
                joinedload(FuelCode.fuel_type).joinedload(FuelType.provision_1),
                joinedload(FuelCode.fuel_type).joinedload(FuelType.provision_2),
                selectinload(FuelCode.fuel_production_facility).selectinload(
                    FuelProductionFacility.fuel_codes
                ),
            )
            .where(FuelCode.fuel_code_id == fuel_code_id)
        )

    @repo_handler
    async def get_fuel_code_status(
        self, fuel_code_status: FuelCodeStatusEnum
    ) -> FuelCodeStatus:
        return await self.db.scalar(
            select(FuelCodeStatus).where(FuelCodeStatus.status == fuel_code_status)
        )

    @repo_handler
    async def update_fuel_code(self, fuel_code: FuelCode) -> FuelCodeSchema:

        await self.db.flush()
        await self.db.refresh(fuel_code)

        return FuelCodeSchema.model_validate(fuel_code)

    @repo_handler
    async def delete_fuel_code(self, fuel_code_id: int):
        delete_status = await self.get_fuel_status_by_status(FuelCodeStatusEnum.Deleted)
        await self.db.execute(
            update(FuelCode)
            .where(FuelCode.fuel_code_id == fuel_code_id)
            .values(fuel_status_id=delete_status.fuel_code_status_id)
        )

    @repo_handler
    async def get_organization_by_name(self, name: str) -> Optional[int]:
        """Return the organization_id whose name or operating_name matches
        (case-insensitive), or None."""
        name_norm = name.strip()
        result = await self.db.execute(
            select(Organization.organization_id).where(
                or_(
                    func.lower(Organization.name) == func.lower(name_norm),
                    func.lower(Organization.operating_name) == func.lower(name_norm),
                )
            )
        )
        return result.scalar_one_or_none()

    @repo_handler
    async def get_distinct_company_names(self, company: str) -> List[str]:
        query = (
            select(distinct(FuelCode.company))
            .where(func.lower(FuelCode.company).like(func.lower(company + "%")))
            .order_by(FuelCode.company)
            .limit(10)
        )
        return (await self.db.execute(query)).scalars().all()

    @repo_handler
    async def get_organization_names_like(self, prefix: str) -> List[str]:
        """Return registered organization names starting with prefix (case-insensitive)."""
        query = (
            select(Organization.name)
            .where(func.lower(Organization.name).like(func.lower(prefix + "%")))
            .order_by(Organization.name)
            .limit(10)
        )
        return (await self.db.execute(query)).scalars().all()

    @repo_handler
    async def get_organizations_like(self, prefix: str) -> List[tuple]:
        """Return registered orgs starting with prefix (id + name)."""
        query = (
            select(Organization.organization_id, Organization.name)
            .where(func.lower(Organization.name).like(func.lower(prefix + "%")))
            .order_by(Organization.name)
            .limit(10)
        )
        return (await self.db.execute(query)).all()

    @repo_handler
    async def get_distinct_former_company_names(self, former_company: str) -> List[str]:
        query = (
            select(distinct(FuelCode.former_company))
            .where(
                FuelCode.former_company.isnot(None),
                func.lower(FuelCode.former_company).like(
                    func.lower(former_company + "%")
                ),
            )
            .order_by(FuelCode.former_company)
            .limit(10)
        )
        return (await self.db.execute(query)).scalars().all()

    @repo_handler
    async def get_distinct_feedstocks(self, feedstock: str) -> List[str]:
        query = (
            select(distinct(FuelCode.feedstock))
            .where(
                FuelCode.feedstock.isnot(None),
                FuelCode.feedstock != "",
                func.lower(FuelCode.feedstock).like(func.lower(feedstock + "%")),
            )
            .order_by(FuelCode.feedstock)
            .limit(10)
        )
        return (await self.db.execute(query)).scalars().all()

    @repo_handler
    async def get_distinct_feedstock_locations(
        self, feedstock_location: str
    ) -> List[str]:
        query = (
            select(distinct(FuelCode.feedstock_location))
            .where(
                FuelCode.feedstock_location.isnot(None),
                FuelCode.feedstock_location != "",
                func.lower(FuelCode.feedstock_location).like(
                    func.lower(feedstock_location + "%")
                ),
            )
            .order_by(FuelCode.feedstock_location)
            .limit(10)
        )
        return (await self.db.execute(query)).scalars().all()

    @repo_handler
    async def get_contact_names_by_company(
        self, company: str, contact_name: str
    ) -> List[str]:
        query = (
            select(distinct(FuelCode.contact_name))
            .where(
                and_(
                    func.lower(FuelCode.company) == func.lower(company),
                    func.lower(FuelCode.contact_name).like(
                        func.lower(contact_name + "%")
                    ),
                )
            )
            .order_by(FuelCode.contact_name)
            .limit(10)
        )
        return (await self.db.execute(query)).scalars().all()

    @repo_handler
    async def get_contact_email_by_company_and_name(
        self, company: str, contact_name: str, contact_email: str
    ) -> List[str]:
        query = (
            select(distinct(FuelCode.contact_email))
            .where(
                and_(
                    func.lower(FuelCode.company) == func.lower(company),
                    func.lower(FuelCode.contact_name) == func.lower(contact_name),
                ),
                func.lower(FuelCode.contact_email).like(
                    func.lower(contact_email + "%")
                ),
            )
            .order_by(FuelCode.contact_email)
            .limit(10)
        )
        return (await self.db.execute(query)).scalars().all()

    @repo_handler
    async def get_fp_facility_location_by_name(
        self,
        city: Optional[str] = None,
        province: Optional[str] = None,
        country: Optional[str] = None,
    ) -> List[str]:
        """
        Fetch fuel production locations dynamically based on provided filters.

        - If `city` is provided → Returns "city, province, country"
        - If `province` is provided → Returns "province, country"
        - If `country` is provided → Returns "country"
        """
        # Start building the query
        stmt = select()

        if city:
            stmt = stmt.add_columns(
                func.concat(
                    coalesce(FuelCode.fuel_production_facility_city, ""),
                    ", ",
                    coalesce(FuelCode.fuel_production_facility_province_state, ""),
                    ", ",
                    coalesce(FuelCode.fuel_production_facility_country, ""),
                ).label("location")
            ).filter(FuelCode.fuel_production_facility_city.ilike(f"%{city}%"))

        elif province:
            stmt = stmt.add_columns(
                func.concat(
                    coalesce(FuelCode.fuel_production_facility_province_state, ""),
                    ", ",
                    coalesce(FuelCode.fuel_production_facility_country, ""),
                ).label("location")
            ).filter(
                FuelCode.fuel_production_facility_province_state.ilike(f"%{province}%")
            )

        elif country:
            stmt = stmt.add_columns(
                coalesce(FuelCode.fuel_production_facility_country, "").label(
                    "location"
                )
            ).filter(FuelCode.fuel_production_facility_country.ilike(f"%{country}%"))

        else:
            return []  # If no filter is provided, return an empty list.

        # Ensure uniqueness and limit results
        stmt = stmt.distinct().limit(10)

        # Execute query
        result = await self.db.execute(stmt)
        return [row[0] for row in result.unique().all()]

    @repo_handler
    async def get_distinct_fuel_codes_by_code(
        self, fuel_code: str, prefix: str
    ) -> List[str]:
        numeric_suffix_sort_fields = _numeric_fuel_suffix_sort_fields(
            FuelCode.fuel_suffix
        )
        query = (
            select(
                FuelCode.fuel_suffix,
                *numeric_suffix_sort_fields,
            )
            .distinct()
            .join(
                FuelCodePrefix, FuelCodePrefix.fuel_code_prefix_id == FuelCode.prefix_id
            )
            .where(
                and_(
                    FuelCode.fuel_suffix.like(fuel_code + "%"),
                    func.lower(FuelCodePrefix.prefix) == func.lower(prefix),
                    FuelCodeStatus.status != FuelCodeStatusEnum.Deleted,
                )
            )
            .order_by(*numeric_suffix_sort_fields)
            .limit(10)
        )

        return (await self.db.execute(query)).scalars().all()

    @repo_handler
    async def get_fuel_code_by_code_prefix(
        self, fuel_suffix: str, prefix: str
    ) -> list[FuelCodeCloneSchema]:
        # The WHERE clause filters on fuel_code_prefix and fuel_code_status, so
        # join them explicitly and load the relationships from those joins.
        # Without the joins SQLAlchemy added both tables as bare FROM entries
        # (a cross join), which matched the suffix under every prefix and
        # ignored the status filter.
        query = (
            select(FuelCode)
            .join(FuelCode.fuel_code_prefix)
            .join(FuelCode.fuel_code_status)
            .options(
                contains_eager(FuelCode.fuel_code_status),
                contains_eager(FuelCode.fuel_code_prefix),
                joinedload(FuelCode.fuel_type).joinedload(FuelType.provision_1),
                joinedload(FuelCode.fuel_type).joinedload(FuelType.provision_2),
                selectinload(FuelCode.feedstock_fuel_transport_modes).joinedload(
                    FeedstockFuelTransportMode.feedstock_fuel_transport_mode
                ),
                selectinload(FuelCode.finished_fuel_transport_modes).joinedload(
                    FinishedFuelTransportMode.finished_fuel_transport_mode
                ),
            )
            .where(
                and_(
                    FuelCode.fuel_suffix == fuel_suffix,
                    FuelCodePrefix.prefix == prefix,
                    FuelCodeStatus.status != FuelCodeStatusEnum.Deleted,
                )
            )
        )
        fuel_code_main_version = fuel_suffix.split(".")[0]
        results = (await self.db.execute(query)).unique().scalars().all()
        # The sub-version helper filters on fuel_code.prefix_id, so the prefix
        # name has to be resolved to its row first. The matched codes carry
        # it, the no-match path below does not.
        fuel_code_prefix = await self.db.scalar(
            select(FuelCodePrefix).where(FuelCodePrefix.prefix == prefix)
        )
        prefix_id = fuel_code_prefix.fuel_code_prefix_id if fuel_code_prefix else None
        next_suffix = await self.get_next_available_sub_version_fuel_code_by_prefix(
            fuel_code_main_version, prefix_id
        )
        if results is None or len(results) < 1:
            fc = FuelCodeCloneSchema(
                fuel_suffix=next_suffix,
                prefix_id=prefix_id,
                fuel_code_prefix=fuel_code_prefix,
            )
            return [fc]
        else:
            fuel_code_results = []
            for fuel_code in results:
                fc = FuelCodeCloneSchema.model_validate(fuel_code)
                fc.fuel_suffix = next_suffix
                fuel_code_results.append(fc)
            return fuel_code_results

    def format_decimal(self, value):
        parts = str(value).split(".")
        # Keep at least 3 digits without truncating larger code numbers.
        formatted_integer = f"{int(parts[0]):03d}"
        if len(parts) > 1:
            return f"{formatted_integer}.{parts[1]}"
        else:
            return formatted_integer

    @repo_handler
    async def validate_fuel_code(self, suffix: str, prefix_id: int) -> str:
        # check if the fuel_code already exists
        query = (
            select(FuelCode)
            .join(FuelCode.fuel_code_prefix)
            .join(FuelCode.fuel_code_status)
            .options(joinedload(FuelCode.fuel_code_prefix))
            .where(
                and_(
                    FuelCode.fuel_suffix == suffix,
                    FuelCodePrefix.fuel_code_prefix_id == prefix_id,
                    FuelCodeStatus.status != FuelCodeStatusEnum.Deleted,
                )
            )
        )
        result = (await self.db.execute(query)).scalar_one_or_none()
        if result:
            fuel_code_main_version = suffix.split(".")[0]
            suffix = await self.get_next_available_sub_version_fuel_code_by_prefix(
                fuel_code_main_version, prefix_id
            )
            if int(suffix.split(".")[1]) > 9:
                return await self.get_next_available_fuel_code_by_prefix(
                    result.fuel_code_prefix.prefix
                )
            return suffix
        else:
            return suffix

    @repo_handler
    async def get_next_available_fuel_code_by_prefix(
        self, prefix: str, return_none_if_exhausted: bool = False
    ) -> Optional[str]:
        """
        Next main version, formatted with at least three digits and ``.0``.

        BCLCF and C-BCLCF share an increasing sequence starting at 101. Other
        prefixes retain their existing lowest-unused-number behavior.

        When ``return_none_if_exhausted`` is true, return ``None`` instead of
        raising when the next number cannot fit the fuel suffix column. This
        is used for table options so one exhausted prefix doesn't block the
        rest of the Add/Edit grid.
        """
        base_code = cast(func.split_part(FuelCode.fuel_suffix, ".", 1), BigInteger)

        if prefix in {"BCLCF", "C-BCLCF"}:
            highest_used_query = (
                select(func.coalesce(func.max(base_code), 100))
                .select_from(FuelCode)
                .join(
                    FuelCodePrefix,
                    FuelCodePrefix.fuel_code_prefix_id == FuelCode.prefix_id,
                )
                .where(FuelCodePrefix.prefix.in_(["BCLCF", "C-BCLCF"]))
            )
            highest_used = (
                await self.db.execute(highest_used_query)
            ).scalar_one_or_none()
            next_base_code = max(int(highest_used or 100), 100) + 1
            return _format_main_fuel_suffix(
                next_base_code, prefix, return_none_if_exhausted
            )

        parsed_codes = (
            select(base_code.label("base_code"))
            .join(
                FuelCodePrefix, FuelCodePrefix.fuel_code_prefix_id == FuelCode.prefix_id
            )
            .where(
                FuelCodePrefix.prefix == prefix,
                base_code >= (1 if prefix == "PROXY" else 101),
            )
            .distinct()
            .cte("parsed_codes")
        )
        min_code = 1 if prefix == "PROXY" else 101
        codes_with_start = union_all(
            select(literal(min_code - 1, type_=BigInteger).label("base_code")),
            select(parsed_codes.c.base_code),
        ).cte("codes_with_start")
        ordered_codes = select(
            codes_with_start.c.base_code,
            func.lead(codes_with_start.c.base_code)
            .over(order_by=codes_with_start.c.base_code)
            .label("next_base_code"),
        ).cte("ordered_codes")
        first_gap = (
            select(func.min(ordered_codes.c.base_code + 1))
            .where(ordered_codes.c.next_base_code > ordered_codes.c.base_code + 1)
            .scalar_subquery()
        )
        highest_used_plus_one = select(
            func.coalesce(func.max(parsed_codes.c.base_code), min_code - 1) + 1
        ).scalar_subquery()
        next_base_code = func.coalesce(first_gap, highest_used_plus_one)
        query = select((cast(next_base_code, String) + ".0").label("next_fuel_code"))
        result = (await self.db.execute(query)).scalar_one_or_none()
        next_base_number = int(str(result).split(".", 1)[0])
        return _format_main_fuel_suffix(
            next_base_number, prefix, return_none_if_exhausted
        )

    async def get_next_available_sub_version_fuel_code_by_prefix(
        self,
        input_version: str,
        prefix_id: int,
        reserved_suffixes: Optional[set[str]] = None,
    ) -> str:
        """
        Lowest unused sub version of ``input_version`` for a prefix. Gaps are
        reused while excluding suffixes already reserved by the current
        generation batch; when the next iteration exceeds 9, start the next
        main number.
        """
        main_version_int = int(input_version)
        main_version = cast(func.split_part(FuelCode.fuel_suffix, ".", 1), BigInteger)
        sub_version = cast(func.split_part(FuelCode.fuel_suffix, ".", 2), Integer)
        reserved_sub_versions = {
            int(suffix.split(".", 1)[1])
            for suffix in reserved_suffixes or set()
            if suffix.split(".", 1)[0] == input_version
        }
        sub_versions = (
            select(sub_version.label("sub_version"))
            .where(
                FuelCode.prefix_id == prefix_id,
                main_version == main_version_int,
            )
            .cte("sub_versions")
        )
        highest_used = select(
            func.coalesce(func.max(sub_versions.c.sub_version), -1)
        ).scalar_subquery()
        highest_used_or_reserved = (
            func.greatest(highest_used, max(reserved_sub_versions))
            if reserved_sub_versions
            else highest_used
        )
        all_sub_versions = select(
            func.generate_series(0, highest_used_or_reserved).label("sub_version")
        ).cte("all_sub_versions")
        first_gap_query = (
            select(all_sub_versions.c.sub_version)
            .outerjoin(
                sub_versions,
                all_sub_versions.c.sub_version == sub_versions.c.sub_version,
            )
            .where(sub_versions.c.sub_version.is_(None))
        )
        if reserved_sub_versions:
            first_gap_query = first_gap_query.where(
                all_sub_versions.c.sub_version.not_in(reserved_sub_versions)
            )
        first_gap = (
            first_gap_query.order_by(all_sub_versions.c.sub_version)
            .limit(1)
            .scalar_subquery()
        )
        next_sub_version = func.coalesce(
            cast(first_gap, String),
            cast(highest_used_or_reserved + 1, String),
        )
        query = select(
            (literal(str(main_version_int)) + "." + next_sub_version).label(
                "next_available_version"
            )
        )
        result = (await self.db.execute(query)).scalar_one_or_none()
        next_suffix = self.format_decimal(result)
        if int(next_suffix.split(".")[1]) > 9:
            prefix = await self.db.scalar(
                select(FuelCodePrefix.prefix).where(
                    FuelCodePrefix.fuel_code_prefix_id == prefix_id
                )
            )
            if prefix in {"BCLCF", "C-BCLCF"}:
                return await self.get_next_available_fuel_code_by_prefix(prefix)
        return next_suffix

    async def get_latest_fuel_codes(self) -> List[FuelCodeSchema]:
        subquery = (
            select(func.max(FuelCode.fuel_suffix).label("latest_code"))
            .group_by(func.split_part(FuelCode.fuel_suffix, ".", 1))
            .subquery()
        )

        query = (
            select(FuelCode)
            .join(subquery, FuelCode.fuel_suffix == subquery.c.latest_code)
            .options(
                selectinload(FuelCode.feedstock_fuel_transport_modes).joinedload(
                    FeedstockFuelTransportMode.feedstock_fuel_transport_mode
                ),
                selectinload(FuelCode.finished_fuel_transport_modes).joinedload(
                    FinishedFuelTransportMode.finished_fuel_transport_mode
                ),
                joinedload(FuelCode.fuel_type).joinedload(FuelType.provision_1),
                joinedload(FuelCode.fuel_type).joinedload(FuelType.provision_2),
            )
            .filter(FuelCodeStatus.status != FuelCodeStatusEnum.Deleted)
        )

        result = await self.db.execute(query)

        fuel_codes = result.unique().scalars().all()

        next_fuel_codes = []

        for fuel_code in fuel_codes:
            base_code, version = fuel_code.fuel_code.rsplit(".", 1)
            next_version = str(int(version) + 1)
            next_code = f"{base_code}.{next_version}"

            fuel_code_pydantic = FuelCodeSchema.from_orm(fuel_code)

            fuel_code_dict = fuel_code_pydantic.dict()

            next_fuel_codes.append({**fuel_code_dict, "fuel_code": next_code})

        return next_fuel_codes

    @repo_handler
    async def get_fuel_code_field_options(self):
        query = select(
            FuelCode.company,
            FuelCode.feedstock,
            FuelCode.feedstock_location,
            FuelCode.feedstock_misc,
            FuelCode.former_company,
            FuelCode.contact_name,
            FuelCode.contact_email,
        )

        result = (await self.db.execute(query)).all()

        return result

    @repo_handler
    async def get_fp_locations(self):
        query = select(
            FuelCode.fuel_production_facility_city,
            FuelCode.fuel_production_facility_province_state,
            FuelCode.fuel_production_facility_country,
        )

        result = (await self.db.execute(query)).all()

        return result

    @repo_handler
    async def get_fuel_code_by_name(self, fuel_code: str) -> FuelCode:
        result = await self.db.execute(
            select(FuelCode)
            .join(FuelCode.fuel_code_prefix)
            .join(
                FuelCodeStatus,
                FuelCode.fuel_status_id == FuelCodeStatus.fuel_code_status_id,
            )
            .outerjoin(FuelType, FuelCode.fuel_type_id == FuelType.fuel_type_id)
            .options(
                contains_eager(FuelCode.fuel_code_prefix),
                joinedload(FuelCode.fuel_code_status),
                joinedload(FuelCode.fuel_type),
            )
            .where(
                and_(
                    func.concat(FuelCodePrefix.prefix, FuelCode.fuel_suffix)
                    == fuel_code,
                    FuelCodeStatus.status != FuelCodeStatusEnum.Deleted,
                )
            )
        )
        return result.scalar_one_or_none()

    @repo_handler
    async def get_provision_of_the_act_by_name(
        self, provision_of_the_act: str
    ) -> ProvisionOfTheAct:
        result = await self.db.execute(
            select(ProvisionOfTheAct).where(
                ProvisionOfTheAct.name == provision_of_the_act
            )
        )
        return result.scalar_one_or_none()

    @repo_handler
    async def get_energy_effectiveness_ratio(
        self,
        fuel_type_id: int,
        fuel_category_id: int,
        compliance_period_id: int,
        end_use_type_id: Optional[int],
    ) -> EnergyEffectivenessRatio:
        """
        Retrieves the Energy Effectiveness Ratio based on fuel type, fuel category,
        and optionally the end use type.

        Args:
            compliance_period_id (int): The ID of the compliance period.
            fuel_type_id (int): The ID of the fuel type.
            fuel_category_id (int): The ID of the fuel category.
            end_use_type_id (Optional[int]): The ID of the end use type (optional).

        Returns:
            Optional[EnergyEffectivenessRatio]: The matching EnergyEffectivenessRatio record or None.
        """
        conditions = [
            EnergyEffectivenessRatio.fuel_type_id == fuel_type_id,
            EnergyEffectivenessRatio.compliance_period_id == compliance_period_id,
            EnergyEffectivenessRatio.fuel_category_id == fuel_category_id,
        ]

        if end_use_type_id is not None:
            conditions.append(
                EnergyEffectivenessRatio.end_use_type_id == end_use_type_id
            )

        stmt = select(EnergyEffectivenessRatio).where(*conditions)
        result = await self.db.execute(stmt)
        energy_effectiveness_ratio = result.scalars().first()

        # Fallback: if no match with a specific end_use_type_id, try matching
        # rows where end_use_type_id IS NULL. Pre-2024 EER data has no end-use
        # type breakdown, so all rows have end_use_type_id=NULL.
        if energy_effectiveness_ratio is None and end_use_type_id is not None:
            fallback_conditions = [
                EnergyEffectivenessRatio.fuel_type_id == fuel_type_id,
                EnergyEffectivenessRatio.compliance_period_id == compliance_period_id,
                EnergyEffectivenessRatio.fuel_category_id == fuel_category_id,
                EnergyEffectivenessRatio.end_use_type_id.is_(None),
            ]
            fallback_stmt = select(EnergyEffectivenessRatio).where(*fallback_conditions)
            fallback_result = await self.db.execute(fallback_stmt)
            energy_effectiveness_ratio = fallback_result.scalars().first()

        return energy_effectiveness_ratio

    @repo_handler
    async def get_target_carbon_intensity(
        self, fuel_category_id: int, compliance_period: str
    ) -> Optional[TargetCarbonIntensity]:
        """
        Get target carbon intensity for specified compliance period and fuel category.

        Returns None if no TCI record exists for the given compliance period,
        which can happen for legacy years (pre-2024) that were migrated from TFRS.
        """
        compliance_period_id_subquery = (
            select(CompliancePeriod.compliance_period_id)
            .where(CompliancePeriod.description == compliance_period)
            .scalar_subquery()
        )

        stmt = (
            select(TargetCarbonIntensity)
            .where(
                TargetCarbonIntensity.fuel_category_id == fuel_category_id,
                TargetCarbonIntensity.compliance_period_id
                == compliance_period_id_subquery,
            )
            .options(
                selectinload(TargetCarbonIntensity.fuel_category),
                selectinload(TargetCarbonIntensity.compliance_period),
            )
        )
        result = await self.db.execute(stmt)

        return result.scalar_one_or_none()

    @repo_handler
    async def is_fuel_code_public_for_year(
        self, fuel_code_id: int, compliance_year: int
    ) -> bool:
        """
        True when the fuel code is Approved and in effect at some point during
        the compliance year. These are the codes the public calculator and the
        public bulletins already show; a missing date is open-ended.
        """
        return bool(
            await self.db.scalar(
                select(FuelCode.fuel_code_id)
                .join(
                    FuelCodeStatus,
                    FuelCode.fuel_status_id == FuelCodeStatus.fuel_code_status_id,
                )
                .where(
                    FuelCode.fuel_code_id == fuel_code_id,
                    FuelCodeStatus.status == FuelCodeStatusEnum.Approved,
                    or_(
                        FuelCode.effective_date.is_(None),
                        FuelCode.effective_date <= date(compliance_year, 12, 31),
                    ),
                    or_(
                        FuelCode.expiration_date.is_(None),
                        FuelCode.expiration_date >= date(compliance_year, 1, 1),
                    ),
                )
            )
        )

    async def ensure_fuel_code_reportable(
        self,
        fuel_code_id: Optional[int],
        *,
        fuel_type_id: Optional[int],
        compliance_report_id: int,
        check_effective_dates: bool = True,
    ) -> None:
        """Reject a fuel code a schedule row in this report may not claim (422).

        The fuel code sets the row's carbon intensity, so it must be an
        Approved code for the row's fuel type, effective during the report's
        compliance year: the same codes the schedule's fuel code list offers.
        The compliance year is the stored report's.

        *check_effective_dates* is False when an existing row keeps the code it
        already had: reports from before 2024 carry codes that expired before
        their year, and re-saving those rows must keep working.

        Not wrapped in ``repo_handler``: the 422 must reach the view as is.
        """
        if fuel_code_id is None:
            return

        fuel_code = (
            await self.db.execute(
                select(
                    FuelCodeStatus.status,
                    FuelCode.fuel_type_id,
                    FuelCode.effective_date,
                    FuelCode.expiration_date,
                )
                .join(
                    FuelCodeStatus,
                    FuelCode.fuel_status_id == FuelCodeStatus.fuel_code_status_id,
                )
                .where(FuelCode.fuel_code_id == fuel_code_id)
            )
        ).one_or_none()

        problem = None
        if fuel_code is None or fuel_code.status != FuelCodeStatusEnum.Approved:
            problem = "must be an approved fuel code"
        elif fuel_code.fuel_type_id != fuel_type_id:
            problem = "does not match the fuel type"
        elif check_effective_dates:
            compliance_year = int(
                await self.db.scalar(
                    select(CompliancePeriod.description)
                    .join(
                        ComplianceReport,
                        ComplianceReport.compliance_period_id
                        == CompliancePeriod.compliance_period_id,
                    )
                    .where(ComplianceReport.compliance_report_id == compliance_report_id)
                )
            )
            if (
                fuel_code.effective_date is not None
                and fuel_code.effective_date > date(compliance_year, 12, 31)
            ) or (
                fuel_code.expiration_date is not None
                and fuel_code.expiration_date < date(compliance_year, 1, 1)
            ):
                problem = f"is not effective in {compliance_year}"

        if problem:
            raise fuel_code_validation_error(problem)

    @repo_handler
    async def get_standardized_fuel_data(
        self,
        fuel_type_id: int,
        fuel_category_id: int,
        end_use_id: int,
        compliance_period: str,
        fuel_code_id: Optional[int] = None,
        provision_of_the_act: Optional[str] = None,
        export_date: Optional[date] = None,
    ) -> CarbonIntensityResult:
        """
        Fetch and standardize fuel data values required for compliance calculations.
        """
        compliance_period_id = await self.get_compliance_period_id(compliance_period)
        # Fetch the fuel type details
        fuel_type = await self.get_fuel_type_by_id(fuel_type_id)
        if not fuel_type:
            raise ValueError("Invalid fuel type ID")

        # Determine energy density
        energy_density_result = await self.get_energy_density(
            fuel_type_id, compliance_period_id
        )
        energy_density = (
            energy_density_result.density
            if energy_density_result and fuel_type.fuel_type != "Other"
            else None
        )

        # Find lowest CI from active fuel codes in last 12 months if provision_of_the_act is 'unknown'
        if provision_of_the_act and provision_of_the_act.lower() == "unknown":
            if not export_date:
                raise ValueError(
                    "Export date is required when provision_of_the_act is 'unknown'."
                )

            # Calculate 12 months prior
            twelve_months_ago = export_date - timedelta(days=365)

            # Fetch the lowest carbon intensity from active fuel codes
            stmt = (
                select(FuelCode.carbon_intensity)
                .join(FuelCode.fuel_code_status)
                .where(
                    and_(
                        FuelCode.fuel_type_id == fuel_type_id,
                        FuelCodeStatus.status == FuelCodeStatusEnum.Approved,
                        or_(
                            FuelCode.effective_date.is_(None),
                            FuelCode.effective_date <= export_date,
                        ),
                        or_(
                            FuelCode.expiration_date.is_(None),
                            FuelCode.expiration_date > export_date,
                        ),
                        or_(
                            FuelCode.effective_date.is_(None),
                            FuelCode.effective_date >= twelve_months_ago,
                        ),
                    )
                )
                .order_by(asc(FuelCode.carbon_intensity))
                .limit(1)
            )
            lowest_ci = (await self.db.execute(stmt)).scalar_one_or_none()

            if lowest_ci is None:
                # If we can't find any active fuel codes, just revert to the default carbon intensity
                effective_carbon_intensity = await self.get_default_carbon_intensity(
                    fuel_type_id, compliance_period
                )
            else:
                effective_carbon_intensity = lowest_ci

        else:
            if fuel_code_id:
                fuel_code = await self.get_fuel_code(fuel_code_id)
                effective_carbon_intensity = fuel_code.carbon_intensity
            # Other Fuel uses the Default CI of the Category
            elif fuel_type.unrecognized:
                effective_carbon_intensity = await self.get_category_carbon_intensity(
                    fuel_category_id=fuel_category_id,
                    compliance_period=compliance_period,
                )
            else:
                effective_carbon_intensity = await self.get_default_carbon_intensity(
                    fuel_type_id=fuel_type_id, compliance_period=compliance_period
                )

        # Get energy effectiveness ratio (EER)
        energy_effectiveness = await self.get_energy_effectiveness_ratio(
            fuel_type_id, fuel_category_id, compliance_period_id, end_use_id
        )
        if energy_effectiveness:
            eer = energy_effectiveness.ratio
        elif int(compliance_period) < int(LCFS_Constants.LEGISLATION_TRANSITION_YEAR):
            # Pre-2024 EER data only lists some fuels; anything not listed is 1.0.
            eer = 1.0
        else:
            # From 2024 the EER table lists every combination the forms offer, so
            # a missing row is a gap in the reference data. Fail rather than
            # silently calculating at 1.0 (#5113).
            fuel_category = await self.db.get(FuelCategory, fuel_category_id)
            end_use = await self.db.get(EndUseType, end_use_id) if end_use_id else None
            combination = f"fuel type {fuel_type.fuel_type}, fuel category " + (
                fuel_category.category if fuel_category else str(fuel_category_id)
            )
            if end_use:
                combination += f", end use {end_use.type}"
            raise ValueError(
                f"No energy effectiveness ratio is configured for {combination} "
                f"in {compliance_period}"
            )

        # Fetch target carbon intensity (TCI)
        # For legacy years (pre-2024), TCI may not exist in the database
        target_carbon_intensity = await self.get_target_carbon_intensity(
            fuel_category_id, compliance_period
        )
        target_ci = (
            target_carbon_intensity.target_carbon_intensity
            if target_carbon_intensity
            else None
        )

        # Additional Carbon Intensity (UCI)
        uci = await self.get_additional_carbon_intensity(
            fuel_type_id, end_use_id, compliance_period
        )

        return CarbonIntensityResult(
            effective_carbon_intensity=effective_carbon_intensity,
            target_ci=target_ci,
            eer=eer,
            energy_density=energy_density,
            uci=uci.intensity if uci else None,
            unrecognized=bool(fuel_type.unrecognized),
        )

    @repo_handler
    async def get_additional_carbon_intensity(
        self, fuel_type_id: int, end_use_type_id: int, compliance_period: str
    ) -> Optional[AdditionalCarbonIntensity]:
        """Get a single use of a carbon intensity (UCI), returns None if one does not apply"""

        compliance_period_id_subquery = (
            select(CompliancePeriod.compliance_period_id)
            .where(CompliancePeriod.description == compliance_period)
            .scalar_subquery()
        )

        # Exact match for compliance_period_id
        query = select(AdditionalCarbonIntensity).where(
            AdditionalCarbonIntensity.end_use_type_id == end_use_type_id,
            AdditionalCarbonIntensity.fuel_type_id == fuel_type_id,
            AdditionalCarbonIntensity.compliance_period_id
            == compliance_period_id_subquery,
        )

        result = await self.db.execute(query)
        return result.scalars().one_or_none()

    @repo_handler
    async def get_default_carbon_intensity(
        self, fuel_type_id: int, compliance_period: str
    ) -> Optional[float]:
        """Get default carbon intensity for specified compliance period.

        Falls back to the fuel_type table's default_carbon_intensity if no
        period-specific entry exists (common for pre-2024 petroleum-based fuels).
        """

        compliance_period_id_subquery = (
            select(CompliancePeriod.compliance_period_id)
            .where(CompliancePeriod.description == compliance_period)
            .scalar_subquery()
        )

        query = select(DefaultCarbonIntensity).where(
            DefaultCarbonIntensity.fuel_type_id == fuel_type_id,
            DefaultCarbonIntensity.compliance_period_id
            == compliance_period_id_subquery,
        )

        result = await self.db.execute(query)
        record = result.scalar_one_or_none()
        if record:
            return record.default_carbon_intensity

        # Fallback: use the fuel_type table's default_carbon_intensity
        fuel_type = await self.db.execute(
            select(FuelType.default_carbon_intensity).where(
                FuelType.fuel_type_id == fuel_type_id
            )
        )
        fallback_ci = fuel_type.scalar_one_or_none()
        return fallback_ci if fallback_ci is not None else 0.0

    @repo_handler
    async def get_category_carbon_intensity(
        self, fuel_category_id: int, compliance_period: str
    ) -> Optional[float]:
        """Get default carbon intensity for specified compliance period and fuel category"""

        compliance_period_id_subquery = (
            select(CompliancePeriod.compliance_period_id)
            .where(CompliancePeriod.description == compliance_period)
            .scalar_subquery()
        )

        query = select(CategoryCarbonIntensity).where(
            CategoryCarbonIntensity.fuel_category_id == fuel_category_id,
            CategoryCarbonIntensity.compliance_period_id
            == compliance_period_id_subquery,
        )

        result = await self.db.execute(query)
        record = result.scalar_one_or_none()
        return record.category_carbon_intensity if record else 0.0

    @repo_handler
    async def is_fuel_code_used(self, fuel_code_id: int) -> bool:
        """
        Check if a fuel code is used in any of the compliance reports.
        """
        exists_query = select(
            or_(
                exists().where(FuelSupply.fuel_code_id == fuel_code_id),
                exists().where(AllocationAgreement.fuel_code_id == fuel_code_id),
                exists().where(FuelExport.fuel_code_id == fuel_code_id),
                exists().where(OtherUses.fuel_code_id == fuel_code_id),
            )
        )
        result = await self.db.execute(exists_query)
        return result.scalar()

    @repo_handler
    async def get_open_ci_application_id(self, fuel_code_id: int) -> Optional[int]:
        """
        Return the CI application that generated this fuel code and hasn't been
        completed yet, or None. A completed application has approved its
        generated fuel codes; until then they belong to the application.
        """
        return await self.db.scalar(
            select(CIApplicationFuelCodeAssociation.ci_application_id)
            .join(
                CIApplication,
                CIApplication.ci_application_id
                == CIApplicationFuelCodeAssociation.ci_application_id,
            )
            .join(
                CIApplicationStatus,
                CIApplicationStatus.ci_application_status_id
                == CIApplication.status_id,
            )
            .where(
                CIApplicationFuelCodeAssociation.fuel_code_id == fuel_code_id,
                CIApplicationStatus.status != "Completed",
            )
            .order_by(CIApplicationFuelCodeAssociation.ci_application_id.desc())
            .limit(1)
        )

    @repo_handler
    async def get_expiring_fuel_codes(self) -> List[FuelCode]:
        """
        Get all fuel codes that are expiring within a 90 days date range
        and have not yet been sent an expiry notification.
        """
        query = (
            select(FuelCode)
            .join(FuelCode.fuel_code_status)
            .options(
                contains_eager(FuelCode.fuel_code_status),
                joinedload(FuelCode.fuel_code_prefix),
            )
            .where(
                and_(
                    FuelCode.expiration_date.between(
                        date.today(), date.today() + timedelta(days=90)
                    ),
                    FuelCodeStatus.status == FuelCodeStatusEnum.Approved,
                    # Only include fuel codes that haven't been notified yet
                    FuelCode.expiry_notification_sent_at.is_(None),
                )
            )
        )
        result = await self.db.execute(query)
        return result.scalars().all()

    @repo_handler
    async def mark_fuel_codes_notified(self, fuel_code_ids: List[int]) -> None:
        """
        Mark fuel codes as having been sent an expiry notification.

        Args:
            fuel_code_ids: List of fuel code IDs to mark as notified
        """
        from datetime import datetime, timezone

        if not fuel_code_ids:
            return

        stmt = (
            update(FuelCode)
            .where(FuelCode.fuel_code_id.in_(fuel_code_ids))
            .values(expiry_notification_sent_at=datetime.now(timezone.utc))
        )
        await self.db.execute(stmt)
