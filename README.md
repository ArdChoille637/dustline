# Dustline

A turn-based **2.5D isometric** wasteland crawl for the PicoCalc, written as a Picoware (MicroPython) app.
Walk a 20x20 desert map with raised mesas, rock walls and water; fight radscorpions and raiders with
**aimed shots** (pick a target and a body part, spend Action Points); loot caps, stims and a rifle; reach the gate.
A wrist computer shows stats, inventory and a fog-of-war map.

![explore](docs/explore.png) ![aim](docs/aim.png) ![wrist inventory](docs/wrist-inv.png) ![wrist map](docs/wrist-map.png)

## Controls
| Key | Action |
|---|---|
| **Q E Z C** | Move one tile along the iso diagonals: Q up-left, E up-right, Z down-left, C down-right (the four corners of the key block = the four tile edges) |
| Walk into an enemy | Punch it |
| **Arrow Up** | Stim |
| **Arrow Left / Right** | Equip favorite weapon (Left = slot 1, Right = slot 2; free action) |
| **Arrow Down** | Open the wrist computer (STAT / INV / MAP) |
| Enter or V | Aim (needs a target in range + line of sight) |
| Aim: A/D, W/S, Enter, Back | Cycle target, cycle body part, fire (weapon's AP cost), leave (world takes one turn) |
| Wrist computer: A/D tabs, W/S rows, Enter use/equip, Left/Right set favorite slot | Down or Back closes |
| H | Stim (alias) |
| Space / . | Wait a turn |
| Back | Title menu (game is kept) / exit from the title |

Weapons: 10mm Pistol (start) and a Hunting Rifle found on the map (longer range, +accuracy, 32 AP). In the wrist computer's INV tab,
press Left/Right on a weapon to assign it to a favorite slot.

## Install
- **Wireless (preferred):** on the PicoCalc open *Library > Applications > ftp-server* (WiFi connected; it shows its IP;
  Back stops it), then on the Mac: `python3 tools/push.py`. It finds the device on the LAN (or pass `--host <ip>`),
  uploads every file to `/sd/picoware/apps/`, downloads each one back and compares bytes, and remembers the IP.
  Relaunch Dustline on the device to load the new code. The stock ftp-server has **no login**: anyone on the network can write
  the SD card while it is open, so use it on home WiFi and press Back when done.
- **Card:** `tools/install-to-sd.sh` (copies to the `PICOCALC` volume and ejects).
- **Simulator:** symlink `apps/Dustline.py` and `apps/dust/` into `picoware/simulator/sdcard/picoware/apps/`, then `--app Dustline`.

## Layout
- `apps/Dustline.py` entry; `apps/dust/{data,world,render,app}.py`
- `world.py` is pure Python (no Picoware imports): `python3 tests/test_core.py`; `python3 tests/test_push.py` tests the pusher against a stand-in for the device's FTP server
- `render.py` projects 2:1 diamonds with extruded height, painter's-algorithm order, entities drawn with their cell.
  It calls the native `_fill_polygon` etc. directly (no per-vertex `Vector` allocation) and **clips every shape to the
  screen itself**: the simulator's native polygon fill paints a stray full-width band for shapes with negative x.
- `tests/scripts/gen.py` builds simulator key scripts (`gen.py "enter z*4 c*2 enter"`).

## Relationship to fnv_decomp
This is **not a port**. [momusdigital/fnv_decomp](https://github.com/momusdigital/fnv_decomp) is a byte-matching C++ decompilation of the
PC Fallout: New Vegas executable (Gamebryo 3D engine, x86, ~6.5k files, no assets); none of that can run on an RP2350 and no
code from it is used here. It served as a *reference for the rules vocabulary* only: the seven-attribute stat set, the Action
Point formula (65 + 3xAGI), and the aimed-shot/body-part idea come from reading its `ActorValue` enums. All code, map
and sprites here are original. Names are deliberately generic: no Fallout/Bethesda marks or assets (the in-game
wrist computer, aim mode, stims and STR/END/AGI/PER/INT/CHA/LCK attributes were renamed 2026-11-29 for this).
