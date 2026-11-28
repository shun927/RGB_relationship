import adsk.core, adsk.fusion, math
TB = adsk.fusion.TemporaryBRepManager.get()
def run(_context: str):
    app = adsk.core.Application.get()
    doc = [x for x in app.documents if x.name.startswith("rgb-ph3-chain-8-eq-ring")][0]
    d = adsk.fusion.Design.cast(doc.products.itemByProductType("DesignProductType")); root = d.rootComponent
    occ = [o for o in root.allOccurrences if o.component.name == "05_IR_COMPLETE_SET"][0]
    cl = [b for b in occ.bRepBodies if b.name == "clamp_M22"][0]; pm = [b for b in occ.bRepBodies if b.name.startswith("ORDERED_IR_PORT_MASK")][0]
    for dr in (0.15, 0.25, 0.30):
        worst = 0.0
        for k in range(12):
            a = 2 * math.pi * k / 12; t = TB.copy(pm); m = adsk.core.Matrix3D.create(); m.translation = adsk.core.Vector3D.create(dr * math.cos(a) / 10, dr * math.sin(a) / 10, 0); TB.transform(t, m)
            TB.booleanOperation(t, TB.copy(cl), adsk.fusion.BooleanTypes.IntersectionBooleanType)
            worst = max(worst, t.volume * 1000 if t else 0)
        print("port mask shifted %.2f mm sideways: worst overlap with clamp %.4f mm3" % (dr, worst))
