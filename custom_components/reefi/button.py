"""Resume-schedule button.

Equivalent to clearing manual mode (MMSetDelay=0) so the device's normal
schedule takes over again.
"""
from __future__ import annotations

from typing import Any

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import ReefiCoordinator


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: ReefiCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([ReefiResumeButton(coordinator)])


class ReefiResumeButton(CoordinatorEntity[ReefiCoordinator], ButtonEntity):
    _attr_has_entity_name = True
    _attr_name = "Resume Schedule"
    _attr_icon = "mdi:calendar-clock"

    def __init__(self, coordinator: ReefiCoordinator) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.entry.entry_id}_resume"

    @property
    def device_info(self) -> dict[str, Any]:
        return self.coordinator.device_info

    async def async_press(self) -> None:
        await self.coordinator.api.resume_schedule()
        await self.coordinator.async_request_refresh()
