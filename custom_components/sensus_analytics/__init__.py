"""Sensus Analytics Home Assistant Integration.

Wires together the API client, the DataUpdateCoordinator, and the sensor /
binary_sensor platforms.  One config entry corresponds to one Sensus portal
account, which may expose any number of meters.
"""
from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import SensusApiClient
from .const import CONF_PORTAL_URL, LOGGER, PLATFORMS
from .coordinator import SensusDataUpdateCoordinator


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Sensus Analytics from a config entry.

    Steps performed:
    1. Build an authenticated :class:`SensusApiClient` using the credentials
       stored in the config entry.
    2. Create a :class:`SensusDataUpdateCoordinator` and perform the first
       data refresh.  If the portal is unreachable the setup fails cleanly and
       HA will retry automatically.
    3. Store the coordinator in ``entry.runtime_data`` so platform modules can
       retrieve it without touching ``hass.data``.
    4. Forward entry setup to every platform listed in :data:`PLATFORMS`.
    """
    session = async_get_clientsession(hass)

    client = SensusApiClient(
        base_url=entry.data[CONF_PORTAL_URL],
        username=entry.data[CONF_USERNAME],
        password=entry.data[CONF_PASSWORD],
        session=session,
    )

    # --- Phase 1: Authentication & cookie capture ----------------------------
    # aiohttp stores the Set-Cookie headers from the login response in
    # session.cookie_jar automatically.  All subsequent calls on the same
    # session object (including every coordinator poll) will carry those
    # cookies, so we only need to authenticate once per HA restart.
    #
    # If the credentials are wrong we raise ConfigEntryAuthFailed so HA shows
    # the re-auth UI instead of repeatedly retrying with bad credentials.
    if not await client.async_authenticate():
        raise ConfigEntryAuthFailed(
            "Could not authenticate with the Sensus portal. "
            "Please verify your subdomain, username, and password."
        )

    coordinator = SensusDataUpdateCoordinator(hass, client)

    # Fetch data before platforms are set up so entity initial states are
    # available immediately.  Raises ConfigEntryNotReady on failure.
    await coordinator.async_config_entry_first_refresh()

    entry.runtime_data = coordinator

    LOGGER.debug(
        "Sensus Analytics entry '%s' loaded with %d meter(s)",
        entry.title,
        len(coordinator.data),
    )

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a Sensus Analytics config entry.

    Delegates to HA's platform unload helper which calls ``async_unload_entry``
    in each platform module (sensor, binary_sensor) and deregisters all entities.
    """
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
