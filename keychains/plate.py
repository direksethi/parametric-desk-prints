"""Lay the keychains and one split loop each on a Creality Print plate (SPARKX i7,
260 x 260). Each keychain is one object with a base part on filament 1 (black) and
a lettering part on filament 2 (white); the loops are black. Run after keychain.py;
reads out/keychains.json and writes out/keychains.3mf.
"""
import json
from pathlib import Path

from creality_plate import PlateObject, write_project

OUT = Path(__file__).parent / "out"
MAX_PER_PLATE = 4   # the prime tower sits at x 110-150, y 225 up, so the rows stay below it
ROW = 35.0          # keychain row pitch
LOOP_PITCH = 40.0

# Both spools are the same unbranded PETG (240-255 C nozzle, 60-70 C bed, fan on).
# The preset names are locally saved Creality Print filament presets; rename them
# to yours.
PETG = {
    "filament_type": "PETG",
    "nozzle_temperature": "245", "nozzle_temperature_initial_layer": "250",
    # Creality's change_filament_gcode cuts and purges at range_high; the inherited
    # 240 is too cold for this PETG and blocked the nozzle on the black-to-white swap.
    "nozzle_temperature_range_low": "230", "nozzle_temperature_range_high": "255",
    "hot_plate_temp": "70", "hot_plate_temp_initial_layer": "70",
    "textured_plate_temp": "70", "textured_plate_temp_initial_layer": "70",
    "fan_min_speed": "30", "fan_max_speed": "60", "overhang_fan_speed": "90",
    "filament_max_volumetric_speed": "8",
}
FILAMENTS = [
    {**PETG, "filament_settings_id": "Black PETG CFS1 @SPARKX i7 0.4 nozzle", "filament_colour": "#000000"},
    {**PETG, "filament_settings_id": "White PETG @SPARKX i7 0.4 nozzle", "filament_colour": "#FFFFFF"},
]
# Purge per change in mm3, row = from, column = to. Black to white needs a long
# purge or the lettering comes out grey; it happens once, where the base ends.
FLUSH = [[0, 650], [200, 0]]
PROCESS = {"wall_loops": "3", "sparse_infill_density": "20%", "enable_support": "0",
           "layer_height": "0.2", "print_settings_id": "Name keychains, two-colour PETG"}


def layout(keychains):
    """Keychains in a column, one loop each in a row above them."""
    n = len(keychains)
    assert 1 <= n <= MAX_PER_PLATE, f"{MAX_PER_PLATE} keychains fit on one plate; run keychain.py with fewer names"
    y0 = 180 - ROW * n
    objects = [PlateObject(k["text"], 125, y0 + ROW * i,
                           [(f"{k['text']} base", 1, OUT / f"{k['slug']}_base.stl"),
                            (f"{k['text']} lettering", 2, OUT / f"{k['slug']}_text.stl")])
               for i, k in enumerate(keychains)]
    for i in range(n):
        x = 125 + LOOP_PITCH * (i - (n - 1) / 2)
        objects.append(PlateObject(f"Loop {i + 1}", x, 182, [("loop", 1, OUT / "ring.stl")]))
    return objects


def main():
    keychains = json.loads((OUT / "keychains.json").read_text())
    objects = layout(keychains)
    out = OUT / "keychains.3mf"
    write_project(out, objects, plate_name="Name keychains", process=PROCESS,
                  filaments=FILAMENTS, flush=FLUSH, edge=3.0, gap=6.0)
    print(f"wrote {out.name}: {len(objects)} objects")


if __name__ == "__main__":
    main()
