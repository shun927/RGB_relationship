import adsk.core, adsk.fusion, math
R = 7.8
def run(_context: str):
    app = adsk.core.Application.get()
    doc = [x for x in app.documents if x.name.startswith("rgb-ph3-chain-8-eq-ring")][0]
    d = adsk.fusion.Design.cast(doc.products.itemByProductType("DesignProductType")); root = d.rootComponent
    L = []
    for o in root.allOccurrences:
        if o.childOccurrences.count: continue
        for b in o.bRepBodies:
            if "WS2812B" in b.name:
                c = b.physicalProperties.centerOfMass
                f = max(b.faces, key=lambda f: f.area); ok, n = f.evaluator.getNormalAtPoint(f.pointOnFace)
                if n.x * c.x + n.y * c.y + n.z * c.z < 0: n = adsk.core.Vector3D.create(-n.x, -n.y, -n.z)
                n.normalize(); L.append((o.component.name[:6], adsk.core.Point3D.create(c.x + n.x * 0.2, c.y + n.y * 0.2, c.z + n.z * 0.2), n))
    N = 500; ga = math.pi * (3 - math.sqrt(5)); pts = []
    for i in range(N):
        z = 1 - 2 * (i + 0.5) / N; rr = math.sqrt(1 - z * z); th = ga * i
        pts.append((R * rr * math.cos(th), R * rr * math.sin(th), R * z))
    E = {nm: [0.0] * N for nm, o, n in L}
    for nm, o, n in L:
        for k, (x, y, z) in enumerate(pts):
            dv = adsk.core.Vector3D.create(x - o.x, y - o.y, z - o.z); dist = dv.length; dv.normalize()
            cl = dv.dotProduct(n)
            if cl < math.cos(math.radians(88)): continue
            hp = adsk.core.ObjectCollection.create()
            hits = root.findBRepUsingRay(o, dv, adsk.fusion.BRepEntityTypes.BRepFaceEntityType, -1.0, True, hp)
            blocked = False
            for h in range(hits.count):
                p = hp.item(h); dd = math.sqrt((p.x - o.x) ** 2 + (p.y - o.y) ** 2 + (p.z - o.z) ** 2)
                if 0.01 < dd < dist - 0.01 and not (hits.item(h).body and "WS2812B" in hits.item(h).body.name): blocked = True; break
            if blocked: continue
            E[nm][k] = cl * abs(dv.dotProduct(adsk.core.Vector3D.create(x / R, y / R, z / R))) / (dist * dist)
    valid = [k for k in range(N) if pts[k][2] < 7.0]
    ys = ("LED_03", "LED_05", "LED_06", "LED_08")
    for g in (1.0, 0.85, 0.7, 0.6, 0.5):
        T = [sum(E[nm][k] * (g if nm in ys else 1.0) for nm in E) for k in range(N)]
        mean = sum(T[k] for k in valid) / len(valid); ev = sorted(T[k] / mean for k in valid)
        print("y-side gain %.2f: min %.2f p5 %.2f p95 %.2f p95/p5 %.2f max %.2f" % (g, ev[0], ev[int(.05 * len(ev))], ev[int(.95 * len(ev))], ev[int(.95 * len(ev))] / ev[int(.05 * len(ev))], ev[-1]))
