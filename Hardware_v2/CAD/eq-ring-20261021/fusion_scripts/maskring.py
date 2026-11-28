# v33 (2026-10-27) after a test fit of the v32 IR seat:
# (1) the port-mask threads (r 9.93) stuck out 0.28 mm past the seat keyhole flats (+-9.65), so the mask had to be screwed
#     through the seat: cut the same flats as the key (+-9.3 about the axis) on the threaded part too;
# (2) the clamp ring (7.95 mm) went into the 9.0 mm window between the seat arms with ~1 mm to spare and did not fit in
#     print: make it 6.5 mm thick (cut from the bottom; the top entry cone that meets the mask stays), and pare the inside
#     of the seat arms 0.5 mm (half-width 13.1 -> 13.6 about the axis, arms 2.4 -> 1.9 mm) so the ring has ~1.1 mm a side.
import adsk.core, adsk.fusion, math
DRY = __DRY__
TB = adsk.fusion.TemporaryBRepManager.get()
DF = adsk.fusion.BooleanTypes.DifferenceBooleanType; IN = adsk.fusion.BooleanTypes.IntersectionBooleanType
def P3(x, y, z): return adsk.core.Point3D.create(x / 10, y / 10, z / 10)
def V3(x, y, z): return adsk.core.Vector3D.create(x, y, z)
def abox(x0, x1, y0, y1, z0, z1): return TB.createBox(adsk.core.OrientedBoundingBox3D.create(P3((x0+x1)/2,(y0+y1)/2,(z0+z1)/2), V3(1,0,0), V3(0,1,0), (x1-x0)/10, (y1-y0)/10, (z1-z0)/10))
def mm(b):
    q = b.boundingBox; return "x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f" % (q.minPoint.x*10, q.maxPoint.x*10, q.minPoint.y*10, q.maxPoint.y*10, q.minPoint.z*10, q.maxPoint.z*10)
def moved(b, dx, dy, dz):
    t = TB.copy(b); m = adsk.core.Matrix3D.create(); m.translation = V3(dx/10, dy/10, dz/10); TB.transform(t, m); return t
def hit(a, b):
    if not a.boundingBox.intersects(b.boundingBox): return 0.0
    x = TB.copy(a); TB.booleanOperation(x, b, IN); return x.volume*1000
AX, AY = 0.47, 0.47
FLAT = 9.3            # same flats as the mask key
THREAD_Z1 = 73.0      # the key section (already flatted) starts here
CLAMP_CUT = 1.45      # 7.95 -> 6.5 mm
ARM_IN = 13.6         # seat arm inner half-width (was 13.1)
WIN_Z0, WIN_Z1 = 64.0, 73.0   # the window between the foot bridge and the seat ring: arms only

def find(root, name):
    for o in root.allOccurrences:
        if o.fullPathName.startswith("99_") or o.childOccurrences.count: continue
        b = o.component.bRepBodies.itemByName(name)
        if b: return o, b.nativeObject or b
def world(o, b):
    t = TB.copy(b); TB.transform(t, o.transform2); return t

def run(_context: str):
    app = adsk.core.Application.get()
    doc = [x for x in app.documents if x.name.startswith("rgb-ph3-chain-8-eq-ring")][0]
    if app.activeDocument != doc: doc.activate()
    root = adsk.fusion.Design.cast(doc.products.itemByProductType("DesignProductType")).rootComponent
    so, sb = find(root, "SELECTED_KEYED_SEAT_DEEP_IR_MOUNT"); seat = world(so, sb)
    mo, mb = find(root, "ORDERED_IR_PORT_MASK_TX4p4_RX6p2"); mask = world(mo, mb)
    co, cb = find(root, "clamp_M22"); clamp = world(co, cb)
    m0, c0 = mask.volume*1000, clamp.volume*1000
    print("before: mask", mm(mask), "clamp", mm(clamp))
    for sx in (1, -1):
        x0, x1 = sorted((AX + sx*FLAT, AX + sx*20))
        TB.booleanOperation(mask, abox(x0, x1, -20, 20, 55, THREAD_Z1), DF)
    q = clamp.boundingBox
    TB.booleanOperation(clamp, abox(-20, 20, -20, 20, q.minPoint.z*10 - 1, q.minPoint.z*10 + CLAMP_CUT), DF)
    s0 = seat.volume*1000
    TB.booleanOperation(seat, abox(AX-3, AX+3, AY-ARM_IN, AY+ARM_IN, WIN_Z0, WIN_Z1), DF)
    print("        seat", mm(seat), "removed %.2f mm3, lumps %d" % (s0 - seat.volume*1000, seat.lumps.count))
    print("after : mask", mm(mask), "removed %.2f mm3, lumps %d" % (m0 - mask.volume*1000, mask.lumps.count))
    print("        clamp", mm(clamp), "removed %.2f mm3, lumps %d" % (c0 - clamp.volume*1000, clamp.lumps.count))
    print("mask in from top vs seat:", " ".join("%.1f:%.3f" % (d, hit(moved(mask,0,0,d), seat)) for d in [0.2,0.5,1,2,3,4,5,6,8,10,12,15]))
    print("mask vs clamp at rest %.3f" % hit(mask, clamp))
    print("clamp sideways +x vs seat:", " ".join("%d:%.3f" % (d, hit(moved(clamp,d,0,0), seat)) for d in [1,4,8,13,20,26]))
    print("clamp up/down room:", " ".join("%+.1f:%.3f" % (d, hit(moved(clamp,0,0,d), seat)) for d in [0.05,0.1,-0.5,-1,-1.5,-2,-2.4,-2.6,-3]))
    # other parts touching the changed seat
    hits = []
    for o in root.allOccurrences:
        if o.childOccurrences.count or o.fullPathName.startswith("99_"): continue
        for b in o.bRepBodies:
            if b.name in ("SELECTED_KEYED_SEAT_DEEP_IR_MOUNT", "clamp_M22", "ORDERED_IR_PORT_MASK_TX4p4_RX6p2"): continue
            t = world(o, b.nativeObject or b)
            for nm, x in (("seat", seat), ("clamp", clamp), ("mask", mask)):
                v = hit(x, t)
                if v > 0.05: hits.append("%s/%s %.2f" % (nm, b.name[:30], v))
    print("hits:", ", ".join(hits) or "none")
    lo, hi = 10.0, 16.0
    for _ in range(14):
        w = (lo + hi) / 2
        if hit(abox(AX-3, AX+3, AY-w, AY+w, 64.3, 72.7), seat) > 1e-4: hi = w
        else: lo = w
    print("arm inner half-width %.2f (clamp radius 12.50)" % lo)
    if mask.lumps.count != 1 or clamp.lumps.count != 1 or seat.lumps.count != 1: print("ABORT lumps"); return
    if DRY: print("DRY run: nothing changed"); return
    for o, b, t, nm in ((mo, mb, mask, "ORDERED_IR_PORT_MASK_TX4p4_RX6p2"), (co, cb, clamp, "clamp_M22"), (so, sb, seat, "SELECTED_KEYED_SEAT_DEEP_IR_MOUNT")):
        Ti = o.transform2.copy(); Ti.invert(); TB.transform(t, Ti)
        mat, ap = b.material, b.appearance
        nb = o.component.bRepBodies.add(t); b.deleteMe(); nb.name = nm
        try: nb.material = mat; nb.appearance = ap
        except Exception: pass
        print(nm, "mass %.2f g" % (nb.physicalProperties.mass * 1000))
    print("saved", doc.save("v33: port-mask thread flats +-9.3 (slides through the seat keyhole), clamp ring 6.5 mm thick, seat arms pared 0.5 mm (ring fits the seat window)"))
