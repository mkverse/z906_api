"""Tests for the number platform's spec table and generic entity."""

from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from custom_components.z906_api.const import Endpoints
from custom_components.z906_api.number import VOLUME_ENTITIES, Z906Number


@pytest.fixture
def coordinator():
    return SimpleNamespace(
        data={},
        last_update_success=True,
        async_send=AsyncMock(return_value={"value": 1}),
        async_request_refresh=AsyncMock(),
    )


def _spec(suffix):
    return next(s for s in VOLUME_ENTITIES if s.unique_id_suffix == suffix)


def _bridge_store_and_read(raw):
    """Mimic the bridge's integer math: 0-255 -> level 0-43 -> 0-255, both rounding down."""
    return (raw * 43 // 255) * 255 // 43


@pytest.mark.parametrize("level", range(44))
def test_every_level_survives_the_bridge_round_trip(level):
    spec = _spec("main-volume")
    [(_, [(_, raw)])] = spec.write(level)
    assert spec.cast(_bridge_store_and_read(raw)) == level


def test_write_covers_the_full_raw_range_and_clamps():
    write = _spec("main-volume").write
    assert write(0) == [(Endpoints.VOLUME_MAIN_SET, [("value", 0)])]
    assert write(43) == [(Endpoints.VOLUME_MAIN_SET, [("value", 255)])]
    assert write(-1) == write(0)
    assert write(44) == write(43)


def test_slider_has_one_position_per_device_level(coordinator):
    entity = Z906Number(coordinator, "192.0.2.1", _spec("main-volume"))
    assert entity.native_min_value == 0
    assert entity.native_max_value == 43
    assert entity.native_step == 1
    assert entity.native_unit_of_measurement is None


def test_all_four_volume_entities_present():
    suffixes = {s.unique_id_suffix for s in VOLUME_ENTITIES}
    assert suffixes == {"main-volume", "subwoofer-volume", "center-volume", "rear-volume"}


def test_native_value_reads_and_converts(coordinator):
    coordinator.data = {Endpoints.VOLUME_MAIN: 124}
    entity = Z906Number(coordinator, "192.0.2.1", _spec("main-volume"))
    assert entity.native_value == 21


@pytest.mark.parametrize(
    "level, icon",
    [(0, "low"), (14, "low"), (15, "medium"), (28, "medium"), (29, "high"), (43, "high")],
)
def test_icon_reflects_volume_level(coordinator, level, icon):
    coordinator.data = {Endpoints.VOLUME_MAIN: level * 255 // 43}
    entity = Z906Number(coordinator, "192.0.2.1", _spec("main-volume"))
    assert entity.icon == f"mdi:volume-{icon}"


async def test_set_native_value_sends_converted_command_and_refreshes(coordinator):
    entity = Z906Number(coordinator, "192.0.2.1", _spec("main-volume"))
    await entity.async_set_native_value(21)
    coordinator.async_send.assert_awaited_once_with(Endpoints.VOLUME_MAIN_SET, [("value", 125)])
    coordinator.async_request_refresh.assert_awaited_once()
