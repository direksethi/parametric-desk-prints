"""Shaded preview: out/preview.png. One piece as printed, the plate on its rods,
and a section across the rods. Run after top.py."""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import trimesh
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

import top

OUT = Path(__file__).parent / "out"
LIGHT = np.array([0.4, -0.5, 0.8])


def to_mesh(solid):
    m = solid.to_mesh()
    return trimesh.Trimesh(np.asarray(m.vert_properties)[:, :3], np.asarray(m.tri_verts))


def draw(ax, mesh, colour):
    # small triangles, so matplotlib's back-to-front sort draws the parts in the right order
    vertices, faces = trimesh.remesh.subdivide_to_size(mesh.vertices, mesh.faces, max_edge=6.0)
    mesh = trimesh.Trimesh(vertices, faces, process=False)
    shade = 0.35 + 0.65 * np.clip(mesh.face_normals @ LIGHT, 0, 1)
    ax.add_collection3d(Poly3DCollection(mesh.triangles, facecolors=colour(0.25 + shade * 0.5), edgecolor="none"))


def frame(ax, lo, hi, view, title):
    ax.set_xlim(lo[0], hi[0]); ax.set_ylim(lo[1], hi[1]); ax.set_zlim(lo[2], hi[2])
    ax.set_box_aspect(np.asarray(hi) - np.asarray(lo))
    ax.view_init(*view); ax.axis("off"); ax.set_title(title, fontsize=11)


def main():
    fig = plt.figure(figsize=(14, 4.8))

    printed = trimesh.load_mesh(OUT / "top-1.stl")
    ax = fig.add_subplot(1, 3, 1, projection="3d")
    draw(ax, printed, plt.cm.Greys)
    frame(ax, printed.bounds[0], printed.bounds[1], (32, -60), "one piece, as printed (top face down)")

    ax = fig.add_subplot(1, 3, 2, projection="3d")
    colours = [plt.cm.Greys, plt.cm.Blues]
    for n, part in enumerate(top.pieces()):
        draw(ax, to_mesh(part), colours[n % 2])
    for rod in top.rods(top.ROD_D):
        draw(ax, to_mesh(rod), plt.cm.copper)
    r = top.ROD_D / 2
    # seen from behind and above, so the rods under the plate are visible
    frame(ax, (-20, 0, -r), (top.LENGTH + 20, top.DEPTH, top.TOP), (30, -118), f"on {top.RODS} rods, {len(top.pieces())} piece(s)")

    ax = fig.add_subplot(1, 3, 3)
    for outline in top.section().to_polygons():
        ax.fill(outline[:, 0], outline[:, 1], color="#3a3a3a")
    turn = np.linspace(0, 2 * np.pi, 96)
    for y in top.rod_centres():
        ax.fill(y + r * np.cos(turn), r * np.sin(turn), color="#b98a5a")
    ax.annotate("front lip", (top.DEPTH, top.TOP - top.LIP_DROP + 4), (top.DEPTH + 6, top.TOP - top.LIP_DROP + 4), fontsize=9, va="center")
    ax.text(top.DEPTH / 2, -r - 9, f"{top.DEPTH:.1f} mm deep, rods of {top.ROD_D:g} every {top.PITCH:g}", ha="center", fontsize=9)
    ax.set_xlim(-6, top.DEPTH + 30)
    ax.set_aspect("equal"); ax.axis("off"); ax.set_title("section across the rods", fontsize=11)
    plt.tight_layout(); plt.savefig(OUT / "preview.png", dpi=110)
    print("out/preview.png")


if __name__ == "__main__":
    main()
