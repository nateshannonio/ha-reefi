"""Constants for the ReeFi integration."""
from __future__ import annotations

from datetime import timedelta

DOMAIN = "reefi"

# Config entry keys
CONF_HOST = "host"
CONF_NAME = "name"

# Polling
DEFAULT_SCAN_INTERVAL = timedelta(seconds=10)
HTTP_TIMEOUT = 5.0

# Device limits
CHANNEL_MIN = 0
CHANNEL_MAX = 1000
MASTER_MIN = 0
MASTER_MAX = 200

# Channels exposed by Uno Pro 2.1 (9 LEDs).
# (key, label, icon)
CHANNELS: list[tuple[str, str, str]] = [
    ("ch0", "UV (400nm)", "mdi:lightning-bolt"),
    ("ch1", "Deep Violet (420nm)", "mdi:flower"),
    ("ch2", "Violet (435nm)", "mdi:flower-tulip"),
    ("ch3", "Royal Blue (450nm)", "mdi:water"),
    ("ch4", "Blue (470nm)", "mdi:waves"),
    ("ch5", "Lime", "mdi:leaf"),
    ("ch6", "Amber", "mdi:weather-sunset"),
    ("ch7", "Warm White", "mdi:white-balance-sunny"),
    ("ch8", "Cool White", "mdi:white-balance-iridescent"),
]
