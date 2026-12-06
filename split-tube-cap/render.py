"""Shaded preview: out/preview.png. One half as printed, the closed cap, and a
section through the tube. Run after cap.py."""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import trimesh
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

import cap

OUT = Path(__file__).parent / "out"
LIGHT = np.array([0.4, -0.5, 0.8])


def draw(ax, mesh, colour):
    shade = 0.35 + 0.65 * np.clip(mesh.face_normals @ LIGHT, 0, 1)
    ax.add_collection3d(Poly3DCollection(mesh.triangles, facecolors=colour(0.25 + shade * 0.5), edgecolor="none"))


def main():
    one = trimesh.load_mesh(OUT / "cap-half.stl")
    other = one.copy()
    other.apply_transform(trimesh.transformations.rotation_matrix(np.pi, [0, 0, 1]))
    r, top = cap.FLANGE_D / 2 + 2, cap.FLANGE_T + cap.DEPTH

    fig = plt.figure(figsize=(13, 4.6))
    for i, (title, meshes, view) in enumerate([
        ("one half, as printed", [(one, plt.cm.Greys)], (28, -70)),
        ("closed around the pole", [(one, plt.cm.Greys), (other, plt.cm.Blues)], (28, -35)),
    ]):
        ax = fig.add_subplot(1, 3, i + 1, projection="3d")
        for mesh, colour in meshes:
            draw(ax, mesh, colour)
        ax.set_xlim(-r, r); ax.set_ylim(-r, r); ax.set_zlim(0, top); ax.set_box_aspect((2 * r, 2 * r, top))
        ax.view_init(*view); ax.axis("off"); ax.set_title(title, fontsize=11)

    # section: the profile on both sides of the axis, with the tube and the pole
    ax = fig.add_subplot(1, 3, 3)
    p = np.array(cap.profile())
    for side in (1, -1):
        ax.fill(side * p[:, 0], p[:, 1], color="#3a3a3a")
    wall = 1.6
    for side in (1, -1):
        ax.fill(side * np.array([cap.TUBE_ID / 2, cap.TUBE_ID / 2 + wall, cap.TUBE_ID / 2 + wall, cap.TUBE_ID / 2]),
                [cap.FLANGE_T, cap.FLANGE_T, top + 8, top + 8], color="#9fb4c7")
    ax.fill([-cap.POLE / 2, cap.POLE / 2, cap.POLE / 2, -cap.POLE / 2], [-6, -6, top + 8, top + 8], color="#d9d9d9")
    ax.text(0, top + 4, f"pole {cap.POLE:g}", ha="center", fontsize=9)
    ax.text(cap.TUBE_ID / 2 + wall + 1, top + 4, f"tube {cap.TUBE_ID:g} inside", fontsize=9)
    ax.set_aspect("equal"); ax.axis("off"); ax.set_title("section, flange down", fontsize=11)
    plt.tight_layout(); plt.savefig(OUT / "preview.png", dpi=110)
    print("out/preview.png")


if __name__ == "__main__":
    main()
