"""Lay a whole book on one SPARKX i7 plate as a Creality Print project:
out/<book>/<book>-book.3mf. Run book.py first, with the same BOOK (instax or mini).

Creality Print ignores a project's process settings once its own preset loads, but it
always applies per-object settings, so the layer height and shells go on every object.
"""
import os
from pathlib import Path

from creality_plate import PlateObject, write_project

BOOK = os.environ.get("BOOK", "instax")
OUT = Path(__file__).parent / "out" / BOOK

# 0.2 mm layers still leave a full layer of gap in every 0.35 mm hinge clearance, and are
# about a quarter faster than 0.16; 2 walls, since the panels are thin enough to be nearly
# solid anyway. Elephant foot compensation keeps the first layer from bridging the gaps
# between hinge parts, which is what welds print-in-place hinges.
PROCESS = {"layer_height": "0.2", "wall_loops": "2", "sparse_infill_density": "15%",
           "top_shell_layers": "4", "bottom_shell_layers": "3",
           "brim_type": "no_brim", "enable_support": "0",
           "elefant_foot_compensation": "0.2", "elefant_foot_compensation_layers": "2"}

# Creality Hyper PLA, black; the template already carries its preset.
PLA = {"filament_settings_id": "Hyper PLA @SPARKX i7 0.4 nozzle", "filament_type": "PLA",
       "filament_colour": "#000000", "nozzle_temperature": "220",
       "nozzle_temperature_initial_layer": "220", "hot_plate_temp": "55"}

# (part, quarter turns about Z, centre x, centre y)
LAYOUTS = {"instax": [
    ("pages_1_2", 0, 33.15, 102.3), ("pages_3_4", 0, 94.95, 102.3), ("pages_5_6", 0, 156.75, 100.2),
    ("back_cover", 0, 221.95, 55.1), ("front_cover", 0, 221.95, 158.7), ("spine", 1, 53.0, 221.2),
], "mini": [("mini_book", 0, 130.0, 130.0)]}
LAYOUT = LAYOUTS[BOOK]
TITLE = {"instax": "Instax Mini book, 6 pages", "mini": "Mini book, 4 pages"}[BOOK]


def main():
    objects = [PlateObject(name, x, y, OUT / f"{name}.stl", PROCESS, turns)
               for name, turns, x, y in LAYOUT]
    out = OUT / f"{BOOK}-book.3mf"
    boxes = write_project(out, objects, plate_name=TITLE, filaments=[PLA], edge=3.0, gap=2.0,
                          process={**PROCESS, "print_settings_id": f"{TITLE}, 0.2 mm"})
    for name, lo, hi in boxes:
        print(f"{name:12s} {hi[0]-lo[0]:6.1f} x {hi[1]-lo[1]:6.1f} at x {lo[0]:5.1f}-{hi[0]:5.1f}, y {lo[1]:5.1f}-{hi[1]:5.1f}")
    print("wrote", out.name)


if __name__ == "__main__":
    main()
