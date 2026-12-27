"""Switch platform: power and mute, driven by a declarative spec table."""

from dataclasses import dataclass
from typing import Callable

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import CONF_HOST

from .base_entity import Command, EntitySpec, Z906Entity
from .const import DOMAIN, AssumedState, Endpoints


@dataclass(frozen=True)
class SwitchSpec(EntitySpec):
    """A toggleable entity: on/off command-builders."""

    on: Callable[[], list[Command]]
    off: Callable[[], list[Command]]


SWITCH_ENTITIES = [
    SwitchSpec(
        name="Power",
        unique_id_suffix="power",
        state_key=Endpoints.POWER_STATE,
        cast=bool,
        on=lambda: [
            (Endpoints.POWER_ON, []),
            (Endpoints.INPUT_ENABLE, []),
            (Endpoints.MUTE_OFF, []),
        ],
        off=lambda: [(Endpoints.POWER_OFF, [])],
    ),
    SwitchSpec(
        name="Mute",
        unique_id_suffix="mute",
        state_key=AssumedState.MUTE,
        cast=bool,
        on=lambda: [(Endpoints.MUTE_ON, [])],
        off=lambda: [(Endpoints.MUTE_OFF, [])],
    ),
]


async def async_setup_entry(hass, entry, async_add_entities):
    """Set up switches from config entry."""
    host = entry.data[CONF_HOST]
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([Z906Switch(coordinator, host, spec) for spec in SWITCH_ENTITIES])


class Z906Switch(Z906Entity, SwitchEntity):
    """A power/mute-style toggle for the Logitech Z906, driven by SwitchSpec."""

    def __init__(self, coordinator, host, spec: SwitchSpec):
        super().__init__(coordinator, host, spec)
        self._spec: SwitchSpec = spec

    @property
    def is_on(self):
        return self._read()

    async def async_turn_on(self, **kwargs):
        await self._send_and_settle(self._spec.on())

    async def async_turn_off(self, **kwargs):
        await self._send_and_settle(self._spec.off())
