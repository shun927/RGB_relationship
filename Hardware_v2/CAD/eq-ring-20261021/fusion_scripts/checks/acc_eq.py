def target_design(app):
    import adsk.core, adsk.fusion
    doc = [x for x in app.documents if x.name.startswith("rgb-ph3-chain-8-eq-ring")][0]
    if app.activeDocument != doc: doc.activate()
    return adsk.fusion.Design.cast(doc.products.itemByProductType("DesignProductType"))
import adsk.core, adsk.fusion, math
TB = adsk.fusion.TemporaryBRepManager.get()
I = adsk.fusion.BooleanTypes.IntersectionBooleanType
def wbox(x0, y0, z0, x1, y1, z1):
    return TB.createBox(adsk.core.OrientedBoundingBox3D.create(adsk.core.Point3D.create((x0+x1)/20, (y0+y1)/20, (z0+z1)/20), adsk.core.Vector3D.create(1,0,0), adsk.core.Vector3D.create(0,1,0), (x1-x0)/10, (y1-y0)/10, (z1-z0)/10))
def lbox(L2W, t0, t1, v0, v1, n0, n1):
    b = TB.createBox(adsk.core.OrientedBoundingBox3D.create(adsk.core.Point3D.create((t0+t1)/20, (v0+v1)/20, (n0+n1)/20), adsk.core.Vector3D.create(1,0,0), adsk.core.Vector3D.create(0,1,0), (t1-t0)/10, (v1-v0)/10, (n1-n0)/10))
    TB.transform(b, L2W); return b
def wcyl(x, y, z0, z1, r):
    return TB.createCylinderOrCone(adsk.core.Point3D.create(x/10, y/10, z0/10), r/10, adsk.core.Point3D.create(x/10, y/10, z1/10), r/10)
def ledframe(occ):
    bs = {b.name: b for b in occ.bRepBodies}
    pcb = [b for k, b in bs.items() if "PCB" in k][0]; led = [b for k, b in bs.items() if "WS2812" in k][0]
    ph0 = [b for k, b in bs.items() if "PH0" in k][0]
    c = pcb.physicalProperties.centerOfMass; lc = led.physicalProperties.centerOfMass; pc = ph0.physicalProperties.centerOfMass
    f = max(pcb.faces, key=lambda f: f.area); ok, n = f.evaluator.getNormalAtPoint(f.pointOnFace)
    if (lc.x-c.x)*n.x + (lc.y-c.y)*n.y + (lc.z-c.z)*n.z < 0: n = adsk.core.Vector3D.create(-n.x, -n.y, -n.z)
    n.normalize()
    a = adsk.core.Vector3D.create(pc.x-c.x, pc.y-c.y, pc.z-c.z); d = a.dotProduct(n)
    a = adsk.core.Vector3D.create(a.x-d*n.x, a.y-d*n.y, a.z-d*n.z); a.normalize()
    m = adsk.core.Matrix3D.create(); m.setWithCoordinateSystem(c, a, n.crossProduct(a), n); return m

def run(_context: str):
    app = adsk.core.Application.get(); d = target_design(app); root = d.rootComponent
    solids = []
    for o in root.allOccurrences:
        if o.childOccurrences.count or not o.isVisible: continue
        for b in o.bRepBodies: solids.append((o.component.name, b.name, b))
    def hits(tool, skip=()):
        out = []
        for on, bn, b in solids:
            if any(s in on or s in bn for s in skip): continue
            if not tool.boundingBox.intersects(b.boundingBox): continue
            x = TB.copy(tool); TB.booleanOperation(x, TB.copy(b), I)
            if x.volume * 1000 > 0.05: out.append("%s/%s %.1f" % (on, bn, x.volume * 1000))
        return out or "clear"
    print("J1 plug pull + fingers (14x12 above board to z36):", hits(wbox(-14, -30.5, 16.5, 0, -18.5, 36), ("J1_ENVELOPE", "04_CENTRAL")))
    print("J2 plug pull + fingers:", hits(wbox(-7, 20.5, 16.5, 7, 30.5, 36), ("J2_ENVELOPE", "04_CENTRAL")))
    print("J3 plug pull + fingers:", hits(wbox(-21, -23, 16.5, -8, -7, 36), ("J3_ENVELOPE", "04_CENTRAL")))
    print("SW1 lever access (above, 10x14 to z36):", hits(wbox(0.5, -29, 17.3, 10.5, -17, 36), ("04_CENTRAL",)))
    for k, (x, y) in enumerate(((15.5, 20.0), (15.5, -20.0))):
        print("PCB M2 screwdriver axis %d (d4, to z70):" % k, hits(wcyl(x, y, 12.0, 70.0, 2.0), ("04_CENTRAL",)))
    for (x, y) in ((30.4, 0.0), (-30.4, 0.0), (0.0, 40.1), (0.0, -42.5)):
        print("mid-side M3 driver from below (%.1f,%.1f) d6, z-60..-4.5:" % (x, y), hits(wcyl(x, y, -60.0, -4.5, 3.0), ("40_HARNESS",)))
    for k, bx in {"USB plug corridor": (19.6, -8.5, 18, 47, 3.5, 29), "USB cable down": (44, -8.5, -50, 58, 3.5, 29)}.items():
        print(k, hits(wbox(*bx), ("04_CENTRAL",)))
    for i in range(1, 9):
        L = ledframe([o for o in root.allOccurrences if o.component.name == "LED_%02d_CONNECTOR_SET" % i][0])
        nut = [round(sum(1 for _ in [0]) and 0, 1)]
        res = []
        for (tt, vv) in ((-6, 7), (6, -7)):
            t0, t1 = (tt, tt + 18.0) if tt > 0 else (tt - 18.0, tt)
            r = hits(lbox(L, t0, t1, vv - 2.0, vv + 2.0, -4.3, -2.4), ("LED_%02d" % i,))
            res.append(r if r == "clear" else r[:2])
        plug = [hits(lbox(L, 12.4, 24.0, -4.5, 4.5, -6.5, 0.5), ("LED_%02d" % i,)), hits(lbox(L, -24.0, -12.4, -4.5, 4.5, -6.5, 0.5), ("LED_%02d" % i,))]
        front = hits(lbox(L, -2.5, 2.5, -2.5, 2.5, 2.4, 25.0))
        print("LED_%02d nut paths %s | plug exits %s | front of LED %s" % (i, res, plug, front))
