"""Sensus Analytics Sensor Platform.

Dynamically creates one sensor entity per meter found in the coordinator's data,
covering Water, Electric, and Gas service types.
"""
from __future__ import annotations

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfEnergy, UnitOfVolume
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import (
    ATTR_ACCOUNT_NUMBER,
    ATTR_METER_ID,
    ATTR_SERVICE_TYPE,
    ICON_ELECTRIC,
    ICON_GAS,
    ICON_WATER,
    LOGGER,
)
from .coordinator import SensusDataUpdateCoordinator

# ---------------------------------------------------------------------------
# Service type → HA sensor configuration mapping
# ---------------------------------------------------------------------------
# The portal uses these exact strings in the "service_type" field.
# Extend this dict when adding Gas or additional service types.
_SERVICE_TYPE_MAP: dict[str, dict] = {
    "Water": {
        "device_class": SensorDeviceClass.WATER,
        "unit": UnitOfVolume.GALLONS,
        "icon": ICON_WATER,
    },
    "Electric": {
        "device_class": SensorDeviceClass.ENERGY,
        "unit": UnitOfEnergy.KILO_WATT_HOUR,
        "icon": ICON_ELECTRIC,
    },
    "Gas": {
        "device_class": SensorDeviceClass.GAS,
        "unit": UnitOfVolume.CUBIC_FEET,
        "icon": ICON_GAS,
    },
}
_DEFAULT_SERVICE_CONFIG = _SERVICE_TYPE_MAP["Water"]


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Sensus Analytics sensor entities from a config entry.

    One :class:`SensusSensor` is created for every meter_id present in the
    coordinator's data dict at the time of setup.
    """
    coordinator: SensusDataUpdateCoordinator = entry.runtime_data

    entities = [
        SensusSensor(coordinator, entry, meter_id)
        for meter_id in coordinator.data
    ]

    LOGGER.debug("Setting up %d Sensus sensor(s)", len(entities))
    async_add_entities(entities)


class SensusSensor(CoordinatorEntity[SensusDataUpdateCoordinator], SensorEntity):
    """Sensor entity representing a single Sensus meter's cumulative usage.

    The sensor is configured with ``state_class = TOTAL_INCREASING`` so that
    Home Assistant's Energy Dashboard can ingest the readings directly, perform
    automatic delta calculations, and apply tier-based cost analysis.
    """

    _attr_state_class = SensorStateClass.TOTAL_INCREASING
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: SensusDataUpdateCoordinator,
        entry: ConfigEntry,
        meter_id: str,
    ) -> None:
        """Initialise the sensor from coordinator data."""
        super().__init__(coordinator)
        self._meter_id = meter_id

        meter_data = coordinator.data[meter_id]
        service_type: str = meter_data.get("service_type", "Water")
        config = _SERVICE_TYPE_MAP.get(service_type, _DEFAULT_SERVICE_CONFIG)

        # Composite unique_id prevents collisions when multiple accounts or
        # meters of the same type are linked to the same HA instance.
        self._attr_unique_id = f"{entry.entry_id}_{meter_id}"

        # Prefer a human-friendly description from the portal; fall back to a
        # generated name so every meter is always identifiable.
        self._attr_name = (
            meter_data.get("description")
            or f"{service_type} Meter {meter_id}"
        )

        self._attr_device_class = config["device_class"]
        self._attr_native_unit_of_measurement = config["unit"]
        self._attr_icon = config["icon"]

    # ------------------------------------------------------------------
    # CoordinatorEntity overrides
    # ------------------------------------------------------------------

    @property
    def native_value(self) -> float | None:
        """Return the current cumulative meter reading (odometer value)."""
        return self.coordinator.data.get(self._meter_id, {}).get("reading")

    @property
    def extra_state_attributes(self) -> dict:
        """Expose additional portal metadata as entity attributes."""
        data = self.coordinator.data.get(self._meter_id, {})
        return {
            ATTR_METER_ID: self._meter_id,
            ATTR_ACCOUNT_NUMBER: data.get("account_number"),
            ATTR_SERVICE_TYPE: data.get("service_type"),
            "read_date": data.get("read_date"),
            "unit": data.get("unit"),
        }
