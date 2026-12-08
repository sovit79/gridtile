"""Tests for the one-button press state machine (no windows, no Win32 moves).

PressState.decide owns the whole user-visible contract:
  * count changed          -> fresh grid, orientation resets to "h"
  * same count pressed     -> flip h <-> v in place
  * same window count run  -> one chain id (double-click restores the start)
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from gridtile.engine import Snapshot, chain_undo  # noqa: E402
from gridtile.engine import PressState, _apply_priority  # noqa: E402


class FakeWin:
    def __init__(self, hwnd: int) -> None:
        self.hwnd = hwnd


def test_apply_priority_pins_seats():
    ordered = [FakeWin(1), FakeWin(2), FakeWin(3)]
    out = _apply_priority(ordered, [3, 1])
    assert [x.hwnd for x in out] == [3, 1, 2]


def test_apply_priority_ignores_stale_entries():
    ordered = [FakeWin(1), FakeWin(2)]
    out = _apply_priority(ordered, [99, 2])
    assert [x.hwnd for x in out] == [2, 1]


def test_apply_priority_empty_pinned():
    ordered = [FakeWin(5), FakeWin(6)]
    assert _apply_priority(ordered, []) == ordered


def test_first_press_is_horizontal_new_chain():
    st = PressState()
    assert st.decide({0: 2}) == {0: "h"}
    assert st.chain == 1


def test_same_count_flips_back_and_forth():
    st = PressState()
    assert st.decide({0: 2}) == {0: "h"}
    assert st.decide({0: 2}) == {0: "v"}
    assert st.decide({0: 2}) == {0: "h"}
    assert st.decide({0: 2}) == {0: "v"}
    # one chain across all of it
    assert st.chain == 1


def test_count_change_repartitions_and_new_chain():
    st = PressState()
    st.decide({0: 4})
    st.decide({0: 4})  # now "v"
    assert st.decide({0: 5}) == {0: "h"}  # new count resets to h
    assert st.chain == 2
    assert st.decide({0: 5}) == {0: "v"}


def test_monitors_are_independent():
    st = PressState()
    first = st.decide({0: 2, 1: 4})
    assert first == {0: "h", 1: "h"}
    second = st.decide({0: 2, 1: 4})
    assert second == {0: "v", 1: "v"}
    # monitor 1 gains a window, monitor 0 unchanged
    third = st.decide({0: 2, 1: 5})
    assert third == {0: "h", 1: "h"}


def test_reset_starts_fresh_chain_at_h():
    st = PressState()
    st.decide({0: 2})
    st.decide({0: 2})  # v
    st.reset()
    assert st.decide({0: 2}) == {0: "h"}
    assert st.chain == 2  # a new chain after reset


def test_empty_press_does_not_grow_chain():
    st = PressState()
    st.decide({0: 3})
    first = st.chain
    st.decide({})  # no tilable windows anywhere
    assert st.chain == first


def _snap(chain: int, label: str) -> Snapshot:
    return Snapshot(0.0, [], label, chain)


def test_chain_undo_pops_only_its_chain():
    store = [_snap(1, "old"), _snap(2, "a"), _snap(2, "b"), _snap(2, "c")]
    assert chain_undo(store, 2) == 0  # states are empty; just membership
    assert [s.chain for s in store] == [1]


def test_chain_undo_returns_oldest_first():
    store = [_snap(2, "first"), _snap(2, "later")]
    chain_undo(store, 2)
    assert store == []


def test_chain_undo_zero_chain_is_noop():
    store = [_snap(1, "x")]
    assert chain_undo(store, 0) == 0
    assert len(store) == 1


def test_source_hwnd_scopes_press_to_its_monitor():
    """A caption-button click tiles only the clicked window's monitor."""
    import types
    from gridtile import engine
    from gridtile.config import Settings

    m1 = types.SimpleNamespace(index=1, is_primary=True)
    m2 = types.SimpleNamespace(index=2, is_primary=False)
    real_list = engine.w.list_monitors
    real_for = engine.w.monitor_for_window
    real_fg = engine.w.foreground_monitor
    try:
        engine.w.list_monitors = lambda **_kw: [m1, m2]
        engine.w.monitor_for_window = lambda hwnd: m2
        engine.w.foreground_monitor = lambda: m2
        settings = Settings(monitor_scope="all")
        got = engine.monitor_areas(settings, source_hwnd=42)
        assert got == [m2], got
        # without a source the configured scope still rules
        assert engine.monitor_areas(settings) == [m1, m2]
        assert engine.monitor_areas(Settings(monitor_scope="current")) == [m2]
    finally:
        engine.w.list_monitors = real_list
        engine.w.monitor_for_window = real_for
        engine.w.foreground_monitor = real_fg


if __name__ == "__main__":
    failed = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print(f"PASS {name}")
            except Exception as exc:  # noqa: BLE001
                failed += 1
                print(f"FAIL {name}: {exc!r}")
    sys.exit(1 if failed else 0)
