"""Typed shapes for what the gateway reports.

Kept free of Home Assistant imports so the parsing that fills them can be
tested on a bare interpreter against saved HTML.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field


@dataclass
class BroadbandStats:
    """The broadband (WAN) statistics page, parsed.

    Every field is optional: the page is scraped from firmware-authored HTML,
    so a renamed row must degrade to None rather than break the whole poll.
    """

    connection_up: bool | None = None
    connection_source: str | None = None
    ipv4_address: str | None = None
    line_state: str | None = None
    speed_mbps: int | None = None
    duplex: str | None = None
    rx_bytes: int | None = None
    tx_bytes: int | None = None
    rx_packets: int | None = None
    tx_packets: int | None = None
    rx_errors: int | None = None
    tx_errors: int | None = None


@dataclass
class PortStats:
    """One LAN Ethernet port's column of the home network statistics page.

    The byte counters are the gateway's own and wrap: on a BGW320-500 they
    read far fewer bytes than the packet counts allow, so they are taken as
    32-bit counters (see throughput.py).
    """

    state: str | None = None
    speed_bps: int | None = None
    rx_bytes: int | None = None
    tx_bytes: int | None = None
    rx_packets: int | None = None
    tx_packets: int | None = None
    rx_errors: int | None = None
    tx_errors: int | None = None
    rx_dropped: int | None = None
    tx_dropped: int | None = None


@dataclass
class WifiBandStats:
    """One Wi-Fi band's column of the home network statistics page."""

    rx_bytes: int | None = None
    tx_bytes: int | None = None
    rx_packets: int | None = None
    tx_packets: int | None = None
    rx_errors: int | None = None
    tx_errors: int | None = None


@dataclass
class LanStats:
    """The home network statistics page: LAN ports by number, Wi-Fi by band."""

    ports: dict[int, PortStats] = field(default_factory=dict)
    # Keyed "2_4ghz" and "5ghz", the entity key suffixes.
    wifi: dict[str, WifiBandStats] = field(default_factory=dict)


@dataclass
class SysInfo:
    """The system information page, parsed: uptime plus the identity fields."""

    uptime: int
    # Model, serial, firmware and MAC, as parse_model returns them; a field the
    # page did not carry is absent.
    info: dict[str, str] = field(default_factory=dict)


@dataclass
class GatewayData:
    """One poll's worth of gateway state."""

    uptime: int
    # The gateway's software version, or None when the page did not carry it.
    firmware: str | None = None
    broadband: BroadbandStats = field(default_factory=BroadbandStats)
    # False when the broadband page could not be read on this poll; the
    # broadband entities are then unavailable rather than showing old values.
    broadband_read: bool = True
    # None when home network statistics are off in the options, or the page
    # could not be read on this poll; its entities are then unavailable.
    home_network: LanStats | None = None
    # Average Mbit/s since the previous read of that page, by entity key
    # (`lan_port_1_rx_rate`, `wifi_5ghz_tx_rate`...); empty on the first read
    # and after the gateway rebooted.
    lan_rates: dict[str, float | None] = field(default_factory=dict)


def gateway_identity(info: Mapping[str, str]) -> str | None:
    """The config entry's unique id: serial number, else MAC, from sysinfo.ha."""
    return info.get("serial") or (info.get("mac") or "").lower() or None
