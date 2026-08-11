"""Constants for the Sensus Analytics integration."""
from logging import Logger, getLogger

LOGGER: Logger = getLogger(__package__)

# Integration Domain
DOMAIN = "sensus_analytics"

# Configuration Keys
CONF_PORTAL_URL = "portal_url"
CONF_USER_ID = "user_id"
CONF_PASSWORD = "password"

# Default Values
DEFAULT_SCAN_INTERVAL = 60  # Minutes

# API Endpoints
# URL structure confirmed via browser capture against my-spf.sensus-analytics.com.
# Users provide the full base URL (e.g. https://my-spf.sensus-analytics.com).

# Spring Security form-login endpoint — portal POSTs j_username + j_password here.
LOGIN_ENDPOINT = "/j_spring_security_check"

# Returns account number and device IDs scoped to a commodity.
# POST body: {"accountNumber": "...", "meterTypeByValue": "water"|"electric"}
ACCOUNT_DETAILS_ENDPOINT = "/account/details"

# Returns the usage widget for one device.
# POST body: {"group":"dashboard","accountNumber":"...","widgetIds":["usage"],
#             "deviceId":"...","minSize":1,"maxSize":4,
#             "touch":false,"desktop":true,"meterCount":<N>}
WIDGET_BYPAGE_ENDPOINT_FORMAT = "/{commodity}/widget/byPage"

# Commodities tracked on this portal (gas is a separate system).
SUPPORTED_COMMODITIES = ["water", "electric"]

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