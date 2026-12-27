"""Number platform: volume sliders, driven by a declarative spec table."""

import math
from dataclasses import dataclass
from typing import Callable

from homeassistant.components.number import NumberEntity
from homeassistant.const import CONF_HOST

from .base_entity import Command, EntitySpec, Z906Entity
from .const import DOMAIN, Endpoints

RAW_MAX_VALUE = 255
# The Z906 has volume levels 0-43. The bridge converts to and from 0-255 with
# integer division, rounding down both ways.
MAX_LEVEL = 43


def _raw_to_level(value: int) -> int:
    # Round to nearest to undo the bridge rounding down on read.
    return round(value * MAX_LEVEL / RAW_MAX_VALUE)


def _level_to_raw(level: float) -> int:
    # Round up so that the bridge rounding down on write lands on this level.
    return max(0, min(RAW_MAX_VALUE, math.ceil(level * RAW_MAX_VALUE / MAX_LEVEL)))


@dataclass(frozen=True)
class NumberSpec(EntitySpec):
    """A 0-43 device level slider backed by a 0-255 raw endpoint."""

    write: Callable[[float], list[Command]]


def _volume_spec(
    name: str, unique_id_suffix: str, get_endpoint: Endpoints, set_endpoint: Endpoints
) -> NumberSpec:
    return NumberSpec(
        name=name,
        unique_id_suffix=unique_id_suffix,
        get_endpoint=get_endpoint,
        cast=lambda v: _raw_to_level(int(v)),
        write=lambda value: [(set_endpoint, [("value", _level_to_raw(value))])],
    )


VOLUME_ENTITIES = [
    _volume_spec("Main Volume", "main-volume", Endpoints.VOLUME_MAIN, Endpoints.VOLUME_MAIN_SET),
    _volume_spec(
        "Subwoofer Volume", "subwoofer-volume", Endpoints.VOLUME_SUBWOOFER, Endpoints.VOLUME_SUBWOOFER_SET
    ),
    _volume_spec("Center Volume", "center-volume", Endpoints.VOLUME_CENTER, Endpoints.VOLUME_CENTER_SET),
    _volume_spec("Rear Volume", "rear-volume", Endpoints.VOLUME_REAR, Endpoints.VOLUME_REAR_SET),
]


async def async_setup_entry(hass, entry, async_add_entities):
    """Set up volume sliders from config entry."""
    host = entry.data[CONF_HOST]
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([Z906Number(coordinator, host, spec) for spec in VOLUME_ENTITIES])


class Z906Number(Z906Entity, NumberEntity):
    """A volume slider for the Logitech Z906, driven by NumberSpec."""

    _attr_native_min_value = 0
    _attr_native_max_value = MAX_LEVEL
    _attr_native_step = 1
    _attr_mode = "slider"

    def __init__(self, coordinator, host, spec: NumberSpec):
        super().__init__(coordinator, host, spec)
        self._spec: NumberSpec = spec

    @property
    def native_value(self):
        return self._read()

    @property
    def icon(self) -> str | None:
        """Icon of the entity."""
        value = self.native_value or 0
        if value < 15:
            return "mdi:volume-low"
        elif value < 29:
            return "mdi:volume-medium"
        else:
            return "mdi:volume-high"

    async def async_set_native_value(self, value: float):
        """Handle user changing the volume slider."""
        await self._send_and_settle(self._spec.write(value))
