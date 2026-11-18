"""Creality Print project for the all-PLA side-entry dock: the dock, both cartridge
halves and the printed pins, keys and washers on one plate. Run after
dock_side_pla.py; writes out_pla/macbook-dock-all-PLA.3mf.

dock_project() is also used by plate_flat.py.
"""
from pathlib import Path

from creality_plate import SOLID, PlateObject, write_project

OUT = Path(__file__).parent / "out_pla"

GENERIC_PLA = {
    "filament_settings_id": "Generic PLA black, conservative",
    "filament_vendor": "Generic", "filament_ids": "00001",
    "filament_max_volumetric_speed": "8",
    "nozzle_temperature": "220", "nozzle_temperature_initial_layer": "220",
    "textured_plate_temp": "60", "textured_plate_temp_initial_layer": "60",
}
# Cooling, applied on top of whichever filament is used.
COOLING = {
    "filament_colour": "#000000",
    "fan_min_speed": "80", "fan_max_speed": "100",
    "overhang_fan_speed": "100", "full_fan_speed_layer": "3",
    "slow_down_layer_time": "14",
}
# Slow and strong: 4 walls, 25% gyroid, 4 mm brim.
PROCESS = {
    "wall_loops": "4",
    "top_shell_layers": "5", "bottom_shell_layers": "5",
    "only_one_wall_top": "0", "sparse_infill_density": "25%",
    "sparse_infill_pattern": "gyroid", "brim_type": "outer_only",
    "brim_width": "4", "brim_object_gap": "0.15",
    "initial_layer_speed": ["25"], "initial_layer_infill_speed": ["30"],
    "outer_wall_speed": ["50"], "inner_wall_speed": ["80"],
    "top_surface_speed": ["40"], "sparse_infill_speed": ["100"],
    "internal_solid_infill_speed": ["80"], "gap_infill_speed": ["50"],
    "bridge_speed": ["20"], "internal_bridge_speed": ["25"],
    "default_acceleration": ["2000"], "outer_wall_acceleration": ["1000"],
    "inner_wall_acceleration": ["2000"], "initial_layer_acceleration": ["500"],
    "enable_support": "0", "enable_prime_tower": "0",
    "print_settings_id": "PLA dock, 4 walls, 25% gyroid",
}
LAYOUT = [
    ("1_dock_PLA", 130, 190),
    ("2_cartridge_A_PLA", 40, 90), ("3_cartridge_B_PLA", 88, 90),
    ("4_lock_pin", 134, 90), ("4_lock_pin", 165, 90),
    ("5_lock_key", 211, 75), ("5_lock_key", 211, 103),
    ("6_washer", 130, 135), ("6_washer", 165, 135),
]


def dock_project(layout, src, out_path, plate_name, filament=GENERIC_PLA, solid=None, process=None,
                 small_overrides=None, object_overrides=None):
    """Lay STLs from `src` out on one plate. layout: (stl name, bed x, bed y).
    `solid` names the parts printed solid (default: every part after the first).
    `process` overrides print settings; `filament` = {} keeps the template's
    Creality Hyper PLA."""
    objects = []
    for i, (name, x, y) in enumerate(layout, 1):
        # Creality ignores a project's process settings when its own preset is loaded,
        # but it always applies per-object settings
        settings = {k: v[0] if isinstance(v, list) else v
                    for k, v in ((object_overrides or {}).get(name) or {}).items()}
        if (name in solid) if solid is not None else i > 1:
            settings.update(small_overrides or SOLID)
        objects.append(PlateObject(name, x, y, Path(src) / f"{name}.stl", settings))
    # every part keeps 4 mm from the bed edges and 8 mm from its neighbours, room for the brims
    write_project(out_path, objects, plate_name=plate_name, filaments=[{**filament, **COOLING}],
                  process={**PROCESS, **(process or {})}, edge=4.0, gap=8.0)
    print(f"wrote {Path(out_path).name}: {len(layout)} parts")


def main():
    dock_project(LAYOUT, OUT, OUT / "macbook-dock-all-PLA.3mf", "All PLA dock and locks")


if __name__ == "__main__":
    main()
