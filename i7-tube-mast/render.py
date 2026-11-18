"""Shaded preview of the mast: out/preview.png. Run after tube_mast.py."""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import trimesh
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

OUT = Path(__file__).parent / "out"
m = trimesh.load_mesh(OUT / "i7_tube_mast.stl")
fig = plt.figure(figsize=(12, 5))
for i, (e, a) in enumerate([(25, -60), (10, 20)]):
    ax = fig.add_subplot(1, 2, i + 1, projection="3d")
    shade = 0.35 + 0.65 * np.clip(m.face_normals @ np.array([0.4, -0.5, 0.8]), 0, 1)
    ax.add_collection3d(Poly3DCollection(m.triangles, facecolors=plt.cm.Greys(1 - shade * 0.8), edgecolor="none"))
    ax.set_xlim(0, 240); ax.set_ylim(-60, 60); ax.set_zlim(-50, 70); ax.set_box_aspect((240, 120, 120))
    ax.view_init(e, a); ax.axis("off")
plt.tight_layout(); plt.savefig(OUT / "preview.png", dpi=110)
