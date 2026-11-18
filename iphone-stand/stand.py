"""Low desk stand for iPhone 17 Pro Max, with or without a case. PLA, prints upright
with no supports.

The phone leans back at a relaxed 62 degrees, its bottom 7 to 9 mm above the desk.
Its two bottom corners drop onto 50 degree ramps, so any width from the bare phone
(78 mm) to a chunky case (about 88 mm) settles centered with no side play: to move
sideways it would have to climb a ramp. Nothing touches the bottom edge, and the
middle 68 mm is open down to the desk, so the speaker, microphones and USB-C port
face you through open air.

Edit the numbers below, then run: python stand.py
"""

import math
from pathlib import Path

from build123d import Axis, Face, Solid, Vector, Wire, export_stl
from shapely.geometry import Polygon, box as sbox
from shapely.ops import unary_union

OUT = Path(__file__).parent / "out"

PHONE_H = 163.4      # iPhone 17 Pro Max: 163.4 x 78.0 x 8.75 mm
SLOT_T = 15.5        # front-to-back room: bare phone up to thick rugged cases
ANGLE = 62.0         # from the desk. 90 is upright; lower is more laid back
SEAT_Z = 9.0         # height of the ramp foot line at the backrest
RAMP_X0 = 34.0       # ramps start here each side of center (bottom edge stays clear)
RAMP_X1 = 45.0       # ramps end, side rails start
RAMP_ANGLE = 50.0
LIP = 10.0           # front lip height along the screen, outer corners only
LIP_T = 4.0
BACK_T = 5.0         # backrest thickness
BACK_LEN = 90.0      # backrest length along the phone (camera plateau starts ~123)
RAIL_T = 4.0
RAIL_LEN = 30.0      # stays below the Camera Control button
RAIL_PROUD = 1.5     # rails stand this far past the slot front face
REAR_Y = 62.0        # rear foot, measured back from the seat
FOOT_D, FOOT_DEPTH = 10.5, 1.0   # recesses for 10 mm stick-on rubber bumpers

R_OUT, R_IN = 2.5, 1.0   # profile rounding: outside corners, inside corners

ca, sa = math.cos(math.radians(ANGLE)), math.sin(math.radians(ANGLE))
tr = math.tan(math.radians(RAMP_ANGLE))


def P(a, b):
    """Point a mm up along the phone back and b mm out from it toward the screen."""
    return (a * ca - b * sa, SEAT_Z + a * sa + b * ca)


def to_world(solid):
    """Phone frame (x, a, b) to world: lean back by ANGLE, lift to SEAT_Z."""
    return solid.rotate(Axis.X, ANGLE).translate(Vector(0, 0, SEAT_Z))


def seat_a(width, corner_r):
    """Where the bottom edge of a phone this wide settles, in mm along the phone."""
    s, c = math.sin(math.radians(RAMP_ANGLE)), math.cos(math.radians(RAMP_ANGLE))
    x_touch = width / 2 - corner_r + corner_r * s
    return (x_touch - RAMP_X0) * tr - corner_r + corner_r * c


def bezier(p0, p1, p2, n=40):
    return [tuple((1 - t) ** 2 * p0[i] + 2 * t * (1 - t) * p1[i] + t * t * p2[i]
                  for i in range(2)) for t in (k / n for k in range(n + 1))]


def rounded(poly, ro=R_OUT, ri=R_IN):
    poly = poly.buffer(-ro, quad_segs=12).buffer(ro, quad_segs=12)
    return poly.buffer(ri, quad_segs=12).buffer(-ri, quad_segs=12)


def profiles():
    """Side profiles (y forward-negative, z up) for the three width bands."""
    ts = SLOT_T
    # Front face runs parallel to the phone, continued down to the desk.
    t0 = -(SEAT_Z + (ts + LIP_T) * ca) / sa
    front = P(t0, ts + LIP_T)
    top = P(BACK_LEN, -BACK_T)
    back = bezier(top, (top[0] - 16, 22), (REAR_Y, 0))
    body = Polygon([front, P(LIP, ts + LIP_T), P(LIP, ts), P(0, ts), P(0, 0),
                    P(BACK_LEN, 0), *back])
    body = body.intersection(sbox(front[0] + 2.5, 0, 200, 200))

    # Middle band: everything in front of the backrest plane goes, down to the desk,
    # so sound and a cable have a clear path straight out the front.
    middle = body.difference(Polygon([P(-60, 0), P(200, 0), P(200, 120), P(-60, 120)]))

    rail = Polygon([P(-30, -BACK_T), P(RAIL_LEN, -BACK_T),
                    P(RAIL_LEN, ts + RAIL_PROUD), P(-30, ts + RAIL_PROUD)])
    side = unary_union([body, rail]).intersection(sbox(-200, 0, 200, 200))
    return rounded(body), rounded(middle), rounded(side), front[0]


def slab(poly, x0, x1):
    pts = [Vector(x0, y, z) for y, z in list(poly.exterior.coords)[:-1]]
    face = Face(Wire.make_polygon(pts, close=True))
    return Solid.extrude(face, Vector(x1 - x0, 0, 0))


def ramp(side):
    """Wedge under one bottom corner, built in the phone frame, full slot depth."""
    top = (RAMP_X1 - RAMP_X0) * tr
    pts = [(RAMP_X0, 0), (RAMP_X1, top), (RAMP_X1, -6), (RAMP_X0, -6)]
    face = Face(Wire.make_polygon([Vector(side * x, a, 0) for x, a in pts], close=True))
    return to_world(Solid.extrude(face, Vector(0, 0, SLOT_T)))


def build():
    body, middle, side, y_front = profiles()
    x_out = RAMP_X1 + RAIL_T

    part = slab(middle, -RAMP_X0, RAMP_X0)
    for s in (-1, 1):
        part = part.fuse(slab(body, *sorted((s * RAMP_X0, s * RAMP_X1))))
        part = part.fuse(slab(side, *sorted((s * RAMP_X1, s * x_out))))
        part = part.fuse(ramp(s))
    part = part.clean()

    for x in (-x_out + 10, x_out - 10):
        for y in (y_front + 12, REAR_Y - 9):
            pocket = Solid.make_cylinder(FOOT_D / 2, FOOT_DEPTH + 1)
            part = part.cut(pocket.translate(Vector(x, y, -1)))
    return part


# Preview phones: (width, thickness, corner radius). The case is a typical one.
GHOSTS = {"bare": (78.0, 8.75, 13.0), "case": (84.0, 12.5, 15.0)}


def ghost_phone(width, thick, corner_r):
    """Phone box resting on the ramps, for preview renders only."""
    import trimesh
    m = trimesh.creation.box(extents=(width, PHONE_H, thick))
    m.apply_translation((0, PHONE_H / 2 + seat_a(width, corner_r), thick / 2))
    rot = trimesh.transformations.rotation_matrix(math.radians(ANGLE), (1, 0, 0))
    m.apply_transform(rot)
    m.apply_translation((0, 0, SEAT_Z))
    return m


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for f in OUT.glob("*.stl"):
        f.unlink()
    part = build()
    export_stl(part, str(OUT / "iphone17pm_stand.stl"))
    bb = part.bounding_box()
    print(f"size {bb.size.X:.1f} x {bb.size.Y:.1f} x {bb.size.Z:.1f} mm, "
          f"volume {part.volume / 1000:.1f} cm3")
    for name, (w, t, r) in GHOSTS.items():
        a = seat_a(w, r)
        print(f"{name}: bottom edge {a:+.1f} mm from ramp foot, "
              f"{SEAT_Z + a * sa:.1f} mm above the desk")

