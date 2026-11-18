"""Flat desk dock for MacBook Pro 14" (2021 to M5), two fixed UGREEN USB-C plugs.

The laptop lies flat on the desk, lid closed, and slides LEFT into a low end cap. Its
left-side feet ride up a ramp onto a 2 mm floor, the front and back walls funnel it into
place, and the two plugs held in the end block seat into the left Thunderbolt ports.

Frame: X along the laptop width (end block inner face at X=0, laptop extends +X),
Y along the laptop depth (front edge at Y=0, hinge edge at Y=MAC_D), Z up from the desk.

The plugs live in a two-half cartridge that drops into the end block. Its outside never
changes, so if the plugs miss the ports, change TUNE_Y / TUNE_Z and reprint only the
cartridge halves (about 30 minutes), not the dock.

Run: python dock_flat.py   -> writes STL files into ./out_flat
"""

from pathlib import Path

from bd_warehouse.thread import IsoThread
from build123d import (
    Align,
    Axis,
    Box,
    BuildLine,
    BuildSketch,
    Cone,
    Cylinder,
    Part,
    Plane,
    Polyline,
    Pos,
    Rot,
    export_stl,
    extrude,
    fillet,
    make_face,
)

OUT = Path(__file__).parent / "out_flat"

# ---------------- measurements (edit after measuring with calipers) ----------------
MAC_T = 17.0  # closed laptop standing on its feet: Apple's 15.5 body plus about 1.8 mm feet
MAC_D = 221.2  # laptop depth, front edge to hinge edge (Apple spec)
CLR_D = 1.2  # total clearance front to back where the walls are tight

PORT_FROM_HINGE = 45.1  # rear port centre from the hinge edge: measured 66.1 to the front plug's front face, minus 6.05 and the 15.0 pitch
PORT_PITCH = 15.0  # centre to centre: 26.8 across both plugs gives 14.9, the 3.2 gap between them gives 15.1
PORT_FROM_BOTTOM = 9.6  # port centre above the desk on its feet: measured 10.9 to the top inside edge, minus half the 2.56 mm USB-C opening

# The floor lifts only the left feet, so the laptop tilts a little; the ports rise a bit
# more than the floor. Feet positions are estimates; the effect is about 0.2 mm.
FOOT_INSET = 22.0  # foot centre from the left and right edges
MAC_W = 312.6

# UGREEN US316 100W braided cable, measured with a vernier caliper.
# The aluminium housing is a rounded oval, 12.4 x 6.3; the rubber boot tapers from
# 11.8 wide to a 7.5 round neck over 9.6 mm; the braid is 4.6.
PLUG_WS = (11.7, 12.1)  # aluminium housing widths (along Y here): rear port plug, front port plug
PLUG_W = max(PLUG_WS)
PLUG_T = 6.3  # housing thickness (along Z here)
PLUG_L = 18.7  # housing length, front face to where the rubber boot starts
PLUG_CLR_W = 0.3  # per side across the width
PLUG_CLR_T = 0.3  # per side across the thickness
RIB = 0.4  # crush ribs stand this far into the pocket: 0.1 mm squash gives zero play, so the plug can't tilt
BOOT_L = 9.6
BOOT_TAPER = 6.0
BOOT_D = 7.2  # boot neck is 7.5: the closed halves squeeze the rubber, which holds the plug
CABLE_D = 5.4  # free channel for the 4.6 mm braid (a pinching channel was too tight in the first print)

# Fine tuning after the fit test: moves the plugs inside the cartridge only.
TUNE_Y = 0.0  # + moves the plugs toward the hinge (range +-4)
TUNE_Z = 0.0  # + moves the plugs up (range +-1.5)

# ---------------- shape ----------------
FLOOR = 2.0  # floor under the laptop's left edge
WALL = 6.0  # front and back wall thickness
BLOCK_X0 = -44.0  # outer face of the end block
WALL_X1 = 45.0  # where the walls end
FLARE = 3.0  # lead-in at the wall entrance, each side
FLARE_X = 22.0  # flare starts here and widens to WALL_X1
FLOOR_X1 = 72.0  # floor end
RAMP = 16.0  # ramp length at the floor end
TOP = FLOOR + MAC_T  # flush with the closed lid
ADJ_Y, ADJ_Z = 4.0, 1.5
LIP = 1.4  # retaining lip in front of the cartridge
POCKET_FLOOR = 1.0
FIT = 0.15  # cartridge to pocket clearance per side

YF, YB = -CLR_D / 2, MAC_D + CLR_D / 2  # inner wall faces
LIFT = FLOOR * (MAC_W - FOOT_INSET) / (MAC_W - 2 * FOOT_INSET)
Y1_NOM = MAC_D - PORT_FROM_HINGE  # rear port
Y2_NOM = Y1_NOM - PORT_PITCH  # front port
ZP_NOM = LIFT + PORT_FROM_BOTTOM
PORTS_Y = (Y1_NOM + TUNE_Y, Y2_NOM + TUNE_Y)
ZP = ZP_NOM + TUNE_Z

# cartridge envelope, fixed whatever the tuning
C_X0, C_X1 = -40.0, -LIP - FIT
C_Y0, C_Y1 = Y2_NOM - 16.0 - ADJ_Y, Y1_NOM + 16.0 + ADJ_Y
C_Z0 = POCKET_FLOOR
FACE_X = -0.3  # plug housing faces sit just behind the block face
TEST_PORT_Z = PORT_FROM_BOTTOM  # standalone test holder: plug centre this high above the table
SCREW_D, SCREW_PITCH = 8.0, 1.5  # printed thumb screws; coarse pitch prints cleanly at 0.2 mm layers
SCREW_HOLE_R = 4.2  # threaded hole bore; the printed thread ridges stand inside it
SCREW_EDGE = 6.5  # screw centre in from each end of the holder
SCREW_HEAD_D, SCREW_HEAD_H = 15.0, 4.0


def box(x0, x1, y0, y1, z0, z1) -> Part:
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)


def prism_xy(points, z0, z1) -> Part:
    with BuildSketch() as sk:
        with BuildLine():
            Polyline(*points, close=True)
        make_face()
    return Pos(0, 0, z0) * extrude(sk.sketch, amount=z1 - z0)


def prism_xz(points, y0, y1) -> Part:
    """Polygon in XZ extruded along Y from y0 to y1."""
    with BuildSketch() as sk:
        with BuildLine():
            Polyline(*points, close=True)
        make_face()
    return Pos(0, y1, 0) * Rot(90, 0, 0) * extrude(sk.sketch, amount=y1 - y0)


def dock(y_cut: float | None = None) -> Part:
    oy0, oy1 = YF - WALL, YB + WALL
    body = box(BLOCK_X0, WALL_X1, oy0, oy1, 0, TOP)
    body = fillet(body.edges().filter_by(Axis.Z), radius=5)
    tray = box(BLOCK_X0 + 10, FLOOR_X1, oy0, oy1, 0, FLOOR)
    tray = fillet(tray.edges().filter_by(Axis.Z), radius=5)
    body += tray
    # laptop channel with a lead-in flare at the entrance
    body -= prism_xy(
        [(0, YF), (FLARE_X, YF), (WALL_X1 + 0.5, YF - FLARE), (WALL_X1 + 30, YF - FLARE),
         (WALL_X1 + 30, YB + FLARE), (WALL_X1 + 0.5, YB + FLARE), (FLARE_X, YB), (0, YB)],
        FLOOR, TOP + 1,
    )
    # the floor beyond the walls, and the ramp the feet ride up
    body -= box(WALL_X1, FLOOR_X1 + 1, oy0 - 1, oy1 + 1, FLOOR, TOP + 1)
    body -= prism_xz(
        [(FLOOR_X1 - RAMP, FLOOR), (FLOOR_X1 + 1, 0.4), (FLOOR_X1 + 1, FLOOR + 1), (FLOOR_X1 - RAMP, FLOOR + 1)],
        oy0 - 1, oy1 + 1,
    )
    # cartridge pocket, open at the top
    body -= box(C_X0 - FIT, -LIP, C_Y0 - FIT, C_Y1 + FIT, POCKET_FLOOR, TOP + 1)
    # notch in the lip for the plug housings, open at the top so the cartridge drops in
    hw = PLUG_W / 2 + PLUG_CLR_W + ADJ_Y + 0.5
    ht = PLUG_T / 2 + PLUG_CLR_T + ADJ_Z + 0.3
    body -= box(-LIP - 1, 1, Y2_NOM - hw, Y1_NOM + hw, ZP_NOM - ht, TOP + 1)
    # cable exit through the outer wall, open at the top
    cw = CABLE_D / 2 + 0.8 + ADJ_Y
    body -= box(BLOCK_X0 - 1, C_X0, Y2_NOM - cw, Y1_NOM + cw, ZP_NOM - CABLE_D / 2 - 0.8 - ADJ_Z, TOP + 1)
    # finger notches either side of the cartridge to lift it out
    for y in (C_Y0 - FIT - 3, C_Y1 + FIT + 3):
        body -= Pos(-20, y, TOP) * Cylinder(5, 2 * (TOP - 9), align=(Align.CENTER, Align.CENTER, Align.CENTER))
    if y_cut is not None:
        body &= box(BLOCK_X0 - 1, FLOOR_X1 + 1, y_cut, oy1 + 1, -1, TOP + 1)
    return body


def cartridge_half(lower: bool, env=None) -> Part:
    """Assembly position. The halves split on the plug centre plane Z=ZP.
    env = (x0, x1, y0, y1, z0, z1) overrides the dock envelope (used by the test holder)."""
    x0, x1, y0, y1, zb, zt = env or (C_X0, C_X1, C_Y0, C_Y1, C_Z0, TOP)
    z0, z1 = (zb, ZP) if lower else (ZP, zt)
    half = box(x0, x1, y0, y1, z0, z1)
    pt = PLUG_T + 2 * PLUG_CLR_T
    x_boot = FACE_X - PLUG_L
    for y, w in zip(PORTS_Y, PLUG_WS):
        pw = w + 2 * PLUG_CLR_W
        # rounded-end pocket matching the oval aluminium housing
        r = pt / 2
        xs = x_boot - 0.4  # overlap the boot taper a little so the two cuts never share a face
        half -= box(xs, x1 + 1, y - pw / 2 + r, y + pw / 2 - r, ZP - pt / 2, ZP + pt / 2)
        for yy in (y - pw / 2 + r, y + pw / 2 - r):
            half -= Pos(xs, yy, ZP) * Rot(0, 90, 0) * Cylinder(
                r, x1 + 1 - xs, align=(Align.CENTER, Align.CENTER, Align.MIN))
        # crush ribs along the housing: two under it in the lower half, two over it in the upper
        zr = ZP - pt / 2 + RIB - 0.5 if lower else ZP + pt / 2 - RIB + 0.5
        for yy in (y - pw / 6, y + pw / 6):
            half += Pos(x_boot + 1, yy, zr) * Rot(0, 90, 0) * Cylinder(
                0.5, x1 - 1.5 - x_boot, align=(Align.CENTER, Align.CENTER, Align.MIN))
        taper = Pos(x_boot - BOOT_TAPER / 2, y, ZP) * Rot(0, -90, 0) * Cone(pw / 2 - 0.3, BOOT_D / 2, BOOT_TAPER)
        half -= taper & box(x_boot - BOOT_TAPER, x_boot, y - pw / 2, y + pw / 2, ZP - pt / 2, ZP + pt / 2)
        half -= Pos(x_boot - BOOT_L / 2, y, ZP) * Rot(0, 90, 0) * Cylinder(BOOT_D / 2, BOOT_L)
        half -= Pos(x0 - 1, y, ZP) * Rot(0, 90, 0) * Cylinder(
            CABLE_D / 2, x_boot - BOOT_L - x0 + 1, align=(Align.CENTER, Align.CENTER, Align.MIN)
        )
    # two printed thumb screws, one at each end, clamp the halves: clearance hole in the
    # upper half, printed thread in the lower half
    for y in (y0 + SCREW_EDGE, y1 - SCREW_EDGE):
        xc = (x0 + x1) / 2
        if lower:
            depth = ZP - zb - 1.6  # blind hole, 1.6 mm floor
            half -= Pos(xc, y, ZP - depth) * Cylinder(SCREW_HOLE_R, depth + 1, align=(Align.CENTER, Align.CENTER, Align.MIN))
            thread = Pos(xc, y, ZP - depth) * IsoThread(major_diameter=SCREW_D + 0.5, pitch=SCREW_PITCH, length=depth,
                                                         external=False, end_finishes=("fade", "square"))
            half += thread & box(xc - 6, xc + 6, y - 6, y + 6, ZP - depth, ZP - 0.4)
        else:
            half -= Pos(xc, y, ZP - 1) * Cylinder(SCREW_D / 2 + 0.45, 30, align=(Align.CENTER, Align.CENTER, Align.MIN))
    return half


def prism_xz_y(points_yz, x0, x1) -> Part:
    """Polygon in YZ extruded along X from x0 to x1."""
    with BuildSketch(Plane.YZ.offset(x0)) as sk:
        with BuildLine():
            Polyline(*points_yz, close=True)
        make_face()
    return extrude(sk.sketch, amount=x1 - x0)


def thumb_screw(length: float) -> Part:
    """Knurled-head printed screw. Printed head down; thread `length` under the head."""
    head = Cylinder(SCREW_HEAD_D / 2, SCREW_HEAD_H, align=(Align.CENTER, Align.CENTER, Align.MIN))
    for k in range(12):
        a = k * 30
        head -= Rot(0, 0, a) * Pos(SCREW_HEAD_D / 2 + 0.6, 0, -1) * Cylinder(1.2, SCREW_HEAD_H + 2, align=(Align.CENTER, Align.CENTER, Align.MIN))
    core = Pos(0, 0, SCREW_HEAD_H) * Cylinder(SCREW_D / 2 - 0.85, length, align=(Align.CENTER, Align.CENTER, Align.MIN))
    thread = Pos(0, 0, SCREW_HEAD_H) * IsoThread(major_diameter=SCREW_D - 0.2, pitch=SCREW_PITCH, length=length,
                                                  external=True, end_finishes=("square", "chamfer"))
    return head + core + thread


def screw_length(env) -> float:
    """Through the upper half and into the lower half's thread, stopping short of its floor."""
    zb, zt = env[4], env[5]
    return (zt - ZP) + (ZP - zb - 1.6) - 0.8


def test_envelope():
    """Short standalone holder: sits on the bare table with the plugs at port height."""
    x_boot = FACE_X - PLUG_L
    zb = ZP - TEST_PORT_Z
    return (x_boot - BOOT_L - 4.0, FACE_X, min(PORTS_Y) - PLUG_W / 2 - 12.5, max(PORTS_Y) + PLUG_W / 2 + 12.5,
            zb, ZP + PLUG_T / 2 + 3.0)


def foot_pad() -> Part:
    """Only for the fit test: goes under the front-left foot so the laptop sits level."""
    pad = box(-15, 15, -15, 15, 0, FLOOR)
    return fillet(pad.edges().filter_by(Axis.Z), radius=4)


def to_bed(part: Part) -> Part:
    bb = part.bounding_box()
    return Pos(-bb.center().X, -bb.center().Y, -bb.min.Z) * part


def main() -> None:
    OUT.mkdir(exist_ok=True)
    print(f"port centre Z={ZP:.2f}, rear port Y={PORTS_Y[0]:.1f}, front port Y={PORTS_Y[1]:.1f}")
    parts = {
        "1_dock_flat": dock(),
        "0_fit_test_corner": dock(y_cut=C_Y0 - 30),
        "0_fit_test_foot_pad": foot_pad(),
        "0_test_holder_lower": cartridge_half(True, test_envelope()),
        "0_test_holder_upper": Rot(180, 0, 0) * cartridge_half(False, test_envelope()),
        "0_test_screw": thumb_screw(screw_length(test_envelope())),
        "4_screw": thumb_screw(screw_length((C_X0, C_X1, C_Y0, C_Y1, C_Z0, TOP))),
        # lower half prints as is, upper half flipped split face up
        "2_cartridge_lower": cartridge_half(True),
        "3_cartridge_upper": Rot(180, 0, 0) * cartridge_half(False),
    }
    for name, part in parts.items():
        part = to_bed(part)
        bb = part.bounding_box()
        assert part.is_valid and len(part.solids()) == 1, name
        print(f"{name:22s} {bb.size.X:6.1f} x {bb.size.Y:6.1f} x {bb.size.Z:6.1f} mm")
        export_stl(part, OUT / f"{name}.stl", tolerance=0.02, angular_tolerance=0.1)
    asm = dock() + cartridge_half(True) + cartridge_half(False)
    export_stl(asm, OUT / "assembly_preview.stl", tolerance=0.05)


if __name__ == "__main__":
    main()
