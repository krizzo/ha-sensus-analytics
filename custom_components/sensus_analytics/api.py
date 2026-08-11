"""Sensus Analytics API Client.

Authentication and data-fetch flow confirmed via browser capture:

1. POST /j_spring_security_check  (form fields: j_username, j_password)
   → 200 redirect to /main.html on success; JSESSIONID cookie set automatically.

2. For each commodity ("water", "electric"):
   POST /account/details  {"accountNumber": acct, "meterTypeByValue": commodity}
   → returns device IDs for that commodity.

3. For each (commodity, deviceId):
   POST /{commodity}/widget/byPage  {"widgetIds": ["usage"], "deviceId": ..., ...}
   → returns usage widget with summary (monthly value), unit, and commodity.
"""
from __future__ import annotations

import aiohttp
import asyncio
from .const import (
    LOGGER,
    LOGIN_ENDPOINT,
    ACCOUNT_DETAILS_ENDPOINT,
    WIDGET_BYPAGE_ENDPOINT_FORMAT,
    SUPPORTED_COMMODITIES,
)


class SensusApiError(Exception):
    """Exception raised for Sensus Analytics API errors."""


class SensusApiClient:
    """Main API Client for Sensus Analytics."""

    def __init__(
            self,
            base_url: str,
            username: str,
            password: str,
            session: aiohttp.ClientSession,
    ) -> None:
        """Initialize the API client."""
        self._base_url = base_url.rstrip("/")
        self._username = username
        self._password = password
        self._session = session
        # Account number is discovered from /account/details after first auth.
        self._account_number: str | None = None

    async def async_authenticate(self) -> bool:
        """Authenticate with the Sensus portal via Spring Security form login.

        POSTs j_username / j_password to /j_spring_security_check.  A successful
        login redirects to /main.html; the JSESSIONID cookie is stored automatically
        by aiohttp's cookie_jar for all subsequent requests.
        """
        url = f"{self._base_url}{LOGIN_ENDPOINT}"
        payload = {
            "j_username": self._username,
            "j_password": self._password,
        }

        try:
            async with asyncio.timeout(10):
                response = await self._session.post(url, data=payload)

                # Successful login redirects away from /login.
                if response.status == 200 and "login" not in str(response.url):
                    LOGGER.debug("Successfully authenticated with Sensus portal")
                    return True

                LOGGER.error("Authentication failed: check username and password")
                return False

        except Exception as err:  # noqa: BLE001
            LOGGER.error("Error connecting to Sensus portal: %s", err)
            return False

    async def _async_get_account_details(self, commodity: str) -> dict:
        """POST /account/details for a given commodity.

        Returns the full response dict including ``account`` and ``devices``.
        Raises SensusApiError on HTTP or auth errors.
        """
        url = f"{self._base_url}{ACCOUNT_DETAILS_ENDPOINT}"
        payload: dict = {}
        if self._account_number:
            payload["accountNumber"] = self._account_number
        payload["meterTypeByValue"] = commodity

        try:
            async with asyncio.timeout(10):
                resp = await self._session.post(url, json=payload)
                if resp.status in (401, 403):
                    raise SensusApiError(
                        "Authentication expired or invalid; re-authentication required"
                    )
                resp.raise_for_status()
                return await resp.json()
        except asyncio.TimeoutError as err:
            raise SensusApiError("Timeout fetching account details") from err
        except aiohttp.ClientResponseError as err:
            raise SensusApiError(
                f"HTTP error fetching account details: {err.status} {err.message}"
            ) from err
        except SensusApiError:
            raise
        except Exception as err:  # noqa: BLE001
            raise SensusApiError(f"Unexpected error fetching account details: {err}") from err

    async def _async_get_usage_widget(
        self, commodity: str, device_id: str, meter_count: int
    ) -> dict | None:
        """POST /{commodity}/widget/byPage for the 'usage' widget of one device.

        Returns the usage widget dict, or None if the portal returned no data.
        Raises SensusApiError on HTTP or auth errors.
        """
        url = f"{self._base_url}{WIDGET_BYPAGE_ENDPOINT_FORMAT.format(commodity=commodity)}"
        payload = {
            "group": "dashboard",
            "accountNumber": self._account_number,
            "widgetIds": ["usage"],
            "deviceId": device_id,
            "minSize": 1,
            "maxSize": 4,
            "touch": False,
            "desktop": True,
            "meterCount": meter_count,
        }

        try:
            async with asyncio.timeout(10):
                resp = await self._session.post(url, json=payload)
                if resp.status in (401, 403):
                    raise SensusApiError(
                        "Authentication expired or invalid; re-authentication required"
                    )
                resp.raise_for_status()
                raw = await resp.json()
        except asyncio.TimeoutError as err:
            raise SensusApiError(
                f"Timeout fetching usage widget for {commodity}/{device_id}"
            ) from err
        except aiohttp.ClientResponseError as err:
            raise SensusApiError(
                f"HTTP error fetching usage widget: {err.status} {err.message}"
            ) from err
        except SensusApiError:
            raise
        except Exception as err:  # noqa: BLE001
            raise SensusApiError(
                f"Unexpected error fetching usage widget: {err}"
            ) from err

        widget_list = raw.get("widgetList", [])
        for widget in widget_list:
            if widget.get("id") == "usage":
                return widget
        return None

    async def async_get_data(self) -> list[dict]:
        """Fetch current-month usage for every meter on the account.

        Flow (confirmed from browser capture):
          For each commodity in SUPPORTED_COMMODITIES:
            1. POST /account/details → discover device IDs for that commodity.
            2. For each device: POST /{commodity}/widget/byPage?widgetIds=usage
               → extract summary (monthly total) + unit.

        Returns a list of meter dicts, each containing:
            meter_id      - portal device ID string
            service_type  - "Water" or "Electric"
            reading       - current-month usage total (float)
            unit          - "GAL" or "KWH" (as returned by the portal)
            commodity     - lowercase commodity string ("water" / "electric")

        Raises:
            SensusApiError: on auth expiry, timeouts, or unexpected responses.
        """
        meters: list[dict] = []

        for commodity in SUPPORTED_COMMODITIES:
            details = await self._async_get_account_details(commodity)

            # Cache account number from first successful response.
            if not self._account_number:
                acct = details.get("account", {}).get("accountNumber")
                if acct:
                    self._account_number = str(acct)

            devices: dict = details.get("devices", {})
            device_ids = list(devices.keys())
            meter_count = len(device_ids)

            if not device_ids:
                LOGGER.debug("No %s devices found for this account", commodity)
                continue

            for device_id in device_ids:
                widget = await self._async_get_usage_widget(commodity, device_id, meter_count)
                if widget is None:
                    LOGGER.warning(
                        "No usage widget returned for %s device %s", commodity, device_id
                    )
                    continue

                data = widget.get("data", {})
                meters.append({
                    "meter_id":     device_id,
                    "service_type": commodity.capitalize(),
                    "reading":      data.get("summary"),
                    "unit":         data.get("from"),
                    "commodity":    commodity,
                    "label":        devices[device_id].get("label"),
                })
                LOGGER.debug(
                    "Fetched %s device %s: %s %s",
                    commodity, device_id, data.get("summary"), data.get("from"),
                )

        return meters