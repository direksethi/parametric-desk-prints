"""Cross-sections through the page hinge (YZ plane) at a link and at a knuckle:
out/instax/section.png. Instax size only (run without BOOK=mini)."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import book as B

pr = B.chain(2, True, True)
parts = {"page A": pr["pages"][0], "page B": pr["pages"][1], "links": pr["links"]}
colors = {"page A": "#d9b44a", "page B": "#7fb3d5", "links": "#c0392b"}
fig, axs = plt.subplots(2, 1, figsize=(12, 7))
for ax, x, title in ((axs[0], 0.0, "through a link (x = 0)"), (axs[1], 10.0, "through a knuckle (x = 10)")):
    for name, m in parts.items():
        cs = m.rotate([0, -90, 0]).slice(x)   # rotate so X becomes height, then slice at that height
        for poly in cs.to_polygons():
            # after rotating -90 about Y: old (y, z) -> new (y, x_new = -z?) ; map back for plotting
            ys, zs = poly[:, 1], -poly[:, 0]
            ax.fill(ys, zs, color=colors[name], alpha=0.85, lw=0.5, ec="k")
    ax.set_xlim(85, 112); ax.set_ylim(-1, 5); ax.set_aspect("equal"); ax.set_title(title); ax.grid(alpha=0.3)
axs[0].legend(handles=[plt.Rectangle((0, 0), 1, 1, color=c) for c in colors.values()], labels=list(colors), loc="upper right")
B.OUT.mkdir(parents=True, exist_ok=True)
plt.tight_layout(); plt.savefig(B.OUT / "section.png", dpi=110)
