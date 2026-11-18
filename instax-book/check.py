"""Check the book before printing: the gaps between parts that print assembled, and that
every hinge folds through its whole range without parts running into each other.
BOOK=mini checks the mini book."""
import itertools
import numpy as np
import book as B


def rot_x(m, deg, y, z):
    """Rotate about an axis along X through (y, z)."""
    return m.translate([0, -y, -z]).rotate([deg, 0, 0]).translate([0, y, z])


def rot_y(m, deg, x, z):
    return m.translate([-x, 0, -z]).rotate([0, deg, 0]).translate([x, 0, z])


def clash(a, b):
    return (a ^ b).volume()


def separate(named):
    """Every body must print free of every other: no fusing, at least 0.25 mm apart."""
    bodies = [(f"{name} {i}", b) for name, m in named.items() for i, b in enumerate(m.decompose())]
    worst = min(a.min_gap(b, 2) for (_, a), (_, b) in itertools.combinations(bodies, 2))
    total = len(B.union([m for m in named.values()]).decompose())
    print(f"print gaps: {len(bodies)} bodies, closest {worst:.2f} mm apart; printed together they stay {total} bodies")
    assert worst >= 0.25 and total == len(bodies)


def gaps():
    if B.MINI:
        b = B.mini_book()
        separate({"back": b["back"], "back links": b["back_links"], "spine": b["spine"], "front": b["front"],
                  "links": b["links"], **{f"page {k + 1}": p for k, p in enumerate(b["pages"])}})
    else:
        pr = B.chain(2, True, True)
        separate({"page A": pr["pages"][0], "page B": pr["pages"][1], "links": pr["links"]})
        back = B.cover(True, "fixed", "loose")
        separate({"back cover": back["cover"], "links": back["links"]})


def fold_pair():
    """Fold page B over page A both ways, link and page each turning 0..90 degrees."""
    pr = B.chain(2, False, False)
    (a, b), lk = pr["pages"], pr["links"]
    ya = B.PAGE_L - B.R
    worst = 0.0
    for sign in (1, -1):
        for t1 in range(0, 91, 10):
            for t2 in range(0, 91, 15):
                l1 = rot_x(lk, sign * t1, ya, B.R)
                # axis B moves with the link
                th = np.radians(sign * t1)
                by, bz = ya + B.P * np.cos(th), B.R + B.P * np.sin(th)
                b1 = rot_x(rot_x(b, sign * t1, ya, B.R), sign * t2, by, bz)
                worst = max(worst, clash(a, l1), clash(a, b1), clash(l1, b1))
    folded = rot_x(rot_x(b, 90, ya, B.R), 90, ya, B.R + B.P)
    lo, hi = folded.bounding_box()[2], folded.bounding_box()[5]
    print(f"page fold: worst overlap {worst:.3f} mm3; folded page sits at z {lo:.2f}..{hi:.2f} (pitch {B.P})")
    assert worst < 0.05 and abs(lo - B.P) < 0.05


def close_cover():
    """Close the cover over a full stack of pages: back flat, spine up 90, front over."""
    kinds = ("bore", "pin") if B.MINI else ("fixed", "loose")
    back = B.cover(True, kinds[0], kinds[1] if B.MINI else "loose")["cover"]
    # flat-open layout, as the mini prints: spine left of the back, front mirrored beyond it
    sp = B.spine(kinds[1]).translate([-B.SPINE_AXES, 0, 0])
    fr = B.cover(False, kinds[0])["cover"].mirror([1, 0, 0]).translate([2 * B.R - B.SPINE_AXES, 0, 0])
    assert clash(back, sp) < 0.05 and clash(sp, fr) < 0.05
    x0 = B.SPINE_SIDE
    stack = B.union([B.box(x0, x0 + B.PAGE_W, 0, B.PAGE_L, B.T + B.GAP + k * B.P, B.T + B.GAP + k * B.P + B.T)
                     for k in range(B.N_PAGES)])
    worst = 0.0
    for t in range(0, 91, 10):
        s1 = rot_y(sp, t, B.R, B.R)                     # spine turns up about the back's axis
        ax = B.R - B.SPINE_AXES * np.cos(np.radians(t))
        az = B.R + B.SPINE_AXES * np.sin(np.radians(t))
        f1 = rot_y(rot_y(fr, t, B.R, B.R), t, ax, az)   # front rides on the spine, then closes
        worst = max(worst, clash(back, s1), clash(s1, f1), clash(back, f1),
                    clash(s1, stack) if t == 90 else 0, clash(f1, stack) if t == 90 else 0)
    bb = f1.bounding_box()
    print(f"cover close: worst overlap {worst:.3f} mm3; closed front at z {bb[2]:.2f}..{bb[5]:.2f}, "
          f"stack top {B.T + B.N_PAGES * B.P:.2f}")
    assert worst < 0.05 and bb[2] >= B.T + B.N_PAGES * B.P


if __name__ == "__main__":
    gaps()
    fold_pair()
    close_cover()
    print("all checks passed")
