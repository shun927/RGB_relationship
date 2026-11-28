# EQ ring v2 (2026-10-25): smaller central case with the PCB recessed in a pocket,
# ring hugging the new case, 8 LEDs evenly spaced (45 deg) on one circle, chain order around the ring.
# DRY=True: build and report only. DRY=False: back up, replace bodies, move parts, save.
import adsk.core, adsk.fusion, math, os
DRY = __DRY__
BACKUP = r"C:/Users/popco/project/2026/RGB_relationship/Hardware_v2/CAD/eq-ring-20261021/backup/rgb-ph3-chain-8-eq-ring_v19_before_v2.f3d"
TB = adsk.fusion.TemporaryBRepManager.get()
UN = adsk.fusion.BooleanTypes.UnionBooleanType; DF = adsk.fusion.BooleanTypes.DifferenceBooleanType; IN = adsk.fusion.BooleanTypes.IntersectionBooleanType
def cm(v): return v / 10.0
def P3(x, y, z): return adsk.core.Point3D.create(cm(x), cm(y), cm(z))
def V3(x, y, z): return adsk.core.Vector3D.create(x, y, z)
def box(cx, cy, cz, lx, ly, lz, xd=(1, 0, 0), yd=(0, 1, 0)):
    return TB.createBox(adsk.core.OrientedBoundingBox3D.create(P3(cx, cy, cz), V3(*xd), V3(*yd), cm(lx), cm(ly), cm(lz)))
def bx(x0, x1, y0, y1, z0, z1): return box((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2, x1 - x0, y1 - y0, z1 - z0)
def cyl(a, b, r): return TB.createCylinderOrCone(P3(*a), cm(r), P3(*b), cm(r))
def sph(c, r): return TB.createSphere(P3(*c), cm(r))
def union(t, *tools):
    for x in tools:
        if x is not None: TB.booleanOperation(t, x, UN)
    return t
def cut(t, *tools):
    for x in tools:
        if x is not None: TB.booleanOperation(t, x, DF)
    return t
def hexp(cx, cy, z0, z1, af, rot=0.0):
    b = None
    for k in range(3):
        a = math.radians(rot + 60 * k)
        s = box(cx, cy, (z0 + z1) / 2, af * 2.0, af, z1 - z0, (math.cos(a), math.sin(a), 0), (-math.sin(a), math.cos(a), 0))
        if b is None: b = s
        else: TB.booleanOperation(b, s, IN)
    return b
def rrect2(x0, x1, y0, y1, r, z0, z1):
    zc = (z0 + z1) / 2; h = z1 - z0; cx = (x0 + x1) / 2; cy = (y0 + y1) / 2
    b = box(cx, cy, zc, x1 - x0 - 2 * r, y1 - y0, h); union(b, box(cx, cy, zc, x1 - x0, y1 - y0 - 2 * r, h))
    for x in (x0 + r, x1 - r):
        for y in (y0 + r, y1 - r):
            union(b, cyl((x, y, z0), (x, y, z1), r))
    return b
def mat_local(C, t, v, n):
    m = adsk.core.Matrix3D.create(); m.setWithCoordinateSystem(P3(*C), V3(*t), V3(*v), V3(*n)); return m
def lp(C, t, v, n, a, b, c): return tuple(C[i] + a * t[i] + b * v[i] + c * n[i] for i in range(3))
def strut(a, b, r=2.75): return union(cyl(a, b, r), sph(a, r), sph(b, r))
def mm(bb): return "x %.1f..%.1f y %.1f..%.1f z %.1f..%.1f" % (bb.minPoint.x * 10, bb.maxPoint.x * 10, bb.minPoint.y * 10, bb.maxPoint.y * 10, bb.minPoint.z * 10, bb.maxPoint.z * 10)

# ---------------- parameters (mm, assembly coordinates)
PCB_X0, PCB_X1, PCB_Y0, PCB_Y1, PCB_ZB, PCB_ZT = -19.0, 19.0, -30.0, 30.0, 8.65, 10.25
CL = 0.4                                   # PCB-to-pocket clearance
CAV_X0, CAV_X1 = -20.5, PCB_X1 + CL        # -X side 1.5 mm wider: battery (34.5) clears the +X screws
CAV_Y0, CAV_Y1 = PCB_Y0 - CL, PCB_Y1 + CL
CH_X0, CH_X1, CH_Y0 = CAV_X0, -4.0, -32.0  # battery-lead channel beside the -Y edge, up to J1
WALL, FLOOR_Z0, FLOOR_T = 1.8, -7.2, 2.0
TOP = PCB_ZT + 1.5                         # rim 1.5 mm above the PCB top
OUT_X0, OUT_X1, OUT_Y0, OUT_Y1, OUT_CR = CAV_X0 - WALL, CAV_X1 + WALL, CH_Y0 - WALL, CAV_Y1 + WALL, 5.0
LIP_Y = (24.0, -25.0); LIP_HW = 3.0; LIP_TIP = PCB_X0 + 2.0; LIP_CH = 0.8   # -X hold-down lips (part-free edge zones)
SCREWS = ((15.5, 20.0), (15.5, -20.0))     # PCB H1/H2, M2x6 + SHNS square nut
SHELF_X0, SHELF_Z0, SHELF_HY = 13.0, 5.7, 4.0
BAT_X0, BAT_X1 = CAV_X0, CAV_X0 + 34.5     # battery against the -X wall
Z_C, RING_T, RING_W = 5.0, 4.0, 5.0
RCX = OUT_X1 + 0.8 + RING_W / 2            # ring centre line, clear of the case by 0.8 (x) / 2.2 (y)
RCY = OUT_Y1 + 2.2 + RING_W / 2
RCYN = -OUT_Y0 + 2.2 + RING_W / 2
RING_CR = 6.0
MOUNTS = [(RCX + 2.0, 14.0), (RCX + 2.0, -14.0), (-RCX - 2.0, 14.0), (-RCX - 2.0, -14.0)]
AIM, Z_OFF, BACK_MIN = 55.0, 2.0, 12.6     # LED tilt, up/down offset, min seat-to-ring-centreline distance
LED_CY = (RCY - RCYN) / 2                  # LED circle centre (y), to balance the +Y / -Y ends
HUB_CUT_Z = 46.5
FOOT_D = 8.8                               # leg foot: distance from the ring corner arc centre (outer edge 8.5)
ROOT_R, ROOT_AZ, HUB_Z0, LEG_R = 11.0, 53.3, 53.3, 2.0
M3_HOLE, M3_NUT_AF, M3_NUT_T = 3.4, 5.7, 2.6

def ring_hit(px, py, dx, dy):
    """distance along (dx,dy) from (px,py) back to the ring centre line (straight parts only)."""
    best = None
    if abs(dx) > 1e-6:
        for X in (RCX, -RCX):
            k = (px - X) / dx
            y = py - k * dy
            if k > 0 and -RCYN + RING_CR <= y <= RCY - RING_CR and (best is None or k < best[0]): best = (k, (X, y))
    if abs(dy) > 1e-6:
        for Y in (RCY, -RCYN):
            k = (py - Y) / dy
            x = px - k * dx
            if k > 0 and -RCX + RING_CR <= x <= RCX - RING_CR and (best is None or k < best[0]): best = (k, (x, Y))
    return best

def led_radius():
    """smallest common radius that keeps every seat BACK_MIN beyond the ring centre line."""
    R = 30.0
    for k in range(8):
        az = math.radians(90 - 45 * k)
        h = ring_hit(R * math.cos(az), LED_CY + R * math.sin(az), math.cos(az), math.sin(az))
        need = (R - h[0]) + BACK_MIN if h else R
        R = max(R, need)
    for _ in range(3):
        for k in range(8):
            az = math.radians(90 - 45 * k)
            h = ring_hit(R * math.cos(az), LED_CY + R * math.sin(az), math.cos(az), math.sin(az))
            R = max(R, (R - h[0]) + BACK_MIN)
    return R

def spots():
    """chain order: J2 (+Y) -> az 90 -> 45 -> 0 -> ... clockwise; alternating up / down."""
    R = led_radius(); out = []
    for k in range(8):
        azd = 90 - 45 * k; az = math.radians(azd); up = (k % 2 == 1)
        C = (R * math.cos(az), LED_CY + R * math.sin(az), Z_C + (Z_OFF if up else -Z_OFF))
        aa = math.radians(AIM if up else -AIM)
        n = (math.cos(aa) * math.cos(az), math.cos(aa) * math.sin(az), math.sin(aa))
        t = (-math.sin(az), math.cos(az), 0.0)                 # CCW tangent: towards the previous LED
        v = (n[1] * t[2] - n[2] * t[1], n[2] * t[0] - n[0] * t[2], n[0] * t[1] - n[1] * t[0])
        out.append((C, t, v, n, up, azd))
    return R, out

def seat_local():
    s = box(0, 0, -3.2, 18, 20, 4.8)
    c = None
    for sx in (-1, 1):
        sl = box(sx * 6.9, 0, -3.2, 5.6, 8.6, 7.0); c = sl if c is None else union(c, sl)
    for (a, b) in ((-6.0, 7.0), (6.0, -7.0)):
        union(c, cyl((a, b, -8.0), (a, b, 1.0), 1.2))
        union(c, hexp(a, b, -4.4, -2.3, 4.3, rot=0))
        sg = 1 if a > 0 else -1
        union(c, box(a + sg * 3.0, b, -3.35, 6.0, 4.3, 2.1))
    return s, c

def build_case():
    body = rrect2(OUT_X0, OUT_X1, OUT_Y0, OUT_Y1, OUT_CR, FLOOR_Z0, TOP)
    cut(body, rrect2(CAV_X0, CAV_X1, CAV_Y0, CAV_Y1, 1.0, FLOOR_Z0 + FLOOR_T, TOP + 1))
    cut(body, bx(CH_X0, CH_X1, CH_Y0, CAV_Y0 + 0.5, FLOOR_Z0 + FLOOR_T, TOP + 1))
    cutters = []
    for (sx, sy) in SCREWS:                 # +X shelves carry the PCB and the square nuts
        union(body, bx(SHELF_X0, OUT_X1 - 0.5, sy - SHELF_HY, sy + SHELF_HY, SHELF_Z0, PCB_ZB))
        union(body, bx(BAT_X1 + 0.3, OUT_X1 - 0.5, sy - SHELF_HY, sy + SHELF_HY, FLOOR_Z0 + FLOOR_T, PCB_ZB))
        cutters.append(cyl((sx, sy, FLOOR_Z0 + FLOOR_T + 0.6), (sx, sy, PCB_ZB + 1), 1.15))
        cutters.append(bx(SHELF_X0 - 1, sx + 2.45, sy - 2.15, sy + 2.15, 6.0, 7.75))      # SHNS M2 slot, open to -X
    for hy in LIP_Y:                        # -X lips over the PCB edge (2 mm), zero gap, lead-in chamfer
        union(body, bx(OUT_X0 + 0.5, LIP_TIP, hy - LIP_HW, hy + LIP_HW, PCB_ZT, TOP))
        s2 = math.sqrt(0.5)
        cutters.append(TB.createBox(adsk.core.OrientedBoundingBox3D.create(P3(LIP_TIP, hy, PCB_ZT), V3(s2, 0, s2), V3(0, 1, 0),
                       cm(2 * LIP_CH * math.sqrt(2)), cm(2 * LIP_HW + 1), cm(2 * LIP_CH * math.sqrt(2)))))
    tz0, tz1 = Z_C - RING_T / 2 - 4.0, Z_C - RING_T / 2
    for (cx, cy) in MOUNTS:                 # tabs under the ring
        union(body, cyl((cx, cy, tz0), (cx, cy, tz1), 4.0))
        ex = math.copysign(OUT_X1 - 1.0, cx)
        union(body, bx(min(cx, ex), max(cx, ex), cy - 3.0, cy + 3.0, tz0, tz1))
        cutters.append(cyl((cx, cy, tz0 - 1), (cx, cy, tz1 + 1), M3_HOLE / 2))
    for c in cutters: cut(body, c)
    return body

def build_frame(hub_part):
    zc0, zc1 = Z_C - RING_T / 2, Z_C + RING_T / 2; w2 = RING_W / 2
    body = cut(rrect2(-RCX - w2, RCX + w2, -RCYN - w2, RCY + w2, RING_CR + w2, zc0, zc1),
               rrect2(-RCX + w2, RCX - w2, -RCYN + w2, RCY - w2, RING_CR - w2, zc0 - 1, zc1 + 1))
    union(body, hub_part)
    cutters = []; notes = []
    for (cx, cy) in MOUNTS:
        union(body, cyl((cx, cy, zc0), (cx, cy, zc1), 4.5))
        union(body, bx(min(cx, math.copysign(RCX, cx)), max(cx, math.copysign(RCX, cx)), cy - 4.5, cy + 4.5, zc0, zc1))
        cutters.append(cyl((cx, cy, zc0 - 1), (cx, cy, zc1 + 1), M3_HOLE / 2))
        cutters.append(hexp(cx, cy, zc1 - M3_NUT_T, zc1 + 1, M3_NUT_AF))
    # legs: hub roots unchanged, feet on the outer half of the ring corners
    for sx in (-1, 1):
        for sy in (-1, 1):
            az = math.atan2(sy * math.sin(math.radians(ROOT_AZ)), sx * math.cos(math.radians(ROOT_AZ)))
            H = (ROOT_R * math.cos(az), ROOT_R * math.sin(az), HUB_Z0)
            ccx = sx * (RCX - RING_CR); ccy = (RCY - RING_CR) if sy > 0 else -(RCYN - RING_CR)
            F = (ccx + sx * FOOT_D * math.sqrt(0.5), ccy + sy * FOOT_D * math.sqrt(0.5), zc1 - 0.5)
            union(body, strut(H, F, LEG_R), cyl((F[0], F[1], zc0), (F[0], F[1], zc1), 2.6))
            notes.append("leg foot (%.1f, %.1f)" % (F[0], F[1]))
    R, sp = spots()
    for C, t, v, n, up, azd in sp:
        s, c = seat_local(); m = mat_local(C, t, v, n)
        TB.transform(s, m); TB.transform(c, m); union(body, s); cutters.append(c)
        back = lp(C, t, v, n, 0, 0, -5.4)
        hn = (n[0], n[1]); L = math.hypot(*hn); hn = (hn[0] / L, hn[1] / L)
        h = ring_hit(back[0], back[1], hn[0], hn[1])
        rp = (h[1][0], h[1][1], Z_C)
        union(body, strut(back, rp))
        notes.append("LED az %4d %s C (%.1f, %.1f, %.1f) strut %.1f mm" % (azd, "up  " if up else "down", C[0], C[1], C[2], math.dist(back, rp)))
    for c in cutters: cut(body, c)
    g = 0.5                                  # keep clear of the case outline and its tabs
    cut(body, rrect2(OUT_X0 - g, OUT_X1 + g, OUT_Y0 - g, OUT_Y1 + g, OUT_CR + g, FLOOR_Z0 - 1.0, TOP + 0.3))
    tz0, tz1 = Z_C - RING_T / 2 - 4.0, Z_C - RING_T / 2
    for (cx, cy) in MOUNTS:
        cut(body, cyl((cx, cy, tz0 - g), (cx, cy, tz1 - 0.02), 4.0 + g))
        ex = math.copysign(OUT_X1 - 1.0, cx)
        cut(body, bx(min(cx, ex), max(cx, ex), cy - 3.0 - g, cy + 3.0 + g, tz0 - g, tz1 - 0.02))
    return body, R, sp, notes

def fasteners():
    out = []; zt = Z_C + RING_T / 2; zb = Z_C - RING_T / 2 - 4.0
    for k, (cx, cy) in enumerate(MOUNTS):
        scr = union(cyl((cx, cy, zb - 3.0), (cx, cy, zb), 2.75), cyl((cx, cy, zb), (cx, cy, zb + 10.0), 1.5))
        nut = cut(hexp(cx, cy, zt - M3_NUT_T, zt - M3_NUT_T + 2.4, 5.5), cyl((cx, cy, zt - 5), (cx, cy, zt + 5), 1.5))
        out += [("M3x10_ORDERED_%d" % k, scr), ("M3_NUT_ORDERED_%d" % k, nut)]
    return out

def led_world_frame(bodies):
    bs = {b.name: b for b in bodies}
    pcb = [b for k, b in bs.items() if "PCB" in k][0]; led = [b for k, b in bs.items() if "WS2812" in k][0]
    ph0 = [b for k, b in bs.items() if "PH0" in k][0]
    c = pcb.physicalProperties.centerOfMass; lc = led.physicalProperties.centerOfMass; pc = ph0.physicalProperties.centerOfMass
    f = max(pcb.faces, key=lambda f: f.area); ok, n = f.evaluator.getNormalAtPoint(f.pointOnFace)
    if (lc.x - c.x) * n.x + (lc.y - c.y) * n.y + (lc.z - c.z) * n.z < 0: n = V3(-n.x, -n.y, -n.z)
    n.normalize()
    a = V3(pc.x - c.x, pc.y - c.y, pc.z - c.z); d = a.dotProduct(n); a = V3(a.x - d * n.x, a.y - d * n.y, a.z - d * n.z); a.normalize()
    return c, a, n.crossProduct(a), n

def replace_body(comp, old, tb):
    mat, ap, name = old.material, old.appearance, old.name
    nb = comp.bRepBodies.add(tb); old.deleteMe(); nb.name = name
    try: nb.material = mat; nb.appearance = ap
    except Exception: pass
    return nb

def run(_context: str):
    app = adsk.core.Application.get()
    doc = [x for x in app.documents if x.name.startswith("rgb-ph3-chain-8-eq-ring")][0]
    if app.activeDocument != doc: doc.activate()
    d = adsk.fusion.Design.cast(doc.products.itemByProductType("DesignProductType")); root = d.rootComponent
    occ = {o.component.name: o for o in root.allOccurrences}
    focc = occ["EQ_FRAME_RING_HUB"]; fbody = focc.component.bRepBodies.itemByName("EQ_FRAME_RING_HUB")
    T = focc.transform2; Ti = T.copy(); Ti.invert()
    old = TB.copy(fbody); TB.transform(old, T)                       # frame in assembly coordinates
    hub = TB.copy(old); TB.booleanOperation(hub, bx(-60, 60, -60, 60, HUB_CUT_Z, 90), IN)
    print("hub part kept above z=%.1f: %s, lumps %d" % (HUB_CUT_Z, mm(hub.boundingBox), hub.lumps.count))
    case = build_case()
    frame, R, sp, notes = build_frame(hub)
    print("case  %s  vol %.0f mm3 lumps %d" % (mm(case.boundingBox), case.volume * 1000, case.lumps.count))
    print("frame %s  vol %.0f mm3 lumps %d" % (mm(frame.boundingBox), frame.volume * 1000, frame.lumps.count))
    print("ring centre line x +-%.1f, y +%.1f / -%.1f; LED circle r %.1f centred y %.1f; chord %.1f mm" % (RCX, RCY, RCYN, R, LED_CY, 2 * R * math.sin(math.radians(22.5))))
    for s in notes: print("  " + s)
    # leg to case-edge clearance at the rim height
    for sx in (-1, 1):
        for sy in (-1, 1):
            az = math.atan2(sy * math.sin(math.radians(ROOT_AZ)), sx * math.cos(math.radians(ROOT_AZ)))
            H = (ROOT_R * math.cos(az), ROOT_R * math.sin(az), HUB_Z0)
            ccx = sx * (RCX - RING_CR); ccy = (RCY - RING_CR) if sy > 0 else -(RCYN - RING_CR)
            F = (ccx + sx * FOOT_D * math.sqrt(0.5), ccy + sy * FOOT_D * math.sqrt(0.5), Z_C + RING_T / 2 - 0.5)
            s = (HUB_Z0 - (TOP + 0.3)) / (HUB_Z0 - F[2]); P = (H[0] + s * (F[0] - H[0]), H[1] + s * (F[1] - H[1]))
            ccx2 = sx * (abs(OUT_X1 if sx > 0 else OUT_X0) - OUT_CR); ccy2 = (OUT_Y1 - OUT_CR) if sy > 0 else (OUT_Y0 + OUT_CR)
            dx = max(0.0, abs(P[0]) - abs(ccx2)) if abs(P[0]) > abs(ccx2) else 0.0
            dy = max(0.0, abs(P[1]) - abs(ccy2)) if abs(P[1]) > abs(ccy2) else 0.0
            print("  leg (%+d,%+d) at rim z: centre-to-case %.2f mm (leg r %.1f)" % (sx, sy, math.hypot(dx, dy) - OUT_CR, LEG_R))
    if case.lumps.count != 1 or frame.lumps.count != 1: print("ABORT: lumps"); return
    if DRY: print("DRY run: nothing changed"); return
    os.makedirs(os.path.dirname(BACKUP), exist_ok=True)
    em = d.exportManager; ok = em.execute(em.createFusionArchiveExportOptions(BACKUP)); print("backup", ok, BACKUP)
    TB.transform(frame, Ti); replace_body(focc.component, fbody, frame)
    cc = occ["EQ_CENTRAL_CASE"].component; replace_body(cc, cc.bRepBodies.itemByName("EQ_CENTRAL_CASE"), case)
    # LED sets: LED_0k goes to chain position k
    for k, (C, t, v, n, up, azd) in enumerate(sp):
        o = occ["LED_%02d_CONNECTOR_SET" % (k + 1)]
        c0, a0, b0, n0 = led_world_frame(list(o.component.bRepBodies))
        M = adsk.core.Matrix3D.create(); M.setToAlignCoordinateSystems(c0, a0, b0, n0, P3(*C), V3(*t), V3(*v), V3(*n))
        for b in list(o.component.bRepBodies):
            nb = TB.copy(b); TB.transform(nb, M); replace_body(o.component, b, nb)
    # battery, insulating sheet and its wire move with the battery against the -X wall
    dx = BAT_X0 - (-22.8)
    Mv = adsk.core.Matrix3D.create(); Mv.translation = V3(cm(dx), 0, 0)
    for cname, names in (("06_BATTERY_REFERENCE", ("BATTERY_MAX_56x34_5x10_3", "BAT_PLUS_MANUAL_WIRE_ROUTE_PROVISIONAL")),
                         ("04_CENTRAL_BOARD_SENSOR_REVG_GY521_SOCKET_SET", ("SELECTED_INSULATING_SHEET_H3_RELIEF",))):
        comp = [o for o in root.allOccurrences if o.component.name.startswith(cname[:12])][0].component
        for nm in names:
            b = comp.bRepBodies.itemByName(nm)
            if b: nb = TB.copy(b); TB.transform(nb, Mv); replace_body(comp, b, nb)
    fc = occ["EQ_FASTENERS"].component
    for nm, tb in fasteners():
        b = fc.bRepBodies.itemByName(nm)
        if b: replace_body(fc, b, tb)
    h = occ.get("40_HARNESS_EQ")
    if h: h.component.name = "99_HARNESS_EQ_BEFORE_V2"; h.isLightBulbOn = False
    for b in (focc.component.bRepBodies.itemByName("EQ_FRAME_RING_HUB"), cc.bRepBodies.itemByName("EQ_CENTRAL_CASE")):
        print(b.name, "mass %.1f g" % (b.physicalProperties.mass * 1000))
    print("saved", doc.save("v2: smaller case with recessed PCB (lips + shelves), ring hugs the case, 8 LEDs evenly spaced at 45 deg"))
