import adsk.core, adsk.fusion, math
DOC_PREFIX = "rgb-ph3-chain-8-eq-ring"           # "" = unsaved concept document
FRAME = ["EQ_FRAME_RING_HUB", "EQ_CENTRAL_CASE", "EQ_FASTENERS", "40_HARNESS_EQ"]                # component names treated as "frame" (hidden for the reference run)
SKIP = ["99_COMPARE"]                  # components hidden in both runs (old reference parts, harness)
R = 7.8

def get_design(app):
    if DOC_PREFIX:
        doc = [x for x in app.documents if x.name.startswith(DOC_PREFIX)][0]
    else:
        doc = [x for x in app.documents if not x.isSaved][0]
    if app.activeDocument != doc: doc.activate()
    return adsk.fusion.Design.cast(doc.products.itemByProductType("DesignProductType"))

def leaves(root):
    return [o for o in root.allOccurrences if o.childOccurrences.count == 0]

def run(_context: str):
    app = adsk.core.Application.get(); d = get_design(app); root = d.rootComponent
    for o in root.allOccurrences:
        if o.childOccurrences.count: o.isLightBulbOn = not any(s in o.component.name for s in SKIP)
    L = []
    for o in leaves(root):
        for b in o.bRepBodies:
            if "WS2812B" in b.name:
                c = b.physicalProperties.centerOfMass
                f = max(b.faces, key=lambda f: f.area); ok, n = f.evaluator.getNormalAtPoint(f.pointOnFace)
                if n.x * c.x + n.y * c.y + n.z * c.z < 0: n = adsk.core.Vector3D.create(-n.x, -n.y, -n.z)
                n.normalize()
                L.append((adsk.core.Point3D.create(c.x + n.x * 0.2, c.y + n.y * 0.2, c.z + n.z * 0.2), n))
    N = 500; pts = []; ga = math.pi * (3 - math.sqrt(5))
    for i in range(N):
        z = 1 - 2 * (i + 0.5) / N; rr = math.sqrt(1 - z * z); th = ga * i
        pts.append((R * rr * math.cos(th), R * rr * math.sin(th), R * z))
    def illum(hide_frame):
        for o in leaves(root):
            nm = o.component.name
            o.isLightBulbOn = not any(s in nm for s in SKIP) and not (hide_frame and nm in FRAME)
        E = [0.0] * N; blk = {}; pb = [dict() for _ in range(N)]
        for (o, n) in L:
            for k, (x, y, z) in enumerate(pts):
                dv = adsk.core.Vector3D.create(x - o.x, y - o.y, z - o.z); dist = dv.length; dv.normalize()
                cl = dv.dotProduct(n)
                if cl < math.cos(math.radians(88)): continue
                hp = adsk.core.ObjectCollection.create()
                hits = root.findBRepUsingRay(o, dv, adsk.fusion.BRepEntityTypes.BRepFaceEntityType, -1.0, True, hp)
                bl = None
                for h in range(hits.count):
                    p = hp.item(h); dd = math.sqrt((p.x - o.x) ** 2 + (p.y - o.y) ** 2 + (p.z - o.z) ** 2)
                    if 0.01 < dd < dist - 0.01:
                        e = hits.item(h); bn = e.body.name if e.body else "?"
                        if "WS2812B" in bn: continue
                        bl = bn; break
                if bl:
                    blk[bl] = blk.get(bl, 0) + 1; w = cl * abs(adsk.core.Vector3D.create(x / R, y / R, z / R).dotProduct(dv)) / (dist * dist); pb[k][bl] = pb[k].get(bl, 0) + w; continue
                sn = adsk.core.Vector3D.create(x / R, y / R, z / R)
                E[k] += cl * abs(dv.dotProduct(sn)) / (dist * dist)
        return E, blk, pb
    Ef, blk, pb = illum(False)
    En, _, _ = illum(True)
    for o in leaves(root):
        o.isLightBulbOn = not any(s in o.component.name for s in SKIP)
    valid = [k for k in range(N) if pts[k][2] < 7.0]
    mean = sum(Ef[k] for k in valid) / len(valid)
    ev = sorted(Ef[k] / mean for k in valid)
    print("light: min %.2f p5 %.2f p95/p5 %.2f" % (ev[0], ev[int(.05 * len(ev))], ev[int(.95 * len(ev))] / ev[int(.05 * len(ev))]))
    for a, b in [(-90, -45), (-45, -10), (-10, 10), (10, 45), (45, 90)]:
        ks = [k for k in valid if a <= math.degrees(math.asin(pts[k][2] / R)) < b]
        e = [Ef[k] / mean for k in ks]
        print("  lat %4d..%3d: min %.2f avg %.2f max %.2f" % (a, b, min(e), sum(e) / len(e), max(e)))
    depth = [1 - Ef[k] / En[k] for k in valid if En[k] > 0]
    print("frame shadow depth: max %.0f%%, mean %.1f%%, area >5%% %.0f%%, >15%% %.0f%%, >30%% %.0f%%" % (
        100 * max(depth), 100 * sum(depth) / len(depth), 100 * sum(1 for x in depth if x > .05) / len(depth),
        100 * sum(1 for x in depth if x > .15) / len(depth), 100 * sum(1 for x in depth if x > .30) / len(depth)))
    print("blocked rays by body:", sorted(blk.items(), key=lambda t: -t[1])[:10])

    # --- diagnostics over the whole shell (except the IR window at the top) ---
    allk = [k for k in range(N) if math.hypot(pts[k][0], pts[k][1]) > 1.2 or pts[k][2] < 0]
    rows = []
    for k in allk:
        if En[k] <= 0: continue
        dpt = 1 - Ef[k] / En[k]
        lat = math.degrees(math.asin(pts[k][2] / R)); lon = math.degrees(math.atan2(pts[k][1], pts[k][0]))
        top = sorted(pb[k].items(), key=lambda t: -t[1])[:2]
        rows.append((dpt, lat, lon, [(n, round(w / En[k] * 100)) for n, w in top]))
    rows.sort(key=lambda r: -r[0])
    print("deepest shadows (whole shell, %d pts):" % len(rows))
    for r in rows[:14]: print("  depth %3.0f%% lat %5.1f lon %6.1f  by %s" % (100 * r[0], r[1], r[2], r[3]))
    cap = [r for r in rows if r[1] >= 50]
    print("top cap lat>=50: n %d, max %.0f%%, mean %.1f%%" % (len(cap), 100 * max(r[0] for r in cap), 100 * sum(r[0] for r in cap) / len(cap)))
    att = {}
    for k in allk:
        if En[k] <= 0: continue
        for n, w in pb[k].items(): att[n] = att.get(n, 0) + w / En[k]
    tot = sum(att.values())
    print("shadow share by body (all blockers):", [(n, "%.0f%%" % (100 * v / tot)) for n, v in sorted(att.items(), key=lambda t: -t[1])[:10]])
    m2 = sum(Ef[k] for k in allk) / len(allk)
    br = sorted(((Ef[k] / m2, k) for k in allk), reverse=True)[:6]
    for v, k in br:
        x, y, z = pts[k]; dmin = min(math.dist((x, y, z), (o.x, o.y, o.z)) for o, n in L) * 10
        print("  hot %.2f lat %5.1f lon %6.1f nearest LED %.1f mm" % (v, math.degrees(math.asin(z / R)), math.degrees(math.atan2(y, x)), dmin))
