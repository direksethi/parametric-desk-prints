"""Put the holder on one SPARKX i7 plate with a black PETG preset on the textured
PEI plate. Run after holder_v2.py; writes out/continuity-holder-v2.3mf."""
from pathlib import Path

from creality_plate import PlateObject, write_project

OUT = Path(__file__).parent / "out"

# One part, printed upside down (top face on the bed) as exported by holder_v2.py, no supports.
LAYOUT = [("continuity-holder-v2", 130, 130, {"wall_loops": "4", "sparse_infill_density": "15%"})]

# Black PETG (spool label: 240-255 C nozzle, 60-70 C bed, fan on). The preset name is
# a locally saved Creality Print filament preset; rename it to one of yours.
PETG = {
    "filament_type": "PETG",
    "filament_settings_id": "Black PETG CFS1 @SPARKX i7 0.4 nozzle",
    "filament_colour": "#000000",
    "nozzle_temperature": "245", "nozzle_temperature_initial_layer": "250",
    "nozzle_temperature_range_low": "230", "nozzle_temperature_range_high": "255",
    "hot_plate_temp": "70", "hot_plate_temp_initial_layer": "70",
    "textured_plate_temp": "70", "textured_plate_temp_initial_layer": "70",
    "fan_min_speed": "30", "fan_max_speed": "60", "overhang_fan_speed": "90",
    "filament_max_volumetric_speed": "8",
}
PROCESS = {"wall_loops": "4", "sparse_infill_density": "15%", "sparse_infill_pattern": "gyroid",
           "enable_support": "0", "print_settings_id": "Continuity holder, PETG",
           "curr_bed_type": "Textured PEI Plate"}


def main():
    objects = [PlateObject(name, x, y, OUT / f"{name}.stl", settings) for name, x, y, settings in LAYOUT]
    out = OUT / "continuity-holder-v2.3mf"
    write_project(out, objects, plate_name="Continuity holder", process=PROCESS, filaments=[PETG])
    print(f"wrote {out.name}")


if __name__ == "__main__":
    main()
