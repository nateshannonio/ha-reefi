"""DataUpdateCoordinator for ReeFi.

Polls /info4 + /now.cfg every DEFAULT_SCAN_INTERVAL and exposes the merged dict
to entities. Profiles are fetched once at setup (rarely change) and refreshed
opportunistically when the user changes them in the web UI.
"""
from __future__ import annotations

import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import ReefiApi, ReefiApiError
from .const import DEFAULT_SCAN_INTERVAL, DOMAIN

_LOGGER = logging.getLogger(__name__)


class ReefiCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Coordinator that fans data out to all platforms."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, api: ReefiApi) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN} ({entry.title})",
            update_interval=DEFAULT_SCAN_INTERVAL,
        )
        self.entry = entry
        self.api = api
        self.profiles: dict[str, dict[str, int]] = {}
        self._device_info: dict[str, Any] = {}

    async def async_load_profiles(self) -> None:
        """Fetch profile definitions from the device's web UI."""
        try:
            self.profiles = await self.api.fetch_profiles()
        except ReefiApiError as err:
            _LOGGER.warning("Failed to load profiles: %s", err)
            self.profiles = {}

    @property
    def device_info(self) -> dict[str, Any]:
        return self._device_info

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            info = await self.api.fetch_info()
            state = await self.api.fetch_state()
        except ReefiApiError as err:
            raise UpdateFailed(str(err)) from err

        # Cache the immutable bits for the device registry on first poll.
        if not self._device_info and info.get("hostname"):
            self._device_info = {
                "identifiers": {(DOMAIN, info["hostname"])},
                "manufacturer": "ReeFi",
                "model": "Uno Pro",
                "name": self.entry.title,
                "sw_version": info.get("version"),
                "configuration_url": f"http://{self.entry.data['host']}",
            }

        return {**info, **state}
