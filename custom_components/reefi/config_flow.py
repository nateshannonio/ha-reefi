"""Config flow for ReeFi.

User enters host (IP or hostname). We probe /info4 to (a) confirm reachability
and (b) read gHost which we use as the unique_id so a moved IP doesn't create
a duplicate device.
"""
from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import ReefiApi, ReefiApiError
from .const import CONF_HOST, CONF_NAME, DOMAIN

_LOGGER = logging.getLogger(__name__)

STEP_USER_DATA_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_HOST): str,
        vol.Optional(CONF_NAME): str,
    }
)


class ReefiConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for ReeFi."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}

        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            session = async_get_clientsession(self.hass)
            api = ReefiApi(host, session)
            try:
                info = await api.fetch_info()
            except ReefiApiError as err:
                _LOGGER.warning("Probe of %s failed: %s", host, err)
                errors["base"] = "cannot_connect"
            else:
                hostname = info.get("hostname") or host
                await self.async_set_unique_id(hostname)
                self._abort_if_unique_id_configured(updates={CONF_HOST: host})

                title = user_input.get(CONF_NAME) or hostname
                return self.async_create_entry(
                    title=title, data={CONF_HOST: host}
                )

        return self.async_show_form(
            step_id="user",
            data_schema=STEP_USER_DATA_SCHEMA,
            errors=errors,
        )
