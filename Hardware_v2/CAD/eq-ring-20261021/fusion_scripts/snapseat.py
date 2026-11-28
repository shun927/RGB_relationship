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

# v40 (2026-10-31, user): no clip. The seat gets two snap claws (+-Y) that click into the existing port-mask groove when
# the mask is pushed in from outside. Each claw is a 0.9 mm slab cut free from its column by a slot, rooted on the foot
# at z 61, standing up through an opening in the seat ring (free end at z 75, so nothing overhangs it in print).
# Hook at z 70.6..71.8 reaching to r 9.4: 0.5 mm under the mask lip (r 9.9); its top is a 45 deg ramp the descending lip
# pushes on. The claws sit at x +0.5..+4.5 to stay clear of the IR block, spacer, nut and the seat's own M2 screws.
# Columns and ears grow outward (to r 16.5, x up to +5) to carry the ring round the openings (user: +1-2 mm is fine).
CU0, CU1 = 0.0, 4.0                       # claw along x, relative to the axis
CL_IN, CL_OUT, SLOT_OUT, COL_OUT = 11.3, 12.2, 13.4, 16.5
ROOT_Z, SLOT_Z, CLAW_TOP = 61.0, 62.5, 75.0
HOOK_R, HOOK_Z0, RAMP_Z0, RAMP_R1, HOOK_TOP = 9.4, 70.6, 71.0, 10.2, 71.8
EAR_TOP = 76.3
def cone(r0, z0, r1, z1): return TB.createCylinderOrCone(P3(AX, AY, z0), r0/10, P3(AX, AY, z1), r1/10)
def yband(s, a, b):
    y0, y1 = sorted((AY + s*a, AY + s*b)); return y0, y1
def new_seat(seat0, log):
    seat = TB.copy(seat0)
    for s in (1, -1):
        op(seat, abox(AX+CU0-0.6, AX+CU1+0.6, *yband(s, 9.0, SLOT_OUT), SLOT_Z, 73.0), DF)      # claw room + slots
        op(seat, abox(AX-3.4, AX+CU1+0.6, *yband(s, SLOT_OUT, COL_OUT), 63.9, 73.0), UN)         # column, wider
        ear = abox(AX-3.4, AX+CU1+1.6, *yband(s, 11.0, COL_OUT), 73.0, EAR_TOP)
        op(seat, ear, UN)
        op(seat, abox(AX+CU0-0.3, AX+CU1+0.3, *yband(s, 10.0, SLOT_OUT), 72.9, 80.0), DF)      # ring opening
        claw = abox(AX+CU0, AX+CU1, *yband(s, CL_IN, CL_OUT), ROOT_Z, CLAW_TOP)
        op(claw, abox(AX+CU0, AX+CU1, *yband(s, CL_IN, 12.3), ROOT_Z, SLOT_Z), UN)              # root into the foot
        hook = abox(AX+CU0, AX+CU1, *yband(s, HOOK_R - 0.3, CL_IN + 0.05), HOOK_Z0, HOOK_TOP)
        op(hook, cyl(HOOK_R, HOOK_Z0 - 1, RAMP_Z0), DF)
        op(hook, cone(HOOK_R, RAMP_Z0, HOOK_R + 2.0, RAMP_Z0 + 2.0), DF)                       # 45 deg lead-in
        op(claw, hook, UN)
        op(seat, claw, UN)
    log.append("seat lumps %d vol %.1f -> %.1f mm3" % (seat.lumps.count, seat0.volume*1000, seat.volume*1000))
    return seat

def run(_context: str):
    app = adsk.core.Application.get()
    doc = [x for x in app.documents if x.name.startswith("rgb-ph3-chain-8-eq-ring")][0]
    if app.activeDocument != doc: doc.activate()
    design = adsk.fusion.Design.cast(doc.products.itemByProductType("DesignProductType")); root = design.rootComponent
    print("doc", doc.name)
    so, sb = find(root, "SELECTED_KEYED_SEAT_DEEP_IR_MOUNT"); seat0 = world(so, sb)
    mo, mb = find(root, "ORDERED_IR_PORT_MASK_TX4p4_RX6p2"); mask = world(mo, mb)
    co, cb = find(root, "IR_SLIDE_CLIP")
    log = []; seat = new_seat(seat0, log); print(" / ".join(log)); print("seat", mm(seat))
    print("mask at rest vs seat %.3f" % hit(mask, seat))
    print("mask pushed in from the top vs seat:", " ".join("%.1f:%.2f" % (d, hit(moved(mask, 0, 0, d), seat)) for d in [15, 12, 10, 8, 7, 6, 5, 4, 3, 2, 1.5, 1, 0.5, 0.3, 0.1, 0]))
    print("mask 0.3 lower (thin shell) vs seat %.3f" % hit(moved(mask, 0, 0, -0.3), seat))
    hits = []
    for o in root.allOccurrences:
        if o.childOccurrences.count or o.fullPathName.startswith("99_"): continue
        for b in o.bRepBodies:
            if b.name in ("SELECTED_KEYED_SEAT_DEEP_IR_MOUNT", "IR_SLIDE_CLIP", "ORDERED_IR_PORT_MASK_TX4p4_RX6p2"): continue
            v = hit(seat, world(o, b.nativeObject or b))
            if v > 0.05: hits.append("%s %.2f" % (b.name[:34], v))
    print("seat vs others:", ", ".join(hits) or "none")
    if seat.lumps.count != 1 or DRY: print("DRY / stop"); return
    Ti = so.transform2.copy(); Ti.invert(); TB.transform(seat, Ti)
    mat, ap = sb.material, sb.appearance
    nb = so.component.bRepBodies.add(seat); sb.deleteMe(); nb.name = "SELECTED_KEYED_SEAT_DEEP_IR_MOUNT"
    try: nb.material = mat; nb.appearance = ap
    except Exception: pass
    print("seat mass %.2f g" % (nb.physicalProperties.mass * 1000))
    # the clip is no longer part of the orb: keep the last one (v39, 2.5 mm) with the other clips in the hidden component
    vo = [o for o in root.occurrences if o.component.name == "99_IR_CLIP_VARIANTS"][0]
    kept = vo.component.bRepBodies.add(world(co, cb)); kept.name = "IR_SLIDE_CLIP_v39_ASSEMBLY"
    cb.deleteMe()
    print("clip moved to 99_IR_CLIP_VARIANTS")
    print("saved", doc.save("v40: snap claws on the IR seat hold the port mask (no clip); clip moved to 99_IR_CLIP_VARIANTS"))
