"""Test Sensus Analytics config flow."""
from unittest.mock import patch
import pytest
from homeassistant import config_entries, data_entry_flow
from custom_components.sensus_analytics.const import DOMAIN


@pytest.mark.asyncio
async def test_flow_init(hass):
    """Test the initial step of the config flow."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] == data_entry_flow.FlowResultType.FORM
    assert result["step_id"] == "user"


@pytest.mark.asyncio
async def test_flow_success(hass):
    """Test successful flow completion."""
    # Mock the API authentication so it always returns True
    with patch(
            "custom_components.sensus_analytics.api.SensusApiClient.async_authenticate",
            return_value=True,
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                "portal_subdomain": "spanishfork",
                "username": "test@example.com",
                "password": "test-password",
            },
        )

        assert result["type"] == data_entry_flow.FlowResultType.CREATE_ENTRY
        assert result["title"] == "Sensus (spanishfork)"
        assert result["data"]["username"] == "test@example.com"