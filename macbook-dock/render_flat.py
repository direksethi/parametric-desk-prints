"""Shaded previews of the flat dock with a ghost laptop, into out_flat/*.png."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import trimesh
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

import dock_flat as d

OUT = d.OUT
LIGHT = np.array([0.3, -0.5, 0.8]) / np.linalg.norm([0.3, -0.5, 0.8])


def add(ax, mesh, color, alpha=1.0):
    shade = 0.45 + 0.55 * np.clip(mesh.face_normals @ LIGHT, 0, 1)
    rgb = np.outer(shade, matplotlib.colors.to_rgb(color))
    ax.add_collection3d(Poly3DCollection(mesh.vertices[mesh.faces], facecolors=rgb, alpha=alpha, linewidths=0))


def frame(ax, lo, hi, elev, azim):
    c, r = (lo + hi) / 2, (hi - lo).max() / 2
    ax.set_xlim(c[0] - r, c[0] + r); ax.set_ylim(c[1] - r, c[1] + r); ax.set_zlim(c[2] - r, c[2] + r)
    ax.set_box_aspect((1, 1, 1)); ax.view_init(elev, azim); ax.set_axis_off()


def plugs():
    out = []
    for y, w in zip(d.PORTS_Y, d.PLUG_WS):
        h = trimesh.creation.box(extents=(d.PLUG_L, w, d.PLUG_T))
        h.apply_translation((d.FACE_X - d.PLUG_L / 2, y, d.ZP))
        tip = trimesh.creation.box(extents=(6.6, 8.3, 2.5))
        tip.apply_translation((d.FACE_X + 3.3, y, d.ZP))
        out += [h, tip]
    return trimesh.util.concatenate(out)


def main():
    dock = trimesh.load(OUT / "assembly_preview.stl")
    lap = trimesh.creation.box(extents=(d.MAC_W, d.MAC_D, d.MAC_T))
    lap.apply_translation((d.MAC_W / 2 + 0.2, d.MAC_D / 2, d.MAC_T / 2 + d.FLOOR))
    fig = plt.figure(figsize=(16, 11), dpi=110)
    views = [((28, -120), True, None), ((35, -60), False, None), ((60, -150), False, (-50, 75, 120, 230)), ((10, 180), False, (-50, 75, 130, 210))]
    for i, ((e, a), with_lap, crop) in enumerate(views):
        ax = fig.add_subplot(2, 2, i + 1, projection="3d")
        add(ax, dock, "#3a3f47")
        add(ax, plugs(), "#c8ccd2")
        if with_lap:
            add(ax, lap, "#9aa4b0", alpha=0.35)
            lo, hi = np.array([-50, -10, 0]), np.array([320, 230, 20])
        elif crop:
            lo, hi = np.array([crop[0], crop[2], 0]), np.array([crop[1], crop[3], 20])
        else:
            lo, hi = dock.bounds
        frame(ax, lo, hi, e, a)
    fig.tight_layout(); fig.savefig(OUT / "views.png"); plt.close(fig)

    # sections through the rear plug (XZ) and across both plugs (YZ at X=-8)
    fig, axs = plt.subplots(2, 1, figsize=(12, 8), dpi=110)
    for ax, (origin, normal, keep, title) in zip(axs, [
        ((0, d.PORTS_Y[0], 0), (0, 1, 0), (0, 2), "XZ section through rear plug"),
        ((-8, 0, 0), (1, 0, 0), (1, 2), "YZ section at X=-8 (plug housings)"),
    ]):
        for m, col in ((dock, "#3a3f47"), (plugs(), "#c0392b"), (lap, "#2e86de")):
            segs = trimesh.intersections.mesh_plane(m, plane_normal=normal, plane_origin=origin)
            for seg in segs:
                ax.plot(seg[:, keep[0]], seg[:, keep[1]], color=col, lw=1)
        ax.set_aspect("equal"); ax.set_title(title); ax.grid(alpha=0.3)
    axs[0].set_xlim(-50, 80); axs[1].set_xlim(d.C_Y0 - 30, d.MAC_D + 10)
    fig.tight_layout(); fig.savefig(OUT / "sections.png"); plt.close(fig)


if __name__ == "__main__":
    main()
