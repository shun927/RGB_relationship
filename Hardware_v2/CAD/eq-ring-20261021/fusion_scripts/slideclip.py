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

def clip(t, notches):
    z0, z1 = LIP_TOP, LIP_TOP + t
    c = abox(AX-11.0, AX+12.5, AY-CLIP_HALF, AY+CLIP_HALF, z0, z1)
    op(c, abox(AX+12.0, AX+HANDLE_END, AY-4.0, AY+4.0, z0, z1), UN)           # handle
    op(c, TB.createCylinderOrCone(P3(AX+HOLE_U, AY, z0-1), HOLE_R/10, P3(AX+HOLE_U, AY, z1+1), HOLE_R/10), DF)
    op(c, cyl(ARC_R, z0-1, z1+1), DF)
    op(c, abox(AX-13, AX, AY-MOUTH_HALF, AY+MOUTH_HALF, z0-1, z1+1), DF)      # mouth: 0.25/side under the groove root
    for s in (1, -1):                                                         # lead-in at the mouth
        ax, ay, bx, by = AX-7.0, AY+s*(MOUTH_HALF-0.1), AX-11.0, AY+s*9.9   # starts 0.1 inside the mouth: no edge-on-edge seam
        L = math.hypot(bx-ax, by-ay); dx, dy = (bx-ax)/L, (by-ay)/L
        nx, ny = (-dy, dx) if dx*s > 0 else (dy, -dx)
        if ny*s < 0: nx, ny = -nx, -ny
        op(c, obox((ax+bx)/2 - nx*1.5 + dx*0.5, (ay+by)/2 - ny*1.5 + dy*0.5, (z0+z1)/2, dx, dy, L+1.0, 3.0, t+2), DF)  # everything on the axis side of the line
    for i in range(notches):                                                  # 1-4 notches = 2.4-2.7 mm
        v = (i - (notches-1)/2) * 1.6
        op(c, abox(AX+HANDLE_END-NOTCH_D, AX+HANDLE_END+1, AY+v-0.4, AY+v+0.4, z0-1, z1+1), DF)
    return c

def run(_context: str):
    app = adsk.core.Application.get()
    doc = [x for x in app.documents if x.name.startswith("rgb-ph3-chain-8-eq-ring")][0]
    if app.activeDocument != doc: doc.activate()
    design = adsk.fusion.Design.cast(doc.products.itemByProductType("DesignProductType")); root = design.rootComponent
    print("doc", doc.name)
    so, sb = find(root, "SELECTED_KEYED_SEAT_DEEP_IR_MOUNT"); seat0 = world(so, sb)
    mo, mb = find(root, "ORDERED_IR_PORT_MASK_TX4p4_RX6p2"); mask0 = world(mo, mb)
    co, cb = find(root, "clamp_M22")
    # --- port mask
    slab = op(TB.copy(mask0), abox(-30, 30, -30, 30, 74.0, 75.0), IN)
    print("key slab", mm(slab), "lumps", slab.lumps.count, "area %.2f mm2" % (slab.volume*1000))
    lower = None
    for dz in range(-10, 0):
        s = moved(slab, 0, 0, dz); lower = s if lower is None else op(lower, s, UN)
    lip = op(TB.copy(lower), abox(-30, 30, -30, 30, 65.0, LIP_TOP), IN)
    wall = op(op(TB.copy(lower), abox(-30, 30, -30, 30, LIP_TOP-0.1, GROOVE_TOP+0.1), IN), cyl(GROOVE_R, 60, 80), IN)
    mask = op(op(TB.copy(mask0), abox(-30, 30, -30, 30, GROOVE_TOP, 90), IN), wall, UN); op(mask, lip, UN)
    print("mask", mm(mask), "lumps", mask.lumps.count, "vol %.1f -> %.1f mm3" % (mask0.volume*1000, mask.volume*1000))
    # --- seat
    seat = TB.copy(seat0)
    for s in (1, -1):
        y0, y1 = sorted((AY + s*11.0, AY + s*ARM_OUT))
        col = abox(AX-ARM_HALF_X, AX+ARM_HALF_X, y0, y1, 63.9, COL_TOP)                     # column on the foot
        if s < 0: op(col, abox(-3.2, -0.1, -12.4, -10.4, 63.8, 64.7), DF)                    # 0.3 mm off the IR block corner
        op(seat, col, UN)
        y0, y1 = sorted((AY + s*STUB_IN, AY + s*ARM_OUT))
        op(seat, abox(AX-ARM_HALF_X, AX+ARM_HALF_X, y0, y1, COL_TOP-0.5, RING_UNDER), UN)  # stub beside the clip
    print("seat", mm(seat), "lumps", seat.lumps.count, "vol %.1f -> %.1f mm3" % (seat0.volume*1000, seat.volume*1000))
    # --- clips
    clips = {t: clip(t, n) for t, n in ((2.4, 1), (2.5, 2), (2.6, 3), (2.7, 4))}
    main = clips[2.5]
    print("clip 2.5", mm(main), "lumps", main.lumps.count, "vol %.1f mm3" % (main.volume*1000))
    # --- checks
    print("mask in from top vs seat:", " ".join("%.1f:%.3f" % (d, hit(moved(mask, 0, 0, d), seat)) for d in [0.2, 0.5, 1, 2, 4, 6, 8, 10, 12, 15]))
    print("clip at rest vs seat %.3f, vs mask %.3f" % (hit(main, seat), hit(main, mask)))
    print("clip slid in from +X vs seat:", " ".join("%g:%.3f" % (d, hit(moved(main, d, 0, 0), seat)) for d in [30, 24, 20, 16, 12, 8, 4, 2, 1, 0]))
    print("clip slid in from +X vs mask:", " ".join("%g:%.3f" % (d, hit(moved(main, d, 0, 0), mask)) for d in [30, 24, 20, 18, 16, 14, 12, 10, 8, 6, 4, 2, 1, 0.5, 0]))
    print("clip 2.7 at rest vs seat (preload) %.3f" % hit(clips[2.7], seat))
    # thin shell: the mask sits 0.3 mm lower
    print("mask -0.3 vs seat %.3f, clip 2.7 on it vs seat %.3f" % (hit(moved(mask, 0, 0, -0.3), seat), hit(moved(clips[2.7], 0, 0, -0.3), seat)))
    hb = find(root, "EQ_FRAME_RING_HUB"); hub = world(*hb)
    for nm, x in (("old seat", seat0), ("new seat", seat)):
        h = op(TB.copy(x), hub, IN); print(nm, "vs hub %.2f mm3" % (h.volume*1000), mm(h) if h.volume > 1e-9 else "")
    for t, c in clips.items(): print("clip", t, "lumps", c.lumps.count, " ".join("%.2f" % (l.volume*1000) for l in [None] if False))
    hits = []
    for o in root.allOccurrences:
        if o.childOccurrences.count or o.fullPathName.startswith("99_"): continue
        for b in o.bRepBodies:
            if b.name in ("SELECTED_KEYED_SEAT_DEEP_IR_MOUNT", "clamp_M22", "ORDERED_IR_PORT_MASK_TX4p4_RX6p2"): continue
            t = world(o, b.nativeObject or b)
            for nm, x in (("seat", seat), ("clip", main), ("mask", mask)):
                v = hit(x, t)
                if v > 0.05: hits.append("%s/%s %.2f" % (nm, b.name[:30], v))
    print("hits:", ", ".join(hits) or "none")
    for nm, x in (("seat", seat), ("mask", mask), ("clip", main)):
        if x.lumps.count != 1: print("ABORT lumps", nm); return
    if DRY: print("DRY run: nothing changed"); return
    for o, b, t, nm in ((mo, mb, mask, "ORDERED_IR_PORT_MASK_TX4p4_RX6p2"), (so, sb, seat, "SELECTED_KEYED_SEAT_DEEP_IR_MOUNT"),
                        (co, cb, main, "IR_SLIDE_CLIP")):
        Ti = o.transform2.copy(); Ti.invert(); TB.transform(t, Ti)
        mat, ap = b.material, b.appearance
        nb = o.component.bRepBodies.add(t); b.deleteMe(); nb.name = nm
        try: nb.material = mat; nb.appearance = ap
        except Exception: pass
        print(nm, "mass %.2f g" % (nb.physicalProperties.mass * 1000))
    vo = root.occurrences.addNewComponent(adsk.core.Matrix3D.create()); vo.component.name = "99_IR_CLIP_VARIANTS"
    for t, c in clips.items():
        nb = vo.component.bRepBodies.add(c); nb.name = "IR_SLIDE_CLIP_T%s" % ("%.1f" % t).replace(".", "p")
        try: nb.material = design.materials.itemByName("PLA") or nb.material
        except Exception: pass
    vo.isLightBulbOn = False
    print("variants", ", ".join(b.name for b in vo.component.bRepBodies))
    print("saved", doc.save("v34: slide-in IR clip replaces the clamp ring and threads; seat posts -> columns on the feet + short stubs; clip variants 2.4-2.7 mm in 99_IR_CLIP_VARIANTS"))
