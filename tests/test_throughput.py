"""Throughput across the gateway's wrapping byte counters.

    python -m pytest tests/test_throughput.py

Loads throughput.py by path, as test_parse.py does, so it runs with no Home
Assistant.
"""

import importlib.util
import pathlib

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

_PATH = (
    pathlib.Path(__file__).resolve().parent.parent
    / "custom_components"
    / "att_router_reboot"
    / "throughput.py"
)
_spec = importlib.util.spec_from_file_location("throughput", _PATH)
assert _spec and _spec.loader
throughput = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(throughput)

SPAN = throughput.COUNTER_SPAN


@settings(derandomize=True, deadline=None)
@given(st.integers(0, SPAN - 1), st.integers(0, SPAN - 1))
def test_a_32_bit_counter_gives_back_what_it_counted(start, counted):
    """Up to one wrap between reads, the delta is exactly the bytes counted."""
    assert throughput.counter_delta(start, (start + counted) % SPAN) == counted


@settings(derandomize=True, deadline=None)
@given(st.integers(SPAN, 2**64), st.integers(0, SPAN))
def test_a_wider_counter_that_went_down_was_reset(previous, current):
    if current < previous:
        assert throughput.counter_delta(previous, current) is None


def test_the_rate_is_in_megabits_per_second():
    assert throughput.megabits_per_second(0, 125_000_000, 1.0) == 1000.0
    assert throughput.megabits_per_second(1_000, 1_000, 120.0) == 0.0


def test_the_rate_crosses_a_wrap():
    """15 MB counted across the wrap over two minutes is 1 Mbit/s."""
    previous = SPAN - 5_000_000
    assert throughput.megabits_per_second(previous, 10_000_000, 120.0) == 1.0


@pytest.mark.parametrize(
    ("previous", "current", "seconds"),
    [(None, 10, 1.0), (10, None, 1.0), (10, 20, 0.0), (SPAN + 10, 5, 120.0)],
)
def test_the_rate_is_none_when_it_cannot_be_told(previous, current, seconds):
    assert throughput.megabits_per_second(previous, current, seconds) is None
