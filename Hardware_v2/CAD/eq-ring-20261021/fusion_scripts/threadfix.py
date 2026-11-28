# v45 lessons applied to the M20x1.5 pair: 1.4 mm 45deg entry cones on both clamp faces, 1.4 mm lead-in taper on the
# neck tip, 6 shallow finger flutes on the clamp (ring is only D25, so flutes are 0.35 mm deep; wall at flute >= 1.8 mm).
import adsk.core, adsk.fusion, math
DRY = __DRY__
TB = adsk.fusion.TemporaryBRepManager.get()
UN = adsk.fusion.BooleanTypes.UnionBooleanType; DF = adsk.fusion.BooleanTypes.DifferenceBooleanType; IN = adsk.fusion.BooleanTypes.IntersectionBooleanType
AX, AY, Z0, Z1, R_CLAMP = 0.47, 0.47, 65.0, 72.95, 12.5
def P3(x, y, z): return adsk.core.Point3D.create(x / 10, y / 10, z / 10)
def cone(z0, r0, z1, r1): return TB.createCylinderOrCone(P3(AX, AY, z0), r0 / 10, P3(AX, AY, z1), r1 / 10)
def run(_context: str):
    app = adsk.core.Application.get()
    doc = [x for x in app.documents if x.name.startswith("rgb-ph3-chain-8-eq-ring")][0]
    if app.activeDocument != doc: doc.activate()
    d = adsk.fusion.Design.cast(doc.products.itemByProductType("DesignProductType")); root = d.rootComponent
    occ = [o for o in root.allOccurrences if o.component.name == "05_IR_COMPLETE_SET"][0]; ir = occ.component
    get = lambda n: [b for b in ir.bRepBodies if b.name == n][0]
    cl_old, pm_old = get("clamp_M22"), get("ORDERED_IR_PORT_MASK_TX4p4_RX6p2")
    cl = TB.copy(cl_old); pm = TB.copy(pm_old); v_cl, v_pm = cl.volume * 1000, pm.volume * 1000
    # clamp: entry cones (45 deg), 1.4 mm deep, entry D21.6 at both faces
    TB.booleanOperation(cl, cone(Z0 - 0.01, 10.81, Z0 + 1.4, 9.4), DF)
    TB.booleanOperation(cl, cone(Z1 + 0.01, 10.81, Z1 - 1.4, 9.4), DF)
    # clamp: 6 finger flutes (r 1.6 cylinders, 0.35 mm into the D25 wall), kept 1.6 mm away from both faces
    for k in range(6):
        a = 2 * math.pi * k / 6 + math.pi / 6; cx, cy = AX + (R_CLAMP + 1.6 - 0.35) * math.cos(a), AY + (R_CLAMP + 1.6 - 0.35) * math.sin(a)
        TB.booleanOperation(cl, TB.createCylinderOrCone(P3(cx, cy, Z0 + 1.6), 0.16, P3(cx, cy, Z1 - 1.6), 0.16), DF)
    # neck tip: 1.4 mm lead-in taper from r 9.0 at the tip to the thread crest
    ring = TB.createCylinderOrCone(P3(AX, AY, Z0 - 0.1), 1.2, P3(AX, AY, Z0 + 1.4), 1.2)
    TB.booleanOperation(ring, cone(Z0 - 0.1, 8.9, Z0 + 1.4, 10.4), DF)
    TB.booleanOperation(pm, ring, DF)
    print("clamp %.1f -> %.1f mm3 lumps %d | port mask %.1f -> %.1f mm3 lumps %d" % (v_cl, cl.volume * 1000, cl.lumps.count, v_pm, pm.volume * 1000, pm.lumps.count))
    assert cl.lumps.count == 1 and pm.lumps.count == 1
    # thinnest clamp wall: radial distance from the flute bottom to the thread root (r_A 9.925+0.35)
    print("wall at flute bottom ~ %.2f mm (12.5-0.35-(9.925+0.35)); wall at face ~ %.2f mm" % (12.5 - 0.35 - 10.275, 12.5 - 10.81))
    worst = 0.0
    for k in range(12):
        a = 2 * math.pi * k / 12
        for dr in (0.25,):
            t = TB.copy(pm); m = adsk.core.Matrix3D.create(); m.translation = adsk.core.Vector3D.create(dr * math.cos(a) / 10, dr * math.sin(a) / 10, 0); TB.transform(t, m)
            TB.booleanOperation(t, TB.copy(cl), IN); worst = max(worst, t.volume * 1000 if t else 0)
    print("port mask shifted 0.25 mm sideways: worst overlap with clamp %.4f mm3" % worst)
    if DRY: print("DRY run: nothing changed"); return
    for old, t in ((cl_old, cl), (pm_old, pm)):
        n, mat, ap = old.name, old.material, old.appearance
        nb = ir.bRepBodies.add(t); nb.name = n + "_tmp"; old.deleteMe(); nb = get(n + "_tmp"); nb.name = n; nb.material = mat
        try: nb.appearance = ap
        except Exception: pass
    print("saved", doc.save("M20 pair: v45 lessons (entry cones, lead-in taper, finger flutes)"))
