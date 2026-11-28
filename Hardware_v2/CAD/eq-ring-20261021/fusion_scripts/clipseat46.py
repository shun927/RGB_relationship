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
DRY = __DRY__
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

# v46 (2026-10-31, user): the glued mask (super glue) came off at once; the clip held better. Back to the clip:
# v39 seat (clip window under the ring) plus the later fixes -
#  thick columns x +-4.4 to |y| 16.5 (below the clip z 65..70, beside it |y| >= 12.1 z 69.5..73, the clip is |y| <= 11.5),
#  ears the full column width up the ring to z 76.6 and the old 4 mm ear trimmed flush, 0.15 mm ribs in the nut slots.
# The v39 compact 2.5 mm clip goes back into the assembly.
WALL_XL, WALL_XR, FLOOR, RIB_TOP, RIB_IN, RIB_W = -1.69, 2.65, 58.70, 60.55, 0.15, 0.6
def clip_seat(seat, nut_cys):
    for s in (1, -1):
        def yb(a, b):
            y0, y1 = sorted((AY + s*a, AY + s*b)); return y0, y1
        op(seat, abox(AX-4.4, AX+4.4, *yb(11.0, 16.5), 65.0, 70.0), UN)        # thick column under the clip
        op(seat, abox(AX-4.4, AX+4.4, *yb(12.1, 16.5), 69.5, 73.0), UN)        # thick stub beside the clip
        op(seat, abox(AX-4.4, AX+4.4, *yb(11.0, 16.5), 73.0, 76.6), UN)        # ear as wide as the column
        op(seat, abox(AX-6, AX+6, *yb(12.6, 20.0), 76.6, 80.0), DF)            # old ear stub flush
    for cy in nut_cys:
        op(seat, abox(WALL_XL - 0.3, WALL_XL + RIB_IN, cy - RIB_W/2, cy + RIB_W/2, FLOOR - 0.1, RIB_TOP), UN)
        op(seat, abox(WALL_XR - RIB_IN, WALL_XR + 0.3, cy - RIB_W/2, cy + RIB_W/2, FLOOR - 0.1, RIB_TOP), UN)
    return seat

def run(_context: str):
    app = adsk.core.Application.get()
    doc = [x for x in app.documents if x.name.startswith("rgb-ph3-chain-8-eq-ring")][0]
    design = adsk.fusion.Design.cast(doc.products.itemByProductType("DesignProductType")); root = design.rootComponent
    print("doc", doc.name)
    v39 = [v for v in doc.dataFile.versions if v.versionNumber == 39][0]
    old = app.documents.open(v39, False)
    oroot = adsk.fusion.Design.cast(old.products.itemByProductType("DesignProductType")).rootComponent
    oo, ob = find(oroot, "SELECTED_KEYED_SEAT_DEEP_IR_MOUNT"); seat = world(oo, ob)
    old.close(False)
    if doc != app.activeDocument: doc.activate()
    nuts = [world(*find(root, nm)) for nm in ("SELECTED_DEEP_IR_MOUNT_SHNS_M2_1", "SELECTED_DEEP_IR_MOUNT_SHNS_M2_-1")]
    cys = [(n.boundingBox.minPoint.y + n.boundingBox.maxPoint.y) * 5 for n in nuts]
    seat = clip_seat(seat, cys)
    print("seat", mm(seat), "lumps", seat.lumps.count, "vol %.1f" % (seat.volume*1000))
    so, sb = find(root, "SELECTED_KEYED_SEAT_DEEP_IR_MOUNT")
    mo, mb = find(root, "ORDERED_IR_PORT_MASK_TX4p4_RX6p2"); mask = world(mo, mb)
    vo = [o for o in root.occurrences if o.component.name == "99_IR_CLIP_VARIANTS"][0]; vc = vo.component
    print("mask in from the top vs seat:", " ".join("%g:%.3f" % (d, hit(moved(mask, 0, 0, d), seat)) for d in [15, 6, 2, 0]))
    for nm in ("IR_SLIDE_CLIP_T2p5", "IR_SLIDE_CLIP_T2p7"):
        c = TB.copy(vc.bRepBodies.itemByName(nm))
        print(nm, "vs seat at rest %.3f; slid in from +X:" % hit(c, seat), " ".join("%g:%.3f" % (d, hit(moved(c, d, 0, 0), seat)) for d in [30, 20, 12, 8, 4, 2, 0]),
              "| vs mask at rest %.3f" % hit(c, mask))
        # tines spread 0.15 mm a side while passing the neck: grow the clip in y by 0.3 and check the stubs
        wide = TB.copy(c); m = adsk.core.Matrix3D.create(); m.setCell(1, 1, 1.0 + 0.3/23.0); m.setCell(1, 3, -AY/10*0.3/23.0); TB.transform(wide, m)
        print("   spread clip vs seat at rest %.3f" % hit(wide, seat))
    for k, n in enumerate(nuts): print("nut %d vs seat %.4f" % (k, hit(n, seat)))
    hits = []
    for o in root.allOccurrences:
        if o.childOccurrences.count or o.fullPathName.startswith("99_"): continue
        for b in o.bRepBodies:
            if b.name in ("SELECTED_KEYED_SEAT_DEEP_IR_MOUNT", "ORDERED_IR_PORT_MASK_TX4p4_RX6p2") or "SHNS_M2" in b.name: continue
            v = hit(seat, world(o, b.nativeObject or b))
            if v > 0.05: hits.append("%s %.2f" % (b.name[:34], v))
    print("seat vs others:", ", ".join(hits) or "none")
    if seat.lumps.count != 1 or DRY: print("stop"); return
    Ti = so.transform2.copy(); Ti.invert(); TB.transform(seat, Ti)
    mat, ap = sb.material, sb.appearance
    nb = so.component.bRepBodies.add(seat); sb.deleteMe(); nb.name = "SELECTED_KEYED_SEAT_DEEP_IR_MOUNT"
    try: nb.material = mat; nb.appearance = ap
    except Exception: pass
    print("seat mass %.2f g" % (nb.physicalProperties.mass * 1000))
    clip = TB.copy(vc.bRepBodies.itemByName("IR_SLIDE_CLIP_v39_ASSEMBLY")); TB.transform(clip, Ti)
    cb = so.component.bRepBodies.add(clip); cb.name = "IR_SLIDE_CLIP"
    try: cb.material = mat; cb.appearance = ap
    except Exception: pass
    print("clip back in the assembly, mass %.2f g" % (cb.physicalProperties.mass * 1000))
    print("saved", doc.save("v46: back to the clip (super glue did not hold): v39 clip seat + thick columns/stubs, full-width flush ears, 0.15 mm nut ribs; 2.5 mm compact clip in the assembly"))
