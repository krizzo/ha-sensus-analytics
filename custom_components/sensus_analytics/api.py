"""Sensus Analytics API Client."""
from __future__ import annotations

import aiohttp
import async_timeout
from .const import LOGGER, BASE_URL_FORMAT


class SensusApiClient:
    """Main API Client for Sensus Analytics."""

    def __init__(
            self,
            subdomain: str,
            username: str,
            password: str,
            session: aiohttp.ClientSession
    ) -> None:
        """Initialize the API client."""
        self._subdomain = subdomain
        self._username = username
        self._password = password
        self._session = session
        # Build the base URL from the subdomain we may need to take a raw URL instead
        self._base_url = BASE_URL_FORMAT.format(subdomain=subdomain)

    async def async_authenticate(self) -> bool:
        """Test if we can log into the portal.

        This is used by the Config Flow to verify credentials.
        """
        url = f"{self._base_url}/login.html"
        payload = {
            "username": self._username,
            "password": self._password,
            "rememberMe": "true"
        }

        try:
            async with async_timeout.timeout(10):
                response = await self._session.post(url, data=payload)

                # Sensus usually redirects to index/dashboard on success
                # or stays on login/shows error on failure.
                if response.status == 200 and "login" not in str(response.url):
                    LOGGER.debug("Successfully authenticated with Sensus")
                    return True

                LOGGER.error("Authentication failed: Check username and password")
                return False

        except Exception as err:
            LOGGER.error("Error connecting to Sensus: %s", err)
            return False

    async def async_get_data(self) -> dict:
        """Fetch the latest meter data from the portal."""
        # This will be expanded once we map the exact XHR endpoints
        # for usage and meter identifiers.
        url = f"{self._base_url}/api/v1/usage"  # Placeholder for actual endpoint

        async with async_timeout.timeout(10):
            response = await self._session.get(url)
            response.raise_for_status()
            return await response.json()