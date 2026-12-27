"""Data update coordinator for the Logitech Z906 integration.

Centralizes all REST I/O to the bridge: a single poll cycle fetches every
readable value concurrently, and commands are sent through the same
choke point so there's one place that owns the aiohttp session, timeout,
and error handling.
"""

import asyncio
import logging
from datetime import timedelta
from typing import Any

import aiohttp
import async_timeout

from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

from .const import DOMAIN, AssumedState, Endpoints

_LOGGER = logging.getLogger(__name__)

UPDATE_INTERVAL = timedelta(seconds=30)

# Read endpoints polled every update cycle, keyed by the Endpoints value
# that entities look up their state by.
POLLED_ENDPOINTS = [
    Endpoints.POWER_STATE,
    Endpoints.INPUT_STATE,
    Endpoints.VOLUME_MAIN,
    Endpoints.VOLUME_CENTER,
    Endpoints.VOLUME_REAR,
    Endpoints.VOLUME_SUBWOOFER,
    Endpoints.TEMPERATURE,
]

# What a successful command implies about state the bridge cannot report.
# Applied to whichever entity sent the command, so e.g. power-on's MUTE_OFF
# updates the mute switch too.
COMMAND_EFFECTS: dict[str, tuple[AssumedState, Any]] = {
    Endpoints.MUTE_ON: (AssumedState.MUTE, True),
    Endpoints.MUTE_OFF: (AssumedState.MUTE, False),
}


class Z906Coordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Owns the snapshot: polled values fetched on one schedule, plus assumed values."""

    def __init__(self, hass: HomeAssistant, host: str) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=UPDATE_INTERVAL,
        )
        self.host = host
        self._session = async_get_clientsession(hass)
        # Assumed values start unknown and are only ever set by a command effect.
        self._assumed: dict[AssumedState, Any] = {key: None for key in AssumedState}

    async def async_send(self, endpoint: str, params=None):
        """Send a REST GET request to the bridge with error handling.

        Used for both polling and commands, so it stays the single I/O
        choke point. Returns the parsed JSON body, or None on any error.
        On success, applies the command's effect (if any) to the snapshot.
        """
        result = await self._request(endpoint, params)
        if result is not None and endpoint in COMMAND_EFFECTS:
            self._apply_effect(*COMMAND_EFFECTS[endpoint])
        return result

    def _apply_effect(self, key: AssumedState, value: Any) -> None:
        """Record an assumed value and push it to entities without resetting the poll timer."""
        self._assumed[key] = value
        if self.data is not None:
            self.data[key] = value
        self.async_update_listeners()

    async def _request(self, endpoint: str, params=None):
        params = params or []
        url = f"http://{self.host}{endpoint}"
        try:
            async with async_timeout.timeout(8):
                async with self._session.get(url, params=params) as response:
                    if response.status != 200:
                        _LOGGER.warning("Unexpected status %s from %s", response.status, url)
                        return None

                    try:
                        return await response.json(content_type=None)
                    except Exception:
                        _LOGGER.error("Invalid JSON response from %s", url)
                        return None
        except asyncio.TimeoutError:
            _LOGGER.error("Timeout while calling %s", url)
        except aiohttp.ClientError as e:
            _LOGGER.error("Network error while calling %s: %s", url, e)
        except Exception as e:
            _LOGGER.exception("Unhandled exception calling %s: %s", url, e)

        return None

    async def _async_update_data(self) -> dict[str, Any]:
        """Poll every read endpoint concurrently and return the snapshot.

        Assumed values are merged in so a poll never resets them to unknown.
        """
        results = await asyncio.gather(
            *(self.async_send(endpoint) for endpoint in POLLED_ENDPOINTS)
        )

        data: dict[str, Any] = {}
        for endpoint, result in zip(POLLED_ENDPOINTS, results):
            data[endpoint] = result["value"] if result and "value" in result else None

        data.update(self._assumed)
        return data
