"""Tests for the coordinator's snapshot: polled values, assumed values and command effects."""

import pytest

from custom_components.z906_api.const import AssumedState, Endpoints
from custom_components.z906_api.coordinator import POLLED_ENDPOINTS, Z906Coordinator
from custom_components.z906_api.switch import SWITCH_ENTITIES, Z906Switch

HOST = "192.0.2.1"


def _url(endpoint):
    return f"http://{HOST}{endpoint}"


@pytest.fixture
def bridge(aioclient_mock):
    """A fake bridge: every read endpoint answers, every command succeeds."""
    for endpoint in POLLED_ENDPOINTS:
        aioclient_mock.get(_url(endpoint), json={"value": 1})
    for endpoint in (Endpoints.POWER_ON, Endpoints.INPUT_ENABLE, Endpoints.MUTE_ON):
        aioclient_mock.get(_url(endpoint), json={"value": 1})
    return aioclient_mock


@pytest.fixture
async def coordinator(hass, bridge):
    coordinator = Z906Coordinator(hass, HOST)
    await coordinator.async_refresh()
    yield coordinator
    await coordinator.async_shutdown()


def _switch(coordinator, suffix):
    spec = next(s for s in SWITCH_ENTITIES if s.unique_id_suffix == suffix)
    return Z906Switch(coordinator, HOST, spec)


async def test_assumed_values_start_unknown(coordinator):
    assert coordinator.data[AssumedState.MUTE] is None


@pytest.mark.parametrize(
    ("endpoint", "expected"), [(Endpoints.MUTE_ON, True), (Endpoints.MUTE_OFF, False)]
)
async def test_successful_command_applies_its_effect(coordinator, bridge, endpoint, expected):
    bridge.get(_url(Endpoints.MUTE_OFF), json={"value": 0})
    await coordinator.async_send(endpoint)
    assert coordinator.data[AssumedState.MUTE] is expected


async def test_failed_command_applies_no_effect(coordinator, bridge):
    bridge.get(_url(Endpoints.MUTE_OFF), status=500)
    await coordinator.async_send(Endpoints.MUTE_ON)
    await coordinator.async_send(Endpoints.MUTE_OFF)
    assert coordinator.data[AssumedState.MUTE] is True


async def test_assumed_values_survive_a_poll(coordinator):
    await coordinator.async_send(Endpoints.MUTE_ON)
    await coordinator.async_refresh()
    assert coordinator.data[AssumedState.MUTE] is True
    assert coordinator.data[Endpoints.POWER_STATE] == 1


async def test_effect_notifies_listeners(coordinator):
    calls = []
    remove = coordinator.async_add_listener(
        lambda: calls.append(coordinator.data[AssumedState.MUTE])
    )
    await coordinator.async_send(Endpoints.MUTE_ON)
    remove()
    assert calls == [True]


async def test_power_on_unmutes_the_mute_switch(coordinator, bridge):
    """Regression: power-on sends MUTE_OFF, so the mute switch must follow."""
    bridge.get(_url(Endpoints.MUTE_OFF), json={"value": 0})
    mute = _switch(coordinator, "mute")
    power = _switch(coordinator, "power")

    await mute.async_turn_on()
    assert mute.is_on is True

    await power.async_turn_on()
    assert mute.is_on is False
