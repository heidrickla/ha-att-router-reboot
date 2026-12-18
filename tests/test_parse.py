"""Parser tests against real BGW320-500 HTML.

    python -m pytest tests/test_parse.py

Loads parse.py and models.py by path so the suite runs on a bare interpreter
with no Home Assistant - the parsing is the fragile, firmware-facing part and
deserves to be tested where a gateway is not needed. The fixtures are real
pages from a BGW320-500 (firmware 6.35.8) with the household's WAN IP, IPv6,
MAC and serial replaced by documentation-range placeholders.
"""

import importlib.util
import pathlib
import sys
import types

from hypothesis import given, settings
from hypothesis import strategies as st

ROOT = pathlib.Path(__file__).resolve().parent.parent
COMP = ROOT / "custom_components" / "att_router_reboot"
FIX = ROOT / "tests" / "fixtures"

# A stand-in package so parse.py's `from .models import ...` resolves without
# executing the real __init__.py, which imports Home Assistant.
_pkg = types.ModuleType("att_router_reboot")
_pkg.__path__ = [str(COMP)]
sys.modules["att_router_reboot"] = _pkg


def _load(name: str):
    spec = importlib.util.spec_from_file_location(
        f"att_router_reboot.{name}", COMP / f"{name}.py"
    )
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"att_router_reboot.{name}"] = mod
    spec.loader.exec_module(mod)
    return mod


models = _load("models")
parse = _load("parse")


def _fixture(name: str) -> str:
    return (FIX / name).read_text(encoding="utf-8")


def test_uptime_is_read_as_seconds():
    assert parse.parse_uptime(_fixture("sysinfo.html")) == 1085939


def test_uptime_in_days_hours_minutes_seconds():
    html = _fixture("sysinfo.html").replace("1085939", "01:09:55:37")
    assert parse.parse_uptime(html) == 122137


def test_uptime_is_none_when_the_field_is_absent():
    assert parse.parse_uptime("<html><body>nothing here</body></html>") is None


def test_model_fields_are_read():
    info = parse.parse_model(_fixture("sysinfo.html"))
    assert info["model"] == "BGW320-500"
    assert info["firmware"] == "6.35.8"
    assert "mac" in info and "serial" in info


def test_broadband_status_and_identity():
    b = parse.parse_broadband(_fixture("broadbandstatistics.html"))
    assert b.connection_up is True
    assert b.connection_source == "ETHERNET"
    assert b.ipv4_address == "203.0.113.10"
    assert b.line_state == "Up"
    assert b.speed_mbps == 1000
    assert b.duplex == "full"


def test_broadband_counters_are_the_ipv4_ones():
    """The IPv6 section repeats these labels; the IPv4 values must win.

    The transmit-packets value in the IPv6 section on this unit is a
    13-digit number, so if the slice were wrong tx_packets would be wildly
    larger than the byte count. Pinning the exact IPv4 values guards that.
    """
    b = parse.parse_broadband(_fixture("broadbandstatistics.html"))
    assert b.rx_bytes == 299042212153
    assert b.tx_bytes == 193899216140
    assert b.rx_packets == 295431047
    assert b.tx_packets == 212351256
    assert b.rx_errors == 0
    assert b.tx_errors == 0


def test_broadband_degrades_to_none_on_unfamiliar_markup():
    b = parse.parse_broadband("<html><body><p>maintenance</p></body></html>")
    assert b.connection_up is None
    assert b.ipv4_address is None
    assert b.rx_bytes is None


def test_a_down_connection_reads_false_not_none():
    html = "<table><tr><td>Broadband Connection</td><td>Down</td></tr></table>"
    assert parse.parse_broadband(html).connection_up is False


def test_lan_ports_are_read_by_column():
    lan = parse.parse_lan(_fixture("lanstatistics.html"))
    assert sorted(lan.ports) == [1, 2, 3, 4]
    port = lan.ports[1]
    assert port.state == "up"
    assert port.speed_bps == 1_000_000_000
    assert (port.rx_bytes, port.tx_bytes) == (3485318894, 4012978506)
    assert (port.rx_packets, port.tx_packets) == (565528719, 800263078)
    assert (port.rx_errors, port.tx_errors, port.rx_dropped, port.tx_dropped) == (
        0,
        0,
        0,
        0,
    )
    for number in (2, 3, 4):
        assert lan.ports[number].state == "down"
        assert lan.ports[number].rx_bytes == 0


def test_lan_counters_are_not_the_ipv4_ones_above_them():
    """The page's IPv4 Statistics table repeats "Transmit Packets" earlier on.

    Reading the label anywhere on the page would give port 1 the IPv4 value
    797456538; the port's own column holds 800263078.
    """
    assert parse.parse_lan(_fixture("lanstatistics.html")).ports[1].tx_packets == (
        800263078
    )


def test_wifi_bands_are_read_by_column():
    wifi = parse.parse_lan(_fixture("lanstatistics.html")).wifi
    assert sorted(wifi) == ["2_4ghz", "5ghz"]
    assert wifi["2_4ghz"].tx_bytes == 270176790
    assert wifi["5ghz"].tx_bytes == 810545786
    assert wifi["5ghz"].rx_bytes == 0
    assert wifi["5ghz"].rx_errors == 3245
    assert wifi["2_4ghz"].tx_packets == 4408261


def test_lan_degrades_to_empty_on_unfamiliar_markup():
    lan = parse.parse_lan("<html><body><p>maintenance</p></body></html>")
    assert lan.ports == {}
    assert lan.wifi == {}


def test_a_lan_value_that_is_not_a_number_reads_none():
    html = _fixture("lanstatistics.html").replace(
        '<td class="col2">3485318894</td>', '<td class="col2">n/a</td>'
    )
    lan = parse.parse_lan(html)
    assert lan.ports[1].rx_bytes is None
    assert lan.ports[1].tx_bytes == 4012978506


def _lan_page(columns: list[str], rows: dict[str, list[int]]) -> str:
    head = "".join(f"<th>{c}</th>" for c in columns)
    body = "".join(
        f"<tr><td>{label}</td>" + "".join(f"<td>{v}</td>" for v in values) + "</tr>"
        for label, values in rows.items()
    )
    return (
        "<h2>LAN Ethernet Statistics</h2><table>"
        f"<tr><th>&nbsp;</th>{head}</tr>{body}</table>"
        "<h2>Help</h2><p>Transmit Bytes: what the gateway sent.</p>"
    )


@settings(derandomize=True, deadline=None)
@given(
    st.lists(st.integers(1, 8), min_size=1, max_size=8, unique=True),
    st.data(),
)
def test_every_port_column_round_trips(ports, data):
    """Whatever the port numbers and counter values, each lands on its port."""
    values = {
        label: data.draw(
            st.lists(st.integers(0, 2**64), min_size=len(ports), max_size=len(ports))
        )
        for label in ("Receive Bytes", "Transmit Bytes", "Receive Errors")
    }
    lan = parse.parse_lan(_lan_page([f"Port {n}" for n in ports], values))
    assert sorted(lan.ports) == sorted(ports)
    for index, number in enumerate(ports):
        assert lan.ports[number].rx_bytes == values["Receive Bytes"][index]
        assert lan.ports[number].tx_bytes == values["Transmit Bytes"][index]
        assert lan.ports[number].rx_errors == values["Receive Errors"][index]
        assert lan.ports[number].tx_packets is None
