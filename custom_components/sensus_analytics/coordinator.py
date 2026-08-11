"""Data Update Coordinator for Sensus Analytics."""
from __future__ import annotations

from datetime import timedelta

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import SensusApiClient, SensusApiError
from .const import DEFAULT_SCAN_INTERVAL, DOMAIN, LOGGER


class SensusDataUpdateCoordinator(DataUpdateCoordinator[dict[str, dict]]):
    """Coordinator that polls the Sensus portal and indexes meter data by meter_id.

    ``coordinator.data`` is a dict structured as::

        {
            "W-12345": {
                "meter_id": "W-12345",
                "service_type": "Water",
                "reading": 125430.5,
                "unit": "gallons",
                "continuous_flow": False,
                ...
            },
            "E-67890": {
                "meter_id": "E-67890",
                "service_type": "Electric",
                "reading": 9876.54,
                "unit": "kWh",
                ...
            },
        }

    Using ``meter_id`` as the dictionary key prevents the race condition found in
    earlier integrations where multiple meters would overwrite each other's data.
    """

    def __init__(self, hass: HomeAssistant, client: SensusApiClient) -> None:
        """Initialise the coordinator with a 60-minute poll interval."""
        super().__init__(
            hass,
            LOGGER,
            name=DOMAIN,
            # 60-minute default keeps the integration well below any portal
            # rate-limiting threshold.  Users should not reduce this below 15 min.
            update_interval=timedelta(minutes=DEFAULT_SCAN_INTERVAL),
        )
        self.client = client

    async def _async_update_data(self) -> dict[str, dict]:
        """Fetch all meter data from the Sensus portal and index by meter_id.

        Called automatically by the coordinator on every poll cycle and once
        during initial setup via ``async_config_entry_first_refresh``.

        Session-cookie expiry is handled transparently: if the portal responds
        with a 401/403 the coordinator re-authenticates once and retries the
        data fetch before giving up.  If re-authentication itself fails the
        entry is marked as requiring re-auth so HA surfaces the UI prompt.

        Raises:
            ConfigEntryAuthFailed: when the stored credentials are no longer
                accepted by the portal (triggers the HA re-auth UI).
            UpdateFailed: wraps transient :class:`SensusApiError` failures so
                HA can surface the error without crashing.
        """
        try:
            meters: list[dict] = await self.client.async_get_data()
        except SensusApiError as err:
            if "Authentication expired" not in str(err):
                raise UpdateFailed(
                    f"Error communicating with Sensus portal: {err}"
                ) from err

            # --- Session cookie has expired; attempt a single re-auth ---
            LOGGER.info(
                "Sensus session expired during poll; attempting re-authentication"
            )
            if not await self.client.async_authenticate():
                raise ConfigEntryAuthFailed(
                    "Sensus portal rejected credentials during re-authentication. "
                    "Please update your username and password."
                ) from err

            # Retry the data fetch with fresh cookies.
            try:
                meters = await self.client.async_get_data()
            except SensusApiError as retry_err:
                raise UpdateFailed(
                    f"Data fetch failed even after re-authentication: {retry_err}"
                ) from retry_err

        if not meters:
            LOGGER.warning(
                "Sensus portal returned no meter data; "
                "check account credentials and portal availability"
            )
            return {}

        indexed: dict[str, dict] = {}
        for meter in meters:
            meter_id = meter.get("meter_id")
            if not meter_id:
                LOGGER.warning(
                    "Skipping meter entry that is missing 'meter_id' field: %s", meter
                )
                continue
            indexed[str(meter_id)] = meter

        LOGGER.debug(
            "Fetched data for %d meter(s): %s",
            len(indexed),
            list(indexed.keys()),
        )
        return indexed
