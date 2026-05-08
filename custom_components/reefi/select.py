"""Profile selection (applies a stored profile's channel values)."""
from __future__ import annotations

import logging
from typing import Any

from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import ReefiCoordinator

_LOGGER = logging.getLogger(__name__)

# Sentinel placeholder so HA always has *some* option to render before any
# profile is applied.
NONE_OPTION = "—"


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: ReefiCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([ReefiProfileSelect(coordinator)])


class ReefiProfileSelect(CoordinatorEntity[ReefiCoordinator], SelectEntity):
    """Select to apply one of the device's stored profiles.

    Selecting a profile pushes its channel values to the device. The current
    selection isn't readable from the device, so we track it locally; if the
    user changes channels manually it falls back to the placeholder.
    """

    _attr_has_entity_name = True
    _attr_name = "Profile"
    _attr_icon = "mdi:lightbulb-multiple"

    def __init__(self, coordinator: ReefiCoordinator) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.entry.entry_id}_profile"
        self._current: str = NONE_OPTION

    @property
    def device_info(self) -> dict[str, Any]:
        return self.coordinator.device_info

    @property
    def options(self) -> list[str]:
        return [NONE_OPTION, *self.coordinator.profiles.keys()]

    @property
    def current_option(self) -> str:
        return self._current

    async def async_select_option(self, option: str) -> None:
        if option == NONE_OPTION:
            return
        profile = self.coordinator.profiles.get(option)
        if not profile:
            # Try a refresh in case the user added a new profile in the web UI.
            await self.coordinator.async_load_profiles()
            profile = self.coordinator.profiles.get(option)
        if not profile:
            _LOGGER.error("Unknown profile %r", option)
            return

        values: dict[int, int] = {}
        for ch_key, ch_val in profile.items():
            try:
                idx = int(ch_key.replace("ch", ""))
            except ValueError:
                continue
            values[idx] = ch_val

        await self.coordinator.api.set_channels(values)
        self._current = option
        # Optimistically reflect new channel values so sliders don't snap back.
        if self.coordinator.data is not None:
            for idx, val in values.items():
                self.coordinator.data[f"ch{idx}"] = val
        self.async_write_ha_state()
        await self.coordinator.async_request_refresh()
