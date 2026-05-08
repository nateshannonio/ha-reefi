"""Channel brightness number entities (read/write)."""
from __future__ import annotations

from typing import Any

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import CHANNEL_MAX, CHANNEL_MIN, CHANNELS, DOMAIN
from .coordinator import ReefiCoordinator


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: ReefiCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        ReefiChannelNumber(coordinator, idx, key, label, icon)
        for idx, (key, label, icon) in enumerate(CHANNELS)
    )


class ReefiChannelNumber(CoordinatorEntity[ReefiCoordinator], NumberEntity):
    """A single LED channel exposed as a 0-1000 slider."""

    _attr_has_entity_name = True
    _attr_mode = NumberMode.SLIDER
    _attr_native_min_value = CHANNEL_MIN
    _attr_native_max_value = CHANNEL_MAX
    _attr_native_step = 1

    def __init__(
        self,
        coordinator: ReefiCoordinator,
        index: int,
        key: str,
        label: str,
        icon: str,
    ) -> None:
        super().__init__(coordinator)
        self._index = index
        self._key = key
        self._attr_name = label
        self._attr_icon = icon
        self._attr_unique_id = f"{coordinator.entry.entry_id}_{key}"

    @property
    def device_info(self) -> dict[str, Any]:
        return self.coordinator.device_info

    @property
    def native_value(self) -> float | None:
        value = (self.coordinator.data or {}).get(self._key)
        return float(value) if value is not None else None

    async def async_set_native_value(self, value: float) -> None:
        """Apply a new channel value to the device, then refresh state."""
        await self.coordinator.api.set_channel(self._index, int(value))
        # Apply optimistic update so the UI doesn't snap back during the next poll.
        if self.coordinator.data is not None:
            self.coordinator.data[self._key] = int(value)
            self.async_write_ha_state()
        await self.coordinator.async_request_refresh()
