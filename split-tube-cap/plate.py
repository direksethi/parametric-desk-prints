"""Put both halves on one SPARKX i7 plate, flange down, in PLA on the textured PEI
plate. Run after cap.py; writes out/split-tube-cap.3mf."""
from pathlib import Path

from creality_plate import PlateObject, write_project

OUT = Path(__file__).parent / "out"

# Fast draft settings: the part is small and nothing on it is cosmetic.
SETTINGS = {"layer_height": "0.28", "wall_loops": "2", "sparse_infill_density": "12%"}
LAYOUT = [("cap-half-1", 130, 112), ("cap-half-2", 130, 148)]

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
           "print_settings_id": "Split tube cap, PLA", "curr_bed_type": "Textured PEI Plate"}


def main():
    objects = [PlateObject(name, x, y, OUT / "cap-half.stl", SETTINGS) for name, x, y in LAYOUT]
    out = OUT / "split-tube-cap.3mf"
    boxes = write_project(out, objects, plate_name="Split tube cap", process=PROCESS, filaments=[PLA])
    print(f"wrote {out.name}: {len(boxes)} halves, clear of the bed edges and each other")


if __name__ == "__main__":
    main()
