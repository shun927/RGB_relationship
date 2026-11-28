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
                n.normalize(); L.append((o.component.name, adsk.core.Point3D.create(c.x + n.x * 0.2, c.y + n.y * 0.2, c.z + n.z * 0.2), n))
    print("LED (name, pos mm, aim elev deg, dist to shell along aim mm, min dist to shell mm)")
    for nm, p, n in L:
        # distance to the sphere along the aim direction
        b = p.x * n.x + p.y * n.y + p.z * n.z; cc = p.x ** 2 + p.y ** 2 + p.z ** 2 - R * R; t = -b + math.sqrt(b * b - cc)
        print("  %s (%.1f, %.1f, %.1f) elev %.0f  along-aim %.1f  min %.1f" % (nm[:6], p.x * 10, p.y * 10, p.z * 10, math.degrees(math.asin(n.z)), t * 10, (R - math.sqrt(p.x ** 2 + p.y ** 2 + p.z ** 2)) * 10))
    N = 500; ga = math.pi * (3 - math.sqrt(5)); cat = {}
    for i in range(N):
        z = 1 - 2 * (i + 0.5) / N
        if z < math.sin(math.radians(50)): continue
        rr = math.sqrt(1 - z * z); th = ga * i; q = (R * rr * math.cos(th), R * rr * math.sin(th), R * z)
        for nm, o, n in L:
            dv = adsk.core.Vector3D.create(q[0] - o.x, q[1] - o.y, q[2] - o.z); dist = dv.length; dv.normalize()
            if dv.dotProduct(n) < math.cos(math.radians(88)): continue
            hp = adsk.core.ObjectCollection.create()
            hits = root.findBRepUsingRay(o, dv, adsk.fusion.BRepEntityTypes.BRepFaceEntityType, -1.0, True, hp)
            for h in range(hits.count):
                p = hp.item(h); dd = math.sqrt((p.x - o.x) ** 2 + (p.y - o.y) ** 2 + (p.z - o.z) ** 2)
                if 0.01 < dd < dist - 0.01:
                    e = hits.item(h); bn = e.body.name if e.body else "?"
                    if "WS2812B" in bn or bn.endswith("_A"): continue
                    if bn == "EQ_FRAME_RING_HUB":
                        zz = p.z * 10; r = math.hypot(p.x, p.y) * 10
                        part = "hub(z>52)" if zz > 52 else ("ring/seat(z<12)" if zz < 12 else "leg(12<z<52)")
                    else: part = bn
                    cat[part] = cat.get(part, 0) + 1; break
    print("top-cap (lat>=50) blocked rays by part:", sorted(cat.items(), key=lambda t: -t[1]))
