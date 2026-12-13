"""Lay the pieces on one SPARKX i7 plate, flat top down, in PLA on the textured
PEI plate. Run after top.py; writes out/rod-shelf-top.3mf."""
from pathlib import Path

import trimesh

from creality_plate import BED, PlateObject, write_project

OUT = Path(__file__).parent / "out"
EDGE, GAP = 2.0, 4.0       # two default pieces need 251.4 of the 260 mm bed

# Fast draft settings: a thick flat part that carries almost no load.
SETTINGS = {"layer_height": "0.28", "wall_loops": "2", "sparse_infill_density": "12%"}

# Matte black PLA (spool label: 190-230 C nozzle, 55-65 C bed). The preset name is a
# Creality Print filament preset; rename it to one of yours.
PLA = {
    "filament_type": "PLA",
    "filament_settings_id": "Generic PLA @SPARKX i7 0.4 nozzle",
    "filament_colour": "#000000",
    "nozzle_temperature": "215", "nozzle_temperature_initial_layer": "212",
    "nozzle_temperature_range_low": "190", "nozzle_temperature_range_high": "230",
    "hot_plate_temp": "55", "hot_plate_temp_initial_layer": "60",
    "textured_plate_temp": "55", "textured_plate_temp_initial_layer": "60",
    "fan_min_speed": "100", "fan_max_speed": "100", "overhang_fan_speed": "100",
    "filament_max_volumetric_speed": "18",
}
PROCESS = {**SETTINGS, "sparse_infill_pattern": "grid", "enable_support": "0", "brim_type": "no_brim",
           "print_settings_id": "Rod shelf top, PLA", "curr_bed_type": "Textured PEI Plate"}


def main():
    files = sorted(OUT.glob("top-*.stl"))
    assert files, "run top.py first"
    depths = [trimesh.load_mesh(f).extents[1] for f in files]
    used = sum(depths) + GAP * (len(files) - 1)
    assert used <= BED - 2 * EDGE, f"{len(files)} pieces need {used:.1f} mm of the {BED:g} mm bed; print them on separate plates"
    objects, y = [], (BED - used) / 2
    for f, depth in zip(files, depths):
        objects.append(PlateObject(f.stem, BED / 2, y + depth / 2, f, SETTINGS))
        y += depth + GAP
    out = OUT / "rod-shelf-top.3mf"
    boxes = write_project(out, objects, plate_name="Rod shelf top", process=PROCESS, filaments=[PLA], edge=EDGE, gap=GAP)
    print(f"wrote {out.name}: {len(boxes)} piece(s), clear of the bed edges and each other")


if __name__ == "__main__":
    main()
