"""Integration tests for Sensus Analytics config-entry setup and unload.

These tests verify the full lifecycle of an entry: authentication before
first data refresh, entity registration across sensor and binary_sensor
platforms, graceful failure on bad credentials, and coordinator re-auth.
"""
from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.config_entries import ConfigEntryState

from custom_components.sensus_analytics.api import SensusApiError
from custom_components.sensus_analytics.const import DOMAIN


# ---------------------------------------------------------------------------
# Helpers shared within this module
# ---------------------------------------------------------------------------

_AUTH_OK = patch(
    "custom_components.sensus_analytics.api.SensusApiClient.async_authenticate",
    return_value=True,
)


def _coordinator_patch(data: dict):
    return patch(
        "custom_components.sensus_analytics.coordinator"
        ".SensusDataUpdateCoordinator._async_update_data",
        return_value=data,
    )


# ---------------------------------------------------------------------------
# Entry lifecycle
# ---------------------------------------------------------------------------

async def test_setup_and_unload_entry(hass, mock_config_entry, mock_coordinator_data):
    """Full setup registers sensors + leak binary sensor; unload tears them down."""
    mock_config_entry.add_to_hass(hass)

    with _AUTH_OK, _coordinator_patch(mock_coordinator_data):
        await hass.config_entries.async_setup(mock_config_entry.entry_id)
        await hass.async_block_till_done()

    assert mock_config_entry.state == ConfigEntryState.LOADED

    # Both meters must be present as sensor entities.
    sensor_ids = hass.states.async_entity_ids("sensor")
    assert len(sensor_ids) == 2, f"Expected 2 sensors, got: {sensor_ids}"

    # Water meter carries total_increasing state class (Energy Dashboard).
    water_id = next(e for e in sensor_ids if "culinary" in e or "w_12345" in e)
    assert hass.states.get(water_id).attributes["state_class"] == "total_increasing"

    # The Water meter has continuous_flow → one leak binary sensor.
    leak_ids = hass.states.async_entity_ids("binary_sensor")
    assert len(leak_ids) == 1

    # Unload cleans up all entities.
    assert await hass.config_entries.async_unload(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    assert mock_config_entry.state == ConfigEntryState.NOT_LOADED


# ---------------------------------------------------------------------------
# Phase 1 — Authentication & cookie-gathering
# ---------------------------------------------------------------------------

async def test_bad_credentials_set_entry_to_setup_error(hass, mock_config_entry):
    """Failed authentication must transition the entry to SETUP_ERROR.

    This verifies that __init__ calls async_authenticate() *before* the
    coordinator's first refresh and surfaces ConfigEntryAuthFailed so HA can
    show the re-auth UI.
    """
    mock_config_entry.add_to_hass(hass)

    with patch(
        "custom_components.sensus_analytics.api.SensusApiClient.async_authenticate",
        return_value=False,
    ):
        await hass.config_entries.async_setup(mock_config_entry.entry_id)
        await hass.async_block_till_done()

    assert mock_config_entry.state == ConfigEntryState.SETUP_ERROR


async def test_authenticate_is_called_before_first_data_fetch(
    hass, mock_config_entry, mock_coordinator_data
):
    """async_authenticate must run before the coordinator pulls any meter data.

    Validates the cookie-capture ordering: auth POST → Set-Cookie stored in
    session.cookie_jar → data GET carries those cookies.
    """
    mock_config_entry.add_to_hass(hass)
    call_order: list[str] = []

    async def _track_auth(*_a, **_kw) -> bool:
        call_order.append("authenticate")
        return True

    async def _track_fetch(*_a, **_kw) -> dict:
        call_order.append("fetch")
        return mock_coordinator_data

    with (
        patch(
            "custom_components.sensus_analytics.api.SensusApiClient.async_authenticate",
            side_effect=_track_auth,
        ),
        patch(
            "custom_components.sensus_analytics.coordinator"
            ".SensusDataUpdateCoordinator._async_update_data",
            side_effect=_track_fetch,
        ),
    ):
        await hass.config_entries.async_setup(mock_config_entry.entry_id)
        await hass.async_block_till_done()

    assert call_order[0] == "authenticate", (
        f"authenticate must precede fetch; got order: {call_order}"
    )
    assert "fetch" in call_order


async def test_coordinator_reauths_on_session_expiry(
    hass, mock_config_entry, mock_coordinator_data
):
    """Coordinator re-authenticates when async_get_data signals a 401 expiry.

    On session expiry:
    1. First async_get_data call raises SensusApiError("Authentication expired").
    2. Coordinator calls async_authenticate once.
    3. Coordinator retries async_get_data and succeeds.
    """
    mock_config_entry.add_to_hass(hass)

    with _AUTH_OK, _coordinator_patch(mock_coordinator_data):
        await hass.config_entries.async_setup(mock_config_entry.entry_id)
        await hass.async_block_till_done()

    assert mock_config_entry.state == ConfigEntryState.LOADED
    coordinator = mock_config_entry.runtime_data

    auth_mock = AsyncMock(return_value=True)
    get_data_mock = AsyncMock(side_effect=[
        SensusApiError("Authentication expired or invalid; re-authentication required"),
        list(mock_coordinator_data.values()),
    ])

    with (
        patch.object(coordinator.client, "async_authenticate", auth_mock),
        patch.object(coordinator.client, "async_get_data", get_data_mock),
    ):
        result = await coordinator._async_update_data()

    auth_mock.assert_awaited_once()
    assert get_data_mock.await_count == 2
    assert "W-12345" in result
