"""Async HTTP client for ReeFi devices.

The device exposes a tiny CGI-style API:
  GET /info4         -> 'gHost=...,gVer=...,gT=54.6,gW=78,gRPM=2166,...'
  GET /now.cfg       -> state with cMode=, cMoon=, nowch0=, nowch1=, ...
  GET /Lrequests?NoUpdate=Save&{params}  -> body 'success' on apply
  GET /              -> HTML page; profiles are embedded in a JS string

Profiles look like:  new_values_p("p0_name=Maintenance,p0_ch0=0,p0_ch1=...,p1_name=...")
"""
from __future__ import annotations

import logging
import re
from typing import Any

import aiohttp
from yarl import URL

from .const import CHANNELS, HTTP_TIMEOUT

_LOGGER = logging.getLogger(__name__)


class ReefiApiError(Exception):
    """Raised when a request to the device fails."""


class ReefiApi:
    """Thin async wrapper around the ReeFi HTTP endpoints."""

    def __init__(self, host: str, session: aiohttp.ClientSession) -> None:
        self._host = host
        self._session = session
        self._base = URL(f"http://{host}")

    async def _get(self, path: str, params: dict[str, Any] | None = None) -> str:
        url = self._base / path.lstrip("/")
        try:
            async with self._session.get(
                url, params=params, timeout=aiohttp.ClientTimeout(total=HTTP_TIMEOUT)
            ) as resp:
                resp.raise_for_status()
                return await resp.text()
        except aiohttp.ClientError as err:
            raise ReefiApiError(f"GET {url} failed: {err}") from err
        except TimeoutError as err:
            raise ReefiApiError(f"GET {url} timed out") from err

    async def fetch_info(self) -> dict[str, Any]:
        """Fetch /info4 and parse to a dict.

        Returns keys depending on what the device populates: hostname, version,
        ip, sd_date, date, runtime, temperature_f, power_w, fan_rpm, fan_pct.
        """
        body = await self._get("info4")
        parts = _parse_kv(body)
        return {
            "hostname": parts.get("gHost"),
            "version": parts.get("gVer"),
            "ip": parts.get("gIP"),
            "sd_date": parts.get("gSD"),
            "date": parts.get("gDate"),
            "runtime": parts.get("gRT"),
            "temperature_f": _maybe_float(parts.get("gT")),
            "power_w": _maybe_float(parts.get("gW")),
            "fan_rpm": _maybe_int(parts.get("gRPM")),
            "fan_pct": _maybe_int(parts.get("gFP")),
        }

    async def fetch_state(self) -> dict[str, Any]:
        """Fetch /now.cfg and parse mode/moon/channel values."""
        body = await self._get("now.cfg")
        parts = _parse_kv(body)
        data: dict[str, Any] = {
            "mode": parts.get("cMode"),
            "moon_phase": _maybe_int(parts.get("cMoon")),
        }
        for key, _label, _icon in CHANNELS:
            data[key] = _maybe_int(parts.get(f"now{key}"))
        return data

    async def fetch_profiles(self) -> dict[str, dict[str, int]]:
        """Scrape the device's web UI for stored profile definitions.

        Returns ``{profile_name: {ch0: int, ch1: int, ...}}`` for up to 20 slots.
        """
        body = await self._get("/")
        match = re.search(r'new_values_p\("([^"]+)"\)', body)
        if not match:
            _LOGGER.warning("[%s] no profile data found in web UI", self._host)
            return {}

        pairs = _parse_kv(match.group(1))
        profiles: dict[str, dict[str, int]] = {}
        for i in range(20):
            name = pairs.get(f"p{i}_name")
            if not name:
                continue
            channels: dict[str, int] = {}
            for ch in range(9):
                val = pairs.get(f"p{i}_ch{ch}")
                if val is not None:
                    try:
                        channels[f"ch{ch}"] = int(val)
                    except ValueError:
                        pass
            if channels:
                profiles[name] = channels
        return profiles

    async def apply_command(self, params: dict[str, Any]) -> None:
        """POST equivalent: /Lrequests?NoUpdate=Save&... and verify 'success'."""
        full_params = {"NoUpdate": "Save", **params}
        body = await self._get("Lrequests", params=full_params)
        if body.strip() != "success":
            raise ReefiApiError(f"unexpected response from device: {body[:200]!r}")

    async def set_channel(self, channel_index: int, value: int) -> None:
        await self.apply_command({f"nowch{channel_index}": value})

    async def set_channels(self, values: dict[int, int]) -> None:
        """Apply multiple channels in one request (atomic on the device)."""
        params = {f"nowch{i}": v for i, v in values.items()}
        await self.apply_command(params)

    async def set_manual_mode_delay(self, minutes: int) -> None:
        """Hold manual settings for N minutes (uses the device's stored
        config). Don't pass 0 to "resume" — call resume_schedule() instead,
        which uses the device's dedicated /resume.txt endpoint and avoids
        any side effects on the stored MMSetDelay default."""
        await self.apply_command({"MMSetDelay": minutes})

    async def resume_schedule(self) -> None:
        """Resume the device's normal schedule.

        Uses /resume.txt — the same endpoint the device's own web UI uses
        for its 'Resume Program' button. Distinct from MMSetDelay=0 because
        that path may touch the stored default-hold config.
        """
        try:
            await self._get("resume.txt")
        except ReefiApiError as err:
            _LOGGER.warning("/resume.txt failed (%s); falling back to MMSetDelay=0", err)
            await self.apply_command({"MMSetDelay": 0})


# ── parsers ──────────────────────────────────────────────────────────────────


def _parse_kv(body: str) -> dict[str, str]:
    """Parse a comma-delimited 'k=v,k=v' body into a dict."""
    out: dict[str, str] = {}
    for item in body.split(","):
        if "=" in item:
            k, v = item.split("=", 1)
            out[k.strip()] = v.strip()
    return out


def _maybe_float(value: str | None) -> float | None:
    if value is None:
        return None
    try:
        return float(value)
    except ValueError:
        return None


def _maybe_int(value: str | None) -> int | None:
    if value is None:
        return None
    try:
        return int(value)
    except ValueError:
        return None
