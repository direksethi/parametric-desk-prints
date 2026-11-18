"""PLA side-entry dock with two flat printed pins and tapered locking keys.

No purchased fasteners. Insert pins from the logo side, add a washer on the
other side, then slide each key through its pin until snug by hand.
"""

from pathlib import Path

from build123d import BuildLine, BuildSketch, Polyline, Rot, export_stl, extrude, make_face
import dock_side as d

OUT = Path(__file__).parent / "out_pla"
PIN = 8.0
CLEAR = 0.45
d.SCREW_X = -29.0
d.SCREW_Z = (d.Z1 - 11.0, d.Z2 + 11.0)
d.CART_Z0, d.CART_Z1 = d.Z1 - 18.0, d.Z2 + 18.0
d.SCREW = PIN + CLEAR


def square_slot(x, z0, z1, width):
    return d.box(x - width / 2, x + width / 2, -50, 50,
                 z0 - width / 2, z1 + width / 2)


d.y_slot = square_slot


def cartridge(side):
    # Fill the old circular cutouts, then make square pin apertures.
    half = d.cartridge_half(side)
    y0, y1 = ((d.PORT_Y - d.CART_HALF_T, d.PORT_Y) if side < 0 else
              (d.PORT_Y, d.PORT_Y + d.CART_HALF_T))
    for z in d.SCREW_Z:
        half += d.box(d.SCREW_X - 4.3, d.SCREW_X + 4.3,
                      y0, y1, z - 4.3, z + 4.3)
        half -= square_slot(d.SCREW_X, z, z, PIN + CLEAR)
    return half


def pin():
    # Shaft lies flat on the bed; head and shaft share their lower face.
    p = d.box(-4, 4, 0, 39, 0, 8) + d.box(-9, 9, -4, 0, 0, 8)
    # Transverse key opening leaves 1.8 mm of material above and below.
    p -= d.box(-5, 5, 27.2, 34.2, 1.8, 6.2)
    return p


def key():
    # 30 mm taper, 1.5 to 6.9 mm thick in the clamping direction.
    # The large stop remains outside the pin and doubles as a pull tab.
    with BuildSketch() as sk:
        with BuildLine():
            Polyline((0, 0), (30, 0), (30, 6.9), (0, 1.5), close=True)
        make_face()
    return extrude(sk.sketch, amount=4.0) + d.box(30, 38, -3, 10, 0, 4)


def washer():
    return d.box(-9, 9, -9, 9, 0, 1.5) - d.box(-4.3, 4.3, -4.3, 4.3, -1, 3)


def main():
    OUT.mkdir(exist_ok=True)
    parts = {
        "1_dock_PLA": d.dock(),
        "0_fit_test_tower_PLA": d.dock(x_cut=40),
        "2_cartridge_A_PLA": Rot(90, 0, 0) * cartridge(-1),
        "3_cartridge_B_PLA": Rot(-90, 0, 0) * cartridge(1),
        "4_lock_pin": pin(), "5_lock_key": key(), "6_washer": washer(),
    }
    for name, part in parts.items():
        part = d.to_bed(part)
        bb = part.bounding_box()
        assert part.is_valid and len(part.solids()) == 1, name
        print(f"{name}: {bb.size.X:.1f} x {bb.size.Y:.1f} x {bb.size.Z:.1f} mm")
        export_stl(part, OUT / f"{name}.stl", tolerance=0.02, angular_tolerance=0.1)


if __name__ == "__main__":
    main()
