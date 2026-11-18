"""Fit and motion checks, plus out/preview.png. Run after mount.py."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import trimesh
from build123d import Pos, Rot, export_stl
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

import mount as m

OUT = Path(__file__).parent / "out"


def overlap(a, b):
    i = a & b
    return round(sum(s.volume for s in i.solids()), 3) if i else 0.0


plate, leg = m.clip()

def swung(deg):
    """Leg rotated about the hinge axis; positive folds it down once installed."""
    return Pos(0, m.AX_Y, m.AX_Z) * Rot(deg, 0, 0) * Pos(0, -m.AX_Y, -m.AX_Z) * leg

print("hinge, leg vs plate overlap:", {d: overlap(plate, swung(d)) for d in (0, 45, 90, 110)})

# assemble in print coordinates of the clip, then flip once for the installed view
bolt = Pos(0, m.MOUNT_Y, m.PLATE_T) * Rot(180, 0, 0) * m.bolt()
print("bolt vs plate:", overlap(plate, bolt))

# installed frame: plate top at z=0, mount at y=0
to_installed = Rot(180, 0, 0) * Pos(0, -m.MOUNT_Y, 0)
plate_i, bolt_i = to_installed * plate, to_installed * bolt
cup = m.cup()
ring = Pos(0, 0, m.FLANGE_H + m.TRAVEL) * Rot(180, 0, 0) * m.ring()
center = Pos(0, 0, m.BALL_Z)
ball0 = Pos(0, 0, m.BALL_Z - m.BALL_FLAT) * m.ball()

def tilted(deg, axis="x"):
    r = Rot(deg, 0, 0) if axis == "x" else Rot(0, deg, 0)
    return center * r * Pos(0, 0, -m.BALL_Z) * ball0

def best_phase(fixed, moving, pitch):
    """Threads mate at some rotation; screw the moving part through one turn and keep the best."""
    return min(overlap(fixed, Pos(0, 0, -pitch * a / 360) * Rot(0, 0, a) * moving) for a in range(0, 360, 10))

print("cup vs plate:", overlap(cup, plate_i))
print("bolt vs cup, best thread phase:", best_phase(cup, bolt_i, m.M12_P))
print("ring vs cup, best thread phase:", best_phase(cup, ring, m.CUP_P))
print("bolt thread top", round(bolt_i.bounding_box().max.Z, 2), "cup thread depth", m.CUP_THREAD_D)
for deg in (0, 20, 35, 40, 42, 45, 48):
    b = tilted(deg)
    print(f"ball tilt {deg:2d}: vs ring {overlap(b, ring):7.2f}  vs cup {overlap(b, cup):7.2f}")
for d in (0.4, 0.8, 1.2):
    print(f"ring screwed down {d} mm, presses on ball:", overlap(Pos(0, 0, -d) * ring, ball0) > 0)

for f in sorted(OUT.glob("*.stl")):
    t = trimesh.load(f)
    print(f"{f.name:10s} watertight {t.is_watertight}  bodies {len(t.split())}")


# ---------------------------------------------------------------- preview

def tm(shape):
    p = OUT / "_tmp.stl"; export_stl(shape, p); t = trimesh.load(p); p.unlink(); return t


def draw(ax, parts, elev, azim, title):
    light = np.array([0.4, -0.6, 0.8]); light /= np.linalg.norm(light)
    tris, cols = [], []
    for mesh, col in parts:  # one collection so faces depth-sort together
        shade = 0.45 + 0.55 * np.clip(mesh.face_normals @ light, 0, 1)
        tris.append(mesh.vertices[mesh.faces]); cols.append(np.outer(shade, matplotlib.colors.to_rgb(col)))
    ax.add_collection3d(Poly3DCollection(np.vstack(tris), facecolors=np.vstack(cols), linewidths=0))
    v = np.vstack([p.vertices for p, _ in parts]); lo, hi = v.min(0), v.max(0)
    c, r = (lo + hi) / 2, (hi - lo).max() / 2
    ax.set_xlim(c[0]-r, c[0]+r); ax.set_ylim(c[1]-r, c[1]+r); ax.set_zlim(c[2]-r, c[2]+r)
    ax.set_box_aspect((1, 1, 1)); ax.view_init(elev, azim); ax.set_axis_off(); ax.set_title(title)


ORANGE, BLUE, GREY, DARK = "#e07b39", "#4a7bd0", "#9aa0a6", "#333333"
mon = trimesh.creation.box((70, 18, 45)).subdivide().subdivide()
mon.apply_translation((0, m.MOUNT_Y - m.LIP_T - 9, -22.5))
leg_i = to_installed * swung(95)
installed = [(mon, DARK), (tm(plate_i), ORANGE), (tm(leg_i), ORANGE), (tm(cup), GREY), (tm(ring), BLUE), (tm(tilted(35)), ORANGE)]
explode = [(tm(cup), GREY), (tm(Pos(0, 0, 25) * ring), BLUE), (tm(Pos(0, 0, 50) * ball0), ORANGE), (tm(Pos(0, 0, -25) * bolt_i), BLUE)]

fig = plt.figure(figsize=(18, 6), dpi=100)
draw(fig.add_subplot(1, 3, 1, projection="3d"), explode, 15, -60, "ball head, exploded")
draw(fig.add_subplot(1, 3, 2, projection="3d"), installed, 20, -130, "installed, ball tilted 35 deg")
draw(fig.add_subplot(1, 3, 3, projection="3d"), installed, 3, 0, "installed, side")
plt.tight_layout(); plt.savefig(OUT / "preview.png")
print("wrote preview.png")
