# v2e (2026-10-27) IR seat, after a test print:
# (1) the port-mask key did not go into the seat: keyhole clearance 0.15 -> 0.35 mm (radius and flats);
# (2) the SHNS nut slots in the feet filled with support: give each slot a 45 deg peaked roof so it prints without support.
import adsk.core, adsk.fusion, math
DRY = __DRY__
TB = adsk.fusion.TemporaryBRepManager.get()
UN = adsk.fusion.BooleanTypes.UnionBooleanType; DF = adsk.fusion.BooleanTypes.DifferenceBooleanType; IN = adsk.fusion.BooleanTypes.IntersectionBooleanType
def P3(x, y, z): return adsk.core.Point3D.create(x / 10, y / 10, z / 10)
def V3(x, y, z): return adsk.core.Vector3D.create(x, y, z)
def obox(c, l, w, L, W, H): return TB.createBox(adsk.core.OrientedBoundingBox3D.create(P3(*c), V3(*l), V3(*w), L / 10, W / 10, H / 10))
def abox(x0, x1, y0, y1, z0, z1): return obox(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (1, 0, 0), (0, 1, 0), x1 - x0, y1 - y0, z1 - z0)
def cyl(cx, cy, z0, z1, r): return TB.createCylinderOrCone(P3(cx, cy, z0), r / 10, P3(cx, cy, z1), r / 10)
def mm(b):
    q = b.boundingBox; return "x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f" % (q.minPoint.x * 10, q.maxPoint.x * 10, q.minPoint.y * 10, q.maxPoint.y * 10, q.minPoint.z * 10, q.maxPoint.z * 10)
S2 = math.sqrt(0.5)
AX, AY = 0.47, 0.47
R_KEY, KEY_FLAT, CLEAR = 9.9, 9.3, 0.35
FOOT_R, FOOT_ROUT = 14.3, 17.7
SLOT_HW, SLOT_Z1 = 2.2, 60.65

def run(_context: str):
    app = adsk.core.Application.get()
    doc = [x for x in app.documents if x.name.startswith("rgb-ph3-chain-8-eq-ring")][0]
    if app.activeDocument != doc: doc.activate()
    d = adsk.fusion.Design.cast(doc.products.itemByProductType("DesignProductType")); root = d.rootComponent
    occ = [o for o in root.allOccurrences if not o.fullPathName.startswith("99_") and o.component.bRepBodies.itemByName("SELECTED_KEYED_SEAT_DEEP_IR_MOUNT")][0]
    body = occ.component.bRepBodies.itemByName("SELECTED_KEYED_SEAT_DEEP_IR_MOUNT")
    T = occ.transform2; Ti = T.copy(); Ti.invert()
    s = TB.copy(body); TB.transform(s, T); v0 = s.volume * 1000
    key = cyl(AX, AY, 60, 90, R_KEY + CLEAR); TB.booleanOperation(key, abox(AX - KEY_FLAT - CLEAR, AX + KEY_FLAT + CLEAR, -40, 40, 0, 90), IN)
    TB.booleanOperation(s, key, DF); v1 = s.volume * 1000
    print("keyhole widened to r %.2f / flats +-%.2f: removed %.2f mm3" % (R_KEY + CLEAR, KEY_FLAT + CLEAR, v0 - v1))
    for sy in (-1, 1):
        a0, a1 = sorted((sy * (FOOT_R - 2.3), sy * (FOOT_ROUT + 1)))
        side = SLOT_HW * math.sqrt(2)
        roof = obox((AX, AY + (a0 + a1) / 2, SLOT_Z1), (S2, 0, S2), (0, 1, 0), side, a1 - a0, side)
        TB.booleanOperation(s, roof, DF)
    v2 = s.volume * 1000
    print("nut slot roofs: removed %.2f mm3; seat lumps %d, %s" % (v1 - v2, s.lumps.count, mm(s)))
    # checks against the port mask, its key and the parts in the seat
    hits = []
    for o in root.allOccurrences:
        if o.childOccurrences.count or o.fullPathName.startswith("99_"): continue
        for b in o.bRepBodies:
            if b.name == "SELECTED_KEYED_SEAT_DEEP_IR_MOUNT": continue
            t = TB.copy(b.nativeObject or b); TB.transform(t, o.transform2)
            if not t.boundingBox.intersects(s.boundingBox): continue
            x = TB.copy(s); TB.booleanOperation(x, t, IN)
            if x.volume * 1000 > 0.05: hits.append("%s %.2f" % (b.name[:32], x.volume * 1000))
    print("hits:", ", ".join(hits) or "none")
    if s.lumps.count != 1: print("ABORT: lumps"); return
    if DRY: print("DRY run: nothing changed"); return
    TB.transform(s, Ti)
    mat, ap = body.material, body.appearance; nb = occ.component.bRepBodies.add(s); body.deleteMe(); nb.name = "SELECTED_KEYED_SEAT_DEEP_IR_MOUNT"
    try: nb.material = mat; nb.appearance = ap
    except Exception: pass
    print("seat mass %.2f g" % (nb.physicalProperties.mass * 1000))
    print("saved", doc.save("v2e: IR seat keyhole clearance 0.35 mm, 45 deg roofs on the foot nut slots"))
