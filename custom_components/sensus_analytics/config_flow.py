"""Config flow for Sensus Analytics integration."""
from __future__ import annotations

from typing import Any
import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import CONF_PORTAL_SUBDOMAIN, DOMAIN, LOGGER

# Define the schema for the UI form
DATA_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_PORTAL_SUBDOMAIN): str,
        vol.Required(CONF_USERNAME): str,
        vol.Required(CONF_PASSWORD): str,
    }
)


class SensusAnalyticsConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Sensus Analytics."""

    VERSION = 1

    async def async_step_user(
            self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the initial step."""
        errors: dict[str, str] = {}

        if user_input is not None:
            # unique_id prevents duplicate installations of the same account
            await self.async_set_unique_id(user_input[CONF_USERNAME].lower())
            self._abort_if_unique_id_configured()

            # TODO: Add a call to your API class here to validate credentials
            # if not valid: errors["base"] = "invalid_auth"

            if not errors:
                return self.async_create_entry(
                    title=f"Sensus ({user_input[CONF_PORTAL_SUBDOMAIN]})",
                    data=user_input,
                )

        return self.async_show_form(
            step_id="user", data_schema=DATA_SCHEMA, errors=errors
        )