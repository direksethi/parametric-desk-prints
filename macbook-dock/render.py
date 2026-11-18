"""Render shaded previews of the STL files into out/*.png."""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import trimesh
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

OUT = Path(__file__).parent / "out"


def draw(ax, mesh, color, elev, azim):
    tris = mesh.vertices[mesh.faces]
    light = np.array([0.4, -0.6, 0.8]) / np.linalg.norm([0.4, -0.6, 0.8])
    shade = 0.45 + 0.55 * np.clip(mesh.face_normals @ light, 0, 1)
    base = np.array(matplotlib.colors.to_rgb(color))
    pc = Poly3DCollection(tris, facecolors=np.outer(shade, base), linewidths=0)
    ax.add_collection3d(pc)
    lo, hi = mesh.bounds
    c, r = (lo + hi) / 2, (hi - lo).max() / 2
    ax.set_xlim(c[0] - r, c[0] + r); ax.set_ylim(c[1] - r, c[1] + r); ax.set_zlim(c[2] - r, c[2] + r)
    ax.set_box_aspect((1, 1, 1)); ax.view_init(elev, azim); ax.set_axis_off()


def render(names, out, views=((25, -60), (25, 120)), extra=None):
    fig = plt.figure(figsize=(6 * len(views), 6), dpi=110)
    for i, (e, a) in enumerate(views):
        ax = fig.add_subplot(1, len(views), i + 1, projection="3d")
        meshes = [trimesh.load(OUT / f"{n}.stl") for n in names]
        if extra is not None:
            meshes.append(extra)
        allm = trimesh.util.concatenate(meshes)
        draw(ax, allm, "#8fa3b8", e, a)
    fig.tight_layout(); fig.savefig(OUT / out); plt.close(fig)


if __name__ == "__main__":
    # ghost laptop standing in the channel, for the assembly view
    import dock

    lap = trimesh.creation.box(extents=(dock.MAC_D, dock.MAC_T, 140))
    lap.apply_translation((dock.CLR_D / 2 + dock.MAC_D / 2, 0, dock.PED_H + dock.FLOOR + 70))
    render(["assembly_preview"], "assembly.png", views=((22, -55), (20, 125)))
    render(["1_cradle"], "cradle.png", views=((55, -60), (30, 120)))
    render(["3_plug_carrier"], "carrier.png", views=((40, -60), (-40, -60)))
    render(["0_fit_test_cradle"], "fit_test.png", views=((60, -70),))
