"""Constants for the Sensus Analytics integration."""
from logging import Logger, getLogger

LOGGER: Logger = getLogger(__package__)

# Integration Domain
DOMAIN = "sensus_analytics"

# Configuration Keys
CONF_PORTAL_SUBDOMAIN = "portal_subdomain"
CONF_USER_ID = "user_id"
CONF_PASSWORD = "password"

# Default Values
DEFAULT_SCAN_INTERVAL = 60  # Minutes

# API Endpoints
# Note: Sensus appears to use a subdomain-based URL structure
#       We may need to take a raw URL instead if this doesn't work and people use this.
BASE_URL_FORMAT = "https://my-{subdomain}.sensus-analytics.com"
LOGIN_ENDPOINT = "/login.html"
DATA_ENDPOINT = "/api/v1/usage" # Need to verify this against the portal's XHR requests

# Platforms supported
PLATFORMS = ["sensor", "binary_sensor"]

# Attributes & Units
ATTR_METER_ID = "meter_id"
ATTR_ACCOUNT_NUMBER = "account_number"
ATTR_SERVICE_TYPE = "service_type"

# Device Classes & Icons
ICON_WATER = "mdi:water"
ICON_GAS = "mdi:fire"
ICON_ELECTRIC = "mdi:flash"