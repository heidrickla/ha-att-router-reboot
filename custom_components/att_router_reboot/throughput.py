"""Throughput from the gateway's cumulative byte counters.

Home-Assistant-free, like parse.py. The home network page's byte counters
wrap at 2**32: a BGW320-500 port read 4.0 GB after 800 million packets, which
no traffic of real frame sizes allows. A counter that went down between two
reads is therefore taken to have wrapped once, unless it was already past
2**32 (a wider counter, so it was reset) or the gateway rebooted in between,
which the coordinator tells from the uptime.
"""

from __future__ import annotations

COUNTER_SPAN = 2**32


def counter_delta(previous: int, current: int) -> int | None:
    """Bytes counted between two reads of one counter, or None when it was reset."""
    if current >= previous:
        return current - previous
    if previous >= COUNTER_SPAN:
        return None
    return current + COUNTER_SPAN - previous


def megabits_per_second(
    previous: int | None, current: int | None, seconds: float
) -> float | None:
    """The average rate between two reads, in Mbit/s; None when it cannot be told."""
    if previous is None or current is None or seconds <= 0:
        return None
    delta = counter_delta(previous, current)
    if delta is None:
        return None
    return round(delta * 8 / seconds / 1_000_000, 3)
