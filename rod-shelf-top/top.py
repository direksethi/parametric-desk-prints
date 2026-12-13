"""Top plate for a shelf whose surface is a row of parallel round rods, such as
a desk riser made of wooden dowels or curtain rods between two stands. The plate
gives the rods a flat top: fingers drop between the rods so it cannot slide
front to back, it bears on the rod tops, and a front lip hangs down far enough
to hide the rod ends from view. It lifts straight off.

Printed upside down on its flat top with no supports. A plate longer than the
bed is cut into equal pieces with plain butt joints. Writes out/top-N.stl in
print orientation."""
import math
from pathlib import Path

import numpy as np
import trimesh
from manifold3d import CrossSection, JoinType, Manifold, OpType

ROD_D = 26.2               # diameter of the thickest rod
RODS = 4                   # how many rods the plate sits on
PITCH = 29.8               # distance between rod centres
LENGTH = 270.0             # plate length along the rods
MAX_PIECE = 250.0          # longest piece that fits the bed; longer plates are split
PLAY = 0.4                 # gap between a rod and the side of its channel
SLAB = 6.7                 # plate thickness above the rod tops
FINGER = 6.8               # how far the fingers reach down between the rods
SIDE = 5.0                 # plate beyond the back rod
FRONT = 2.6                # plate between the front rod and the lip
LIP_T = 2.5                # front lip thickness
LIP_DROP = 31.5            # front lip height, measured down from the plate top
CHAMFER = 3.0              # chamfer on the top front edge
CORNER = 10.0              # corner radius seen from above, outer ends only
SEGMENTS = 128             # facets around a rod channel

OUT = Path(__file__).parent / "out"

# Section frame: y across the rods (0 at the back edge), z up, 0 at the rod centres.
ROOF = ROD_D / 2 + 0.05                # channel ceiling, resting on the rod tops
TOP = ROOF + SLAB                      # flat top of the plate
DEPTH = SIDE + (RODS - 1) * PITCH + ROD_D + FRONT + LIP_T
LIP_IN = DEPTH - LIP_T                 # inner face of the front lip


def rod_centres():
    first = SIDE + ROD_D / 2
    return [first + i * PITCH for i in range(RODS)]


def section():
    """(y, z) outline of the plate: slab, fingers, rod channels and the front lip."""
    body = CrossSection.square([LIP_IN, TOP - (ROOF - FINGER)]).translate([0, ROOF - FINGER])
    roof_cut = CrossSection.square([DEPTH, ROD_D]).translate([0, ROOF - ROD_D])
    for y in rod_centres():
        channel = CrossSection.circle(ROD_D / 2 + PLAY, SEGMENTS).translate([y, 0])
        body -= channel ^ roof_cut
    inside = ROOF - FINGER + 1         # the lip overlaps the slab so the two fuse
    lip = CrossSection([[
        (LIP_IN, TOP - LIP_DROP), (DEPTH, TOP - LIP_DROP),
        (DEPTH, TOP - CHAMFER), (DEPTH - CHAMFER, TOP),
        (LIP_IN - 1, TOP), (LIP_IN - 1, inside), (LIP_IN, inside),
    ]])
    return body + lip


def piece(x0, x1, round_start, round_end):
    """One length of the plate, x0 to x1 along the rods."""
    length = x1 - x0
    # extrude the section along z, then turn the extrusion axis into x
    solid = Manifold.extrude(section(), length).transform(np.array([[0, 0, 1, x0], [1, 0, 0, 0], [0, 1, 0, 0]], float))
    plan = CrossSection.square([length, DEPTH]).offset(-CORNER, JoinType.Round).offset(CORNER, JoinType.Round, circular_segments=64)
    if not round_start:
        plan += CrossSection.square([2 * CORNER, DEPTH])
    if not round_end:
        plan += CrossSection.square([2 * CORNER, DEPTH]).translate([length - 2 * CORNER, 0])
    outline = Manifold.extrude(plan.translate([x0, 0]), LIP_DROP).translate([0, 0, TOP - LIP_DROP])
    return solid ^ outline


def pieces():
    assert PITCH > ROD_D + 2 * PLAY + 1.2, "the rods are too close for a finger between them"
    assert FINGER < ROD_D / 2, "fingers past the rod centres would trap the plate on the rods"
    assert LIP_DROP > TOP - (ROOF - FINGER), "the front lip is shorter than the fingers"
    count = math.ceil(LENGTH / MAX_PIECE)
    step = LENGTH / count
    return [piece(i * step, (i + 1) * step, i == 0, i == count - 1) for i in range(count)]


def as_printed(part):
    """Mesh turned upside down, flat top on the bed, corner at the origin."""
    m = part.to_mesh()
    mesh = trimesh.Trimesh(np.asarray(m.vert_properties)[:, :3], np.asarray(m.tri_verts))
    mesh.merge_vertices()
    mesh.apply_transform(trimesh.transformations.rotation_matrix(math.pi, [1, 0, 0]))
    mesh.apply_translation(-mesh.bounds[0])
    return mesh


def rods(diameter):
    return [Manifold.cylinder(LENGTH + 40, diameter / 2, diameter / 2, SEGMENTS).rotate([0, 90, 0]).translate([-20, y, 0])
            for y in rod_centres()]


def main():
    parts = pieces()
    OUT.mkdir(exist_ok=True)
    whole = Manifold.batch_boolean(parts, OpType.Add)
    overlap = sum((whole ^ rod).volume() for rod in rods(ROD_D))
    gap = min(whole.min_gap(rod, 5) for rod in rods(ROD_D))
    print(f"plate {LENGTH:g} x {DEPTH:.1f} x {LIP_DROP:g} mm on {RODS} rods of {ROD_D:g}, {len(parts)} piece(s)")
    print(f"rod overlap {overlap:.3f} mm3, smallest gap to a rod {gap:.2f} mm")
    assert overlap < 1e-6, "the plate cuts into a rod"
    for n, part in enumerate(parts, 1):
        mesh = as_printed(part)
        assert mesh.is_watertight and len(part.decompose()) == 1
        # faces that point down and are not on the bed would need support
        down = (mesh.face_normals[:, 2] < -0.72) & (mesh.triangles_center[:, 2] > 0.05)
        hanging = mesh.area_faces[down].sum()
        assert hanging < 0.01, f"piece {n} has {hanging:.1f} mm2 of unsupported overhang"
        mesh.export(OUT / f"top-{n}.stl")
        x, y, z = mesh.extents
        print(f"out/top-{n}.stl  {x:.1f} x {y:.1f} x {z:.1f} mm  {mesh.volume / 1000:.1f} cm3  watertight, no overhang past 45 degrees")


if __name__ == "__main__":
    main()
