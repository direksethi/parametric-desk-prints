"""Monitor-top mount with a lockable ball head for a light with a 1/4"-20
(standard camera) female thread.

Printed parts (out/):
  clip.stl    plate with a front lip and a print-in-place hinged back leg that
              folds down behind the monitor, so it fits any thickness.
  bolt.stl    hex-head M12 bolt. Goes up through the plate from underneath, the
              head locks in a hex pocket.
  cup.stl     ball-head socket. Screws onto the bolt, sits on top of the plate.
  ball.stl    ball with a 1/4"-20 stud on top for the light.
  ring.stl    clamp ring. Screws down over the cup and locks the ball.
  post.stl    optional fixed (no ball head) stud, screws onto the bolt instead of the cup.

Clip print coordinates: upside down, plate TOP face on the bed, lip pointing up,
leg lying flat behind it. X = width, Y = front to back, Z = up from the bed
(downward once installed). Every other part prints upright as exported.
"""
from pathlib import Path

import trimesh
from bd_warehouse.thread import IsoThread
from build123d import (
    Align, Box, Compound, Cone, Cylinder, Pos, RegularPolygon, Rot, Sphere, export_stl, extrude,
)

OUT = Path(__file__).parent / "out"
BOT = (Align.CENTER, Align.CENTER, Align.MIN)

# --- clip ---
W = 40.0            # width (left-right)
PLATE_T = 8.0       # plate thickness
LIP_T = 3.0         # front lip thickness
LIP_DROP = 12.0     # how far the lip hangs down in front of the screen
GAP = 20.0          # lip inner face to hinge
KN_R = 4.0          # hinge knuckle radius
PIN_R = 2.0         # hinge pin radius
CLR_R = 0.35        # radial hinge clearance
CLR_X = 0.4         # axial gap between knuckles
CUT_R = KN_R + 0.5  # swing clearance around the knuckles
LEG_L = 60.0        # back leg length
LEG_T = 4.0
SEGS = 5            # knuckles: plate, leg, plate, leg, plate

AX_Y = LIP_T + GAP + CUT_R   # hinge axis
AX_Z = KN_R                   # knuckle sits on the bed
MOUNT_Y = LIP_T + GAP / 2     # bolt position

# --- printed thread fit: external threads shrink, internal threads grow ---
EXT_SLACK = 0.25
INT_SLACK = 0.35

# --- M12 bolt joining the clip and the cup ---
M12, M12_P = 12.0, 1.75
BOLT_AF, BOLT_HEAD_H = 16.0, 5.0
POCKET_AF, POCKET_D = BOLT_AF + 0.4, BOLT_HEAD_H + 0.1
BOLT_HOLE = M12 + 0.6
CUP_THREAD_D = 8.0                                    # threaded depth in the cup base
BOLT_L = (PLATE_T - POCKET_D) + CUP_THREAD_D - 0.5    # thread below the head

# --- 1/4"-20 UNC stud for the light (60 degree profile, same as ISO) ---
UNC, UNC_P = 25.4 / 4, 25.4 / 20
STUD_L = 5.0        # camera spec is 4.5 to 6

# --- ball head ---
BALL_R = 10.0
SEAT_R = BALL_R + 0.2
BALL_FLAT = 6.0     # ball printed on a flat this far below its center
NECK_R = 3.5
COLLAR_R, COLLAR_H, COLLAR_Z = 7.0, 2.0, 15.0   # the light tightens down onto this
CUP_D = 36.0        # flange
FLANGE_H = 6.0
CUP_THREAD = 30.0   # M30x2 between cup and ring
CUP_P = 2.0
BALL_Z = 19.0       # ball center above the cup base
RIM_Z = BALL_Z - 0.5
LIP_LO, LIP_HI = 1.5, 5.5   # ring lip spans these heights above the ball center
RING_D = 40.0
TRAVEL = 2.0        # how far the ring can still move down at nominal, for clamping


def ext_thread(major, pitch, length, z=0):
    core = Cylinder(major / 2 - 0.62 * pitch + 0.1, length, align=BOT)
    t = IsoThread(major_diameter=major - EXT_SLACK, pitch=pitch, length=length,
                  external=True, end_finishes=("square", "chamfer"))
    return Pos(0, 0, z) * (core + t)


def int_thread(body, major, pitch, length, z=0):
    """Bore a hole of the given length into body and line it with an internal thread."""
    d = major + INT_SLACK
    body = body - Pos(0, 0, z) * Cylinder(d / 2, length, align=BOT)
    t = IsoThread(major_diameter=d, pitch=pitch, length=length,
                  external=False, end_finishes=("chamfer", "fade"))
    return body.fuse(Pos(0, 0, z) * t)  # '+' drops the multi-solid thread


def save(shape, path):
    """Export, then drop the zero-volume slivers OCC leaves at internal thread seams."""
    export_stl(shape, path)
    mesh = trimesh.load(path)
    keep = [b for b in mesh.split(only_watertight=False) if abs(b.volume) > 1]
    trimesh.util.concatenate(keep).export(path)


def hexagon(af, h):
    return extrude(RegularPolygon(af / 2, 6, major_radius=False), h)


# ---------------------------------------------------------------- clip

def x_bounds(i):
    seg = W / SEGS
    return -W / 2 + i * seg, -W / 2 + (i + 1) * seg


def rod(r, x0, x1):
    """Cylinder along X between x0 and x1, on the hinge axis."""
    return Pos((x0 + x1) / 2, AX_Y, AX_Z) * Rot(0, 90, 0) * Cylinder(r, x1 - x0)


def clip():
    plate = Box(W, AX_Y, PLATE_T, align=(Align.CENTER, Align.MIN, Align.MIN))
    plate = plate + Box(W, LIP_T, PLATE_T + LIP_DROP, align=(Align.CENTER, Align.MIN, Align.MIN))

    leg = Pos(0, AX_Y, 0) * Box(W, LEG_L, LEG_T, align=(Align.CENTER, Align.MIN, Align.MIN))
    # rounded foot so the end that touches the monitor back is smooth
    leg = leg + Pos(0, AX_Y + LEG_L, LEG_T / 2) * Rot(0, 90, 0) * Cylinder(LEG_T / 2, W)

    for i in range(SEGS):
        x0, x1 = x_bounds(i)
        if i % 2 == 0:  # plate knuckle
            a = x0 + (CLR_X / 2 if i > 0 else 0)
            b = x1 - (CLR_X / 2 if i < SEGS - 1 else 0)
            plate = plate + rod(KN_R, a, b)
            leg = leg - rod(CUT_R, x0 - CLR_X / 2, x1 + CLR_X / 2)
        else:           # leg knuckle
            leg = leg + rod(KN_R, x0 + CLR_X / 2, x1 - CLR_X / 2)
            plate = plate - rod(CUT_R, x0 - CLR_X / 2, x1 + CLR_X / 2)

    leg = leg - rod(PIN_R + CLR_R, -W / 2 - 1, W / 2 + 1)
    plate = plate + rod(PIN_R, -W / 2 + 0.01, W / 2 - 0.01)

    # bolt hole, and the hex pocket opening on the underside (top of the print)
    plate = plate - Pos(0, MOUNT_Y, -1) * Cylinder(BOLT_HOLE / 2, PLATE_T + 2, align=BOT)
    plate = plate - Pos(0, MOUNT_Y, PLATE_T - POCKET_D) * hexagon(POCKET_AF, POCKET_D + 1)
    return plate, leg


# ---------------------------------------------------------------- hardware

def bolt():
    """Printed head down."""
    return hexagon(BOLT_AF, BOLT_HEAD_H) + ext_thread(M12, M12_P, BOLT_L, BOLT_HEAD_H)


def cup():
    """Socket. Printed on its flat base."""
    body = Cylinder(CUP_D / 2, FLANGE_H, align=BOT)
    body = body + ext_thread(CUP_THREAD, CUP_P, RIM_Z - FLANGE_H, FLANGE_H)
    body = body - Pos(0, 0, BALL_Z) * Sphere(SEAT_R)
    body = body - Pos(0, 0, RIM_Z) * Cylinder(SEAT_R, 10, align=BOT)
    return int_thread(body, M12, M12_P, CUP_THREAD_D)


def ring():
    """Clamp ring. Printed lip down (as exported), it is upside down in use."""
    h_in_use_bottom = FLANGE_H + TRAVEL
    top = BALL_Z + LIP_HI
    h = top - h_in_use_bottom
    body = Cylinder(RING_D / 2, h, align=BOT)
    for i in range(18):  # grip flutes
        body = body - Rot(0, 0, i * 20) * Pos(RING_D / 2 + 0.6, 0, -1) * Cylinder(1.6, h + 2, align=BOT)
    thread_len = RIM_Z - h_in_use_bottom
    # open space above the cup rim so the ring can travel down (cut before the
    # thread goes in, overlapping the bore so no sliver face is left)
    lip_z = BALL_Z + LIP_LO - h_in_use_bottom
    body = body - Pos(0, 0, thread_len - 1) * Cylinder((CUP_THREAD + INT_SLACK) / 2, lip_z - thread_len + 1, align=BOT)
    body = int_thread(body, CUP_THREAD, CUP_P, thread_len)
    # spherical lip that presses on the top of the ball, plus a cone for tilt clearance
    body = body - Pos(0, 0, BALL_Z - h_in_use_bottom) * Sphere(SEAT_R)
    body = body - Pos(0, 0, h - 2.5) * Cone(6.5, 11.0, 2.6, align=BOT)
    return Rot(180, 0, 0) * body  # flip so the flat top face prints on the bed


def ball():
    """Printed on its flat, stud up."""
    b = Sphere(BALL_R) - Pos(0, 0, -BALL_FLAT - 2 * BALL_R) * Box(30, 30, 2 * BALL_R, align=BOT)
    b = b + Pos(0, 0, BALL_R - 1) * Cylinder(NECK_R, COLLAR_Z - BALL_R + 1, align=BOT)
    b = b + Pos(0, 0, COLLAR_Z) * Cylinder(COLLAR_R, COLLAR_H, align=BOT)
    b = b + ext_thread(UNC, UNC_P, STUD_L, COLLAR_Z + COLLAR_H)
    return Pos(0, 0, BALL_FLAT) * b


def post():
    """Fixed alternative to the ball head: screws onto the bolt, stud on top."""
    body = Cylinder(10, 12, align=BOT)
    body = int_thread(body, M12, M12_P, CUP_THREAD_D)
    return body + ext_thread(UNC, UNC_P, STUD_L, 12)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for old in OUT.glob("*.stl"):
        old.unlink()
    plate, leg = clip()
    # plate and leg stay separate bodies in one STL so the hinge prints in place
    save(Compound([plate, leg]), OUT / "clip.stl")
    for name, fn in (("bolt", bolt), ("cup", cup), ("ring", ring), ("ball", ball), ("post", post)):
        shape = fn()
        bb = shape.bounding_box()
        shape = Pos(0, 0, -bb.min.Z) * shape   # sit on the bed
        save(shape, OUT / f"{name}.stl")
        print(f"{name}: {bb.size.X:.1f} x {bb.size.Y:.1f} x {bb.size.Z:.1f} mm")
