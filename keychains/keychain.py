"""Two-colour name keychains: a base with a key-ring hole in one colour, raised
lettering and an icon on top in a second colour. Writes one STL per part to out/,
a top-view preview and out/keychains.json for plate.py.

    python keychain.py Alex Sam:dog "Robin:cavapoo"
    python plate.py

Each argument is NAME or NAME:ICON. ICON is heart (default), dog, cavapoo, or the
hex codepoint of any glyph in the icon font (f005 is a star in Font Awesome).
--font and --icon-font take any TrueType or OpenType font. All sizes are in
millimetres.
"""
import argparse
import json
import re
from pathlib import Path

import manifold3d as m3d
import matplotlib
import numpy as np
from fontTools.pens.basePen import BasePen
from fontTools.ttLib import TTFont
from shapely import affinity, make_valid
from shapely.geometry import LineString, Point, Polygon
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = Path(__file__).parent
OUT = HERE / "out"
TEXT_FONT = HERE / "fonts/Fredoka-Medium.ttf"  # heavier weights pinch the e shut
ICON_FONT = HERE / "fonts/fa-solid-900.ttf"
HEART, DOG = 0xF004, 0xF6D3
CAVAPOO = "cavapoo"  # drawn below, not a font glyph
ICONS = {"heart": HEART, "dog": DOG, "cavapoo": CAVAPOO}

CAP = 12.0          # height of a capital letter
ICON_H = {HEART: 11.0, DOG: 13.0, CAVAPOO: 14.0}  # icon height, centred on the capitals
ICON_H_DEFAULT = 11.0  # any other glyph
ICON_GAP = 2.2      # space between the name and the icon
BORDER = 2.8        # base rim around the lettering
BASE_T = 2.0        # base thickness
TEXT_T = 0.6        # lettering height above the base (3 layers at 0.2)
TAB_R = 5.6         # outer radius of the ring tab
HOLE_R = 2.25       # 4.5 mm hole for a split ring or keychain loop
TAB_OVERLAP = 3.0   # how far the tab centre sits inside the base outline
FILLET = 2.0        # rounds the joint between tab and base
SMOOTH = 12.0       # bridges the dips between letters so the outline stays smooth
RING_D = 25.0       # loose loop: outer diameter
RING_W = 1.6        # loop wire width (4 lines) and height (8 layers)
RING_GAP = 1.0      # split in the loop; twist the ends apart to thread it through


class FlatPen(BasePen):
    """Collects glyph outlines as flattened rings."""

    def __init__(self, glyphset, steps=12):
        super().__init__(glyphset)
        self.rings, self.ring, self.steps = [], [], steps

    def _moveTo(self, p):
        self.ring = [p]

    def _lineTo(self, p):
        self.ring.append(p)

    def _curveToOne(self, p1, p2, p3):
        p0 = self.ring[-1]
        for t in np.linspace(0, 1, self.steps + 1)[1:]:
            u = 1 - t
            self.ring.append(tuple(u**3 * np.array(p0) + 3 * u * u * t * np.array(p1)
                                   + 3 * u * t * t * np.array(p2) + t**3 * np.array(p3)))

    def _qCurveToOne(self, p1, p2):
        p0 = self.ring[-1]
        for t in np.linspace(0, 1, self.steps + 1)[1:]:
            u = 1 - t
            self.ring.append(tuple(u * u * np.array(p0) + 2 * u * t * np.array(p1) + t * t * np.array(p2)))

    def _closePath(self):
        if len(self.ring) > 2:
            self.rings.append(self.ring)
        self.ring = []

    _endPath = _closePath


def fill(rings):
    """Rings to a shape by winding. A glyph's largest ring is a solid and sets the
    direction: rings drawn the same way are solids, the rest are counters. Fonts
    disagree on that direction, and variable fonts overlap their contours, so
    even-odd would cut holes where two strokes meet."""
    def signed(r):
        return 0.5 * sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(r, r[1:] + r[:1]))
    areas = [signed(r) for r in rings]
    outer = np.sign(max(areas, key=abs))
    solid = [make_valid(Polygon(r)) for r, a in zip(rings, areas) if np.sign(a) == outer]
    holes = [make_valid(Polygon(r)) for r, a in zip(rings, areas) if np.sign(a) != outer]
    shape = unary_union(solid).difference(unary_union(holes))
    return unary_union([g for g in getattr(shape, "geoms", [shape]) if g.geom_type == "Polygon"])


def glyphs(font_path, codepoints):
    """Lay out codepoints on a baseline (font units, no kerning)."""
    font = TTFont(font_path)
    cmap, gs, hmtx = font.getBestCmap(), font.getGlyphSet(), font["hmtx"]
    x, parts = 0, []
    for cp in codepoints:
        name = cmap[cp]
        pen = FlatPen(gs)
        gs[name].draw(pen)
        if pen.rings:
            parts.append(affinity.translate(fill(pen.rings), x, 0))
        x += hmtx[name][0]
    return unary_union(parts), font


def text_shape(text):
    shape, font = glyphs(TEXT_FONT, [ord(c) for c in text])
    cap_units = font["OS/2"].sCapHeight
    s = CAP / cap_units
    return affinity.scale(shape, s, s, origin=(0, 0))


def cavapoo():
    """Front view of a cavapoo head: round teddy-bear face with a curly topknot
    and cheeks, long curly ears hanging beside it, eyes and nose cut through to
    the base. Units are arbitrary; icon_shape scales it."""
    def puffs(points, r):
        return unary_union([Point(x, y).buffer(r, quad_segs=16) for x, y in points])
    face = Point(0, 0).buffer(4.0, quad_segs=32)
    top = puffs([(4.0 * np.cos(a), 4.0 * np.sin(a)) for a in np.radians(np.arange(35, 150, 22))], 1.3)
    cheeks = puffs([(4.0 * np.cos(a), 4.0 * np.sin(a)) for a in np.radians(np.arange(215, 330, 25))], 1.1)
    head = unary_union([face, top, cheeks])
    ear = unary_union([puffs([(5.0, 1.6), (5.5, 0.2), (5.2, -1.2), (5.6, -2.6), (5.2, -3.9)], 1.4),
                       LineString([(5.1, 1.4), (5.3, -3.9)]).buffer(1.5)])
    ears = unary_union([ear, affinity.scale(ear, -1, 1, origin=(0, 0))]).difference(head.buffer(0.7))
    eyes = puffs([(-1.55, 0.6), (1.55, 0.6)], 0.68)
    nose = affinity.scale(Point(0, -1.25).buffer(1.0, quad_segs=16), 1.0, 0.72)
    return unary_union([head.difference(unary_union([eyes, nose])), ears])


def icon_shape(icon, left):
    shape = cavapoo() if icon == CAVAPOO else glyphs(ICON_FONT, [icon])[0]
    x0, y0, x1, y1 = shape.bounds
    height = ICON_H.get(icon, ICON_H_DEFAULT)
    s = height / (y1 - y0)
    shape = affinity.scale(shape, s, s, origin=(x0, y0))
    return affinity.translate(shape, left - x0, CAP / 2 - height / 2 - y0)


def ring():
    """Flat split loop, centred on the origin."""
    band = Point(0, 0).buffer(RING_D / 2, quad_segs=64).difference(Point(0, 0).buffer(RING_D / 2 - RING_W, quad_segs=64))
    return band.difference(Polygon([(0, -RING_GAP / 2), (RING_D, -RING_GAP / 2), (RING_D, RING_GAP / 2), (0, RING_GAP / 2)]))


def keychain(text, icon):
    letters = text_shape(text)
    white = unary_union([letters, icon_shape(icon, letters.bounds[2] + ICON_GAP)])
    # drop pinholes where glyph contours meet (the vertex of the M)
    white = unary_union([Polygon(g.exterior, [r for r in g.interiors if Polygon(r).area > 1.0])
                         for g in getattr(white, "geoms", [white])])
    # outline around the lettering with every counter (the inside of o, a, e) filled
    outline = white.buffer(BORDER + SMOOTH, quad_segs=24).buffer(-SMOOTH, quad_segs=24)
    outline = Polygon(outline.exterior)
    x0, y0, x1, y1 = outline.bounds
    tab = Point(x0 - TAB_R + TAB_OVERLAP, (y0 + y1) / 2).buffer(TAB_R, quad_segs=32)
    black = unary_union([outline, tab]).buffer(FILLET, quad_segs=24).buffer(-FILLET, quad_segs=24)
    black = black.difference(Point(tab.centroid.x, tab.centroid.y).buffer(HOLE_R, quad_segs=32))
    # centre on the origin so the plate script can place each one
    cx, cy = (black.bounds[0] + black.bounds[2]) / 2, (black.bounds[1] + black.bounds[3]) / 2
    return affinity.translate(black, -cx, -cy), affinity.translate(white, -cx, -cy)


def extrude(shape, z0, height):
    contours = []
    for poly in getattr(shape, "geoms", [shape]):
        poly = orient(poly, 1.0)
        contours.append(np.array(poly.exterior.coords[:-1]))
        contours.extend(np.array(r.coords[:-1]) for r in poly.interiors)
    cs = m3d.CrossSection(contours, m3d.FillRule.EvenOdd)
    solid = m3d.Manifold.extrude(cs, height).translate((0, 0, z0))
    mesh = solid.to_mesh()
    return np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts)


def write_stl(path, verts, faces):
    tris = verts[faces]
    normals = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    normals /= np.linalg.norm(normals, axis=1, keepdims=True) + 1e-12
    data = np.zeros(len(faces), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    data["n"], data["v"] = normals, tris
    with open(path, "wb") as f:
        f.write(b"\0" * 80 + np.uint32(len(faces)).tobytes() + data.tobytes())


def draw(ax, shape, colour, edge):
    for poly in getattr(shape, "geoms", [shape]):
        ax.fill(*poly.exterior.xy, color=colour, ec=edge, lw=0.6)
        for r in poly.interiors:
            ax.fill(*r.xy, color="#d9d9d9" if colour == "#111111" else "#111111", lw=0)


def parse(spec):
    """NAME or NAME:ICON to (slug, text, icon)."""
    text, _, icon = spec.partition(":")
    slug = re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")
    assert text.strip() and slug, f"cannot make a file name from {spec!r}"
    icon = icon.strip().lower() or "heart"
    return slug, text.strip(), ICONS[icon] if icon in ICONS else int(icon, 16)


def main():
    global TEXT_FONT, ICON_FONT
    ap = argparse.ArgumentParser(description="Two-colour name keychains.")
    ap.add_argument("names", nargs="+", metavar="NAME[:ICON]",
                    help="text for one keychain, optionally with heart, dog, cavapoo or a hex codepoint")
    ap.add_argument("--font", type=Path, default=TEXT_FONT, help="lettering font (default: bundled Fredoka Medium)")
    ap.add_argument("--icon-font", type=Path, default=ICON_FONT,
                    help="icon font (default: bundled Font Awesome Free Solid)")
    args = ap.parse_args()
    TEXT_FONT, ICON_FONT = args.font, args.icon_font
    keychains = [parse(spec) for spec in args.names]
    assert len({slug for slug, _, _ in keychains}) == len(keychains), "two names give the same file name"

    OUT.mkdir(exist_ok=True)
    for old in OUT.glob("*.stl"):
        old.unlink()
    fig, axes = plt.subplots(len(keychains), 1, figsize=(7, 2.6 * len(keychains)), squeeze=False)
    widest = 0.0
    for ax, (slug, text, icon) in zip(axes[:, 0], keychains):
        black, white = keychain(text, icon)
        assert black.is_valid and white.is_valid and black.geom_type == "Polygon", slug
        assert black.contains(white.buffer(1.5)), f"{slug}: lettering too close to the edge"
        write_stl(OUT / f"{slug}_base.stl", *extrude(black, 0, BASE_T))
        write_stl(OUT / f"{slug}_text.stl", *extrude(white, BASE_T, TEXT_T))
        x0, y0, x1, y1 = black.bounds
        print(f"{slug}: {x1 - x0:.1f} x {y1 - y0:.1f} x {BASE_T + TEXT_T:.1f} mm")
        ax.set_facecolor("#d9d9d9")
        draw(ax, black, "#111111", "#111111")
        draw(ax, white, "#ffffff", "#ffffff")
        ax.set_aspect("equal")
        ax.set_title(f"{text}: {x1 - x0:.0f} x {y1 - y0:.0f} mm", fontsize=10)
        widest = max(widest, x1 - x0)
        ax.set_ylim(-14, 14)
        ax.tick_params(labelsize=7)
    for ax in axes[:, 0]:
        ax.set_xlim(-max(40, widest / 2 + 4), max(40, widest / 2 + 4))
    write_stl(OUT / "ring.stl", *extrude(ring(), 0, RING_W))
    print(f"ring: {RING_D:.0f} mm across, {RING_W} mm wire, {RING_GAP} mm split")
    fig.tight_layout()
    fig.savefig(OUT / "preview.png", dpi=160)
    (OUT / "keychains.json").write_text(json.dumps([{"slug": s, "text": t} for s, t, _ in keychains], indent=1))


if __name__ == "__main__":
    main()
