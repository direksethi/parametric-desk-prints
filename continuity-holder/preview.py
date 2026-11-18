"""Side view on a monitor with a cased phone in the pocket, plus a 3D view: out/preview.png."""
import runpy, math, matplotlib
from pathlib import Path
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from shapely.geometry import Polygon, box
HERE = Path(__file__).parent
g = runpy.run_path(str(HERE / "holder_v2.py"))
u, n, slab = g["u"], g["n"], g["slab"]
fig, (a, b) = plt.subplots(1, 2, figsize=(13, 6))
for geom, c in ((g["tray"], "#333"), (g["hook"], "#333")):
    a.fill(*geom.exterior.xy, color=c)
a.fill(*box(0, -60, g["MONITOR_GAP"], 0).exterior.xy, color="#bcd", label="monitor top (25 mm)")
W, P = g["WALL"], g["POCKET_W"]
phone = slab(g["POCKET_D"] - 81, g["POCKET_D"], W + (P - 12.5) / 2, W + (P + 12.5) / 2)
a.plot(*phone.exterior.xy, "r-", label="17 Pro Max in a 12.5 mm case")
a.set_aspect("equal"); a.grid(True, alpha=.3); a.legend(loc="lower left"); a.set_title("Side view (profile)")
import trimesh
m = trimesh.load(g["OUT"] / "continuity-holder-v2.stl")
ax = fig.add_subplot(1, 2, 2, projection="3d"); b.remove()
import numpy as np; V = np.array(m.vertices); ax.plot_trisurf(V[:, 0], V[:, 1], V[:, 2], triangles=np.array(m.faces), color="#555", edgecolor="none", shade=True)
ax.set_box_aspect(np.array(m.extents, dtype=float)); ax.view_init(25, -60); ax.set_title("As printed (upside down)")
fig.tight_layout(); fig.savefig(g["OUT"] / "preview.png", dpi=90)
