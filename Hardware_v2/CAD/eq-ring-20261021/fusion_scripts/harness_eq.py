import adsk.core, adsk.fusion, math
TB = adsk.fusion.TemporaryBRepManager.get()
CR = 1.25

def target_design(app):
    doc = [x for x in app.documents if x.name.startswith("rgb-ph3-chain-8-eq-ring")][0]
    if app.activeDocument != doc: doc.activate()
    return adsk.fusion.Design.cast(doc.products.itemByProductType("DesignProductType"))

def P3(p): return adsk.core.Point3D.create(p[0] / 10, p[1] / 10, p[2] / 10)
def add(a, b, s=1.0): return tuple(a[i] + s * b[i] for i in range(3))
def cyl(a, b, r): return TB.createCylinderOrCone(P3(a), r / 10, P3(b), r / 10)
def sph(c, r): return TB.createSphere(P3(c), r / 10)
def pipe(pts, r):
    body = sph(pts[0], r)
    for a, b in zip(pts[:-1], pts[1:]):
        TB.booleanOperation(body, cyl(a, b, r), adsk.fusion.BooleanTypes.UnionBooleanType)
        TB.booleanOperation(body, sph(b, r), adsk.fusion.BooleanTypes.UnionBooleanType)
    return body
def plen(pts): return sum(math.dist(a, b) for a, b in zip(pts[:-1], pts[1:]))

def led_ends(occ):
    bs = {b.name: b for b in occ.bRepBodies}
    pcb = [b for k, b in bs.items() if "PCB" in k][0]; led = [b for k, b in bs.items() if "WS2812" in k][0]
    ph0 = [b for k, b in bs.items() if "PH0" in k][0]
    c = pcb.physicalProperties.centerOfMass; lc = led.physicalProperties.centerOfMass; pc = ph0.physicalProperties.centerOfMass
    f = max(pcb.faces, key=lambda f: f.area); ok, n = f.evaluator.getNormalAtPoint(f.pointOnFace)
    n = (n.x, n.y, n.z)
    if sum((getattr(lc, k) - getattr(c, k)) * n[i] for i, k in enumerate("xyz")) < 0: n = tuple(-x for x in n)
    C = (c.x * 10, c.y * 10, c.z * 10)
    a = (pc.x * 10 - C[0], pc.y * 10 - C[1], pc.z * 10 - C[2]); d = sum(a[i] * n[i] for i in range(3))
    a = tuple(a[i] - d * n[i] for i in range(3)); L = math.sqrt(sum(x * x for x in a)); a = tuple(x / L for x in a)
    e0 = add(add(C, a, 14.3), n, -3.2); e1 = add(add(C, a, -14.3), n, -3.2)
    return [(e0, a), (e1, tuple(-x for x in a))]       # (end point, outward plug axis)

def bulge(p, q, push, dz=0.0):
    m = tuple((p[k] + q[k]) / 2 for k in range(3)); r = math.hypot(m[0], m[1])
    return (m[0] * (r + push) / r, m[1] * (r + push) / r, m[2] + dz)

def run(_context: str):
    app = adsk.core.Application.get(); d = target_design(app); root = d.rootComponent
    old = [o for o in root.occurrences if o.component.name == "40_HARNESS_EQ"]
    if old: old[0].deleteMe()
    occ = {o.component.name: o for o in root.allOccurrences}
    ends = {i: led_ends(occ["LED_%02d_CONNECTOR_SET" % i]) for i in range(1, 9)}
    chain = [3, 7, 4, 8, 5, 2, 1, 6]
    J2 = (0.0, 26.05, 18.2); J3 = (-14.5, -15.0, 18.2)
    routes = {}
    # J2 -> nearest end of the first LED
    first = min(ends[chain[0]], key=lambda e: math.dist(e[0], J2))
    p_exit = add(first[0], first[1], 4.0)
    routes["C1 J2 -> LED%02d" % chain[0]] = [J2, (J2[0], J2[1], 24.0), bulge((J2[0], J2[1], 24.0), p_exit, 3.0), p_exit, first[0]]
    used = {chain[0]: first}
    for a_i, b_i in zip(chain[:-1], chain[1:]):
        out_end = [e for e in ends[a_i] if e is not used[a_i]][0]
        nb = min(ends[b_i], key=lambda e: math.dist(e[0], out_end[0]))
        p, q = add(out_end[0], out_end[1], 4.0), add(nb[0], nb[1], 4.0)
        cands = [[out_end[0], p, bulge(p, q, -4.0), q, nb[0]], [out_end[0], p, bulge(p, q, -2.0), q, nb[0]],
                 [out_end[0], p, bulge(p, q, -4.0, -6.0), q, nb[0]], [out_end[0], p, bulge(p, q, -4.0, 6.0), q, nb[0]],
                 [out_end[0], p, bulge(p, q, 0.0), q, nb[0]], [out_end[0], p, bulge(p, q, 5.0), q, nb[0]]]
        for dz in (-9.0, 9.0, -13.0, 13.0):
            cands.append([out_end[0], p, bulge(p, q, 7.0, dz), q, nb[0]])
            m = bulge(p, q, 7.0, dz); cands.append([out_end[0], p, (p[0], p[1], m[2]), m, (q[0], q[1], m[2]), q, nb[0]])
        sx = 1 if (p[0] + q[0]) > 0 else -1; sy = 1 if (p[1] + q[1]) > 0 else -1
        for zc in (min(p[2], q[2]) - 4.0, max(p[2], q[2]) + 4.0):
            for (cxo, cyo) in ((36.0, 48.0), (40.0, 52.0)):
                cp = (sx * cxo, sy * cyo, zc)
                cands.append([out_end[0], p, (p[0], p[1], zc), cp, (q[0], q[1], zc), q, nb[0]])
                cands.append([out_end[0], p, cp, q, nb[0]])
        routes["C LED%02d -> LED%02d" % (a_i, b_i)] = cands
        used[b_i] = nb
    routes["IR J3 -> IR head"] = [J3, (-14.5, -15.0, 19.5), (-10.5, -9.5, 22.0), (-6.0, -3.0, 30.0), (-2.0, -1.0, 45.0), (-1.0, -1.0, 49.0)]
    routes["BAT battery lead -> J1 (inside pocket)"] = [(-20.0, -28.5, 1.0), (-20.0, -32.0, 1.0), (-20.0, -32.0, 13.0), (-13.0, -29.5, 19.0),
                                                       (-7.0, -24.45, 17.5)]
    obs = []
    for x in root.allOccurrences:
        if x.childOccurrences.count: continue
        for b in x.bRepBodies: obs.append((x.component.name, b))
    print("cable, path_mm, suggested_cut_mm, collisions")
    pipes = []
    def collide(body):
        hits = []
        for on, b in obs:
            if not body.boundingBox.intersects(b.boundingBox): continue
            if "PH" in b.name or "_ENVELOPE" in b.name and ("J1" in b.name or "J2" in b.name or "J3" in b.name) or "TAIL_ASSUMED" in b.name or "BATTERY_MAX" in b.name: continue
            t1 = TB.copy(body); TB.booleanOperation(t1, TB.copy(b), adsk.fusion.BooleanTypes.IntersectionBooleanType)
            if t1.volume * 1000 > 0.02: hits.append("%s/%s %.2f" % (on, b.name, t1.volume * 1000))
        return hits
    for name, pts in routes.items():
        r = 1.5 if name.startswith("BAT") else CR
        cand = pts if isinstance(pts[0], list) else [pts]
        best = None
        for c_pts in cand:
            body = pipe(c_pts, r); hits = collide(body)
            if best is None or len(hits) < len(best[2]) or (not hits and plen(c_pts) < plen(best[0])): best = (c_pts, body, hits)
            if not hits: break
        pts, body, hits = best
        L = plen(pts)
        print("%-40s %6.1f %6.0f %s" % (name, L, math.ceil((L * 1.15 + 20) / 5) * 5, hits if hits else "none"))
        pipes.append((name, body))
    o = root.occurrences.addNewComponent(adsk.core.Matrix3D.create()); o.component.name = "40_HARNESS_EQ"
    c = o.component
    if d.designType == adsk.fusion.DesignTypes.DirectDesignType:
        for nm, b in pipes: c.bRepBodies.add(b)
    else:
        bf = c.features.baseFeatures.add(); bf.startEdit()
        for nm, b in pipes: c.bRepBodies.add(b, bf)
        bf.finishEdit()
    for i, (nm, b) in enumerate(pipes): c.bRepBodies.item(i).name = "HARNESS_" + nm.split(" ")[0] + "_%d" % i
