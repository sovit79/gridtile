# GridTile

**Tile the windows you already have open into a grid — only when you ask for it.**

Windows 11 removed the old right-click *"Show windows side by side"* menu, and
always-on tiling managers (GlazeWM, komorebi, FancyZones) restructure your
desktop permanently. GridTile is the middle ground:

- Your windows stay free-floating and overlapping as normal.
- One click on the floating button (or one hotkey) snaps **exactly the windows
  that are open right now** into a grid that matches their **count**.
  3 windows → 3 equal cells. 4 → 2×2. 5 → 3+2. 7 → 3+2+2. No empty slots.
- Press it again and the **same grid turns sideways in place**: two windows
  swap side-by-side ⇄ stacked, four windows keep their exact 2×2 cells and
  only exchange seats. Open a fifth window, press, and it re-partitions.
- Double-click (or the undo hotkey) puts everything back, down to which
  windows were maximized or minimized beforehand.

```
  before (messy overlap)              after  (5 windows -> 3+2 grid)
  +--------+                 +-----------+-----------+-----------+
  |  ___   |                 |           |           |           |
  | |  +-==-==-+             |     A     |     B     |     C     |
  | |  |  ___| |             |           |           |           |
  | +==|==|===+ |    --->     +-----------+-----------+-----------+
  |    |  +----+              |      D           |      E          |
  +----+---+                  +------------------+-----------------+
```

> **💜 Show support for $0.99** — the installer is **free for everyone** from this repo's [Releases](https://github.com/sovit79/gridtile/releases). If you like the app, consider buying it on the [Microsoft Store for $0.99](https://apps.microsoft.com/detail/9P6PKGV0WQ3Z). *(Same features; the purchase funds development and updates.)*

## Screenshots

<p align="center"><video src="https://github.com/user-attachments/assets/2e2ccd63-d535-4ebf-a110-fd29dfe94d88" width="900" controls muted loop></video></p>
<p align="center"><b>13 windows → press once: auto grid (3 columns, no empty cells) → press again: the same grid flips in place → double-click: everything back, exactly.</b></p>


<p align="center">If the player stays blank, an ad-blocker is likely killing GitHub's S3 asset redirect — try an incognito tab or the [direct file](https://sovit79.github.io/gridtile/media/gridtile-demo.mp4|mp4) / [mirror](https://github.com/sovit79/gridtile/releases/download/v1.3.8/gridtile-demo.mp4)</p>

| 13 windows, auto-split | flipped in place |
|---|---|
| <img src="docs/images/shot-13-tiled.png" alt="13 windows auto-split into a balanced grid" width="460"/> | <img src="docs/images/shot-13-flipped.png" alt="the same 13-cell grid rotated" width="460"/> |

## ☕ Support (Solana)

```
7ezFFRe8fvEPPFySXcgUZoh9sHWN7De7gDCEVceVgDGm
```

SOL, USDC and USDT all arrive at this one address (SPL network). **Sending over any other network is unrecoverable**, and anyone asking you to use a different address is a scam. A [Store purchase](https://apps.microsoft.com/detail/9P6PKGV0WQ3Z) is the best support; coins come next.

## Install

Requires **Python 3.9+** on Windows 10/11. The only dependency is Pillow.

```powershell
git clone https://github.com/sovit79/gridtile.git
cd gridtile
pip install -e .
gridtile
```

No-install option — just run it from the repo:

```powershell
pip install pillow
python -m gridtile
```

### Start with Windows

```powershell
python scripts\autostart.py          # adds a per-user startup entry
python scripts\autostart.py --remove # takes it back out
```

## Use it

| Action | How |
| --- | --- |
| **Tile / flip orientation** | Click the floating button · tray icon left-click · `Win+Ctrl+G` |
| **Restore everything (undo whole chain)** | Double-click the button · tray → *Undo last tile* · `Win+Ctrl+Shift+G` |
| **Flip layout** (balanced ⇄ uniform) | Tray · `Win+Ctrl+Shift+T` |
| **Pick the target monitor** | Tray → *Tile on:* cycles focused → all → screen #1 → #2 … |
| **Change cell order** | Right-click the button · tray → *Cell order* |
| **Move / hide the button** | Drag it anywhere · tray → *Show floating button* |
| **Move to another monitor** | Focus a window on that monitor; the button follows |

### The one-button contract

The button is the whole product; the rules are deliberately boring:

| Screen state | Press does |
| --- | --- |
| windows overlapping freely | tiles them into the count-shaped grid (`2x2H`) |
| tiled, same window count | **turns the grid 90° inside the same monitor area** (`2x2H → 2x2V`): 2 windows go side-by-side ⇄ top/bottom, 4 windows keep their exact cells and only swap which window sits in which, 5 windows turn their 3+2 rows into 2+2+1 |
| window count changed (new window opened/closed) | re-partitions fresh for the new count |
| tiled, double-click | restores every window of the chain to exactly where it floated before the first press |

The seat assignment from the first press is pinned for the chain, so flipping
back always returns each window to the cell it had — even if the z-order or
focus changed in between. The button docks top-right **just left of the
window minimise button**, on whatever monitor holds the foreground window.

This mirrors what the open-source tiling community settled on — Winland's
*flip the split direction* (`Win+J`), spacewin's *flip root split axis*,
Tessera's *arrange columns ↔ rows* (`Win+Alt+O`) and the old
Win11AutoHotKeyFixes *tile H / tile V* pair — except reached with a single
visible button instead of hotkey archaeology.

Hotkeys are configurable in `%APPDATA%\GridTile\config.json` (see
[Settings](#settings)) — `GridTile` will rebind them on next start.

If a hotkey is already owned by another program, GridTile does not give up: it
walks a short list of alternates, binds the first free one, and tells you in a
toast which key took effect. `Win+Ctrl+Shift+T` is a frequent casualty because
Windows and various vendors reserve `Win+Ctrl+Shift+*` sets.

### Install (Windows, no Python needed)

Grab **GridTile Setup x.y.z.exe** from the GitHub Releases page (or the store).
Per-user install (no admin), optional *Start with Windows*, and a clean
uninstall. Builds are produced by `scripts\build_exe.py` (PyInstaller) +
`installer\gridtile.iss` (Inno Setup); the store package is produced by
`scripts\build_msix.ps1` — see [STORE.md](STORE.md).

### Verify it on your machine

```powershell
python scripts\test.py           # 74 assertions, no windows touched
python scripts\status.py         # is the resident app healthy right now?
python scripts\selfcheck.py 4    # tile 4 real windows, verify, undo
python scripts\flipcheck.py 2    # press/flip/flip-back/chain-undo on live windows
python scripts\clicktest.py 4    # the same, driven by real messages to the button window
python scripts\overlays.py       # flash the ghost grid and toast, capture them
```

`scripts\test.py` runs the suite without needing pytest installed; the same
files also work under `pytest -q`.

`status.py` enumerates the windows each component is supposed to own (button,
hotkey sink, tray), prints the effective settings and the tail of
`%APPDATA%\GridTile\gridtile.log`, and exits non-zero if anything is missing.
Useful because the app has no console of its own.

`flipcheck.py` walks the one-button contract against real windows and real
Win32 moves: press (h grid) → press (v flip, same area, seats transposed) →
press (exact h again) → chain undo (original free rects). `clicktest.py`
repeats it but drives the actual `GridTileButton` window with posted mouse
messages, so it covers the full UI-thread → worker → engine path, including
the double-click restore. Screenshots of every stage land in
`%APPDATA%\GridTile`.

`selfcheck.py` spawns `scripts\testhost.py` as a separate process so the tiler's
own-process filter cannot mistake the test windows for GridTile's UI. It then
asserts that every window lands exactly on its planned cell, that no two tiled
windows overlap, that undo restores the original rectangles, and that the
resident process really created its button window. It writes a screenshot into
the `%APPDATA%\GridTile` folder so you can look at the result.

`overlays.py` is the visual check: it draws the ghost grid and the toast pill
through the same layered-window path the app uses, samples the screen pixels
where they should have appeared, and saves crops you can open. Layered windows
fail silently, which is exactly the bug class this catches.

### What "grid sized to the count" means

Measured on a 1920x1040 work area with the defaults (`python scripts\shapes.py`
prints this table for any screen size):

| Windows | Shape | Windows | Shape |
| --- | --- | --- | --- |
| 1 | full screen | 7 | 4 + 3 |
| 2 | 1 x 2 | 8 | 2 x 4 |
| 3 | 1 x 3 | 9 | 3 x 3 |
| 4 | 2 x 2 | 10 | 4 + 3 + 3 |
| 5 | 3 + 2 | 11 | 4 + 4 + 3 |
| 6 | 2 x 3 | 12 | 3 x 4 |

Two rules drive that. Up to three windows go side by side, which is what the old
Windows "show windows side by side" did. Four or more aim for the roughly square
shape people expect, and rows are filled widest-first, so a leftover window
becomes one wide cell instead of a hole in the grid.

The shape then adapts to the screen: on a portrait 1080x1920 monitor three
windows stack as 3 rows, and two windows on a 3440x1440 ultrawide stay side by
side rather than becoming two tall columns. A phone-tethering window next to
three browser windows does not end up in an absurdly thin strip either.

## Command line

```powershell
python -m gridtile --list              # show which windows would be tiled
python -m gridtile --dry-run           # print the planned rectangles, move nothing
python -m gridtile --once              # tile a single time and exit
python -m gridtile --once --layout uniform
python -m gridtile --settings          # dump effective settings + config path
```

Useful for checking behaviour on your monitor layout without touching anything,
and for binding the action to a hardware key or a AutoHotkey script.

## Settings

`%APPDATA%\GridTile\config.json` (created on first run):

| Key | Default | Meaning |
| --- | --- | --- |
| `layout_mode` | `"balanced"` | `balanced` fills the screen with rows of equal height. `uniform` makes every cell identical and centers the block. |
| `target_aspect` | `1.18` | Preferred cell shape. `1.0` = square, higher = wider cells. |
| `gap` / `margin` | `0` / `0` | Pixels between cells / around the grid. |
| `order` | `"zorder"` | Which window gets which cell: `zorder`, `area`, `position`, `title`. |
| `pin_focused` | `true` | Keep the window you were using in the top-left cell. |
| `include_minimized` | `true` | Pull minimized windows back onto the grid. |
| `monitor_scope` | `"current"` | `current` = active monitor, `all` = every monitor, or a number (`"2"`) to always tile that screen. Tray menu *Tile on:* cycles these. |
| `tile_hotkey` | `"win+ctrl+g"` | Any `win/ctrl/alt/shift` + key spec, or `""` to disable. |
| `undo_hotkey` | `"win+ctrl+shift+g"` | |
| `cycle_hotkey` | `"win+ctrl+shift+t"` | |
| `show_floating_button` | `true` | The on-screen button. |
| `button_corner` | `"top-right"` | `top-right`, `top-left`, `bottom-right`. |
| `show_preview` / `preview_ms` | `true` / `550` | Flash the ghost grid before windows move. |
| `animate` / `animation_steps` | `true` / `10` | Glide windows into place. |

Invalid values fall back to defaults, so a typo cannot stop the app from
starting.

## How it works

```
gridtile/
  layout.py    pure geometry: n windows -> n cells (unit-tested, no Win32)
  winutil.py   ctypes Win32: enumerate, filter, measure and move windows
  engine.py    selection, ordering, snapshots for undo, the moves themselves
  hotkeys.py   RegisterHotKey on a private message-pump thread
  winapi.py    ctypes prototypes, window classes, layered blits, pump threads
  overlay.py   Pillow sprites (button, ghost grid, toast)
  uiwin.py     the floating button window + transient overlays
  traywin.py   native tray icon and context menu (shell32, no pystray)
  app.py       wiring, worker queue, CLI
```

A few deliberate choices:

- **No always-on hooks.** Nothing watches your windows. All state is read on
  demand, so GridTile is invisible until you press the button.
- **One thread per message owner.** Hotkeys, the tray icon and the overlays each
  live on a `MessageThread` that also runs work posted to it, so no Win32 object
  is ever touched from two threads.
- **DPI correct.** The process opts into per-monitor-v2 awareness, so grids are
  exact on 125%/150% displays and on mixed-DPI multi-monitor setups.
- **Real filtering.** Shell infrastructure, tool windows, cloaked windows from
  other virtual desktops, widgets, search/IPC surfaces and tiny popups are all
  excluded, using window styles, extended styles, class names, process names
  and the DWM cloak attribute.
- **Exact undo.** Before every tile the previous rect plus the maximized and
  minimized flags of each touched window are recorded, so undo restores the
  original state rather than an approximation.
- **Never blocked by a hung app.** Every move uses `SWP_ASYNCWINDOWPOS`, so a
  frozen application cannot freeze the tiling job — `SetWindowPos` without it
  is a synchronous cross-thread message, which is exactly how tiling tools
  used to hang.
- **Pinned seats.** A press chain remembers the first press' window→cell
  assignment, so h→v→h returns each window to its original cell regardless of
  z-order churn between presses.

## Comparison with the usual options

| | Auto-tiling (GlazeWM, komorebi) | Zone managers (FancyZones) | **GridTile** |
| --- | --- | --- | --- |
| Tiles only on demand | no | yes | **yes** |
| Cell count follows open windows | yes | no (fixed zones) | **yes** |
| No pre-drawn zone setup | yes | no | **yes** |
| Free overlapping layout by default | no | yes | **yes** |
| One-click undo | n/a | partial | **yes** |

## Troubleshooting

- **Nothing happens / "No tilable windows"** — the app only sees ordinary
  app windows. `python -m gridtile --list` shows exactly what it found.
- **A hotkey fails to register** — another app owns it. The toast says so; pick
  a different `tile_hotkey` in the config.
- **A window is missed or shouldn't be tiled** — tune `order`,
  `include_minimized`, or add the process name to `BLACKLIST_PROCESSES` /
  class name to `BLACKLIST_CLASSES` in `gridtile/winutil.py`, then restart.
- **Button in the way** — drag it, or set `button_corner`, or turn it off and
  use the hotkey.
- **Button or preview invisible** — everything GridTile draws goes through
  `UpdateLayeredWindow`, which fails silently and leaves the window blank
  rather than wrong-looking. `python scripts\probe.py` isolates that path and
  reports the Win32 error code.
- **Log file** — `%APPDATA%\GridTile\gridtile.log`.

## Development

```powershell
pip install -e ".[dev]"
python scripts\test.py        # 52 assertions, no display needed (pytest works too)
python scripts\lint.py        # syntax warnings + unused imports, no dependencies
python scripts\shapes.py      # what grid each window count produces
python scripts\status.py      # inspect a running instance
python scripts\selfcheck.py 4 # end-to-end: tile, verify, undo
python scripts\flipcheck.py 4 # one-button press chain, live windows
python scripts\clicktest.py 4 # the same through the real button window
python scripts\overlays.py    # ghost grid and toast, with screenshots
python scripts\findbtn.py     # physical monitor layout and where the button landed
python scripts\build_exe.py   # PyInstaller onedir -> dist\GridTile\GridTile.exe
```

Two conventions worth knowing before changing geometry:

* A **rect** is `(left, top, right, bottom)` as Win32 reports it; a **cell** is
  `(x, y, width, height)` as `MoveWindow` wants it. `winutil.as_cell` and
  `as_bounds` convert between them, and snapshots store cells. Passing a rect
  where a cell is expected reads the right edge as a width, which is how undo
  once managed to shrink every window.
* Coordinates are **physical pixels** under per-monitor-v2 awareness, so the
  virtual desktop origin can be negative. Anything that indexes a full-desktop
  screenshot has to subtract it.

## License

Proprietary — all rights reserved. The source is published for viewing and reference only; copying, modifying, redistributing, reselling, or creating derivative works requires prior written permission. Buying on the Store is optional support.
