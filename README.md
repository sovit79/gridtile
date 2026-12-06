# GridTile

**Tile the windows you already have open into a grid — only when you ask for it.**

Windows 11 removed the old right-click *"Show windows side by side"* menu, and
always-on tiling managers (GlazeWM, komorebi, FancyZones) restructure your
desktop permanently. GridTile is the middle ground:

- Your windows stay free-floating and overlapping as normal.
- One click on the floating button (or one hotkey) snaps **exactly the windows
  that are open right now** into a grid that matches their **count**.
  3 windows → 3 equal cells. 4 → 2×2. 5 → 3+2. 7 → 3+2+2. No empty slots.
- One more press undoes everything, down to which windows were maximized or
  minimized beforehand.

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
| **Tile now** | Click the floating button · tray icon left-click · `Win+Ctrl+G` |
| **Undo** | Tray → *Undo last tile* · `Win+Ctrl+Shift+G` |
| **Flip layout** (balanced ⇄ uniform) | Double-click the button · tray · `Win+Ctrl+Shift+T` |
| **Change cell order** | Right-click the button · tray → *Cell order* |
| **Move / hide the button** | Drag it anywhere · tray → *Show floating button* |
| **Move to another monitor** | Focus a window on that monitor; the button follows |

Hotkeys are configurable in `%APPDATA%\GridTile\config.json` (see
[Settings](#settings)) — `GridTile` will rebind them on next start.

If a hotkey is already owned by another program, GridTile does not give up: it
walks a short list of alternates, binds the first free one, and tells you in a
toast which key took effect. `Win+Ctrl+Shift+T` is a frequent casualty because
Windows and various vendors reserve `Win+Ctrl+Shift+*` sets.

### Verify it on your machine

```powershell
python tests\test_layout.py      # geometry only, no windows touched
python scripts\selfcheck.py      # opens 3 Notepad windows, tiles, checks, undoes
```

`selfcheck.py` asserts that every window lands exactly on its planned cell,
that no two tiled windows overlap, that undo restores the original rectangles,
and that the resident process really created its button window. It writes a
screenshot into `%APPDATA%\GridTile\` so you can look at the result.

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
| `gap` / `margin` | `8` / `8` | Pixels between cells / around the grid. |
| `order` | `"zorder"` | Which window gets which cell: `zorder`, `area`, `position`, `title`. |
| `pin_focused` | `true` | Keep the window you were using in the top-left cell. |
| `include_minimized` | `true` | Pull minimized windows back onto the grid. |
| `monitor_scope` | `"current"` | `current` tiles only the active monitor, `all` tiles every one. |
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
- **Log file** — `%APPDATA%\GridTile\gridtile.log`.

## Development

```powershell
pip install -e ".[dev]"
python tests\test_layout.py     # 21 layout assertions, no display needed
pytest -q
```

## License

MIT
