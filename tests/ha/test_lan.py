"""The home network statistics: off by default, LAN port and Wi-Fi band sensors when on."""

import dataclasses
import logging
from unittest.mock import patch

from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import entity_registry as er

from custom_components.att_router_reboot.api import AttRouterError
from custom_components.att_router_reboot.const import (
    CONF_LAN_STATISTICS,
    CONF_SCHEDULE,
    DOMAIN,
    SCHEDULE_OFF,
)
from custom_components.att_router_reboot.models import LanStats

from .conftest import lan_stats

CLOCK = "custom_components.att_router_reboot.coordinator.monotonic"
WAN_IP_SENSOR = "sensor.at_t_gateway_wan_ip_address"


def _entity_id(hass, entry, key: str) -> str | None:
    return er.async_get(hass).async_get_entity_id(
        "sensor", DOMAIN, f"{entry.entry_id}_{key}"
    )


def _state(hass, entry, key: str) -> str:
    entity_id = _entity_id(hass, entry, key)
    assert entity_id is not None, key
    return hass.states.get(entity_id).state


def _with_port_1(stats: LanStats, rx: int, tx: int) -> LanStats:
    ports = dict(stats.ports)
    ports[1] = dataclasses.replace(ports[1], rx_bytes=rx, tx_bytes=tx)
    return dataclasses.replace(stats, ports=ports)


async def _setup(hass, entry, *, lan: bool, clock: float = 1000.0) -> None:
    entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(
        entry, options={CONF_SCHEDULE: SCHEDULE_OFF, CONF_LAN_STATISTICS: lan}
    )
    with patch(CLOCK, return_value=clock):
        await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()


async def _poll(hass, entry, clock: float) -> None:
    with patch(CLOCK, return_value=clock):
        await entry.runtime_data.async_refresh()
        await hass.async_block_till_done()


async def test_off_by_default_the_page_is_never_read(hass, config_entry, gateway):
    config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    gateway.home_network.assert_not_called()
    assert _entity_id(hass, config_entry, "lan_port_1_rx_bytes") is None
    assert _entity_id(hass, config_entry, "wifi_5ghz_tx_rate") is None


async def test_when_on_every_port_and_band_gets_its_sensors(
    hass, config_entry, gateway
):
    await _setup(hass, config_entry, lan=True)
    assert _state(hass, config_entry, "lan_port_1_rx_bytes") == "3485.318894"
    assert _state(hass, config_entry, "lan_port_1_tx_bytes") == "4012.978506"
    assert _state(hass, config_entry, "lan_port_4_rx_bytes") == "0.0"
    assert _state(hass, config_entry, "wifi_2_4ghz_tx_bytes") == "270.17679"
    assert _state(hass, config_entry, "wifi_5ghz_rx_bytes") == "0.0"
    # A rate needs two reads.
    assert _state(hass, config_entry, "lan_port_1_rx_rate") == STATE_UNKNOWN
    names = {
        hass.states.get(_entity_id(hass, config_entry, key)).name
        for key in ("lan_port_2_tx_rate", "wifi_2_4ghz_rx_bytes")
    }
    assert names == {
        "AT&T Gateway LAN port 2 send throughput",
        "AT&T Gateway Wi-Fi 2.4 GHz data received",
    }
    registry = er.async_get(hass)
    lan_entities = [
        e
        for e in er.async_entries_for_config_entry(registry, config_entry.entry_id)
        if "_lan_port_" in e.unique_id or "_wifi_" in e.unique_id
    ]
    assert len(lan_entities) == 24


async def test_the_rate_is_the_average_since_the_previous_read(
    hass, config_entry, gateway
):
    gateway.home_network.return_value = _with_port_1(lan_stats(), rx=1_000, tx=2_000)
    await _setup(hass, config_entry, lan=True, clock=1000.0)
    gateway.uptime.return_value = 1120
    # 15 MB in and 30 MB out over two minutes: 1 and 2 Mbit/s.
    gateway.home_network.return_value = _with_port_1(
        lan_stats(), rx=15_001_000, tx=30_002_000
    )
    await _poll(hass, config_entry, clock=1120.0)
    assert _state(hass, config_entry, "lan_port_1_rx_rate") == "1.0"
    assert _state(hass, config_entry, "lan_port_1_tx_rate") == "2.0"
    assert _state(hass, config_entry, "lan_port_2_rx_rate") == "0.0"


async def test_the_rate_crosses_a_counter_wrap(hass, config_entry, gateway):
    gateway.home_network.return_value = _with_port_1(
        lan_stats(), rx=2**32 - 5_000_000, tx=0
    )
    await _setup(hass, config_entry, lan=True, clock=1000.0)
    gateway.uptime.return_value = 1120
    gateway.home_network.return_value = _with_port_1(lan_stats(), rx=10_000_000, tx=0)
    await _poll(hass, config_entry, clock=1120.0)
    assert _state(hass, config_entry, "lan_port_1_rx_rate") == "1.0"


async def test_after_a_gateway_reboot_the_rate_waits_for_a_new_pair(
    hass, config_entry, gateway
):
    """The counters started over, so the old read says nothing about the new one."""
    gateway.home_network.return_value = _with_port_1(lan_stats(), rx=900_000_000, tx=0)
    await _setup(hass, config_entry, lan=True, clock=1000.0)
    gateway.uptime.return_value = 60
    gateway.home_network.return_value = _with_port_1(lan_stats(), rx=1_000, tx=0)
    await _poll(hass, config_entry, clock=1120.0)
    assert _state(hass, config_entry, "lan_port_1_rx_rate") == STATE_UNKNOWN
    gateway.uptime.return_value = 180
    gateway.home_network.return_value = _with_port_1(lan_stats(), rx=15_001_000, tx=0)
    await _poll(hass, config_entry, clock=1240.0)
    assert _state(hass, config_entry, "lan_port_1_rx_rate") == "1.0"


async def test_a_lost_page_makes_only_its_sensors_unavailable(
    hass, config_entry, gateway, caplog
):
    await _setup(hass, config_entry, lan=True)
    caplog.set_level(logging.INFO, logger="custom_components.att_router_reboot")
    gateway.home_network.side_effect = AttRouterError("page timed out")
    await _poll(hass, config_entry, clock=1120.0)
    await _poll(hass, config_entry, clock=1240.0)
    assert _state(hass, config_entry, "lan_port_1_rx_bytes") == STATE_UNAVAILABLE
    assert _state(hass, config_entry, "wifi_5ghz_tx_rate") == STATE_UNAVAILABLE
    assert hass.states.get(WAN_IP_SENSOR).state == "203.0.113.10"
    assert caplog.text.count("Home network statistics are unavailable") == 1

    # Back: the bytes return at once; the rate needs a second read again.
    gateway.home_network.side_effect = None
    await _poll(hass, config_entry, clock=1360.0)
    assert _state(hass, config_entry, "lan_port_1_rx_bytes") == "3485.318894"
    assert _state(hass, config_entry, "lan_port_1_rx_rate") == STATE_UNKNOWN
    assert caplog.text.count("Home network statistics are available again") == 1


async def test_turning_it_off_removes_the_sensors(hass, config_entry, gateway):
    await _setup(hass, config_entry, lan=True)
    assert _entity_id(hass, config_entry, "lan_port_1_rx_bytes") is not None
    hass.config_entries.async_update_entry(
        config_entry, options={CONF_SCHEDULE: SCHEDULE_OFF, CONF_LAN_STATISTICS: False}
    )
    await hass.async_block_till_done()
    assert _entity_id(hass, config_entry, "lan_port_1_rx_bytes") is None
    assert _entity_id(hass, config_entry, "wifi_5ghz_tx_rate") is None
    assert hass.states.get(WAN_IP_SENSOR).state == "203.0.113.10"


async def test_the_options_flow_turns_it_on(hass, config_entry, gateway):
    config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    result = await hass.config_entries.options.async_init(config_entry.entry_id)
    done = await hass.config_entries.options.async_configure(
        result["flow_id"], {CONF_SCHEDULE: SCHEDULE_OFF, CONF_LAN_STATISTICS: True}
    )
    assert done["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert config_entry.options[CONF_LAN_STATISTICS] is True
    assert config_entry.runtime_data.lan_enabled is True
    assert _state(hass, config_entry, "lan_port_1_tx_bytes") == "4012.978506"
