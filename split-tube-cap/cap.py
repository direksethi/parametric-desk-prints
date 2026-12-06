"""Split end cap for a tube that has a pole running through it, such as the base
tube of a monitor arm. Two D-shaped halves close around the pole and press into
the tube, so the cap goes on without taking the arm apart. Printed flange down,
no supports. Writes out/cap-half.stl; print two."""
from pathlib import Path

import trimesh
from manifold3d import CrossSection, Manifold

TUBE_ID = 32.0             # inside diameter of the tube being capped
POLE = 18.6                # diameter of the pole that passes through the cap
BORE = POLE + 0.8          # hole in the cap, a sliding fit on the pole
BODY = TUBE_ID - 0.5       # plug body, loose in the tube
RIB = TUBE_ID + 0.3        # two ribs, a slight press fit that holds the cap in
FLANGE_D = 38.0            # flange diameter, covers the tube wall
FLANGE_T = 2.4             # flange thickness
DEPTH = 12.0               # how far the plug reaches into the tube
RIB_Z = (3.5, 8.0)         # height of each rib above the flange
SPLIT = 0.3                # gap between the two halves once they are closed
SEGMENTS = 160             # facets around the circle

OUT = Path(__file__).parent / "out"


def profile():
    """(radius, z) outline that is revolved into the cap, flange on the bed at z = 0."""
    bore, body, rib, flange = BORE / 2, BODY / 2, RIB / 2, FLANGE_D / 2
    points = [(bore, 0), (flange - 0.6, 0), (flange, 0.6), (flange, FLANGE_T), (body, FLANGE_T)]
    step = rib - body
    for z in RIB_Z:
        # 45 degree faces above and below, so a rib prints without support
        z += FLANGE_T
        points += [(body, z - step), (rib, z), (rib, z + 0.6), (body, z + 0.6 + step)]
    top = FLANGE_T + DEPTH
    points += [(body, top - 0.8), (body - 0.8, top), (bore + 0.6, top), (bore, top - 0.6)]
    return points


def half():
    assert BORE < BODY - 4, "the pole leaves less than 2 mm of wall in the plug"
    assert FLANGE_T + RIB_Z[-1] + 0.6 + (RIB - BODY) / 2 < FLANGE_T + DEPTH - 0.8, "the top rib runs off the plug"
    ring = Manifold.revolve(CrossSection([profile()]), SEGMENTS)
    size = FLANGE_D + 10
    keep = Manifold.cube([size, size / 2, FLANGE_T + DEPTH + 2]).translate([-size / 2, SPLIT / 2, -1])
    m = (ring ^ keep).to_mesh()
    return trimesh.Trimesh(m.vert_properties[:, :3], m.tri_verts)


def main():
    mesh = half()
    assert mesh.is_watertight
    OUT.mkdir(exist_ok=True)
    mesh.export(OUT / "cap-half.stl")
    x, y, z = mesh.extents
    print(f"out/cap-half.stl  {x:.1f} x {y:.1f} x {z:.1f} mm  {mesh.volume / 1000:.2f} cm3 each")
    print(f"bore {BORE:.1f} for a {POLE:.1f} pole, ribs {RIB:.1f} in a {TUBE_ID:.1f} tube, {SPLIT:.1f} between the halves")


if __name__ == "__main__":
    main()
