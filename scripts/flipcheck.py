r"""End-to-end check of the one-button flip chain against the live desktop.

    python scripts\flipcheck.py [window_count]

Spawns throwaway windows (scripts\testhost.py), then presses the button
semantics without any mouse: tile -> flip -> flip back -> double-click undo.
Every stage asserts against real window rectangles and saves a screenshot
into %APPDATA%\GridTile so the result can be eyeballed.

Assertions (count defaults to 2):
  press 1  h grid: every window on its planned h cell
  press 2  v grid: same monitor area, positions changed, cells non-overlapping
  press 3  h grid again: same cell set as press 1
  double   chain undo: every window back at its original rectangle
"""

from __future__ import annotations

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))

from gridtile import engine, winutil as w  # noqa: E402
from gridtile.config import config_dir, load_settings  # noqa: E402
from selfcheck import (TOLERANCE, TestHost, find_gridtile_windows,  # noqa: E402
                       on_planned, overlapping, parse_count, rects)


def stage(tag: str, shot_ok: bool = True) -> dict[int, tuple[int, int, int, int]]:
    from PIL import ImageGrab
    after = rects()
    if shot_ok:
        path = os.path.join(config_dir(), f"flip-{tag}.png")
        ImageGrab.grab(all_screens=True).save(path)
        print(f"  screenshot -> {path}")
    return after


def main() -> int:
    count = parse_count(sys.argv[1:])
    count = max(2, count)
    w.enable_dpi_awareness()
    settings = load_settings().normalized()
    settings.monitor_scope = "all"   # independent of which monitor has focus
    settings.animate = False         # exact rectangles, no tween race
    settings.show_preview = False

    failures: list[str] = []
    own = find_gridtile_windows()
    print(f"resident GridTile windows: {own or 'none (engine-driven test)'}")

    print(f"\nstarting host with {count} windows...")
    host = TestHost(count)
    host.__enter__()
    with host:
        ours = [hwnd for hwnd in host.handles if hwnd in rects()]
        if len(ours) != count:
            print(f"FAIL: engine sees {len(ours)}/{count} of our windows")
            return 1

        # Confine the engine to our windows: live consoles and transient
        # app windows would otherwise change the tilable count between
        # presses (a count change legitimately starts a fresh partition,
        # which would defeat a flip-chain test).
        real_for_monitor = engine.windows_for_monitor
        ours_set = set(ours)
        engine.windows_for_monitor = lambda m, s: [
            win for win in real_for_monitor(m, s) if win.hwnd in ours_set
        ]

        original = rects()
        store: list[engine.Snapshot] = []
        state = engine.PressState()

        # --- press 1: fresh horizontal grid --------------------------------
        print("\nPRESS 1 (tile, orientation h)")
        r1 = engine.tile_press(settings, store, state)
        print(f"  {r1.summary()} grid={r1.grid} chain={state.chain}")
        if "V" in r1.grid:
            failures.append("press 1 should be horizontal")
        if state.chain != 1:
            failures.append(f"first press opened chain {state.chain}")
        after1 = stage("press1")
        for hwnd in ours:
            r = after1[hwnd]
            print(f"    {hwnd}: {r} center=({(r[0]+r[2])//2},{(r[1]+r[3])//2})")
        print(f"    cells: {r1.cells}")
        for hwnd in ours:
            if not on_planned(after1[hwnd], r1.cells):
                failures.append(f"press1: hwnd {hwnd} at {after1[hwnd]}")
        if overlapping([after1[h] for h in ours]):
            failures.append("press1: overlapping windows")

        # --- press 2: same count -> flip to vertical ------------------------
        print("\nPRESS 2 (flip, orientation v)")
        r2 = engine.tile_press(settings, store, state)
        print(f"  {r2.summary()} grid={r2.grid} chain={state.chain}")
        if "V" not in r2.grid:
            failures.append("press 2 should be vertical (flip of h)")
        if state.chain != 1:
            failures.append(f"flip opened a new chain ({state.chain})")
        after2 = stage("press2")
        for hwnd in ours:
            if not on_planned(after2[hwnd], r2.cells):
                failures.append(f"press2: hwnd {hwnd} at {after2[hwnd]}")
        if all(after2[h] == after1[h] for h in ours):
            failures.append("press 2 moved no window")
        if overlapping([after2[h] for h in ours]):
            failures.append("press2: overlapping windows")

        # --- press 3: flip back to horizontal -------------------------------
        print("\nPRESS 3 (flip back, orientation h)")
        r3 = engine.tile_press(settings, store, state)
        print(f"  {r3.summary()} grid={r3.grid}")
        if "V" in r3.grid:
            failures.append("press 3 should be horizontal again")
        after3 = stage("press3")
        for hwnd in ours:
            r = after3[hwnd]
            print(f"    {hwnd}: {r} center=({(r[0]+r[2])//2},{(r[1]+r[3])//2})")
        print(f"    cells: {r3.cells}")
        # With the same window set the plan is deterministic: every window
        # lands exactly where press 1 put it.
        for hwnd in ours:
            if after3[hwnd] != after1[hwnd]:
                failures.append(f"press3: hwnd {hwnd} at {after3[hwnd]}, "
                                f"press1 was {after1[hwnd]}")

        # --- double click: whole chain back to the free layout --------------
        print("\nDOUBLE-CLICK (chain undo)")
        restored = engine.chain_undo(store, state.chain)
        state.reset()
        print(f"  restored {restored} window(s)")
        if restored == 0:
            failures.append("chain undo restored nothing")
        after4 = stage("undone")
        for hwnd in ours:
            got, want = after4[hwnd], original[hwnd]
            if any(abs(a - b) > TOLERANCE for a, b in zip(got, want)):
                failures.append(f"undo: hwnd {hwnd} at {got}, want {want}")
        if store:
            failures.append(f"{len(store)} snapshots left after chain undo")

        engine.windows_for_monitor = real_for_monitor

    print()
    if failures:
        for line in failures:
            print(f"FAIL: {line}")
        return 1
    print(f"PASS: one-button tile/flip/flip-back/chain-undo verified "
          f"with {count} live windows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
