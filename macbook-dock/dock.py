"""Vertical dock for MacBook Pro 14" (2021+) with two fixed USB-C plugs.

The laptop stands on its LEFT edge (ports down), Apple logo facing the front (+Y),
hinge at the X=0 end. Two cable plugs point straight up through the cradle floor.

Frame: X along the laptop depth (hinge end at X=0), Y across the laptop thickness
(channel centred on Y=0, laptop bottom case toward -Y), Z up. Cradle floor top is Z=FLOOR.

Run: python dock.py   -> writes STL files into ./out
"""

from pathlib import Path

from build123d import (
    Align,
    Box,
    Cylinder,
    Location,
    Plane,
    Polyline,
    Pos,
    Rot,
    Part,
    export_stl,
    extrude,
    make_face,
)

OUT = Path(__file__).parent / "out"

# ---------------- measurements (edit these after measuring with calipers) ----------------
MAC_T = 15.5  # laptop thickness (Apple spec, 14" 2021-2024)
MAC_D = 221.2  # laptop depth, hinge edge to front edge
CLR_T = 0.7  # total clearance across thickness
CLR_D = 1.0  # total clearance along depth

PORT_FROM_HINGE = 46.0  # centre of rear Thunderbolt port, from hinge edge (estimate, adjustable +-12)
PORT_PITCH = 15.0  # centre to centre of the two left Thunderbolt ports
PORT_FROM_BOTTOM = 5.3  # port centreline above the bottom (feet) face (estimate, adjustable +-1.5)

# UGREEN plug housing (the rigid aluminium part, NOT the metal tip)
PLUG_W = 12.4  # width, along the port's long axis
PLUG_T = 6.6  # thickness
PLUG_L = 22.0  # length from front face of housing to where the soft strain relief starts
PLUG_CLR = 0.2  # per side, friction fit
PLUG_SINK = 0.3  # housing face sits this far below the floor surface
CABLE_HOLE = 5.2  # strain relief / cable hole under each pocket

# ---------------- structure ----------------
FLOOR = 4.0  # cradle floor plate thickness
WALL = 6.0  # channel wall thickness
WALL_H = 60.0  # channel wall height above floor
LEAD = 5.0  # lead-in chamfer at the top of the channel
HALF_Y = 60.0  # cradle/pedestal half width (120 mm deep footprint)
PED_H = 50.0  # pedestal height (room for plug carrier + cable bend)
ADJ_X = 12.0  # carrier slide range each way along X
ADJ_Y = 1.5  # carrier slide range each way along Y
CARRIER_H = PLUG_L - (FLOOR - PLUG_SINK) + 3.0  # pocket depth below the floor + 3 mm bottom
SCREW = 3.4  # M3 clearance
SCREW_Y = 24.0  # carrier screw offset from carrier centre

CH_W = MAC_T + CLR_T  # channel inner width
CH_L = MAC_D + CLR_D  # channel inner length
X0, X1 = -WALL, CH_L + WALL  # outer footprint along X
PORT_Y = -MAC_T / 2 + PORT_FROM_BOTTOM  # nominal port centreline in Y
CARRIER_X = CLR_D / 2 + PORT_FROM_HINGE + PORT_PITCH / 2  # nominal carrier centre


def corner_screws(x_cut: float | None = None) -> list[tuple[float, float]]:
    xe = X1 if x_cut is None else x_cut
    return [(x, y) for x in (X0 + 12, xe - 12) for y in (-HALF_Y + 8, HALF_Y - 8)]


def box(x0, x1, y0, y1, z0, z1) -> Part:
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)


def slot(cx, cy, length, width, z0, z1, along_x=True) -> Part:
    """Stadium-shaped slot, `length` is centre-to-centre travel."""
    h = z1 - z0
    r = width / 2
    if along_x:
        body = box(cx - length / 2, cx + length / 2, cy - r, cy + r, z0, z1)
        ends = [(cx - length / 2, cy), (cx + length / 2, cy)]
    else:
        body = box(cx - r, cx + r, cy - length / 2, cy + length / 2, z0, z1)
        ends = [(cx, cy - length / 2), (cx, cy + length / 2)]
    for ex, ey in ends:
        body += Pos(ex, ey, z0) * Cylinder(r, h, align=(Align.CENTER, Align.CENTER, Align.MIN))
    return body


def countersink(x, y, z_top) -> Part:
    """M3 flat-head countersink opening at z_top, plus a through hole."""
    cone = Pos(x, y, z_top - 1.7) * Cylinder(
        3.0, 1.7, align=(Align.CENTER, Align.CENTER, Align.MIN)
    )  # 6 mm head seat (stepped, prints cleanly)
    hole = Pos(x, y, -1) * Cylinder(SCREW / 2, z_top + 2, align=(Align.CENTER, Align.CENTER, Align.MIN))
    return cone + hole


def chamfer_wedge(axis_x: bool, at: float, sign: int, length0: float, length1: float) -> Part:
    """Triangular prism removing the inner top edge of a wall to make a lead-in.

    axis_x: wall runs along X (side wall) else along Y (end wall).
    at: coordinate of the wall's inner face; sign: direction from inner face into the wall.
    """
    top = FLOOR + WALL_H
    # triangle in the (across, z) plane: inner face at 0, going into the wall by `sign`
    pts = [(0, top - LEAD), (0, top + 0.01), (sign * LEAD, top + 0.01)]
    if axis_x:
        prof = make_face(Polyline(*[(at + a, z) for a, z in pts], close=True))
        prism = extrude(Plane.YZ.offset(length0) * prof, amount=length1 - length0)
    else:
        prof = make_face(Polyline(*[(at + a, z) for a, z in pts], close=True))
        prism = extrude(Plane.XZ.offset(-length0) * prof, amount=-(length1 - length0))
    return prism


def cradle(x_cut: float | None = None) -> Part:
    top = FLOOR + WALL_H
    yi = CH_W / 2
    body = box(X0, X1, -HALF_Y, HALF_Y, 0, FLOOR)
    # side walls (along X) and end walls (along Y)
    body += box(X0, X1, yi, yi + WALL, 0, top)
    body += box(X0, X1, -yi - WALL, -yi, 0, top)
    body += box(X0, 0, -yi - WALL, yi + WALL, 0, top)
    body += box(CH_L, X1, -yi - WALL, yi + WALL, 0, top)
    # gussets, kept clear of the carrier screw slots
    for gx in (25, 110, 140, 195):
        for s in (1, -1):
            y_in = s * (yi + WALL)
            tri = make_face(
                Polyline((y_in, FLOOR), (y_in + s * 34, FLOOR), (y_in, FLOOR + 40), close=True)
            )
            body += extrude(Plane.YZ.offset(gx - 1.5) * tri, amount=3)
    # lead-in chamfers on all four inner top edges
    body -= chamfer_wedge(True, yi, 1, X0, X1)
    body -= chamfer_wedge(True, -yi, -1, X0, X1)
    body -= chamfer_wedge(False, 0, -1, -yi - WALL, yi + WALL)
    body -= chamfer_wedge(False, CH_L, 1, -yi - WALL, yi + WALL)
    # plug window: clears both plug housings over the whole adjustment range
    span_x = PORT_PITCH + PLUG_W + 2 * PLUG_CLR + 2 * ADJ_X + 1.0
    span_y = PLUG_T + 2 * PLUG_CLR + 2 * ADJ_Y + 1.0
    body -= box(CARRIER_X - span_x / 2, CARRIER_X + span_x / 2, PORT_Y - span_y / 2, PORT_Y + span_y / 2, -1, FLOOR + 1)
    # carrier slots along X, outside the channel walls
    for s in (1, -1):
        body -= slot(CARRIER_X, PORT_Y + s * SCREW_Y, 2 * ADJ_X, SCREW, -1, FLOOR + 1)
    # corner screws into the pedestal
    for x, y in corner_screws(x_cut):
        body -= countersink(x, y, FLOOR)
    # orientation mark: a groove arrow on the front (+Y, logo side) floor
    body -= box(155, 180, 30, 32, FLOOR - 0.8, FLOOR + 1)
    body -= Pos(167.5, 38, FLOOR - 0.8) * Cylinder(4, 2, align=(Align.CENTER, Align.CENTER, Align.MIN))
    if x_cut is not None:
        body &= box(X0 - 1, x_cut, -HALF_Y - 1, HALF_Y + 1, -1, top + 1)
    return body


def pedestal(x_cut: float | None = None) -> Part:
    t = 4.0
    xe = X1 if x_cut is None else x_cut
    body = box(X0, xe, -HALF_Y, HALF_Y, 0, PED_H)
    body -= box(X0 + t, xe - t, -HALF_Y + t, HALF_Y - t, -1, PED_H + 1)
    ribs = (110, 170) if x_cut is None else ()
    for rx in ribs:
        body += box(rx - 1.5, rx + 1.5, -HALF_Y, HALF_Y, 0, PED_H)
    for x, y in corner_screws(x_cut):
        body += Pos(x, y, 0) * Cylinder(5, PED_H, align=(Align.CENTER, Align.CENTER, Align.MIN))
        body -= Pos(x, y, PED_H - 20) * Cylinder(1.35, 21, align=(Align.CENTER, Align.CENTER, Align.MIN))
    # cable exits through the back (-Y) wall, under the carrier, and at both ends
    body -= box(CARRIER_X - 25, CARRIER_X + 25, -HALF_Y - 1, -HALF_Y + t + 1, -1, 18)
    body -= box(X0 - 1, X0 + t + 1, -15, 15, -1, 18)
    if x_cut is not None:
        return body
    body -= box(X1 - t - 1, X1 + 1, -15, 15, -1, 18)
    return body


def carrier() -> Part:
    """Plug holder, modelled in assembly position (top face at Z=0, under the floor plate)."""
    pw, pt = PLUG_W + 2 * PLUG_CLR, PLUG_T + 2 * PLUG_CLR
    core_x = PORT_PITCH + pw + 2 * 3.0
    core_y = pt + 2 * 3.0
    flange_t = 5.0
    body = box(-core_x / 2, core_x / 2, -core_y / 2, core_y / 2, -CARRIER_H, 0)
    body += box(-core_x / 2, core_x / 2, -SCREW_Y - 5, SCREW_Y + 5, -flange_t, 0)
    pocket_depth = PLUG_L - (FLOOR - PLUG_SINK)
    for px in (-PORT_PITCH / 2, PORT_PITCH / 2):
        body -= box(px - pw / 2, px + pw / 2, -pt / 2, pt / 2, -pocket_depth, 1)
        body -= Pos(px, 0, -CARRIER_H - 1) * Cylinder(CABLE_HOLE / 2, CARRIER_H, align=(Align.CENTER, Align.CENTER, Align.MIN))
    for s in (1, -1):
        body -= slot(0, s * SCREW_Y, 2 * ADJ_Y, SCREW, -flange_t - 1, 1, along_x=False)
    return body


def main() -> None:
    OUT.mkdir(exist_ok=True)
    parts = {
        "1_cradle": cradle(),
        "2_pedestal": pedestal(),
        # carrier printed upside down (flange on the bed)
        "3_plug_carrier": Rot(180, 0, 0) * carrier(),
        "0_fit_test_cradle": cradle(x_cut=90),
        "0_fit_test_pedestal": pedestal(x_cut=90),
    }
    for name, part in parts.items():
        bb = part.bounding_box()
        # drop every part onto the bed at Z=0
        part = Pos(0, 0, -bb.min.Z) * part
        bb = part.bounding_box()
        print(f"{name:22s} {bb.size.X:6.1f} x {bb.size.Y:6.1f} x {bb.size.Z:6.1f} mm  valid={part.is_valid}")
        export_stl(part, OUT / f"{name}.stl", tolerance=0.02, angular_tolerance=0.1)
    # assembly for previewing
    asm = Pos(0, 0, PED_H) * cradle() + pedestal() + Pos(CARRIER_X, PORT_Y, PED_H) * carrier()
    export_stl(asm, OUT / "assembly_preview.stl", tolerance=0.05)


if __name__ == "__main__":
    main()
