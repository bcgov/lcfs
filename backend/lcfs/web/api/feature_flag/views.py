from typing import List

from fastapi import APIRouter, Depends, Request, status

from lcfs.db.models.user.Role import RoleEnum
from lcfs.web.api.feature_flag.schema import (
    FeatureFlagHistoryEntrySchema,
    FeatureFlagOverrideDetailSchema,
    FeatureFlagOverrideSchema,
    FeatureFlagUpdateSchema,
    ManagedFeatureFlag,
)
from lcfs.web.api.feature_flag.services import FeatureFlagService
from lcfs.web.core.decorators import view_handler, public_view_handler

router = APIRouter()


@router.get(
    "/overrides",
    response_model=List[FeatureFlagOverrideSchema],
    status_code=status.HTTP_200_OK,
)
@public_view_handler
async def get_feature_flag_overrides(
    request: Request,
    service: FeatureFlagService = Depends(),
) -> List[FeatureFlagOverrideSchema]:
    """
    Returns the System Admin feature flag overrides for this environment.
    No auth required: the frontend applies them before sign-in, because
    public pages (login, credit market data) are behind flags too. Flag
    values are already public in the served config.js. Who changed a flag
    is not included; see get_feature_flag_override_details.
    """
    return await service.get_overrides()


@router.get(
    "",
    response_model=List[FeatureFlagOverrideDetailSchema],
    status_code=status.HTTP_200_OK,
)
@view_handler([RoleEnum.SYSTEM_ADMIN])
async def get_feature_flag_override_details(
    request: Request,
    service: FeatureFlagService = Depends(),
) -> List[FeatureFlagOverrideDetailSchema]:
    """
    The overrides with who last changed each one and when, for the admin
    page. System Admin only.
    """
    return await service.get_override_details()


@router.get(
    "/{flag}/history",
    response_model=List[FeatureFlagHistoryEntrySchema],
    status_code=status.HTTP_200_OK,
)
@view_handler([RoleEnum.SYSTEM_ADMIN])
async def get_feature_flag_history(
    request: Request,
    flag: ManagedFeatureFlag,
    service: FeatureFlagService = Depends(),
) -> List[FeatureFlagHistoryEntrySchema]:
    """Who changed a feature flag and when, newest first. System Admin only."""
    return await service.get_history(flag)


@router.put(
    "/{flag}",
    response_model=FeatureFlagOverrideSchema,
    status_code=status.HTTP_200_OK,
)
@view_handler([RoleEnum.SYSTEM_ADMIN])
async def update_feature_flag(
    request: Request,
    flag: ManagedFeatureFlag,
    data: FeatureFlagUpdateSchema,
    service: FeatureFlagService = Depends(),
) -> FeatureFlagOverrideSchema:
    """Turns a feature flag on or off for this environment. System Admin only."""
    return await service.set_flag(flag, data.enabled)


@router.delete(
    "/{flag}",
    status_code=status.HTTP_204_NO_CONTENT,
)
@view_handler([RoleEnum.SYSTEM_ADMIN])
async def reset_feature_flag(
    request: Request,
    flag: ManagedFeatureFlag,
    service: FeatureFlagService = Depends(),
) -> None:
    """
    Removes the override for a feature flag, so the value from the
    deployment configuration applies again. System Admin only.
    """
    await service.reset_flag(flag)
