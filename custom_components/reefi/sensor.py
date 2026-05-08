"""Read-only sensors for a ReeFi device."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import PERCENTAGE, REVOLUTIONS_PER_MINUTE, UnitOfPower, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import ReefiCoordinator


@dataclass(frozen=True, kw_only=True)
class ReefiSensorEntityDescription(SensorEntityDescription):
    value_fn: Callable[[dict[str, Any]], Any]


# Convert device's reported Fahrenheit to native Fahrenheit (HA converts to user's
# preferred unit automatically). Reefi reports its internal heatsink temp; high.
SENSORS: tuple[ReefiSensorEntityDescription, ...] = (
    ReefiSensorEntityDescription(
        key="temperature",
        translation_key="temperature",
        name="Temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.FAHRENHEIT,
        value_fn=lambda d: d.get("temperature_f"),
    ),
    ReefiSensorEntityDescription(
        key="power",
        translation_key="power",
        name="Power",
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfPower.WATT,
        value_fn=lambda d: d.get("power_w"),
    ),
    ReefiSensorEntityDescription(
        key="fan_rpm",
        translation_key="fan_rpm",
        name="Fan Speed",
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=REVOLUTIONS_PER_MINUTE,
        icon="mdi:fan",
        value_fn=lambda d: d.get("fan_rpm"),
    ),
    ReefiSensorEntityDescription(
        key="fan_pct",
        translation_key="fan_pct",
        name="Fan Duty",
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=PERCENTAGE,
        icon="mdi:fan-chevron-up",
        value_fn=lambda d: d.get("fan_pct"),
    ),
    ReefiSensorEntityDescription(
        key="moon_phase",
        translation_key="moon_phase",
        name="Moon Phase",
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=PERCENTAGE,
        icon="mdi:moon-waning-crescent",
        value_fn=lambda d: d.get("moon_phase"),
    ),
    ReefiSensorEntityDescription(
        key="mode",
        translation_key="mode",
        name="Mode",
        icon="mdi:lightbulb-on",
        value_fn=lambda d: d.get("mode"),
    ),
    ReefiSensorEntityDescription(
        key="runtime",
        translation_key="runtime",
        name="Uptime",
        icon="mdi:timer-outline",
        entity_registry_enabled_default=False,
        value_fn=lambda d: d.get("runtime"),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: ReefiCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        ReefiSensor(coordinator, description) for description in SENSORS
    )


class ReefiSensor(CoordinatorEntity[ReefiCoordinator], SensorEntity):
    entity_description: ReefiSensorEntityDescription
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: ReefiCoordinator,
        description: ReefiSensorEntityDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{coordinator.entry.entry_id}_{description.key}"

    @property
    def device_info(self) -> dict[str, Any]:
        return self.coordinator.device_info

    @property
    def native_value(self) -> Any:
        return self.entity_description.value_fn(self.coordinator.data or {})
