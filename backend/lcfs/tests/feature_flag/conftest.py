import pytest
from unittest.mock import AsyncMock, MagicMock

from lcfs.web.api.feature_flag.repo import FeatureFlagOverrideRepository
from lcfs.web.api.feature_flag.services import FeatureFlagService


@pytest.fixture
def mock_feature_flag_service():
    return MagicMock(spec=FeatureFlagService)


@pytest.fixture
def mock_feature_flag_repo():
    return AsyncMock(spec=FeatureFlagOverrideRepository)


@pytest.fixture
def feature_flag_service(mock_feature_flag_repo):
    service = FeatureFlagService.__new__(FeatureFlagService)
    service.repo = mock_feature_flag_repo
    return service
