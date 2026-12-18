"""Turn the gateway's HTML pages into typed data.

Home-Assistant-free on purpose: this is where the fragile firmware-scraping
lives, and it is tested against saved HTML without a running gateway. Every
extractor returns None on a miss so a markup change on one row cannot take out
the whole page.
"""

from __future__ import annotations

import re

from .models import BroadbandStats, LanStats, PortStats, WifiBandStats


def _cells(html: str) -> list[str]:
    """Flatten a page to its non-empty cell texts, in order."""
    out = []
    for chunk in re.split(r"<[^>]+>", html):
        text = re.sub(r"\s+", " ", chunk).strip()
        if text and text != "&nbsp;":
            out.append(text)
    return out


def _value_after(cells: list[str], label: str) -> str | None:
    """The cell immediately after the first cell equal to `label`.

    Exact match, not substring: the pages repeat short labels ("State",
    "Transmit Packets") in different sections, and a substring match would grab
    the help-text paragraph that echoes the label with a trailing colon.
    """
    for i, cell in enumerate(cells):
        if cell.lower() == label.lower() and i + 1 < len(cells):
            return cells[i + 1]
    return None


def _int_after(cells: list[str], label: str) -> int | None:
    raw = _value_after(cells, label)
    if raw is None:
        return None
    digits = re.sub(r"[^\d]", "", raw)
    return int(digits) if digits else None


def parse_uptime(html: str) -> int | None:
    value = _value_after(_cells(html), "Time Since Last Reboot")
    if value is None:
        return None
    if value.isdecimal():
        return int(value)
    match = re.fullmatch(r"(\d+):(\d{2}):(\d{2}):(\d{2})", value)
    if not match:
        return None
    days, hours, minutes, seconds = map(int, match.groups())
    if hours >= 24 or minutes >= 60 or seconds >= 60:
        return None
    return days * 86400 + hours * 3600 + minutes * 60 + seconds


def parse_model(html: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for label, key in (
        ("Model Number", "model"),
        ("Serial Number", "serial"),
        ("Software Version", "firmware"),
        ("MAC Address", "mac"),
    ):
        m = re.search(
            rf"{re.escape(label)}.*?<td[^>]*>\s*([^<]+?)\s*</td>",
            html,
            re.IGNORECASE | re.DOTALL,
        )
        if m:
            out[key] = m.group(1).strip()
    return out


def parse_broadband(html: str) -> BroadbandStats:
    """The broadband statistics page.

    The IPv4 counters must be read from before the "IPv6 Statistics" heading,
    because the IPv6 section repeats the same "Transmit Packets" style labels
    and taking the first exact match would otherwise be ambiguous. Slicing at
    the heading keeps the counters unambiguously IPv4.
    """
    conn = _value_after(_cells(html), "Broadband Connection")
    source = _value_after(_cells(html), "Broadband Connection Source")
    ipv4 = _value_after(_cells(html), "Broadband IPv4 Address")
    line_state = _value_after(_cells(html), "Line State")
    speed = _int_after(_cells(html), "Current Speed (Mbps)")
    duplex = _value_after(_cells(html), "Current Duplex")

    ipv4_section = re.split(
        r"IPv6\s+Statistics", html, maxsplit=1, flags=re.IGNORECASE
    )[0]
    ipv4_cells = _cells(ipv4_section)

    return BroadbandStats(
        connection_up=None if conn is None else conn.strip().lower() == "up",
        connection_source=source,
        ipv4_address=ipv4,
        line_state=line_state,
        speed_mbps=speed,
        duplex=duplex,
        rx_bytes=_int_after(ipv4_cells, "Receive Bytes"),
        tx_bytes=_int_after(ipv4_cells, "Transmit Bytes"),
        rx_packets=_int_after(ipv4_cells, "Receive Packets"),
        tx_packets=_int_after(ipv4_cells, "Transmit Packets"),
        rx_errors=_int_after(ipv4_cells, "Receive Errors"),
        tx_errors=_int_after(ipv4_cells, "Transmit Errors"),
    )


def _table(html: str, heading: str) -> tuple[list[str], dict[str, list[str]]]:
    """The table under an `<h2>` heading: its column names and its rows by label.

    The page lays each statistic out as a row whose first cell is the label
    and whose other cells are one value per column (port or band). The
    section ends at the next heading, so the help text below, which repeats
    the labels, is never read.
    """
    match = re.search(
        rf"<h2>\s*{re.escape(heading)}\s*</h2>(.*?)(?=<h2>|$)",
        html,
        re.IGNORECASE | re.DOTALL,
    )
    if not match:
        return [], {}
    columns: list[str] = []
    rows: dict[str, list[str]] = {}
    for row in re.findall(r"<tr\b.*?</tr>", match.group(1), re.IGNORECASE | re.DOTALL):
        cells = [
            " ".join(_cells(cell))
            for cell in re.findall(
                r"<t[hd]\b[^>]*>(.*?)</t[hd]>", row, re.IGNORECASE | re.DOTALL
            )
        ]
        if not cells:
            continue
        if not columns:
            columns = cells[1:]
        elif cells[0]:
            rows.setdefault(cells[0], cells[1:])
    return columns, rows


def _column_int(rows: dict[str, list[str]], label: str, index: int) -> int | None:
    values = rows.get(label, [])
    if index >= len(values):
        return None
    raw = values[index].strip()
    return int(raw) if raw.isdecimal() else None


def _column_str(rows: dict[str, list[str]], label: str, index: int) -> str | None:
    values = rows.get(label, [])
    return (values[index].strip() or None) if index < len(values) else None


def parse_lan(html: str) -> LanStats:
    """The home network statistics page (lanstatistics.ha): LAN ports, Wi-Fi bands."""
    stats = LanStats()
    columns, rows = _table(html, "LAN Ethernet Statistics")
    for index, column in enumerate(columns):
        port = re.fullmatch(r"Port\s+(\d+)", column)
        if not port:
            continue
        stats.ports[int(port.group(1))] = PortStats(
            state=_column_str(rows, "State", index),
            speed_bps=_column_int(rows, "Transmit Speed", index),
            rx_bytes=_column_int(rows, "Receive Bytes", index),
            tx_bytes=_column_int(rows, "Transmit Bytes", index),
            rx_packets=_column_int(rows, "Receive Packets", index),
            tx_packets=_column_int(rows, "Transmit Packets", index),
            rx_errors=_column_int(rows, "Receive Errors", index),
            tx_errors=_column_int(rows, "Transmit Errors", index),
            rx_dropped=_column_int(rows, "Receive Dropped", index),
            tx_dropped=_column_int(rows, "Transmit Dropped", index),
        )
    columns, rows = _table(html, "Wi-Fi Network Statistics")
    for index, column in enumerate(columns):
        band = re.fullmatch(r"(2\.4|5|6)\s*GHz", column, re.IGNORECASE)
        if not band:
            continue
        stats.wifi[band.group(1).replace(".", "_") + "ghz"] = WifiBandStats(
            rx_bytes=_column_int(rows, "Receive Bytes", index),
            tx_bytes=_column_int(rows, "Transmit Bytes", index),
            rx_packets=_column_int(rows, "Receive Packets", index),
            tx_packets=_column_int(rows, "Transmit Packets", index),
            rx_errors=_column_int(rows, "Receive Error Packets", index),
            tx_errors=_column_int(rows, "Transmit Error Packets", index),
        )
    return stats
