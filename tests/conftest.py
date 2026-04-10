"""Global fixtures for Sensus Analytics integration."""
import pytest
from unittest.mock import patch
from pytest_homeassistant_custom_component.common import MockConfigEntry
from custom_components.sensus_analytics.const import DOMAIN

@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Enable custom integrations for testing."""
    yield

@pytest.fixture
def mock_config_entry() -> MockConfigEntry:
    """Return a mock config entry."""
    return MockConfigEntry(
        domain=DOMAIN,
        title="Sensus (spanishfork)",
        data={
            "portal_subdomain": "spanishfork",
            "username": "test@example.com",
            "password": "test-password",
        },
        unique_id="test@example.com",
    )