"""Minimal side-entry dock for MacBook Pro 14" (2021+), two fixed UGREEN USB-C plugs.

The laptop stands on its hinge edge in a groove, Apple logo facing you (-Y), and slides
LEFT into the tower, where both plugs seat into the left Thunderbolt ports.

Frame: X along the laptop width (tower inner face at X=0, laptop extends +X),
Y across the thickness (groove centred on Y=0, laptop bottom case toward +Y), Z up.

Run: python dock_side.py   -> writes STL files into ./out_side
"""

from pathlib import Path

from build123d import (
    Align,
    Axis,
    Box,
    BuildLine,
    BuildSketch,
    Cone,
    Cylinder,
    GeomType,
    Polyline,
    Pos,
    Rot,
    Part,
    Spline,
    chamfer,
    export_stl,
    extrude,
    fillet,
    make_face,
)

OUT = Path(__file__).parent / "out_side"

# ---------------- measurements (edit after measuring with calipers) ----------------
MAC_T = 15.5  # laptop thickness
CLR_T = 0.7  # total clearance across the groove

PORT_FROM_HINGE = 46.0  # centre of rear Thunderbolt port above the hinge edge (estimate, +-6 adjustable)
PORT_PITCH = 15.0  # centre to centre of the two left ports
PORT_FROM_BOTTOM = 5.3  # port centreline from the bottom (feet) face

# UGREEN US316 100W braided cable (grey aluminium housing, black rubber boot).
# Housing from a hands-on review (15.9 x 11.1 x 6.4 mm, ruler) and the product photo
# scaled off the 8.25 mm USB-C tip (10.5 x 16.5 mm). Confirm with calipers before printing.
PLUG_W = 10.9  # housing width, along the port's long axis (vertical here)
PLUG_T = 6.4  # housing thickness
PLUG_L = 16.2  # housing length, front face to where the rubber boot starts
PLUG_CLR = 0.2  # per side
BOOT_L = 12.0  # rubber boot length behind the housing
BOOT_TAPER = 7.0  # the first part of the boot tapers from housing size down to BOOT_D
BOOT_D = 6.4  # boot channel diameter (boot measures about 5.9)
CABLE_D = 3.8  # cable grip channel, just under the 4.1 mm braid so it pinches

# ---------------- shape ----------------
FLOOR = 5.0  # groove floor above the bed
HALF_W = 13.1  # body half width (5 mm walls)
TOWER_X0 = -42.0  # outer end of the tower
TOWER_H = 92.0
NECK_X = 22.0  # where the sweep starts
FOOT_X = 205.0  # end of the foot
FOOT_H = 20.0
SOLE_HALF_W = 24.0
SOLE_T = 3.0
ADJ_Z = 6.0  # cartridge height adjustment each way
SCREW = 3.4

GROOVE = (MAC_T + CLR_T) / 2
PORT_Y = MAC_T / 2 - PORT_FROM_BOTTOM  # laptop bottom case faces +Y
Z1 = FLOOR + PORT_FROM_HINGE  # rear port centre
Z2 = Z1 + PORT_PITCH  # front port centre

# cartridge (two halves split on the plug centre plane Y=PORT_Y)
CART_HALF_T = (PLUG_T + 2 * PLUG_CLR) / 2 + 2.5
CART_X0, CART_X1 = -36.0, -0.3  # housing face sits 0.3 mm behind the tower face
CART_Z0, CART_Z1 = Z1 - 13.0, Z2 + 13.0
SCREW_X = -32.0  # in the cable grip zone, clear of housings and boots
SCREW_Z = (Z1 - 7.5, Z2 + 7.5)


def box(x0, x1, y0, y1, z0, z1) -> Part:
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)


def y_slot(x, z0, z1, width) -> Part:
    """Slot through the body along Y, elongated in Z from z0 to z1 (centres)."""
    r = width / 2
    s = box(x - r, x + r, -50, 50, z0, z1)
    for z in (z0, z1):
        s += Pos(x, 0, z) * Rot(90, 0, 0) * Cylinder(r, 100)
    return s


def profile() -> Part:
    """Side silhouette in XZ, extruded across Y."""
    with BuildSketch() as sk:
        with BuildLine():
            Polyline((FOOT_X, FOOT_H), (FOOT_X, 0), (TOWER_X0, 0), (TOWER_X0, TOWER_H), (NECK_X, TOWER_H))
            Spline((NECK_X, TOWER_H), (NECK_X + 105, FOOT_H), tangents=[(0, -1), (1, 0)])
            Polyline((NECK_X + 105, FOOT_H), (FOOT_X, FOOT_H))
        make_face()
        fillet(sk.vertices().filter_by(lambda v: v.Y > 1 and (v.X > FOOT_X - 1 or v.X < TOWER_X0 + 1)), radius=8)
    # sketch X,Y -> world X,Z, extruded symmetric across world Y
    return Rot(90, 0, 0) * extrude(sk.sketch, amount=HALF_W, both=True)


def dock(x_cut: float | None = None) -> Part:
    body = profile()
    sole = box(TOWER_X0, FOOT_X, -SOLE_HALF_W, SOLE_HALF_W, 0, SOLE_T)
    sole = fillet(sole.edges().filter_by(Axis.Z), radius=10)
    body += sole
    # laptop groove, open to the top along the whole length
    body -= box(0, FOOT_X + 1, -GROOVE, GROOVE, FLOOR, TOWER_H + 1)
    # soften the groove's top edges so the laptop drops in easily
    try:
        lips = body.edges().filter_by(lambda e: abs(abs(e.center().Y) - GROOVE) < 0.01 and e.center().Z > FLOOR + 3 and e.geom_type != GeomType.LINE or (abs(abs(e.center().Y) - GROOVE) < 0.01 and e.center().Z > FOOT_H - 0.1 and abs(e.tangent_at(0.5).Z) < 0.1))
        body = chamfer(lips, 1.2)
    except Exception as exc:  # cosmetic only
        print("lead-in chamfer skipped:", exc)
    # cartridge pocket, open at the top and toward the laptop
    cy0, cy1 = PORT_Y - CART_HALF_T - 0.15, PORT_Y + CART_HALF_T + 0.15
    body -= box(CART_X0 - 0.3, 0.1, cy0, cy1, CART_Z0 - ADJ_Z, TOWER_H + 1)
    # cable exit slot in the tower end wall
    body -= box(TOWER_X0 - 1, CART_X0, PORT_Y - 2.8, PORT_Y + 2.8, CART_Z0 - ADJ_Z + 4, TOWER_H + 1)
    # side-wall slots for the two clamp screws
    for z in SCREW_Z:
        body -= y_slot(SCREW_X, z - ADJ_Z, z + ADJ_Z, SCREW)
    if x_cut is not None:
        body &= box(TOWER_X0 - 1, x_cut, -50, 50, -1, TOWER_H + 1)
    return body


def cartridge_half(side: int) -> Part:
    """side=-1: half toward -Y (logo side), side=+1: half toward +Y. Assembly position."""
    y0, y1 = (PORT_Y - CART_HALF_T, PORT_Y) if side < 0 else (PORT_Y, PORT_Y + CART_HALF_T)
    half = box(CART_X0, CART_X1, y0, y1, CART_Z0, CART_Z1)
    pw, pt = PLUG_W + 2 * PLUG_CLR, PLUG_T + 2 * PLUG_CLR
    for z in (Z1, Z2):
        half -= box(CART_X1 - PLUG_L, CART_X1 + 1, PORT_Y - pt / 2, PORT_Y + pt / 2, z - pw / 2, z + pw / 2)
        x_boot = CART_X1 - PLUG_L  # where the boot starts
        taper = Pos(x_boot - BOOT_TAPER / 2, PORT_Y, z) * Rot(0, -90, 0) * Cone(pw / 2, BOOT_D / 2, BOOT_TAPER)
        half -= taper & box(x_boot - BOOT_TAPER, x_boot, PORT_Y - pt / 2, PORT_Y + pt / 2, z - pw / 2, z + pw / 2)
        half -= Pos(x_boot - BOOT_L / 2, PORT_Y, z) * Rot(0, 90, 0) * Cylinder(BOOT_D / 2, BOOT_L)
        half -= Pos(CART_X0 - 1, PORT_Y, z) * Rot(0, 90, 0) * Cylinder(
            CABLE_D / 2, x_boot - BOOT_L - CART_X0 + 1, align=(Align.CENTER, Align.CENTER, Align.MIN)
        )
    for z in SCREW_Z:
        half -= Pos(SCREW_X, PORT_Y, z) * Rot(90, 0, 0) * Cylinder(SCREW / 2, 40)
    return half


def to_bed(part: Part) -> Part:
    bb = part.bounding_box()
    return Pos(-bb.center().X, -bb.center().Y, -bb.min.Z) * part


def main() -> None:
    OUT.mkdir(exist_ok=True)
    parts = {
        "1_dock": dock(),
        "0_fit_test_tower": dock(x_cut=40),
        # halves printed split face up
        "2_cartridge_half_A": Rot(90, 0, 0) * cartridge_half(-1),
        "3_cartridge_half_B": Rot(-90, 0, 0) * cartridge_half(1),
    }
    for name, part in parts.items():
        part = to_bed(part)
        bb = part.bounding_box()
        print(f"{name:22s} {bb.size.X:6.1f} x {bb.size.Y:6.1f} x {bb.size.Z:6.1f} mm  valid={part.is_valid}")
        export_stl(part, OUT / f"{name}.stl", tolerance=0.02, angular_tolerance=0.1)
    asm = dock() + cartridge_half(-1) + cartridge_half(1)
    export_stl(asm, OUT / "assembly_preview.stl", tolerance=0.05)


if __name__ == "__main__":
    main()
