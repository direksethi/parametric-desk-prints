"""Lay every part on one Creality Print plate (SPARKX i7, 260 x 260) with
per-part walls and infill. Run after mount.py; writes out/monitor-light-mount.3mf.

Creality Print ignores a project's own process settings once its preset is
loaded, but it always applies per-object settings, so infill lives there.
"""
from pathlib import Path

from creality_plate import SOLID, PlateObject, write_project

OUT = Path(__file__).parent / "out"

# name, bed x, bed y, per-part settings. Low infill wherever walls carry the load:
# the clip plate, cup and ring are mostly perimeters anyway. The ball keeps more
# so it holds its shape under the clamp, and the bolt is solid since it takes all
# the force on a small cross section.
LAYOUT = [
    ("clip", 55, 130, {"wall_loops": "4", "sparse_infill_density": "15%"}),
    ("cup", 120, 95, {"wall_loops": "4", "sparse_infill_density": "15%"}),
    ("ring", 120, 160, {"wall_loops": "4", "sparse_infill_density": "15%"}),
    ("post", 120, 215, {"wall_loops": "4", "sparse_infill_density": "20%"}),
    ("ball", 175, 95, {"wall_loops": "5", "sparse_infill_density": "30%"}),
    ("bolt", 175, 150, SOLID),
]

# Black PETG (spool label: 240-255 C nozzle, 60-70 C bed, fan on). The preset name is
# a locally saved Creality Print filament preset; rename it to one of yours.
PETG = {
    "filament_type": "PETG",
    "filament_settings_id": "Black PETG CFS1 @SPARKX i7 0.4 nozzle",
    "filament_colour": "#000000",
    "nozzle_temperature": "245", "nozzle_temperature_initial_layer": "250",
    "hot_plate_temp": "70", "hot_plate_temp_initial_layer": "70",
    "textured_plate_temp": "70", "textured_plate_temp_initial_layer": "70",
    "fan_min_speed": "30", "fan_max_speed": "60", "overhang_fan_speed": "90",
    "filament_max_volumetric_speed": "8",
}
PROCESS = {"wall_loops": "4", "sparse_infill_density": "15%", "sparse_infill_pattern": "gyroid",
           "enable_support": "0", "print_settings_id": "Monitor light mount, PETG"}


def main():
    # the clip is two bodies (plate and leg) in one STL so the hinge prints in place
    objects = [PlateObject(name, x, y, OUT / f"{name}.stl", settings) for name, x, y, settings in LAYOUT]
    out = OUT / "monitor-light-mount.3mf"
    write_project(out, objects, plate_name="Monitor light mount", process=PROCESS, filaments=[PETG])
    print(f"wrote {out.name}: {len(LAYOUT)} parts, clear of the bed edges and each other")


if __name__ == "__main__":
    main()
