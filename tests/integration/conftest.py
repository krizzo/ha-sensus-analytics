"""Shared fixtures for Sensus Analytics integration tests."""
from __future__ import annotations

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.sensus_analytics.const import DOMAIN


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Enable custom integrations for every test in this package.

    ``enable_custom_integrations`` is provided by
    pytest-homeassistant-custom-component and gates whether HA will load
    components from ``custom_components/``.
    """
    yield


@pytest.fixture
def mock_config_entry() -> MockConfigEntry:
    """A pre-built config entry representing a single Sensus portal account."""
    return MockConfigEntry(
        domain=DOMAIN,
        title="Sensus (https://my-spf.sensus-analytics.com)",
        data={
            "portal_url": "https://my-spf.sensus-analytics.com",
            "username": "test@example.com",
            "password": "test-password",
        },
        unique_id="test@example.com",
    )


@pytest.fixture
def mock_coordinator_data() -> dict:
    """Minimal two-meter coordinator payload used across integration tests.

    Covers:
    - A Water meter with a ``continuous_flow`` flag (triggers leak sensor).
    - An Electric meter without a flow flag (no leak sensor created).
    """
    return {
        "W-12345": {
            "meter_id": "W-12345",
            "account_number": "ACC-001",
            "service_type": "Water",
            "reading": 125430.5,
            "unit": "gallons",
            "read_date": "2024-01-15T10:30:00",
            "continuous_flow": False,
            "description": "Culinary Water",
        },
        "E-67890": {
            "meter_id": "E-67890",
            "account_number": "ACC-001",
            "service_type": "Electric",
            "reading": 9876.54,
            "unit": "kWh",
            "read_date": "2024-01-15T10:30:00",
        },
    }
