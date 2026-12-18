"""Sensors: uptime and firmware, the broadband (WAN) statistics, and, when
the options turn them on, the LAN port and Wi-Fi band statistics.

All of these come from pages the gateway serves without a login. The LAN and
Wi-Fi ones cost one more, slower page per poll, which is why they are opt-in.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum
from functools import partial
from typing import override

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    EntityCategory,
    UnitOfDataRate,
    UnitOfInformation,
    UnitOfTime,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import DOMAIN, LAN_PORTS, WIFI_BANDS
from .coordinator import AttRouterConfigEntry, AttRouterCoordinator
from .entity import AttRouterEntity
from .models import GatewayData, PortStats, WifiBandStats

# Read from values already in the coordinator; nothing to serialise.
PARALLEL_UPDATES = 0


class Page(StrEnum):
    """The gateway page a sensor's value comes from, which decides its availability."""

    SYSINFO = "sysinfo"
    BROADBAND = "broadband"
    HOME_NETWORK = "home_network"


@dataclass(frozen=True, kw_only=True)
class AttRouterSensorDescription(SensorEntityDescription):
    """A sensor plus how to pull its value out of one poll."""

    value_fn: Callable[[GatewayData], int | float | str | None]
    page: Page = Page.BROADBAND


SENSORS: tuple[AttRouterSensorDescription, ...] = (
    AttRouterSensorDescription(
        key="uptime",
        translation_key="uptime",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.SECONDS,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        suggested_display_precision=0,
        value_fn=lambda d: d.uptime,
        page=Page.SYSINFO,
    ),
    # The gateway's software version, from the same page as uptime.
    AttRouterSensorDescription(
        key="firmware",
        translation_key="firmware",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: d.firmware,
        page=Page.SYSINFO,
    ),
    AttRouterSensorDescription(
        key="wan_ip",
        translation_key="wan_ip",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: d.broadband.ipv4_address,
    ),
    AttRouterSensorDescription(
        key="line_rate",
        translation_key="line_rate",
        device_class=SensorDeviceClass.DATA_RATE,
        native_unit_of_measurement=UnitOfDataRate.MEGABITS_PER_SECOND,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: d.broadband.speed_mbps,
    ),
    # Counters. TOTAL_INCREASING, not TOTAL: they reset to zero when the
    # gateway reboots, which is exactly the reset semantics that class handles.
    AttRouterSensorDescription(
        key="rx_bytes",
        translation_key="rx_bytes",
        device_class=SensorDeviceClass.DATA_SIZE,
        native_unit_of_measurement=UnitOfInformation.BYTES,
        suggested_unit_of_measurement=UnitOfInformation.GIGABYTES,
        state_class=SensorStateClass.TOTAL_INCREASING,
        entity_category=EntityCategory.DIAGNOSTIC,
        suggested_display_precision=2,
        value_fn=lambda d: d.broadband.rx_bytes,
    ),
    AttRouterSensorDescription(
        key="tx_bytes",
        translation_key="tx_bytes",
        device_class=SensorDeviceClass.DATA_SIZE,
        native_unit_of_measurement=UnitOfInformation.BYTES,
        suggested_unit_of_measurement=UnitOfInformation.GIGABYTES,
        state_class=SensorStateClass.TOTAL_INCREASING,
        entity_category=EntityCategory.DIAGNOSTIC,
        suggested_display_precision=2,
        value_fn=lambda d: d.broadband.tx_bytes,
    ),
    AttRouterSensorDescription(
        key="rx_errors",
        translation_key="rx_errors",
        state_class=SensorStateClass.TOTAL_INCREASING,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: d.broadband.rx_errors,
    ),
    AttRouterSensorDescription(
        key="tx_errors",
        translation_key="tx_errors",
        state_class=SensorStateClass.TOTAL_INCREASING,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: d.broadband.tx_errors,
    ),
)


def _port(data: GatewayData, number: int) -> PortStats:
    return (
        data.home_network.ports.get(number, PortStats())
        if data.home_network
        else PortStats()
    )


def _band(data: GatewayData, band: str) -> WifiBandStats:
    return (
        data.home_network.wifi.get(band, WifiBandStats())
        if data.home_network
        else WifiBandStats()
    )


def _bytes_of(
    stats: Callable[[GatewayData], PortStats | WifiBandStats], direction: str
) -> Callable[[GatewayData], int | None]:
    def value(data: GatewayData) -> int | None:
        counters = stats(data)
        return counters.rx_bytes if direction == "rx" else counters.tx_bytes

    return value


def _rate_of(key: str) -> Callable[[GatewayData], float | None]:
    def value(data: GatewayData) -> float | None:
        return data.lan_rates.get(key)

    return value


# The gateway's byte counters wrap at 4 GiB, which TOTAL_INCREASING reads as a
# reset; the throughput sensors work their rate out across the wrap
# (throughput.py).
def _data(
    key: str,
    placeholders: dict[str, str],
    value_fn: Callable[[GatewayData], int | None],
    *,
    translation_key: str,
) -> AttRouterSensorDescription:
    return AttRouterSensorDescription(
        key=key,
        translation_key=translation_key,
        translation_placeholders=placeholders,
        device_class=SensorDeviceClass.DATA_SIZE,
        native_unit_of_measurement=UnitOfInformation.BYTES,
        suggested_unit_of_measurement=UnitOfInformation.MEGABYTES,
        state_class=SensorStateClass.TOTAL_INCREASING,
        suggested_display_precision=1,
        value_fn=value_fn,
        page=Page.HOME_NETWORK,
    )


def _throughput(
    key: str, placeholders: dict[str, str], *, translation_key: str
) -> AttRouterSensorDescription:
    return AttRouterSensorDescription(
        key=key,
        translation_key=translation_key,
        translation_placeholders=placeholders,
        device_class=SensorDeviceClass.DATA_RATE,
        native_unit_of_measurement=UnitOfDataRate.MEGABITS_PER_SECOND,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
        value_fn=_rate_of(key),
        page=Page.HOME_NETWORK,
    )


def _lan_sensors() -> tuple[AttRouterSensorDescription, ...]:
    """Data in and out, and the throughput of each, per LAN port and Wi-Fi band."""
    out: list[AttRouterSensorDescription] = []
    for number in LAN_PORTS:
        key, names = f"lan_port_{number}", {"port": str(number)}
        port = partial(_port, number=number)
        out += (
            _data(
                f"{key}_rx_bytes",
                names,
                _bytes_of(port, "rx"),
                translation_key="lan_port_rx_bytes",
            ),
            _data(
                f"{key}_tx_bytes",
                names,
                _bytes_of(port, "tx"),
                translation_key="lan_port_tx_bytes",
            ),
            _throughput(f"{key}_rx_rate", names, translation_key="lan_port_rx_rate"),
            _throughput(f"{key}_tx_rate", names, translation_key="lan_port_tx_rate"),
        )
    for band, name in WIFI_BANDS.items():
        key, names = f"wifi_{band}", {"band": name}
        stats = partial(_band, band=band)
        out += (
            _data(
                f"{key}_rx_bytes",
                names,
                _bytes_of(stats, "rx"),
                translation_key="wifi_rx_bytes",
            ),
            _data(
                f"{key}_tx_bytes",
                names,
                _bytes_of(stats, "tx"),
                translation_key="wifi_tx_bytes",
            ),
            _throughput(f"{key}_rx_rate", names, translation_key="wifi_rx_rate"),
            _throughput(f"{key}_tx_rate", names, translation_key="wifi_tx_rate"),
        )
    return tuple(out)


LAN_SENSORS = _lan_sensors()


async def async_setup_entry(
    hass: HomeAssistant,
    entry: AttRouterConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    descriptions = SENSORS
    if coordinator.lan_enabled:
        descriptions += LAN_SENSORS
    else:
        # Turned off in the options: the entities go with it, rather than
        # staying behind as unavailable ones nothing will ever update.
        registry = er.async_get(hass)
        for description in LAN_SENSORS:
            entity_id = registry.async_get_entity_id(
                "sensor", DOMAIN, f"{entry.entry_id}_{description.key}"
            )
            if entity_id is not None:
                registry.async_remove(entity_id)
    async_add_entities(
        AttRouterSensor(coordinator, description) for description in descriptions
    )


class AttRouterSensor(AttRouterEntity, SensorEntity):
    """One value read from a gateway page."""

    entity_description: AttRouterSensorDescription

    def __init__(
        self,
        coordinator: AttRouterCoordinator,
        description: AttRouterSensorDescription,
    ) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    @override
    def available(self) -> bool:
        data = self.coordinator.data
        page = self.entity_description.page
        return super().available and (
            page is Page.SYSINFO
            or (page is Page.BROADBAND and data.broadband_read)
            or (page is Page.HOME_NETWORK and data.home_network is not None)
        )

    @property
    @override
    def native_value(self) -> int | float | str | None:
        return self.entity_description.value_fn(self.coordinator.data)
