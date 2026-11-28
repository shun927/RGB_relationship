# v2d (2026-10-25): (1) IR board mount block moves to the LED side of the board (the solder side kept free),
# spacer / M2 screws / nuts follow; the IR seat gets a pocket for the moved block.
# (2) central case: SHNS nut pockets open from the top of the +X shelves (the side slots filled with support),
# a 45 deg gusset carries each shelf, the screw hole no longer breaks through a thin wall.
import adsk.core, adsk.fusion, math
DRY = __DRY__
TB = adsk.fusion.TemporaryBRepManager.get()
UN = adsk.fusion.BooleanTypes.UnionBooleanType; DF = adsk.fusion.BooleanTypes.DifferenceBooleanType; IN = adsk.fusion.BooleanTypes.IntersectionBooleanType
def P3(x, y, z): return adsk.core.Point3D.create(x / 10, y / 10, z / 10)
def V3(x, y, z): return adsk.core.Vector3D.create(x, y, z)
def obox(c, l, w, L, W, H): return TB.createBox(adsk.core.OrientedBoundingBox3D.create(P3(*c), V3(*l), V3(*w), L / 10, W / 10, H / 10))
def bx(x0, x1, y0, y1, z0, z1): return obox(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (1, 0, 0), (0, 1, 0), x1 - x0, y1 - y0, z1 - z0)
def cyl(cx, cy, z0, z1, r): return TB.createCylinderOrCone(P3(cx, cy, z0), r / 10, P3(cx, cy, z1), r / 10)
def cone(a, ra, b, rb): return TB.createCylinderOrCone(P3(*a), ra / 10, P3(*b), rb / 10)
def U(t, *xs):
    for x in xs: TB.booleanOperation(t, x, UN)
    return t
def D(t, *xs):
    for x in xs: TB.booleanOperation(t, x, DF)
    return t
def I(t, x): TB.booleanOperation(t, x, IN); return t
S2 = math.sqrt(0.5)
UD, WD = (S2, S2, 0.0), (S2, -S2, 0.0)          # u: normal to the IR board (towards +x+y = solder / TSOP side), w: along it
def uwbox(u0, u1, w0, w1, z0, z1):
    uc, wc = (u0 + u1) / 2, (w0 + w1) / 2
    return obox((uc * UD[0] + wc * WD[0], uc * UD[1] + wc * WD[1], (z0 + z1) / 2), UD, WD, u1 - u0, w1 - w0, z1 - z0)
def halfspace(p0, n, l):
    w = (n[1] * l[2] - n[2] * l[1], n[2] * l[0] - n[0] * l[2], n[0] * l[1] - n[1] * l[0])
    return obox(tuple(p0[i] + n[i] * 60 for i in range(3)), l, w, 200, 200, 120)
def mm(b):
    q = b.boundingBox; return "x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f" % (q.minPoint.x * 10, q.maxPoint.x * 10, q.minPoint.y * 10, q.maxPoint.y * 10, q.minPoint.z * 10, q.maxPoint.z * 10)

Z0, ZH, HUB_RI = 53.3, 57.0, 7.0
UB = -1.1                                        # IR board centre plane (u); mirror: u' = 2*UB - u
def mu(u): return 2 * UB - u
# ---- case (same numbers as eqv2.py)
PCB_ZB, FLOOR_TOP, CAV_X1, BAT_X1 = 8.65, -5.2, 19.4, 14.0
SCREWS = ((15.5, 20.0), (15.5, -20.0)); SHELF_HY = 4.0
SHELF_X0, SHELF_Z0, GUSSET_X0 = 12.4, 5.7, 14.2   # gusset starts 0.2 beyond the battery edge
NUT_POCKET, NUT_DEPTH = 4.8, 1.8                  # SHNS M2 (about 4.6 x 4.0 x 1.6), dropped in from the top

def new_block():
    blk = uwbox(mu(7.7), mu(3.7), -7.2, 7.2, ZH - 0.01, 64.4)
    for sw in (-1, 1):
        D(blk, uwbox(mu(7.8), mu(5.8), sw * 3.7 - 2.2, sw * 3.7 + 2.2, 58.3, 64.5))          # M2 hex nut slots, open on top
        p = (mu(3.5) * UD[0] + sw * 3.7 * WD[0], mu(3.5) * UD[1] + sw * 3.7 * WD[1], 60.8)
        q = (mu(8.0) * UD[0] + sw * 3.7 * WD[0], mu(8.0) * UD[1] + sw * 3.7 * WD[1], 60.8)
        D(blk, cone(p, 1.2, q, 1.2))
    fill = I(I(uwbox(mu(7.6), mu(3.7), -7.2, 7.2, Z0, ZH), cyl(0, 0, Z0, ZH, HUB_RI + 0.05)),
             halfspace((mu(7.0) * UD[0], mu(7.0) * UD[1], Z0), (-0.5, -0.5, S2), WD))          # 45 deg underside inside the bore
    return blk, fill

def new_shelf(sy):
    s = bx(SHELF_X0, CAV_X1 + 0.1, sy - SHELF_HY, sy + SHELF_HY, SHELF_Z0, PCB_ZB)
    g = bx(GUSSET_X0, CAV_X1 + 0.1, sy - SHELF_HY, sy + SHELF_HY, FLOOR_TOP, SHELF_Z0 + 0.01)
    d = (S2, 0.0, -S2); n = (S2, 0.0, S2)                       # 45 deg line through (GUSSET_X0, SHELF_Z0); keep the side above it
    c = obox((GUSSET_X0 - n[0] * 50, sy, SHELF_Z0 - n[2] * 50), d, (0, 1, 0), 200, 200, 100)
    D(g, c); U(s, g)
    return s

def run(_context: str):
    app = adsk.core.Application.get()
    doc = [x for x in app.documents if x.name.startswith("rgb-ph3-chain-8-eq-ring")][0]
    if app.activeDocument != doc: doc.activate()
    d = adsk.fusion.Design.cast(doc.products.itemByProductType("DesignProductType")); root = d.rootComponent
    B = {}
    for o in root.allOccurrences:
        if o.childOccurrences.count or o.fullPathName.startswith("99_"): continue
        for b in o.bRepBodies: B[b.name] = (b, o)
    def world(nm):
        b, o = B[nm]; t = TB.copy(b.nativeObject or b); TB.transform(t, o.transform2); return t   # native + transform (a proxy is already in assembly space)
    # ---- (1) frame: old block (+u, solder side) out, new block on the LED side
    fr = world("EQ_FRAME_RING_HUB"); v0 = fr.volume * 1000
    D(fr, uwbox(3.6, 7.8, -7.3, 7.3, ZH - 0.005, 64.6))
    D(fr, I(uwbox(3.6, 7.7, -7.3, 7.3, Z0 - 0.5, ZH + 0.01), cyl(0, 0, Z0 - 0.5, ZH + 0.01, HUB_RI + 0.06)))
    blk, fill = new_block(); U(fr, blk, fill)
    print("frame: %.0f -> %.0f mm3, lumps %d; new block %s" % (v0, fr.volume * 1000, fr.lumps.count, mm(blk)))
    seat = world("SELECTED_KEYED_SEAT_DEEP_IR_MOUNT"); sv0 = seat.volume * 1000
    pocket = uwbox(mu(7.7) - 0.3, mu(3.7) + 0.3, -7.5, 7.5, ZH - 0.5, 64.7)
    D(seat, pocket)
    print("seat: pocket for the moved block removed %.1f mm3, lumps %d" % (sv0 - seat.volume * 1000, seat.lumps.count))
    # IR spacer / screws / nuts: 180 deg about the vertical line through the board centre (u'=2UB-u, w'=-w)
    pc = (UB * UD[0], UB * UD[1])
    R = adsk.core.Matrix3D.create(); R.setToRotation(math.pi, V3(0, 0, 1), P3(pc[0], pc[1], 0))
    moved = {}
    for nm in ("IR_SPACER_RELIEVED_FOR_C1", "UNIFIED_IR_M2X10_1", "UNIFIED_IR_M2X10_-1", "IR_M2_NUT_1_ASSUMED", "IR_M2_NUT_-1_ASSUMED"):
        t = world(nm); TB.transform(t, R); moved[nm] = t
    sp = moved["IR_SPACER_RELIEVED_FOR_C1"]; sv1 = seat.volume * 1000
    for du, dw in ((0, 0), (0.25, 0), (-0.25, 0), (0, 0.25), (0, -0.25)):        # 0.25 mm around the moved spacer
        t = TB.copy(sp); M = adsk.core.Matrix3D.create(); M.translation = V3((du * UD[0] + dw * WD[0]) / 10, (du * UD[1] + dw * WD[1]) / 10, 0); TB.transform(t, M); D(seat, t)
    print("seat: clearance around the moved spacer removed %.2f mm3" % (sv1 - seat.volume * 1000))
    # ---- (2) case shelves
    cs = world("EQ_CENTRAL_CASE"); c0 = cs.volume * 1000
    for (sx, sy) in SCREWS:
        D(cs, bx(SHELF_X0 - 1.0, CAV_X1, sy - SHELF_HY - 0.01, sy + SHELF_HY + 0.01, FLOOR_TOP, PCB_ZB + 0.01))
        U(cs, new_shelf(sy))
        D(cs, cyl(sx, sy, FLOOR_TOP + 0.6, PCB_ZB + 1, 1.15))
        D(cs, bx(sx - NUT_POCKET / 2, sx + NUT_POCKET / 2, sy - NUT_POCKET / 2, sy + NUT_POCKET / 2, PCB_ZB - NUT_DEPTH, PCB_ZB + 1))
    print("case: %.0f -> %.0f mm3, lumps %d" % (c0, cs.volume * 1000, cs.lumps.count))
    # ---- checks against the electronics
    parts = {nm: world(nm) for nm in B if nm.startswith(("ORDERED_IR", "IR_", "UNIFIED_IR", "UNIFIED_DEEP", "SELECTED_DEEP", "clamp_M22", "ORDERED_IR_PORT"))}
    parts.update(moved)
    for nm in ("BATTERY_MAX_56x34_5x10_3", "ORDERED_CENTRAL_PCB_REVG_60x38", "UNIFIED_CENTRAL_M2X6_20", "UNIFIED_CENTRAL_M2X6_-20"): parts[nm] = world(nm)
    nut = {}
    for nm in ("SELECTED_CENTRAL_SHNS_M2_20", "SELECTED_CENTRAL_SHNS_M2_-20"):
        t = world(nm); bb = t.boundingBox; zc = (bb.minPoint.z + bb.maxPoint.z) * 5
        M = adsk.core.Matrix3D.create(); M.translation = V3(0, 0, ((PCB_ZB - NUT_DEPTH + 0.8) - zc) / 10); TB.transform(t, M); nut[nm] = t; parts[nm] = t
    hits = []
    for a_nm, a in (("frame", fr), ("seat", seat), ("case", cs)):
        for nm, p in parts.items():
            if nm in ("SELECTED_KEYED_SEAT_DEEP_IR_MOUNT",) or not a.boundingBox.intersects(p.boundingBox): continue
            x = TB.copy(a); TB.booleanOperation(x, TB.copy(p), IN)
            if x.volume * 1000 > 0.05: hits.append("%s x %s %.2f [%s]" % (a_nm, nm[:30], x.volume * 1000, mm(x)))
    x = TB.copy(fr); TB.booleanOperation(x, TB.copy(seat), IN)
    if x.volume * 1000 > 0.05: hits.append("frame x seat %.2f [%s]" % (x.volume * 1000, mm(x)))
    print("hits:", "; ".join(hits) if hits else "none")
    if fr.lumps.count != 1 or seat.lumps.count != 1 or cs.lumps.count != 1: print("ABORT: lumps"); return
    if DRY: print("DRY run: nothing changed"); return
    def put(nm, t):
        b, o = B[nm]; Ti = o.transform2.copy(); Ti.invert(); TB.transform(t, Ti)
        mat, ap = b.material, b.appearance; nb = o.component.bRepBodies.add(t); b.deleteMe(); nb.name = nm
        try: nb.material = mat; nb.appearance = ap
        except Exception: pass
        return nb
    put("EQ_FRAME_RING_HUB", fr); put("SELECTED_KEYED_SEAT_DEEP_IR_MOUNT", seat); put("EQ_CENTRAL_CASE", cs)
    for nm, t in moved.items(): put(nm, t)
    for nm, t in nut.items(): put(nm, t)
    for nm in ("EQ_FRAME_RING_HUB", "EQ_CENTRAL_CASE", "SELECTED_KEYED_SEAT_DEEP_IR_MOUNT"):
        b = [x for o in root.allOccurrences for x in o.bRepBodies if x.name == nm and not o.fullPathName.startswith("99_")][0]
        print(nm, "mass %.2f g" % (b.physicalProperties.mass * 1000))
    print("saved", doc.save("v2d: IR mount block on the LED side of the board (spacer/screws/nuts follow, seat pocket); case SHNS pockets open from the top, 45 deg shelf gussets"))
