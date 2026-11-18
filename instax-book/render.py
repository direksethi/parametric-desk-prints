"""Quick shaded renders of the parts for a visual check: out/<book>/preview.png."""
import os
from pathlib import Path
import numpy as np
import trimesh
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

def draw(ax, mesh, elev, azim, crop=None):
    if crop is not None:
        mesh = mesh.slice_plane(crop[0], crop[1]) if crop else mesh
    tris = mesh.vertices[mesh.faces]
    light = np.array([0.4, -0.5, 0.8]); light /= np.linalg.norm(light)
    shade = 0.35 + 0.65 * np.clip(mesh.face_normals @ light, 0, 1)
    pc = Poly3DCollection(tris, facecolors=np.c_[shade * 0.95, shade * 0.85, shade * 0.4], edgecolor="none")
    ax.add_collection3d(pc)
    lo, hi = mesh.bounds
    c, r = (lo + hi) / 2, (hi - lo).max() / 2
    ax.set_xlim(c[0] - r, c[0] + r); ax.set_ylim(c[1] - r, c[1] + r); ax.set_zlim(c[2] - r, c[2] + r)
    ax.view_init(elev, azim); ax.set_axis_off()

BOOK = os.environ.get("BOOK", "instax")
OUT = Path(__file__).parent / "out" / BOOK
# (part, elevation, azimuth, close-up box (x0, x1, y0, y1) or None)
VIEWS = {"instax": [("pages_1_2", 50, -60, None), ("pages_1_2", 35, -50, (-8, 99, 85, 112)),
                    ("back_cover", 55, -120, None), ("spine", 50, -60, None)],
         "mini": [("mini_book", 60, -70, None)]}[BOOK]

if __name__ == "__main__":
    fig = plt.figure(figsize=(16, 10 if len(VIEWS) > 2 else 8))
    for i, (name, e, a, crop) in enumerate(VIEWS, 1):
        m = trimesh.load_mesh(OUT / f"{name}.stl")
        if crop:
            cen = m.triangles_center
            keep = (cen[:, 0] > crop[0]) & (cen[:, 0] < crop[1]) & (cen[:, 1] > crop[2]) & (cen[:, 1] < crop[3])
            m = m.submesh([np.nonzero(keep)[0]], append=True)
        ax = fig.add_subplot(2 if len(VIEWS) > 2 else 1, 2, i, projection="3d")
        draw(ax, m, e, a); ax.set_title(name + (" (hinge close-up)" if crop else ""))
    plt.tight_layout(); plt.savefig(OUT / "preview.png", dpi=90)
