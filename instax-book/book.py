"""Fold-out photo book, vertical: a three-piece hard cover (back, spine, front) and an
accordion of pages that folds into it. Two sizes, picked with BOOK=instax (default) or
BOOK=mini:

  instax  Instax Mini photos (54 x 86), 6 pages. Too long to print in one piece, so the
          pages print in hinged pairs and join with 1.75 mm filament pins.
  mini    Watch-sized (closed about 42 x 48 x 20 mm), photos cut to 30 x 38, 4 pages.
          Prints as one piece, every hinge assembled: nothing to put together or lose.

The idea of a fold-out accordion book in a hard cover is inspired by AF Inventions'
Book Hub; the geometry here is an independent design. Each page is a tray: the
photo presses in from the front past small nubs, and slots in the back let you push it
out again. Nothing slides, so nothing sticks or falls out.

Page to page: a double-pivot hinge. A short link turns 90 degrees on each page's pin, so
every joint folds a full 180 degrees either way and the pages stack flat (zigzag).

Filament pins are locked: the hole is closed at the far end, so the pin stops there, and
the first 3 mm of the entry is a press fit, so it cannot work back out. The part it turns
in has a loose hole. Every hole that lies on its side is a teardrop, so its top prints
clean instead of sagging into the pin.

Frame for every flat part: X across, Y along the chain, Z up from the bed (inner face up).
Writes out/<book>/*.stl for plate.py.
"""
import os
from pathlib import Path
import numpy as np
import manifold3d
from manifold3d import Manifold

BOOK = os.environ.get("BOOK", "instax")
assert BOOK in ("instax", "mini"), BOOK
MINI = BOOK == "mini"
HERE = Path(__file__).parent
OUT = HERE / "out" / BOOK
SEG = 64
ADD = manifold3d.OpType.Add

N_PAGES = 4 if MINI else 6  # even, so page N faces the front cover
PHOTO = (30.0, 38.0) if MINI else (54.0, 86.0)   # portrait
FILM = 0.5 if MINI else 1.0  # photo thickness allowance under the nubs (Instax film is about 0.9)
T = 3.0 if MINI else 3.8     # panel thickness (pages and covers)
GAP = 0.4                   # gap between stacked pages
P = T + GAP                 # link length = stack pitch
R = T / 2                   # knuckle radius, axis on the mid-plane
CR = 0.35                   # radial clearance around turning parts
CA = 0.35                   # axial clearance between knuckles
PIN_R = 0.6 if MINI else 0.85    # printed-in-place pin
PIN_FLAT = 0.4 if MINI else 0.55  # pin is flat this far below the axis: a short bridge, not a sagging arc
BORE_R = PIN_R + 0.35       # bore around a printed pin
BORE_DROP = 0.2 if MINI else 0.3  # bore reaches lower still, so a drooped pin cannot fuse
FIL_LOOSE = 1.1             # 1.75 mm filament turns in this hole
FIL_SNUG = 1.0              # the pin's own part: snug (sideways holes print about 0.1 small)
FIL_GRIP = 0.88             # entry press fit, GRIP_L long
GRIP_L = 3.0
BLIND = 1.0                 # wall left at the closed end of a filament hole

BASE = 1.0 if MINI else 1.2  # tray floor
POCKET = (PHOTO[0] + 0.5, PHOTO[1] + 0.5)
RIM = 1.8 if MINI else 2.4
END = 4.0 if MINI else 5.0   # solid band at each hinge end
PAGE_W = POCKET[0] + 2 * RIM
PAGE_L = POCKET[1] + 2 * END
NUB = 0.5 if MINI else 0.6   # how far each nub reaches over the photo
NUB_Z = BASE + FILM + 0.1    # underside of the nubs
NUB_YS = (-12.0, 0.0, 12.0) if MINI else (-30.0, 0.0, 30.0)
NUB_L = 5.0 if MINI else 6.0
SLOTS = ((-7.0, 7.0), 3.0, 6.0) if MINI else ((-15.0, 0.0, 15.0), 5.0, 10.0)  # x, width, end margin
LINKS = (-8.0, 8.0) if MINI else (-20.0, 0.0, 20.0)   # link centres across the page
LINK_W = 6.0

COVER_OVER = 1.5 if MINI else 2.5   # cover overhang past the pages at the top and the open side
SPINE_SIDE = T + 0.5        # pages start this far from the spine edge of a cover
COVER_W = SPINE_SIDE + PAGE_W + COVER_OVER
COVER_L = PAGE_L + COVER_OVER
SPINE_AXES = N_PAGES * P + T + GAP   # axis to axis: back cover, the stack, gap under the front
SPINE_L = SPINE_AXES + 2 * R
SPINE_KNUCKLES = 5          # alternating knuckles along each cover hinge; covers own the even ones


def box(x0, x1, y0, y1, z0, z1):
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def cyl_x(x0, x1, r, y, z):
    return Manifold.cylinder(x1 - x0, r, r, SEG).rotate([0, 90, 0]).translate([x0, y, z])


def union(parts):
    return Manifold.batch_boolean(list(parts), ADD)


def frame(u, n, p):
    """Canonical hinge space (X along the axis, +Y outward, axis through the origin at
    z = R) onto the part: X -> u, Y -> n, origin -> p."""
    return np.array([[u[0], n[0], 0, p[0]], [u[1], n[1], 0, p[1]], [0, 0, 1, 0]], float)


def inverse(m):
    return np.linalg.inv(np.vstack([m, [0, 0, 0, 1]]))[:3]


def flip(ranges):
    return [(-b, -a) for a, b in ranges]


def tear(a, b, r, y):
    """Hole along X at (y, R), pointed upward so its roof prints without sagging."""
    tip = cyl_x(a, b, 0.05, y, R + r * 1.41)
    return (cyl_x(a, b, r, y, R) + tip).hull() - box(a - 1, b + 1, y - 2, y + 2, R + r * 1.2, R + 3)


def drop(a, b, y):
    """Bore around a printed pin, reaching down so a drooped pin cannot fuse."""
    return (cyl_x(a, b, BORE_R, y, R) + cyl_x(a, b, BORE_R, y, R - BORE_DROP)).hull()


def edge(part, m, span, notches=(), kind=None):
    """Make one end of a panel a hinge end. In canonical space the axis runs along X at
    y = 0, z = R; the panel lies at y <= R and spans `span` along X. The end is rounded
    about the axis; `notches` clear room where a link or the other part's knuckles turn.
    kind: 'pin' adds a printed pin across the notches, 'bore' takes another part's printed
    pin, 'fixed' holds a filament pin (entry at span start, closed at the end), 'loose'
    lets a filament pin turn."""
    s0, s1 = span
    local = part.transform(inverse(m))
    local -= box(s0 - 1, s1 + 1, 0, R + 1, -1, T + 1) - cyl_x(s0 - 2, s1 + 2, R, 0, R)
    for a, b in notches:
        # square, not round: a link standing upright runs straight down past the face
        local -= box(a - CA, b + CA, -(R + CR), R + 2, -1, T + 1)
    if kind == "pin":
        local += cyl_x(s0 + 0.5, s1 - 0.5, PIN_R, 0, R) ^ box(s0, s1, -2, 2, R - PIN_FLAT, T)
    elif kind == "bore":
        local -= drop(s0 - 2, s1 + 2, 0)
    elif kind == "fixed":
        local -= tear(s0 - 2, s0 + GRIP_L, FIL_GRIP, 0) + tear(s0 + GRIP_L, s1 - BLIND, FIL_SNUG, 0)
    elif kind == "loose":
        local -= tear(s0 - 2, s1 + 2, FIL_LOOSE, 0)
    return local.transform(m)


def links(m, ranges, kind_a, kind_b):
    """Link segments in canonical space (axis A at y = 0, axis B at y = P), placed by m.
    Each end is 'pin' (a page's printed pin turns in it) or 'loose' (a filament pin)."""
    segs = []
    for a, b in ranges:
        body = (cyl_x(a, b, R, 0, R) + cyl_x(a, b, R, P, R)).hull()
        for y, kind in ((0, kind_a), (P, kind_b)):
            body -= drop(a - 1, b + 1, y) if kind == "pin" else tear(a - 1, b + 1, FIL_LOOSE, y)
        segs.append(body)
    return union(segs).transform(m)


def link_ranges(centre=0.0):
    return [(centre + c - LINK_W / 2, centre + c + LINK_W / 2) for c in LINKS]


def tray(part, cx, cy, slots=True):
    """Photo pocket centred at (cx, cy): floor, three nubs per long side, push-out slots."""
    px, py = POCKET[0] / 2, POCKET[1] / 2
    cut = box(cx - px, cx + px, cy - py, cy + py, BASE, T + 1)
    if slots:
        xs, w, margin = SLOTS
        for sx in xs:
            cut += box(cx + sx - w / 2, cx + sx + w / 2, cy - py + margin, cy + py - margin, -1, BASE + 0.1)
    nubs = []
    for side in (-1, 1):
        wall = cx + side * px
        for y in NUB_YS:
            lo, hi = sorted((wall, wall - side * NUB))
            under = box(lo, hi, cy + y - NUB_L / 2, cy + y + NUB_L / 2, NUB_Z, NUB_Z + 0.6)
            lo2, hi2 = sorted((wall, wall - side * 0.01))
            ramp = box(lo2, hi2, cy + y - NUB_L / 2, cy + y + NUB_L / 2, NUB_Z, NUB_Z + 0.6 + NUB)
            nubs.append((under + ramp).hull())   # flat underside holds, 45 degree top lets it in
    return part - cut + union(nubs)


SPAN = (-PAGE_W / 2, PAGE_W / 2)


def end_up(part, y_end, kind, notches):
    return edge(part, frame((1, 0), (0, 1), (0, y_end - R)), SPAN, notches, kind)


def end_down(part, y_end, kind, notches):
    return edge(part, frame((-1, 0), (0, -1), (0, y_end + R)), flip([SPAN])[0], flip(notches), kind)


def page(y0):
    return tray(box(-PAGE_W / 2, PAGE_W / 2, y0, y0 + PAGE_L, 0, T), 0, y0 + PAGE_L / 2)


def chain(n, fil_in, link_out):
    """n pages hinged together, printed assembled: page k starts at y = k (PAGE_L + GAP).
    fil_in: page 1's bottom end takes a filament pin (else a printed pin, for a link that
    prints with it). link_out: the last page's top end carries a link with a filament hole
    for the next chain."""
    lr = link_ranges()
    pages, segs = [], []
    for k in range(n):
        y0 = k * (PAGE_L + GAP)
        p = end_down(page(y0), y0, "fixed" if k == 0 and fil_in else "pin", lr)
        if k < n - 1 or link_out:
            p = end_up(p, y0 + PAGE_L, "pin", lr)
            last = k == n - 1
            segs.append(links(frame((1, 0), (0, 1), (0, y0 + PAGE_L - R)), lr, "pin", "loose" if last else "pin"))
        pages.append(p)
    return {"pages": pages, "links": union(segs) if segs else None}


def cover_ranges(own):
    w = COVER_L / SPINE_KNUCKLES
    return [(i * w, (i + 1) * w) for i in range(SPINE_KNUCKLES) if (i % 2 == 0) == own]


def cover(back, kind, link_kind=None):
    """Cover, flat, inner face up: x from the spine edge (0) to COVER_W, y from the edge
    the pages hang from (0) to COVER_L. The front is printed mirrored in y so that it
    lands on the back when the book closes. kind: the spine hinge ('fixed' or 'bore');
    link_kind: the far end of the back cover's page links ('loose' or 'pin')."""
    c = tray(box(0, COVER_W, 0, COVER_L, 0, T), SPINE_SIDE + PAGE_W / 2, PAGE_L / 2, slots=False)
    spine_edge = lambda c: edge(c, frame((0, 1), (-1, 0), (R, 0)), (0, COVER_L), cover_ranges(False), kind)
    if not back:
        return {"cover": spine_edge(c).mirror([0, 1, 0]).translate([0, COVER_L, 0])}
    lr = link_ranges(SPINE_SIDE + PAGE_W / 2)
    m = frame((-1, 0), (0, -1), (0, R))
    # the page hinge's pin crosses the corner, so the spine hinge's hole is cut after it
    c = spine_edge(edge(c, m, (-COVER_W, 0), flip(lr), "pin"))
    return {"cover": c, "links": links(m, flip(lr), "pin", link_kind)}


def spine(kind):
    """Spine, flat, inner face up: hinge axes along Y at x = R and x = R + SPINE_AXES."""
    s = box(0, SPINE_L, 0, COVER_L, 0, T)
    s = edge(s, frame((0, 1), (-1, 0), (R, 0)), (0, COVER_L), cover_ranges(True), kind)
    s = edge(s, frame((0, -1), (1, 0), (R + SPINE_AXES, 0)), (-COVER_L, 0), flip(cover_ranges(True)), kind)
    return s


def mini_book():
    """The whole mini book flat and assembled, inner faces up: back cover at the origin,
    spine and front to its left (-x), pages hanging below it (-y)."""
    back = cover(True, "bore", "pin")
    sp = spine("pin").translate([-SPINE_AXES, 0, 0])
    # front mirrored across the spine, its axis on the spine's second axis (x = R - SPINE_AXES)
    front = cover(False, "bore")["cover"].mirror([1, 0, 0]).translate([2 * R - SPINE_AXES, 0, 0])
    ch = chain(N_PAGES, fil_in=False, link_out=False)
    # page 1's bottom axis (local y = R) onto the back cover link's far axis (y = R - P),
    # turned 180 degrees so the chain runs down the plate
    cx = SPINE_SIDE + PAGE_W / 2
    place = lambda m: m.rotate([0, 0, 180]).translate([cx, 2 * R - P, 0])
    pages = [place(p) for p in ch["pages"]]
    return {"back": back["cover"], "back_links": back["links"], "spine": sp, "front": front,
            "pages": pages, "links": place(ch["links"])}


def instax_parts():
    pr, last = chain(2, True, True), chain(2, True, False)
    back = cover(True, "fixed", "loose")
    return {"pages_1_2": union(pr["pages"] + [pr["links"]]),
            "pages_3_4": union(pr["pages"] + [pr["links"]]),
            "pages_5_6": union(last["pages"] + [last["links"]]),
            "back_cover": back["cover"] + back["links"],
            "front_cover": cover(False, "fixed")["cover"],
            "spine": spine("loose")}


def export(m, name):
    import trimesh
    mesh = m.to_mesh()
    tm = trimesh.Trimesh(mesh.vert_properties[:, :3], mesh.tri_verts, process=True)
    tm.export(OUT / f"{name}.stl")
    return tm


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    if MINI:
        b = mini_book()
        parts = {"mini_book": union([b["back"], b["back_links"], b["spine"], b["front"], *b["pages"], b["links"]])}
    else:
        parts = instax_parts()
    for name, m in parts.items():
        tm = export(m, name)
        print(f"{name:12s} {np.round(tm.extents, 1)}  bodies {len(m.decompose())}")
    print(f"page {PAGE_W:.1f} x {PAGE_L:.1f} x {T}; cover {COVER_W:.1f} x {COVER_L:.1f}; spine {SPINE_L:.1f}; "
          f"closed about {COVER_W + T:.0f} x {COVER_L:.0f} x {SPINE_AXES + T:.0f} mm")


if __name__ == "__main__":
    main()
