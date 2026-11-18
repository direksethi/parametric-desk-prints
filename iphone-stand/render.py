"""Preview PNGs of the stand, alone and with a ghost phone, into out/."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import trimesh
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

import stand


def draw(ax, meshes, elev, azim):
    light = np.array([0.4, -0.6, 0.8]) / np.linalg.norm([0.4, -0.6, 0.8])
    for mesh, color, alpha in meshes:
        # Small, even triangles keep matplotlib's painter sort from tearing.
        v, f = trimesh.remesh.subdivide_to_size(mesh.vertices, mesh.faces, max_edge=4)
        mesh = trimesh.Trimesh(v, f, process=False)
        shade = 0.45 + 0.55 * np.clip(mesh.face_normals @ light, 0, 1)
        rgb = np.outer(shade, matplotlib.colors.to_rgb(color))
        ax.add_collection3d(Poly3DCollection(mesh.vertices[mesh.faces], facecolors=rgb,
                                             linewidths=0, alpha=alpha))
    allv = np.vstack([m.vertices for m, _, _ in meshes])
    lo, hi = allv.min(0), allv.max(0)
    c, r = (lo + hi) / 2, (hi - lo).max() / 2
    ax.set_xlim(c[0] - r, c[0] + r); ax.set_ylim(c[1] - r, c[1] + r); ax.set_zlim(c[2] - r, c[2] + r)
    ax.set_box_aspect((1, 1, 1)); ax.view_init(elev, azim); ax.set_axis_off()


part = trimesh.load(stand.OUT / "iphone17pm_stand.stl")
stone, ink = "#d9d4c7", "#3a3f47"
for name, ghost in stand.GHOSTS.items():
    phone = stand.ghost_phone(*ghost)
    views = [((22, -60), [(part, stone, 1)]),
             ((15, -120), [(part, stone, 1)]),
             ((10, -50), [(part, stone, 1), (phone, ink, 0.55)]),
             ((0, 0.01), [(part, stone, 1), (phone, ink, 0.55)])]
    fig = plt.figure(figsize=(16, 9), dpi=100)
    for i, ((e, a), ms) in enumerate(views):
        draw(fig.add_subplot(2, 2, i + 1, projection="3d"), ms, e, a)
    fig.tight_layout(); fig.savefig(stand.OUT / f"preview_{name}.png"); plt.close(fig)
print("watertight:", part.is_watertight, "bodies:", len(part.split()))
