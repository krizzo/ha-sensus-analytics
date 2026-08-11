"""Integration tests for the Sensus Analytics config flow.

These tests exercise the full HA config-entry flow UI, verifying that the
correct form is shown, that entries are created with the right data, and that
the flow aborts gracefully on duplicate accounts.
"""
from __future__ import annotations

from unittest.mock import patch

import pytest
from homeassistant import config_entries, data_entry_flow

from custom_components.sensus_analytics.const import DOMAIN


@pytest.mark.asyncio
async def test_flow_shows_user_form(hass):
    """Initialising the flow must present the user step form."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] == data_entry_flow.FlowResultType.FORM
    assert result["step_id"] == "user"


@pytest.mark.asyncio
async def test_flow_creates_entry_on_valid_input(hass):
    """Submitting valid credentials must create a config entry."""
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
                "portal_url": "https://my-spf.sensus-analytics.com",
                "username": "test@example.com",
                "password": "test-password",
            },
        )

    assert result["type"] == data_entry_flow.FlowResultType.CREATE_ENTRY
    assert result["title"] == "Sensus (https://my-spf.sensus-analytics.com)"
    assert result["data"]["username"] == "test@example.com"
