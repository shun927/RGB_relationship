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

# v39 (2026-10-29, user): smaller clip with rounded corners, light enough to fit by hand. Tines end at -9.5 (was -11),
# half-width 11.5 (was 11.7, still 1.25 mm under the seat ring at +-Y), body ends at 11 and a round tab (r 4) at 15.5
# (was a 8 x 6 handle to 18), 2.4 mm hole for tweezers. Vertical edges are filleted (r 2.5 on the body corners,
# 0.6 elsewhere). Thickness marks: 0-4 dimples on the top (2.0 / 2.4 / 2.5 / 2.6 / 2.7 mm, as the old notches).
MOUTH2, HALF2, TIP2, BACK2, TAB_C, TAB_R, HOLE2_U, HOLE2_R = 8.8, 11.5, -9.5, 11.0, 11.5, 4.0, 13.0, 1.2
def clip2(t, dots):
    z0, z1 = LIP_TOP, LIP_TOP + t
    c = abox(AX+TIP2, AX+BACK2, AY-HALF2, AY+HALF2, z0, z1)
    op(c, abox(AX+BACK2-0.5, AX+TAB_C, AY-TAB_R, AY+TAB_R, z0, z1), UN)
    op(c, TB.createCylinderOrCone(P3(AX+TAB_C, AY, z0), TAB_R/10, P3(AX+TAB_C, AY, z1), TAB_R/10), UN)
    op(c, cyl(ARC_R, z0-1, z1+1), DF)
    op(c, abox(AX-13, AX, AY-MOUTH2, AY+MOUTH2, z0-1, z1+1), DF)
    for s in (1, -1):                                                         # lead-in at the mouth
        ax, ay, bx, by = AX-6.0, AY+s*(MOUTH2-0.1), AX+TIP2, AY+s*9.8
        L = math.hypot(bx-ax, by-ay); dx, dy = (bx-ax)/L, (by-ay)/L
        nx, ny = (-dy, dx) if dx*s > 0 else (dy, -dx)
        if ny*s < 0: nx, ny = -nx, -ny
        op(c, obox((ax+bx)/2 - nx*1.5 + dx*0.5, (ay+by)/2 - ny*1.5 + dy*0.5, (z0+z1)/2, dx, dy, L+1.0, 3.0, t+2), DF)
    op(c, TB.createCylinderOrCone(P3(AX+HOLE2_U, AY, z0-1), HOLE2_R/10, P3(AX+HOLE2_U, AY, z1+1), HOLE2_R/10), DF)
    for i in range(dots):                                                     # 0.5 mm deep dimples on the top
        v = -5.6 - 1.4*i
        op(c, TB.createCylinderOrCone(P3(AX+8.6, AY+v, z1-0.5), 0.06, P3(AX+8.6, AY+v, z1+1), 0.06), DF)
    return c

def fillet(comp, body, t):
    """Round the vertical edges between two planar faces: body corners r 2.5, the rest r 0.6."""
    def edges(pred):
        oc = adsk.core.ObjectCollection.create()
        for e in body.edges:
            g = e.geometry
            if not isinstance(g, adsk.core.Line3D): continue
            a, b = g.startPoint, g.endPoint
            if abs(abs(a.z - b.z)*10 - t) > 0.01 or abs(a.x - b.x) > 1e-5 or abs(a.y - b.y) > 1e-5: continue
            if any(f.geometry.surfaceType != adsk.core.SurfaceTypes.PlaneSurfaceType for f in e.faces): continue
            if pred(a.x*10, a.y*10): oc.add(e)
        return oc
    done = []
    for r, pred in ((2.5, lambda x, y: abs(x - (AX+BACK2)) < 0.05 and abs(abs(y-AY) - HALF2) < 0.05),
                    (0.6, lambda x, y: True)):
        oc = edges(pred)
        if oc.count == 0: continue
        fi = comp.features.filletFeatures.createInput()
        fi.addConstantRadiusEdgeSet(oc, adsk.core.ValueInput.createByReal(r/10), True)
        comp.features.filletFeatures.add(fi); done.append("%d x r%.1f" % (oc.count, r))
    return ", ".join(done)

def run(_context: str):
    app = adsk.core.Application.get()
    doc = [x for x in app.documents if x.name.startswith("rgb-ph3-chain-8-eq-ring")][0]
    if app.activeDocument != doc: doc.activate()
    design = adsk.fusion.Design.cast(doc.products.itemByProductType("DesignProductType")); root = design.rootComponent
    print("design type", design.designType)
    co, cb = find(root, "IR_SLIDE_CLIP")
    so, sb = find(root, "SELECTED_KEYED_SEAT_DEEP_IR_MOUNT"); seat = world(so, sb)
    mo, mb = find(root, "ORDERED_IR_PORT_MASK_TX4p4_RX6p2"); mask = world(mo, mb)
    vo = [o for o in root.occurrences if o.component.name == "99_IR_CLIP_VARIANTS"][0]; vc = vo.component
    spec = ((2.0, 0), (2.4, 1), (2.5, 2), (2.6, 3), (2.7, 4))
    for t, n in spec:
        c = clip2(t, n)
        if c.lumps.count != 1: print("ABORT lumps", t); return
        nm = "IR_SLIDE_CLIP_T%s" % ("%.1f" % t).replace(".", "p")
        old = vc.bRepBodies.itemByName(nm)
        nb = vc.bRepBodies.add(c)
        msg = fillet(vc, nb, t)
        if old: old.deleteMe()
        nb.name = nm
        print(nm, msg, "lumps", nb.lumps.count, "vol %.1f mm3" % (nb.volume*1000))
    main = TB.copy(vc.bRepBodies.itemByName("IR_SLIDE_CLIP_T2p5"))      # variants sit at identity = world
    q = main.boundingBox
    print("clip 2.5", mm(main))
    print("clip at rest vs seat %.3f, vs mask %.3f" % (hit(main, seat), hit(main, mask)))
    print("clip slid in from +X vs seat:", " ".join("%g:%.3f" % (d, hit(moved(main, d, 0, 0), seat)) for d in [30, 20, 12, 8, 4, 2, 1, 0]))
    print("clip slid in from +X vs mask:", " ".join("%g:%.3f" % (d, hit(moved(main, d, 0, 0), mask)) for d in [16, 12, 8, 6, 4, 2, 1, 0.5, 0]))
    print("clip 2.7 vs seat at rest (preload, nominal shell) %.3f" % hit(TB.copy(vc.bRepBodies.itemByName("IR_SLIDE_CLIP_T2p7")), seat))
    hits = []
    for o in root.allOccurrences:
        if o.childOccurrences.count or o.fullPathName.startswith("99_"): continue
        for b in o.bRepBodies:
            if b.name in ("SELECTED_KEYED_SEAT_DEEP_IR_MOUNT", "IR_SLIDE_CLIP", "ORDERED_IR_PORT_MASK_TX4p4_RX6p2"): continue
            tb = world(o, b.nativeObject or b)
            for d in (0, 10, 20):
                v = hit(moved(main, d, 0, 0), tb)
                if v > 0.01: hits.append("%s@%d %.2f" % (b.name[:30], d, v))
    print("clip vs everything else:", ", ".join(hits) or "none")
    # the assembly clip becomes the new 2.5 mm shape
    Ti = co.transform2.copy(); Ti.invert(); TB.transform(main, Ti)
    mat, ap = cb.material, cb.appearance
    nb = co.component.bRepBodies.add(main); cb.deleteMe(); nb.name = "IR_SLIDE_CLIP"
    try: nb.material = mat; nb.appearance = ap
    except Exception: pass
    print("IR_SLIDE_CLIP mass %.2f g, faces %d" % (nb.physicalProperties.mass * 1000, nb.faces.count))
    print("saved", doc.save("v39: smaller IR clip with rounded corners (tines to -9.5, tab r4 to 15.5, 2.4 mm hole), dimple marks; assembly clip 2.5 mm"))
