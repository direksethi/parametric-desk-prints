"""PTFE tube mast for the Creality SPARKX i7.

Zip-ties to the back of the printer's top frame bar and holds the PTFE tube
bundle up in a snap-in hook so it arcs from the CFS Lite to the toolhead.

Print coordinates: X = mast length (vertical when installed), Y = width
(left-right when installed), Z = up from the bed (front-back when installed).
Print flat as exported, no supports.
"""
import math
from pathlib import Path

import cadquery as cq

OUT = Path(__file__).parent / "out"

MAST_LEN = 205      # bar start to hook block, mm
MAST_W = 24
MAST_T = 10
HOOK_LEN = 40       # hook block length along X
HOOK_H = 40         # hook block height (Z)
HOOK_W = 20
HOLE_R = 11         # 22 mm opening fits 4-5 PTFE tubes plus the toolhead cable
SLOT_W = 8          # snap-in gap, a 4 mm tube or the cable pushes through
TIE_W = 6           # zip tie groove width
TIE_D = 1.5
TIE_X = (12, 38)    # groove positions near the base

mast = cq.Workplane("XY").box(MAST_LEN, MAST_W, MAST_T, centered=(False, True, False))

for x in TIE_X:
    groove = (
        cq.Workplane("XY")
        .box(TIE_W, MAST_W + 2, TIE_D, centered=(True, True, False))
        .translate((x, 0, MAST_T - TIE_D))
    )
    mast = mast.cut(groove)

hx0 = MAST_LEN - 5
hook = cq.Workplane("XY").box(HOOK_LEN, HOOK_W, HOOK_H, centered=(False, True, False)).translate((hx0, 0, 0))

# Gusset between mast and hook block, drawn in the XZ plane
gusset = (
    cq.Workplane("XZ")
    .polyline([(hx0 - 40, MAST_T), (hx0, MAST_T), (hx0, HOOK_H), (hx0 - 40, MAST_T)])
    .close()
    .extrude(HOOK_W / 2, both=True)
)

cx, cz = hx0 + HOOK_LEN / 2, HOOK_H - HOLE_R - 6
tip = HOLE_R * math.sqrt(2)  # teardrop point toward +Z, prints without supports
hole = cq.Workplane("XZ").center(cx, cz).circle(HOLE_R).extrude(HOOK_W, both=True)
tear = (
    cq.Workplane("XZ")
    .polyline([
        (cx - HOLE_R / math.sqrt(2), cz + HOLE_R / math.sqrt(2)),
        (cx, cz + tip),
        (cx + HOLE_R / math.sqrt(2), cz + HOLE_R / math.sqrt(2)),
        (cx, cz),
    ])
    .close()
    .extrude(HOOK_W, both=True)
)
slot = (
    cq.Workplane("XY")
    .box(HOOK_LEN, HOOK_W + 2, SLOT_W, centered=(False, True, True))
    .translate((cx, 0, cz))
)

part = mast.union(hook).union(gusset).cut(hole).cut(tear).cut(slot)
# Soften the snap-in entry so tubes push in easily
part = part.edges(cq.selectors.BoxSelector((cx + HOLE_R - 1, -20, cz - SLOT_W), (hx0 + HOOK_LEN + 1, 20, cz + SLOT_W))).edges("|Y").chamfer(1.5)

OUT.mkdir(exist_ok=True)
cq.exporters.export(part, str(OUT / "i7_tube_mast.stl"))
cq.exporters.export(part, str(OUT / "i7_tube_mast.step"))
bb = part.val().BoundingBox()
print(f"size {bb.xlen:.0f} x {bb.ylen:.0f} x {bb.zlen:.0f} mm, volume {part.val().Volume()/1000:.1f} cm3")
