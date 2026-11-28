# v34 (2026-10-28) after a test fit of the v33 IR parts: turning the clamp ring ~5 times inside the seat window, on rough
# printed threads, broke the slender seat posts (4 x 1.9 mm, 9 mm tall, printed across the layers) and a foot.
# The thread and the ring go; a flat U clip slides in sideways instead (no turning):
#  - port mask: below the seat ring the threads become the plain key profile (lip), with one groove z 70.5..73.5
#    (root r 8.95) that the clip sits in;
#  - seat: the posts become columns on the feet (6.8 x 4.5 mm, up to z 70.0; notched 0.3 mm round the IR block corner)
#    and short stubs (r 12.1..15.5) beside the clip;
#  - clip IR_SLIDE_CLIP: 2.5 mm plate under the seat ring (z 70.5..73.0), pushed in from +X, mouth 0.25 mm/side
#    narrower than the groove root so it clicks over the neck. Thickness = 3.5 - shell thickness, so 2.4/2.5/2.6/2.7 mm
#    variants (1-4 notches on the handle) go to the hidden component 99_IR_CLIP_VARIANTS for printing.
import adsk.core, adsk.fusion, math
DRY = False
TB = adsk.fusion.TemporaryBRepManager.get()
UN = adsk.fusion.BooleanTypes.UnionBooleanType; DF = adsk.fusion.BooleanTypes.DifferenceBooleanType
IN = adsk.fusion.BooleanTypes.IntersectionBooleanType
def P3(x, y, z): return adsk.core.Point3D.create(x / 10, y / 10, z / 10)
def V3(x, y, z): return adsk.core.Vector3D.create(x, y, z)
def obox(cx, cy, cz, dx, dy, lx, ly, lz):
    return TB.createBox(adsk.core.OrientedBoundingBox3D.create(P3(cx, cy, cz), V3(dx, dy, 0), V3(-dy, dx, 0), lx / 10, ly / 10, lz / 10))
def abox(x0, x1, y0, y1, z0, z1): return obox((x0+x1)/2, (y0+y1)/2, (z0+z1)/2, 1, 0, x1-x0, y1-y0, z1-z0)
def cyl(r, z0, z1): return TB.createCylinderOrCone(P3(AX, AY, z0), r / 10, P3(AX, AY, z1), r / 10)
def mm(b):
    q = b.boundingBox; return "x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f" % (q.minPoint.x*10, q.maxPoint.x*10, q.minPoint.y*10, q.maxPoint.y*10, q.minPoint.z*10, q.maxPoint.z*10)
def moved(b, dx, dy, dz):
    t = TB.copy(b); m = adsk.core.Matrix3D.create(); m.translation = V3(dx/10, dy/10, dz/10); TB.transform(t, m); return t
def op(a, b, kind): TB.booleanOperation(a, b, kind); return a
def hit(a, b):
    if not a.boundingBox.intersects(b.boundingBox): return 0.0
    x = TB.copy(a); TB.booleanOperation(x, b, IN); return x.volume*1000
AX, AY = 0.47, 0.47
RING_UNDER = 73.0      # seat ring underside (the clip bears up against it)
LIP_TOP = 70.5         # groove lower face on the mask (the clip rests on it): 73.0 - 2.5
GROOVE_TOP, GROOVE_R = 73.5, 8.95
COL_TOP = 70.0         # seat columns end 0.5 mm under the clip
CLIP_HALF, MOUTH_HALF, ARC_R = 11.7, 8.8, 9.05   # mouth 8.7 -> 8.8 in v37: 0.15 mm/side snap (the rubber holds the clip too)
HANDLE_END, HOLE_U, HOLE_R = 18.0, 15.0, 1.4     # v38: handle 18 mm from the axis (v37's 28 mm came 2.8 mm from the shell and
                                                  # would show through), 2.8 mm hole just outside the seat ring for tweezers
NOTCH_D = 0.6                                     # notch depth, keeps 1 mm between the notches and the hole
STUB_IN, ARM_OUT, ARM_HALF_X = 12.1, 15.5, 3.4

def find(root, name):
    for o in root.allOccurrences:
        if o.fullPathName.startswith("99_") or o.childOccurrences.count: continue
        b = o.component.bRepBodies.itemByName(name)
        if b: return o, b.nativeObject or b
def world(o, b):
    t = TB.copy(b); TB.transform(t, o.transform2); return t

# v42 (2026-10-31, user photo): the column-to-ring joint at +-Y broke - the column (6.8 mm wide) met the ring through
# an ear only 4 mm wide. The ear now has the column's full width and runs up the ring, and above the IR block (z 65)
# the column is thicker: x +-4.4 (was +-3.4), |y| 11..16.5 (was 15.5). Ear top 76.6 stays under the shell.
def run(_context: str):
    app = adsk.core.Application.get()
    doc = [x for x in app.documents if x.name.startswith("rgb-ph3-chain-8-eq-ring")][0]
    if doc != app.activeDocument: doc.activate()
    design = adsk.fusion.Design.cast(doc.products.itemByProductType("DesignProductType")); root = design.rootComponent
    print("doc", doc.name)
    so, sb = find(root, "SELECTED_KEYED_SEAT_DEEP_IR_MOUNT"); seat0 = world(so, sb); seat = TB.copy(seat0)
    for s in (1, -1):
        y0, y1 = sorted((AY + s*11.0, AY + s*16.5))
        op(seat, abox(AX-4.4, AX+4.4, y0, y1, 65.0, 73.0), UN)          # thicker column above the IR block
        op(seat, abox(AX-4.4, AX+4.4, y0, y1, 73.0, 76.6), UN)          # ear as wide as the column, up the ring
    print("seat", mm(seat), "lumps", seat.lumps.count, "vol %.1f -> %.1f" % (seat0.volume*1000, seat.volume*1000))
    # the ear corner against the shell (inner radius ~79.1 about the origin)
    rc = math.hypot(AX + 4.4, AY + 16.5); print("ear corner r %.1f, shell inner z there %.2f (ear top 76.6)" % (rc, math.sqrt(79.1**2 - rc**2)))
    mo, mb = find(root, "ORDERED_IR_PORT_MASK_TX4p4_RX6p2"); mask = world(mo, mb)
    print("mask in from the top vs seat:", " ".join("%g:%.3f" % (d, hit(moved(mask, 0, 0, d), seat)) for d in [15, 10, 6, 2, 0]))
    hits = []
    for o in root.allOccurrences:
        if o.childOccurrences.count or o.fullPathName.startswith("99_"): continue
        for b in o.bRepBodies:
            if b.name in ("SELECTED_KEYED_SEAT_DEEP_IR_MOUNT", "ORDERED_IR_PORT_MASK_TX4p4_RX6p2"): continue
            v = hit(seat, world(o, b.nativeObject or b))
            if v > 0.05: hits.append("%s %.2f" % (b.name[:34], v))
    print("seat vs others:", ", ".join(hits) or "none")
    if seat.lumps.count != 1 or len(hits) > 1: print("ABORT"); return
    Ti = so.transform2.copy(); Ti.invert(); TB.transform(seat, Ti)
    mat, ap = sb.material, sb.appearance
    nb = so.component.bRepBodies.add(seat); sb.deleteMe(); nb.name = "SELECTED_KEYED_SEAT_DEEP_IR_MOUNT"
    try: nb.material = mat; nb.appearance = ap
    except Exception: pass
    print("seat mass %.2f g" % (nb.physicalProperties.mass * 1000))
    print("saved", doc.save("v42: IR seat column-to-ring joint thickened (ear full column width up the ring, column x+-4.4, to r16.5 above z65)"))
