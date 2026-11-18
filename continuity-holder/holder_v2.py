"""Continuity Camera holder for an iPhone 17 Pro Max in a case: hooks over the top
of a monitor and holds the phone as a webcam.

Second version. It keeps the monitor fit of the first one (25 mm across the monitor
top, back leg sloping 20 degrees to follow the monitor back) and replaces the small
cradle with a full-length tray: pocket wide enough for a cased phone across the
camera plateau, end walls so the phone cannot slide out sideways, and a longer front
lip.

Profile coordinates: x toward the back of the monitor, y up, y=0 is the monitor top.
The part prints upside down (top face on the bed) with no supports: every wall
leans 20 degrees at most and the pocket floor is a short bridge.
"""
import math
from pathlib import Path

from shapely.geometry import Polygon, box
from shapely.ops import unary_union
from shapely import affinity
import trimesh

# Phone: iPhone 17 Pro Max 163.4 x 78.0 x 8.75 mm. Case adds about 1.5 to 2 mm a side,
# and more across the camera plateau.
POCKET_W = 16.0      # inside width of the pocket, across the phone thickness
POCKET_LEN = 171.0   # inside length, along the phone
POCKET_D = 30.0      # pocket depth along the slope, monitor top to pocket floor
MONITOR_GAP = 25.0   # across the monitor top
LIP = 22.0           # front lip, below the monitor top
HOOK_W = 70.0        # width of the top bar and lip, centred
T = 3.0              # hook thickness
WALL = 2.6           # tray walls and floor
TILT = math.radians(20)

u = (math.sin(TILT), -math.cos(TILT))   # down the slope
n = (math.cos(TILT), math.sin(TILT))    # across the slope, toward the phone


def slab(s0, s1, k0, k1, origin=(MONITOR_GAP, 0.0)):
    """Region between s0..s1 down the slope and k0..k1 across it."""
    pts = []
    for s, k in ((s0, k0), (s1, k0), (s1, k1), (s0, k1)):
        pts.append((origin[0] + u[0] * s + n[0] * k, origin[1] + u[1] * s + n[1] * k))
    return Polygon(pts)


top_clip = box(-100, -100, 100, T)       # everything stops at the top-bar surface
far = -30.0                              # start slabs well above y=T, then clip
tray_solid = slab(far, POCKET_D + WALL, 0, 2 * WALL + POCKET_W).intersection(top_clip)
tray = tray_solid.difference(slab(far, POCKET_D, WALL, WALL + POCKET_W)).simplify(0.01)
hook = unary_union([box(0, 0, MONITOR_GAP + 1, T), box(-T, -LIP, 0, T)])
hook = hook.buffer(0.8, join_style=1).buffer(-0.8, join_style=1)

# The monitor must not touch the tray: check the gap at the top stays clear.
assert not tray.intersects(box(0, -5, MONITOR_GAP - 0.01, -0.01))

length = POCKET_LEN + 2 * WALL
parts = [
    trimesh.creation.extrude_polygon(tray, length),
    trimesh.creation.extrude_polygon(tray_solid, WALL),
    trimesh.creation.extrude_polygon(tray_solid, WALL).apply_translation([0, 0, length - WALL]),
    trimesh.creation.extrude_polygon(hook, HOOK_W).apply_translation([0, 0, (length - HOOK_W) / 2]),
]
assert all(p.is_volume for p in parts)
m = trimesh.boolean.union(parts, engine="manifold")
# Print orientation: flip so the top face (y = T) sits on the bed, length along Y.
m.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [1, 0, 0]))  # profile y -> z, z -> -y
m.apply_transform(trimesh.transformations.rotation_matrix(math.pi, [1, 0, 0]))      # upside down
m.apply_translation(-m.bounds[0])
assert m.is_watertight
print("extents", m.extents.round(1), "volume", round(m.volume / 1000, 1), "cm3")
OUT = Path(__file__).parent / "out"
OUT.mkdir(exist_ok=True)
m.export(OUT / "continuity-holder-v2.stl")
