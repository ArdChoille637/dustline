# Dustline

A turn-based **2.5D isometric** wasteland crawl for the PicoCalc, written as a Picoware (MicroPython) app.
Walk a 20x20 desert map with raised mesas, rock walls and water; fight radscorpions and raiders with
**VATS-style aimed shots** (pick a target and a body part, spend Action Points); loot caps and stimpaks; reach the gate.

![explore](docs/explore.png) ![vats](docs/vats.png)

## Controls
| Key | Action |
|---|---|
| Arrow keys | Move one tile along the iso diagonals (Up = screen up-right, Right = down-right, Down = down-left, Left = up-left) |
| Bump an enemy | Punch it |
| V or Enter | VATS (needs a target in range + line of sight) |
| VATS: Left/Right, Up/Down, Enter, Back | Cycle target, cycle body part, fire (20 AP), leave (world takes one turn) |
| H | Use a stimpak |
| Space / . | Wait a turn |
| Back | Title menu (game is kept) / exit from the title |

## Install
- Simulator: symlink `apps/Dustline.py` and `apps/dust/` into `picoware/simulator/sdcard/picoware/apps/`, then `--app Dustline`.
- Device: `tools/install-to-sd.sh` (copies to the `PICOCALC` card and ejects).

## Layout
- `apps/Dustline.py` entry; `apps/dust/{data,world,render,app}.py`
- `world.py` is pure Python (no Picoware imports): `python3 tests/test_core.py`
- `render.py` projects 2:1 diamonds with extruded height, painter's-algorithm order, entities drawn with their cell.
  It calls the native `_fill_polygon` etc. directly (no per-vertex `Vector` allocation) and **clips every shape to the
  screen itself**: the simulator's native polygon fill paints a stray full-width band for shapes with negative x.
- `tests/scripts/gen.py` builds simulator key scripts (`gen.py "enter down*4 right*2 v"`).

## Relationship to fnv_decomp
This is **not a port**. [momusdigital/fnv_decomp](https://github.com/momusdigital/fnv_decomp) is a byte-matching C++ decompilation of the
PC Fallout: New Vegas executable (Gamebryo 3D engine, x86, ~6.5k files, no assets); none of that can run on an RP2350 and no
code from it is used here. It served as a *reference for the rules vocabulary* only: the SPECIAL stat set, the Action
Point formula (65 + 3xAGI), and the aimed-shot/body-part idea come from reading its `ActorValue` enums. All code, map
and sprites here are original. Names are deliberately generic (no Fallout/Bethesda marks or assets).
