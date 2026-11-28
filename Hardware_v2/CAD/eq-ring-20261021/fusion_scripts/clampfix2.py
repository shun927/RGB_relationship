import adsk.core, adsk.fusion, math
TB = adsk.fusion.TemporaryBRepManager.get()
AX, AY, Z_THR0, Z_THR1, R_CLAMP, CLR, NDIR = 0.47, 0.47, 65.0, 73.0, 12.5, 0.35, 8
THREAD = "C:/path/to/m20x15_ext.smt"
def P3(x, y, z): return adsk.core.Point3D.create(x / 10, y / 10, z / 10)
def moved(dx, dy):
    t = TB.createFromFile(THREAD).item(0); m = adsk.core.Matrix3D.create()
    m.translation = adsk.core.Vector3D.create((AX + dx) / 10, (AY + dy) / 10, (Z_THR0 - 0.5) / 10); TB.transform(t, m); return t
def run(_context: str):
    app = adsk.core.Application.get()
    doc = [x for x in app.documents if x.name.startswith("rgb-ph3-chain-8-eq-ring")][0]
    d = adsk.fusion.Design.cast(doc.products.itemByProductType("DesignProductType")); root = d.rootComponent
    occ = [o for o in root.allOccurrences if o.component.name == "05_IR_COMPLETE_SET"][0]; ir = occ.component
    tool = moved(0, 0)
    for k in range(NDIR):
        a = 2 * math.pi * k / NDIR; TB.booleanOperation(tool, moved(CLR * math.cos(a), CLR * math.sin(a)), adsk.fusion.BooleanTypes.UnionBooleanType)
    c = TB.createCylinderOrCone(P3(AX, AY, Z_THR0), R_CLAMP / 10, P3(AX, AY, Z_THR1 - 0.05), R_CLAMP / 10)
    TB.booleanOperation(c, tool, adsk.fusion.BooleanTypes.DifferenceBooleanType)
    print("new clamp lumps %d vol %.3f cm3" % (c.lumps.count, c.volume)); assert c.lumps.count == 1
    old = [b for b in ir.bRepBodies if b.name == "clamp_M22"][0]; mat, ap = old.material, old.appearance
    nb = ir.bRepBodies.add(c); nb.name = "clamp_M22_new"
    print("added", nb.isValid, nb.volume)
    old.deleteMe(); nb = [b for b in ir.bRepBodies if b.name == "clamp_M22_new"][0]; nb.name = "clamp_M22"; nb.material = mat
    try: nb.appearance = ap
    except Exception: pass
    cl = [b for b in occ.bRepBodies if b.name == "clamp_M22"][0]; pm = [b for b in occ.bRepBodies if b.name.startswith("ORDERED_IR_PORT_MASK")][0]
    print("clamp now vol %.3f, gap to port mask %.3f mm" % (cl.volume, app.measureManager.measureMinimumDistance(cl, pm).value * 10))
    print("saved", doc.save("M20 clamp: radial thread clearance ~0.35 mm (pitch kept)"))
