"""Creality Print projects for the flat dock: a quick plug test, a fit-test plate and
the full dock. Run after dock_flat.py; writes out_flat/flat-dock-*.3mf."""
import trimesh

import dock_flat as d
from plate_pla import dock_project

CARTRIDGE = [("2_cartridge_lower", 170, 130), ("3_cartridge_upper", 222, 130),
             ("4_screw", 170, 190), ("4_screw", 200, 190)]
SOLID = {"2_cartridge_lower", "3_cartridge_upper", "4_screw"}
# Quick test print: Hyper PLA speeds from the stock profile, light infill. Outer walls
# stay a bit slower so the plug pockets come out true to size.
FAST = {
    "wall_loops": "3", "sparse_infill_density": "15%", "sparse_infill_pattern": "grid",
    "top_shell_layers": "4", "bottom_shell_layers": "3",
    "initial_layer_speed": ["50"], "initial_layer_infill_speed": ["80"],
    "outer_wall_speed": ["120"], "inner_wall_speed": ["230"], "top_surface_speed": ["150"],
    "sparse_infill_speed": ["250"], "internal_solid_infill_speed": ["200"], "gap_infill_speed": ["200"],
    "default_acceleration": ["6000"], "outer_wall_acceleration": ["3000"],
    "inner_wall_acceleration": ["4000"], "initial_layer_acceleration": ["2000"],
    "slow_down_layer_time": ["6"], "print_sequence": "by layer",
    "print_settings_id": "Fast test, 3 walls, 15% grid",
}

QUICK = {**FAST, "wall_loops": "2", "sparse_infill_density": "10%", "top_shell_layers": "3",
         "slow_down_layer_time": ["3"], "outer_wall_speed": ["200"],
         "print_settings_id": "Quick test, 2 walls, 10% grid"}

# Whole dock as a working test: two walls, sparse lightning infill that only holds up top
# surfaces, holder halves light too. Screws stay solid.
LIGHT = {**FAST, "wall_loops": "2", "sparse_infill_density": "10%", "sparse_infill_pattern": "lightning",
         "top_shell_layers": "3", "bottom_shell_layers": "3",
         "print_settings_id": "Light test, 2 walls, lightning infill"}


def small_parts_group(name, parts):
    """Merge small parts into one object so a by-object print does them all before the dock.
    parts: (stl name, x, y) relative positions."""
    meshes = []
    for n, x, y in parts:
        m = trimesh.load_mesh(d.OUT / f"{n}.stl")
        m.vertices -= [*m.bounds.mean(axis=0)[:2], m.bounds[0][2]]
        m.vertices += [x, y, 0]
        meshes.append(m)
    trimesh.util.concatenate(meshes).export(d.OUT / f"{name}.stl")


def main():
    hyper_pla = {}  # keep the template's Creality Hyper PLA profile
    dock_project([("0_fit_test_corner", 66, 130), ("0_fit_test_foot_pad", 170, 60), *CARTRIDGE],
                 d.OUT, d.OUT / "flat-dock-1-fit-test.3mf", "Flat dock fit test", hyper_pla, SOLID)
    dock_project([("1_dock_flat", 66, 130), *CARTRIDGE],
                 d.OUT, d.OUT / "flat-dock-2-full.3mf", "Flat dock", hyper_pla, SOLID)
    dock_project([("0_test_holder_lower", 100, 130), ("0_test_holder_upper", 150, 130),
                  ("0_test_screw", 190, 115), ("0_test_screw", 190, 145)], d.OUT,
                 d.OUT / "flat-dock-0-test-holder.3mf", "Quick plug test", hyper_pla, {"0_test_screw"}, QUICK)
    # small parts first, dock last, one plate: the print head needs 64 mm of clear space
    # around finished parts, so the group sits in a column well away from the dock
    small_parts_group("small_parts_flat", [("2_cartridge_lower", 0, -35), ("3_cartridge_upper", 0, 35),
                                           ("4_screw", 32, -20), ("4_screw", 32, 20)])
    dock_project([("small_parts_flat", 222, 130), ("1_dock_flat", 66, 130)], d.OUT,
                 d.OUT / "flat-dock-4-full-light.3mf", "Flat dock, small parts first",
                 hyper_pla, {"small_parts_flat"}, {**LIGHT, "print_sequence": "by object"},
                 small_overrides={"wall_loops": "4", "sparse_infill_density": "25%",
                                  "top_shell_layers": "4", "bottom_shell_layers": "4"})
    dock_project(CARTRIDGE, d.OUT, d.OUT / "flat-dock-3-cartridge-only.3mf", "Flat dock cartridge, fast",
                 hyper_pla, {"4_screw"}, FAST)


if __name__ == "__main__":
    main()
