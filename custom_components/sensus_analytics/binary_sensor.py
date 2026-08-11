"""Sensus Analytics Binary Sensor Platform — Leak / Continuous-Flow Detection.

Creates one binary sensor per meter that exposes a ``continuous_flow`` flag in
its portal data.  The sensor reports ``True`` (Problem) when the meter has
detected uninterrupted flow, which may indicate a water leak or a stuck valve.
"""
from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import ATTR_METER_ID, ATTR_SERVICE_TYPE, ICON_WATER, LOGGER
from .coordinator import SensusDataUpdateCoordinator


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Sensus Analytics binary sensors from a config entry.

    A :class:`SensusLeakSensor` is only created for meters that explicitly
    include a ``continuous_flow`` key in their portal data.  Meters that do not
    report flow data are silently skipped.
    """
    coordinator: SensusDataUpdateCoordinator = entry.runtime_data

    entities = [
        SensusLeakSensor(coordinator, entry, meter_id)
        for meter_id, meter_data in coordinator.data.items()
        if "continuous_flow" in meter_data
    ]

    LOGGER.debug("Setting up %d Sensus leak binary sensor(s)", len(entities))
    async_add_entities(entities)


class SensusLeakSensor(
    CoordinatorEntity[SensusDataUpdateCoordinator], BinarySensorEntity
):
    """Binary sensor that signals continuous / uninterrupted meter flow.

    Maps to ``BinarySensorDeviceClass.MOISTURE`` so Home Assistant treats an
    active state as a *Problem* and surfaces it prominently in the UI and in
    notification automations.
    """

    _attr_device_class = BinarySensorDeviceClass.MOISTURE
    _attr_has_entity_name = True
    _attr_icon = ICON_WATER

    def __init__(
        self,
        coordinator: SensusDataUpdateCoordinator,
        entry: ConfigEntry,
        meter_id: str,
    ) -> None:
        """Initialise the leak sensor from coordinator data."""
        super().__init__(coordinator)
        self._meter_id = meter_id

        meter_data = coordinator.data[meter_id]
        service_type: str = meter_data.get("service_type", "Water")

        # Append "_leak" suffix to distinguish from the usage sensor for the
        # same meter while still sharing the same entry_id namespace.
        self._attr_unique_id = f"{entry.entry_id}_{meter_id}_leak"
        self._attr_name = (
            meter_data.get("description", f"{service_type} Meter {meter_id}")
            + " Continuous Flow"
        )

    # ------------------------------------------------------------------
    # CoordinatorEntity overrides
    # ------------------------------------------------------------------

    @property
    def is_on(self) -> bool | None:
        """Return True when continuous flow is detected (potential leak).

        Returns ``None`` if the portal no longer includes the flag for this
        meter so Home Assistant shows the sensor as unavailable rather than
        falsely reporting no leak.
        """
        data = self.coordinator.data.get(self._meter_id, {})
        value = data.get("continuous_flow")
        if value is None:
            return None
        return bool(value)

    @property
    def extra_state_attributes(self) -> dict:
        """Expose meter identification attributes."""
        data = self.coordinator.data.get(self._meter_id, {})
        return {
            ATTR_METER_ID: self._meter_id,
            ATTR_SERVICE_TYPE: data.get("service_type"),
        }
