# Slim IR tip: neck M20x1.5 (bore r8 about A), cap D24, clamp D25, seat ring D25 with feet on +-X,
# hub ring D27 + ears on +-X (45 deg gussets, counterbores), IR board mount block restored (v59 geometry, narrowed).
# Electronics stay where they are. A = centre of the smallest circle around the IR parts.
import adsk.core, adsk.fusion, math
DRY = True
TB = adsk.fusion.TemporaryBRepManager.get()
UN = adsk.fusion.BooleanTypes.UnionBooleanType; DF = adsk.fusion.BooleanTypes.DifferenceBooleanType; IN = adsk.fusion.BooleanTypes.IntersectionBooleanType
def P3(x, y, z): return adsk.core.Point3D.create(x / 10, y / 10, z / 10)
def V3(x, y, z): return adsk.core.Vector3D.create(x, y, z)
def cyl(cx, cy, z0, z1, r): return TB.createCylinderOrCone(P3(cx, cy, z0), r / 10, P3(cx, cy, z1), r / 10)
def cone(a, ra, b, rb): return TB.createCylinderOrCone(P3(*a), ra / 10, P3(*b), rb / 10)
def obox(c, l, w, L, W, H): return TB.createBox(adsk.core.OrientedBoundingBox3D.create(P3(*c), V3(*l), V3(*w), L / 10, W / 10, H / 10))
def abox(x0, x1, y0, y1, z0, z1): return obox(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (1, 0, 0), (0, 1, 0), x1 - x0, y1 - y0, z1 - z0)
def sph(cx, cy, cz, r): return TB.createSphere(P3(cx, cy, cz), r / 10)
def U(t, *xs):
    for x in xs: TB.booleanOperation(t, x, UN)
    return t
def D(t, *xs):
    for x in xs: TB.booleanOperation(t, x, DF)
    return t
def I(t, x): TB.booleanOperation(t, x, IN); return t
S2 = math.sqrt(0.5)
UD, WD = (S2, S2, 0.0), (S2, -S2, 0.0)          # board-aligned axes (u normal to the IR board, w along it)
def uwbox(u0, u1, w0, w1, z0, z1):
    uc, wc = (u0 + u1) / 2, (w0 + w1) / 2
    c = (uc * UD[0] + wc * WD[0], uc * UD[1] + wc * WD[1], (z0 + z1) / 2)
    return obox(c, UD, WD, u1 - u0, w1 - w0, z1 - z0)
def halfspace(p0, n, l):                         # keep side n.(p-p0) >= 0 ; l: unit vector perpendicular to n
    w = (n[1] * l[2] - n[2] * l[1], n[2] * l[0] - n[0] * l[2], n[0] * l[1] - n[1] * l[0])   # n x l, so that l x w = n
    return obox(tuple(p0[i] + n[i] * 60 for i in range(3)), l, w, 200, 200, 120)

AX, AY = 0.47, 0.47                              # tip axis (smallest circle around the IR parts, r 7.51)
SPH = (AX, AY, 0.0)                              # acrylic sphere centred on the tip axis: inner R79, outer R80
R_BORE, R_KEY, KEY_FLAT, Z_THR0, Z_THR1, Z_CEIL = 8.0, 9.9, 9.3, 65.0, 73.0, 79.2
R_CAP, R_CLAMP, R_SEAT = 12.0, 12.5, 12.5
FOOT_R, ARM_IN, ARM_OUT, ARM_HW, FOOT_HW, FOOT_RIN, FOOT_ROUT = 14.3, 13.1, 15.5, 2.0, 3.4, 10.9, 17.7
Z_FOOT0, Z_FOOT1, Z_SEAT0 = 57.0, 64.0, 73.0
Z0, ZH = 53.3, 57.0                              # hub slab
HUB_RO, HUB_RI, EAR_R = 13.5, 7.0, 3.5
THREAD = "C:/path/to/m20x15_ext.smt"
BACKUP = "C:/Users/popco/project/2026/RGB_relationship/Hardware_v2/CAD/eq-ring-20261021/compare_A_B/before_tip_slim.f3d"

def thread_solid(scale=1.0):
    t = TB.createFromFile(THREAD).item(0)                     # r 9.925 (M20x1.5 6g), z 0..9 at the origin
    if scale != 1.0:
        m = adsk.core.Matrix3D.create(); m.setCell(0, 0, scale); m.setCell(1, 1, scale); m.setCell(2, 2, scale)
        m.setCell(2, 3, (4.5 - 4.5 * scale) / 10); TB.transform(t, m)              # scale about the mid-height point
    m = adsk.core.Matrix3D.create(); m.translation = V3(AX / 10, AY / 10, (Z_THR0 - 0.5) / 10); TB.transform(t, m)
    return t

def port_mask(old):
    top = I(I(TB.copy(old), abox(-40, 40, -40, 40, 78.0, 90.0)), cyl(AX, AY, 60, 90, R_CAP))
    keyprof = I(cyl(AX, AY, -1, 91, R_KEY), abox(AX - KEY_FLAT, AX + KEY_FLAT, -40, 40, -1, 91))
    D(top, D(sph(*SPH, 80.0), keyprof))                         # below the shell outer surface only the keyed neck remains
    neck = I(thread_solid(), abox(-40, 40, -40, 40, Z_THR0, Z_THR1))
    key = I(cyl(AX, AY, Z_THR1, Z_CEIL, R_KEY), abox(AX - KEY_FLAT, AX + KEY_FLAT, -40, 40, 0, 90))
    U(neck, key); D(neck, cyl(AX, AY, 0, Z_CEIL + 0.01, R_BORE))
    return U(top, neck)

def clamp():
    c = cyl(AX, AY, Z_THR0, Z_THR1 - 0.05, R_CLAMP)
    return D(c, thread_solid(scale=(9.925 + 0.15) / 9.925))     # +0.15 mm radial clearance for printing

def seat(axis='x'):
    s = I(cyl(AX, AY, Z_SEAT0, 79.5, R_SEAT), sph(*SPH, 79.0))
    def rbox(r0, r1, hw, z0, z1, sx):          # radial box along the feet axis
        a0, a1 = sorted((sx * r0, sx * r1))
        return abox(AX + a0, AX + a1, AY - hw, AY + hw, z0, z1) if axis == 'x' else abox(AX - hw, AX + hw, AY + a0, AY + a1, z0, z1)
    for sx in (-1, 1):
        U(s, I(rbox(11.5, ARM_OUT, ARM_HW, Z_SEAT0, 79.5, sx), sph(*SPH, 79.0)))
        U(s, I(rbox(ARM_IN, ARM_OUT, ARM_HW, Z_FOOT1 - 0.1, 79.5, sx), sph(*SPH, 79.0)))
        U(s, rbox(FOOT_RIN, FOOT_ROUT, FOOT_HW, Z_FOOT0, Z_FOOT1, sx))
    keyhole = I(cyl(AX, AY, 60, 90, R_KEY + 0.15), abox(AX - KEY_FLAT - 0.15, AX + KEY_FLAT + 0.15, -40, 40, 0, 90))
    D(s, keyhole)
    for sx in (-1, 1):
        fx, fy = (AX + sx * FOOT_R, AY) if axis == 'x' else (AX, AY + sx * FOOT_R)
        D(s, cyl(fx, fy, Z_FOOT0 - 1, 63.6, 1.2))                                      # M2 clearance (screw tip ~63.0)
        D(s, rbox(FOOT_R - 2.3, FOOT_ROUT + 1, 2.2, 58.65, 60.65, sx))                  # SHNS M2 nut slot, open outward
    return s

def ear_gusset(cx, cy, sx, axis='x'):
    if axis == 'x':
        tip = (cx + sx * EAR_R, cy, Z0); box = abox(*sorted((sx * 10.25, cx)), cy - EAR_R, cy + EAR_R, 38.0, Z0); n = (-sx * S2, 0.0, S2); l = (0.0, 1.0, 0.0)
    else:
        tip = (cx, cy + sx * EAR_R, Z0); box = abox(cx - EAR_R, cx + EAR_R, *sorted((sx * 10.25, cy)), 38.0, Z0); n = (0.0, -sx * S2, S2); l = (1.0, 0.0, 0.0)
    blk = U(cyl(cx, cy, 38.0, Z0, EAR_R), box)
    return I(blk, halfspace(tip, n, l))

def v_ridge():
    zb = Z0 - (HUB_RO - HUB_RI) / 2
    outer = cone((0, 0, Z0), HUB_RO, (0, 0, zb - 0.2), HUB_RO - (Z0 - zb + 0.2))
    inner = cone((0, 0, Z0 + 0.1), HUB_RI - 0.1, (0, 0, zb - 0.3), HUB_RI + (Z0 - zb) + 0.4)
    return D(outer, inner)

def old_gusset(sy):                                  # variant B gussets under the old y = +-18 ears (exact copy, to remove)
    blk = U(cyl(0, sy * 18.0, 38.0, Z0, 3.5), obox((0, sy * (10.75 + 18.0) / 2, (38.0 + Z0) / 2), (1, 0, 0), (0, 1, 0), 7.0, 18.0 - 10.75, Z0 - 38.0))
    n = (0, -sy * S2, S2)
    return I(blk, halfspace((0, sy * 21.5, Z0), n, (1.0, 0.0, 0.0)))

def legs():
    out = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            cx, cy = sx * 28.4, sy * 38.1; az = math.atan2(cy, cx); H = (11.0 * math.cos(az), 11.0 * math.sin(az), Z0); R = (cx, cy, 6.5)
            out.append(U(cone(H, 2.0, R, 2.0), sph(*H, 2.0), sph(*R, 2.0)))
    return out

def frame(old):
    b = TB.copy(old)
    D(b, cyl(0, 0, Z0, ZH + 0.05, 23.6))
    for sy in (-1, 1): D(b, old_gusset(sy))
    for lg in legs(): U(b, lg)
    hub = D(cyl(0, 0, Z0, ZH, HUB_RO), cyl(0, 0, Z0 - 1, ZH + 1, HUB_RI))
    dfill = I(I(uwbox(3.7, 7.6, -7.2, 7.2, Z0, ZH), cyl(0, 0, Z0, ZH, HUB_RI + 0.05)),
              halfspace((7.0 * UD[0], 7.0 * UD[1], Z0), (0.5, 0.5, S2), WD))                     # 45 deg underside inside the bore
    U(hub, dfill)
    ears = []
    for sx in (-1, 1):
        cx = AX + sx * FOOT_R; ears.append(cx)
        U(hub, cyl(cx, AY, Z0, ZH, EAR_R))
    U(b, hub, v_ridge())
    for sx, cx in zip((-1, 1), ears): U(b, ear_gusset(cx, AY, sx))
    for cx in ears:
        D(b, cyl(cx, AY, 30.0, Z0, 2.2)); D(b, cyl(cx, AY, Z0 - 1, ZH + 1, 1.2))
    blk = uwbox(3.7, 7.7, -7.2, 7.2, ZH - 0.01, 64.4)
    for sw in (-1, 1):
        D(blk, uwbox(5.8, 7.8, sw * 3.7 - 2.2, sw * 3.7 + 2.2, 58.3, 64.5))                     # M2 hex nut slots, open on top
        a = (5.8 * UD[0] + sw * 3.7 * WD[0], 5.8 * UD[1] + sw * 3.7 * WD[1], 60.8)
        p = (3.5 * UD[0] + sw * 3.7 * WD[0], 3.5 * UD[1] + sw * 3.7 * WD[1], 60.8); q = (8.0 * UD[0] + sw * 3.7 * WD[0], 8.0 * UD[1] + sw * 3.7 * WD[1], 60.8)
        D(blk, cone(p, 1.2, q, 1.2))
    U(b, blk)
    return b

def mm(b):
    q = b.boundingBox; return "x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f" % (q.minPoint.x * 10, q.maxPoint.x * 10, q.minPoint.y * 10, q.maxPoint.y * 10, q.minPoint.z * 10, q.maxPoint.z * 10)

def reorient(b, axis):
    """frame with ears on the given axis, starting from the current (x-axis) slim-tip frame"""
    b = TB.copy(b)
    D(b, cyl(0, 0, Z0, ZH, 23.6))                       # up to the hub top only: the IR board block stands on it
    for sx in (-1, 1): D(b, ear_gusset(AX + sx * FOOT_R, AY, sx, 'x'))
    for lg in legs(): U(b, lg)
    hub = D(cyl(0, 0, Z0, ZH, HUB_RO), cyl(0, 0, Z0 - 1, ZH + 1, HUB_RI))
    U(hub, I(I(uwbox(3.7, 7.6, -7.2, 7.2, Z0, ZH), cyl(0, 0, Z0, ZH, HUB_RI + 0.05)), halfspace((7.0 * UD[0], 7.0 * UD[1], Z0), (0.5, 0.5, S2), WD)))
    ears = [(AX + sx * FOOT_R, AY, sx) if axis == 'x' else (AX, AY + sx * FOOT_R, sx) for sx in (-1, 1)]
    for cx, cy, sx in ears: U(hub, cyl(cx, cy, Z0, ZH, EAR_R))
    U(b, hub, v_ridge())
    for cx, cy, sx in ears: U(b, ear_gusset(cx, cy, sx, axis))
    for cx, cy, sx in ears: D(b, cyl(cx, cy, 30.0, Z0, 2.2)); D(b, cyl(cx, cy, Z0 - 1, ZH + 1, 1.2))
    return b

def run_reorient(axis):
    app = adsk.core.Application.get()
    doc = [x for x in app.documents if x.name.startswith("rgb-ph3-chain-8-eq-ring")][0]
    d = adsk.fusion.Design.cast(doc.products.itemByProductType("DesignProductType")); root = d.rootComponent
    ir = [o for o in root.allOccurrences if o.component.name == "05_IR_COMPLETE_SET"][0].component
    fr = [o for o in root.allOccurrences if o.component.name == "EQ_FRAME_RING_HUB"][0].component
    get = lambda c, n: [x for x in c.bRepBodies if x.name == n][0]
    cur_axis = 'y' if abs(get(ir, "UNIFIED_DEEP_IR_M2X10_1").boundingBox.maxPoint.x * 10 - AX) < 3 else 'x'
    print("current feet axis:", cur_axis, "-> target:", axis)
    if cur_axis == axis: print("nothing to do"); return
    new = {"SELECTED_KEYED_SEAT_DEEP_IR_MOUNT": (ir, seat(axis)), "EQ_FRAME_RING_HUB": (fr, reorient(get(fr, "EQ_FRAME_RING_HUB"), axis))}
    ang = math.pi / 2 if axis == 'y' else -math.pi / 2
    for n in ("UNIFIED_DEEP_IR_M2X10_1", "UNIFIED_DEEP_IR_M2X10_-1", "SELECTED_DEEP_IR_MOUNT_SHNS_M2_1", "SELECTED_DEEP_IR_MOUNT_SHNS_M2_-1"):
        t = TB.copy(get(ir, n)); m = adsk.core.Matrix3D.create(); m.setToRotation(ang, V3(0, 0, 1), P3(AX, AY, 0)); TB.transform(t, m); new[n] = (ir, t)
    for n, (c, t) in new.items():
        print("  %s lumps %d vol %.3f" % (n, t.lumps.count, t.volume))
    for n, (c, t) in new.items():
        assert t.lumps.count == 1, n
        old = get(c, n); mat, ap = old.material, old.appearance
        nb = c.bRepBodies.add(t); nb.name = n + "_tmp"; old.deleteMe(); nb = get(c, n + "_tmp"); nb.name = n; nb.material = mat
        try: nb.appearance = ap
        except Exception: pass
        print("  replaced", n, "vol %.3f" % nb.volume)
    print("saved", doc.save("Slim IR tip: seat feet / hub ears on the %s axis" % axis))

def run_old(_context: str):
    app = adsk.core.Application.get()
    doc = [x for x in app.documents if x.name.startswith("rgb-ph3-chain-8-eq-ring")][0]
    if app.activeDocument != doc: doc.activate()
    d = adsk.fusion.Design.cast(doc.products.itemByProductType("DesignProductType")); root = d.rootComponent
    ir = [o for o in root.allOccurrences if o.component.name == "05_IR_COMPLETE_SET"][0].component
    fr = [o for o in root.allOccurrences if o.component.name == "EQ_FRAME_RING_HUB"][0].component
    get = lambda c, n: c.bRepBodies.itemByName(n)
    new = {"ORDERED_IR_PORT_MASK_TX4p4_RX6p2": (ir, port_mask(get(ir, "ORDERED_IR_PORT_MASK_TX4p4_RX6p2"))),
           "clamp_M22": (ir, clamp()),
           "SELECTED_KEYED_SEAT_DEEP_IR_MOUNT": (ir, seat()),
           "EQ_FRAME_RING_HUB": (fr, frame(get(fr, "EQ_FRAME_RING_HUB")))}
    moved = {}
    for s, n in ((1, "UNIFIED_DEEP_IR_M2X10_1"), (-1, "UNIFIED_DEEP_IR_M2X10_-1"), (1, "SELECTED_DEEP_IR_MOUNT_SHNS_M2_1"), (-1, "SELECTED_DEEP_IR_MOUNT_SHNS_M2_-1")):
        t = TB.copy(get(ir, n)); m = adsk.core.Matrix3D.create(); m.setToRotation(-math.pi / 2, V3(0, 0, 1), P3(0, 0, 0)); TB.transform(t, m)
        m2 = adsk.core.Matrix3D.create(); m2.translation = V3((AX + s * (FOOT_R - 18.0)) / 10, AY / 10, 0); TB.transform(t, m2)
        moved[n] = (ir, t)
    for n, (c, t) in list(new.items()) + list(moved.items()):
        old = get(c, n); print("%-34s lumps %d  vol %.3f -> %.3f cm3  %s" % (n, t.lumps.count, old.volume, t.volume, mm(t)))
        assert t.lumps.count == 1, n
    # clearance of the new printed parts to every other body (electronics, screws, frame, case, harness)
    others = [(o.component.name, x) for o in root.allOccurrences if o.childOccurrences.count == 0 and not o.fullPathName.startswith("99_") for x in o.bRepBodies]
    allnew = dict(list(new.items()) + list(moved.items()))
    for n, (c, t) in new.items():
        hits = []
        for on, x in others:
            if x.name in allnew or not x.boundingBox.intersects(t.boundingBox): continue
            q = TB.copy(x); TB.booleanOperation(q, TB.copy(t), IN)
            if q and q.volume * 1000 > 0.005: hits.append("%s %.3f" % (x.name, q.volume * 1000))
        for n2, (c2, t2) in allnew.items():
            if n2 == n or not t2.boundingBox.intersects(t.boundingBox): continue
            q = TB.copy(t2); TB.booleanOperation(q, TB.copy(t), IN)
            if q and q.volume * 1000 > 0.005: hits.append("NEW %s %.3f" % (n2, q.volume * 1000))
        print("  overlaps of new %s: %s" % (n, hits or "none"))
    mmg = app.measureManager
    elec = [x for x in ir.bRepBodies if x.name.startswith(("ORDERED_IR_PCB", "IR_RX", "IR_TX", "ORDERED_IR_C1", "ORDERED_IR_R", "IR_SPACER", "UNIFIED_IR_M2X10", "IR_M2_NUT", "IR_WIRE", "IR_TAIL"))]
    for n, (c, t) in new.items():
        try:
            best = sorted(((mmg.measureMinimumDistance(t, x).value * 10, x.name) for x in elec))[:3]
            print("  min gap new %-34s to IR parts: %s" % (n, ", ".join("%s %.2f" % (b, a) for a, b in best)))
        except Exception as e: print("  gap measure failed for", n, e)
    if DRY: print("DRY run: nothing changed"); return
    em = d.exportManager; print("backup f3d", em.execute(em.createFusionArchiveExportOptions(BACKUP)))
    for n, (c, t) in list(new.items()) + list(moved.items()):
        old = get(c, n); mat, ap = old.material, old.appearance
        nb = c.bRepBodies.add(t); old.deleteMe(); nb.name = n; nb.material = mat
        try: nb.appearance = ap
        except Exception: pass
    print("saved", doc.save("Slim IR tip: hole D21, neck M20x1.5, cap D24, clamp/seat D25, hub D27, seat feet on +-X, IR board mount block restored"))

def run(_context: str):
    run_reorient('y')
