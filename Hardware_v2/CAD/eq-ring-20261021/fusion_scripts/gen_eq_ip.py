# Equator-ring concept model (visual + interference check). Builds into a NEW unsaved document.
import adsk.core, adsk.fusion, math

P = dict(z_c=5.0, z_off=2.0, aim=55.0, back=18.0, y1=18.0, x1=14.5, leg_in=0.0, mount_out=2.0, yaw=25.0, yaw_x=25.0, back_x=24.6, back_y=22.0, leg_r=2.0,
         ring_cx=28.4, ring_cy=38.1, ring_cyn=40.5, ring_w=5.0, ring_t=4.0,
         case_yn=35.8, pocket_x0=-24.0, pocket_x1=-9.0, hook_y=(24.0, -25.0),
         strut_r=2.75, node_r=3.75,
         hub_z0=53.3, hub_z1=57.0, hub_R=23.0, hub_hole=14.0, ir_screw_y=18.0,
         case_x=25.1, case_y=30.5, case_cr=3.0, wall=1.8, floor_z0=-7.2, floor_t=2.0, case_top=8.65,
         pad_R=5.5, m3_hole=3.4, m3_nut_af=5.7, m3_nut_t=2.6,
         pcb_boss=((15.5, 20.0), (15.5, -20.0)), boss_R=3.0, m2_hole=2.4, m2_nut_af=4.3,
         bat_x0=-15.0, bat_x1=4.0)

def cm(v): return v / 10.0
def P3(x, y, z): return adsk.core.Point3D.create(cm(x), cm(y), cm(z))
def V3(x, y, z): return adsk.core.Vector3D.create(x, y, z)
TB = adsk.fusion.TemporaryBRepManager.get()
UN = adsk.fusion.BooleanTypes.UnionBooleanType
DF = adsk.fusion.BooleanTypes.DifferenceBooleanType
IN = adsk.fusion.BooleanTypes.IntersectionBooleanType

def box(cx, cy, cz, lx, ly, lz, xd=(1, 0, 0), yd=(0, 1, 0)):
    return TB.createBox(adsk.core.OrientedBoundingBox3D.create(P3(cx, cy, cz), V3(*xd), V3(*yd), cm(lx), cm(ly), cm(lz)))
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
def rrect(hx, hy, r, z0, z1):
    zc = (z0 + z1) / 2; h = z1 - z0
    b = box(0, 0, zc, 2 * (hx - r), 2 * hy, h); union(b, box(0, 0, zc, 2 * hx, 2 * (hy - r), h))
    for sx in (-1, 1):
        for sy in (-1, 1):
            union(b, cyl((sx * (hx - r), sy * (hy - r), z0), (sx * (hx - r), sy * (hy - r), z1), r))
    return b
def rrect2(x0, x1, y0, y1, r, z0, z1):
    """rounded rectangle prism spanning x0..x1, y0..y1"""
    zc = (z0 + z1) / 2; h = z1 - z0; cx = (x0 + x1) / 2; cy = (y0 + y1) / 2
    b = box(cx, cy, zc, x1 - x0 - 2 * r, y1 - y0, h); union(b, box(cx, cy, zc, x1 - x0, y1 - y0 - 2 * r, h))
    for x in (x0 + r, x1 - r):
        for y in (y0 + r, y1 - r):
            union(b, cyl((x, y, z0), (x, y, z1), r))
    return b
def xform(b, m): TB.transform(b, m); return b
def mat_local(C, t, v, n):
    m = adsk.core.Matrix3D.create(); m.setWithCoordinateSystem(P3(*C), V3(*t), V3(*v), V3(*n)); return m
def lp(C, t, v, n, a, b, c): return tuple(C[i] + a * t[i] + b * v[i] + c * n[i] for i in range(3))
def strut(a, b, r=None):
    r = r or P["strut_r"]
    return union(cyl(a, b, r), sph(a, r), sph(b, r))

def spots():
    """8 LED frames around the ring: two per side, alternating up / down."""
    ce = math.cos(math.radians(P["aim"])); off = P["back_y"] * ce; offx = P["back_x"] * ce
    s = [((P["ring_cx"] + offx, -P["y1"]), 0, -P["y1"]), ((P["ring_cx"] + offx, P["y1"]), 0, P["y1"]),
         ((P["x1"], P["ring_cy"] + off), 90, P["x1"]), ((-P["x1"], P["ring_cy"] + off), 90, -P["x1"]),
         ((-P["ring_cx"] - offx, P["y1"]), 180, P["y1"]), ((-P["ring_cx"] - offx, -P["y1"]), 180, -P["y1"]),
         ((-P["x1"], -P["ring_cyn"] - off), 270, -P["x1"]), ((P["x1"], -P["ring_cyn"] - off), 270, P["x1"])]
    out = []
    for k, ((x, y), naz, along) in enumerate(s):
        up = (k % 2 == 1)
        z = P["z_c"] + (P["z_off"] if up else -P["z_off"])
        if naz in (0, 180):
            yw = (P["yaw_x"] if y > 0 else -P["yaw_x"]) * (1 if naz == 0 else -1)
        else:
            yw = (-P["yaw"] if x > 0 else P["yaw"]) * (1 if naz == 90 else -1)
        a = math.radians(naz + yw); aa = math.radians(P["aim"] if up else -P["aim"])
        n = (math.cos(aa) * math.cos(a), math.cos(aa) * math.sin(a), math.sin(aa))
        t = (-math.sin(a), math.cos(a), 0.0)
        v = (n[1] * t[2] - n[2] * t[1], n[2] * t[0] - n[0] * t[2], n[0] * t[1] - n[1] * t[0])
        if naz in (90, 270):
            t, v = v, (-t[0], -t[1], -t[2])
        ring_pt = {0: (P["ring_cx"], along), 90: (along, P["ring_cy"]), 180: (-P["ring_cx"], along), 270: (along, -P["ring_cyn"])}[naz]
        out.append(((x, y, z), t, v, n, (ring_pt[0], ring_pt[1], P["z_c"]), up))
    return out

def mount_pts():
    o = P["mount_out"]
    return [(P["ring_cx"] + o, 0.0), (-P["ring_cx"] - o, 0.0), (0.0, P["ring_cy"] + o), (0.0, -P["ring_cyn"] - o)]

def seat_local():
    s = box(0, 0, -3.2, 18, 20, 4.8)
    c = None
    for sx in (-1, 1):
        sl = box(sx * 6.9, 0, -3.2, 5.6, 8.6, 7.0); c = sl if c is None else union(c, sl)
    for (a, b) in ((-6.0, 7.0), (6.0, -7.0)):
        union(c, cyl((a, b, -8.0), (a, b, 1.0), 1.2))
        union(c, hexp(a, b, -4.4, -2.3, P["m2_nut_af"], rot=0))
        sg = 1 if a > 0 else -1
        union(c, box(a + sg * 3.0, b, -3.35, 6.0, P["m2_nut_af"], 2.1))
    return s, c

def build_frame():
    zc0, zc1 = P["z_c"] - P["ring_t"] / 2, P["z_c"] + P["ring_t"] / 2
    w2 = P["ring_w"] / 2
    body = cut(rrect2(-P["ring_cx"] - w2, P["ring_cx"] + w2, -P["ring_cyn"] - w2, P["ring_cy"] + w2, 6.0, zc0, zc1),
               rrect2(-P["ring_cx"] + w2, P["ring_cx"] - w2, -P["ring_cyn"] + w2, P["ring_cy"] - w2, 2.0, zc0 - 1, zc1 + 1))
    cutters = []
    for (cx, cy) in mount_pts():
        L = math.hypot(cx, cy); d = (cx / L, cy / L)
        union(body, cyl((cx, cy, zc0), (cx, cy, zc1), 4.5))                      # outward ear, inner edge = ring inner edge
        bc = (cx - d[0] * 2.25, cy - d[1] * 2.25)
        union(body, box(bc[0], bc[1], (zc0 + zc1) / 2, 4.5 if abs(d[0]) > 0.5 else 9.0, 9.0 if abs(d[0]) > 0.5 else 4.5, zc1 - zc0))
        cutters.append(cyl((cx, cy, zc0 - 1), (cx, cy, zc1 + 1), P["m3_hole"] / 2))
        cutters.append(hexp(cx, cy, zc1 - P["m3_nut_t"], zc1 + 1, P["m3_nut_af"]))
    for sx in (-1, 1):
        for sy in (-1, 1):
            cx, cy = sx * P["ring_cx"], sy * P["ring_cy"]
            az = math.atan2(cy, cx)
            union(body, strut((17 * math.cos(az), 17 * math.sin(az), P["hub_z0"]), (cx, cy, zc1 - 0.5), P["leg_r"]))
    union(body, cyl((0, 0, P["hub_z0"]), (0, 0, P["hub_z1"]), P["hub_R"]))
    cutters.append(cyl((0, 0, P["hub_z0"] - 1), (0, 0, P["hub_z1"] + 1), P["hub_hole"] / 2))
    for sy in (-1, 1):
        cutters.append(cyl((0, sy * P["ir_screw_y"], P["hub_z0"] - 1), (0, sy * P["ir_screw_y"], P["hub_z1"] + 1), 1.2))
    for C, t, v, n, rp, up in spots():
        s, c = seat_local(); m = mat_local(C, t, v, n)
        union(body, xform(s, m)); cutters.append(xform(c, m))
        back = lp(C, t, v, n, 0, 0, -5.4)
        hn = (n[0], n[1]); L = math.hypot(*hn); hn = (hn[0] / L, hn[1] / L)
        if abs(hn[0]) > abs(hn[1]):          # x-side: land where the horizontal back-line meets the ring centre-line
            sx = math.copysign(P["ring_cx"], back[0]); k = (back[0] - sx) / hn[0]
        else:
            sy = math.copysign(P["ring_cy"], back[1]); k = (back[1] - sy) / hn[1]
        rp = (back[0] - k * hn[0], back[1] - k * hn[1], P["z_c"])
        union(body, strut(back, rp))
    for c in cutters: cut(body, c)
    # keep 0.5 mm clear of the case outline and of the case mounting tabs
    g = 0.5
    cut(body, rrect2(-P["case_x"] - g, P["case_x"] + g, -P["case_yn"] - g, P["case_y"] + g, P["case_cr"] + g, P["floor_z0"] - 1.0, P["case_top"] + 0.3))
    tz0, tz1 = P["z_c"] - P["ring_t"] / 2 - 4.0, P["z_c"] - P["ring_t"] / 2
    for (cx, cy) in mount_pts():
        cut(body, cyl((cx, cy, tz0 - g), (cx, cy, tz1 - 0.02), 4.0 + g))
        if abs(cx) > 1: ex, ey = math.copysign(P["case_x"] - 1.0, cx), 0.0
        else: ex, ey = 0.0, (P["case_y"] - 1.0 if cy > 0 else -P["case_yn"] + 1.0)
        L = math.hypot(cx - ex, cy - ey); dd = ((cx - ex) / L, (cy - ey) / L)
        cut(body, box((cx + ex) / 2, (cy + ey) / 2, (tz0 - g + tz1 - 0.02) / 2, L, 6.0 + 2 * g, tz1 - 0.02 - tz0 + g, (dd[0], dd[1], 0), (-dd[1], dd[0], 0)))
    return body

def build_case():
    z0, z1 = P["floor_z0"], P["case_top"]; w = P["wall"]
    yn = P["case_yn"]
    body = rrect2(-P["case_x"], P["case_x"], -yn, P["case_y"], P["case_cr"], z0, z1)
    cut(body, rrect2(-P["case_x"] + w, P["case_x"] - w, -yn + w, P["case_y"] - w, 1.5, z0 + P["floor_t"], z1 + 1))
    # PCB ledge along the -Y edge (PCB edge y = -30), interrupted by the battery-lead pocket
    ly0, ly1 = -yn + w, -28.7
    for (x0, x1) in ((-P["case_x"] + w, P["pocket_x0"]), (P["pocket_x1"], P["case_x"] - w)):
        if x1 - x0 < 1.0: continue
        union(body, box((x0 + x1) / 2, (ly0 + ly1) / 2, (z0 + z1) / 2, x1 - x0, ly1 - ly0, z1 - z0))
    cutters = []
    # -X edge hold-down hooks (PCB slides under them, then +X side is screwed)
    # 2026-10-22: hooks only where the PCB edge strip is free of parts (y=+24/-25), 2.5 mm over the edge,
    # zero gap (0.05 mm preload on the soft sheet) and a 0.8 mm lead-in chamfer (same as kc/casehook.py)
    lz0, lt, tip = 10.25 - 0.05, 1.45, -19.0 + 2.5
    for hy in P["hook_y"]:
        union(body, box(-P["case_x"] + w / 2, hy, (z1 + lz0 + lt) / 2, w, 6.0, lz0 + lt - z1))
        union(body, box((-P["case_x"] + tip) / 2, hy, lz0 + lt / 2, tip + P["case_x"], 6.0, lt))
        s2 = math.sqrt(0.5); ch = 0.8
        cutters.append(TB.createBox(adsk.core.OrientedBoundingBox3D.create(P3(tip, hy, lz0), V3(s2, 0, s2), V3(0, 1, 0), cm(2 * ch * math.sqrt(2)), cm(7.0), cm(2 * ch * math.sqrt(2)))))
    for (bx, by) in P["pcb_boss"]:
        union(body, cyl((bx, by, z0 + 0.5), (bx, by, z1), P["boss_R"]))
        cutters.append(cyl((bx, by, z0 + P["floor_t"]), (bx, by, z1 + 1), P["m2_hole"] / 2 - 0.1))
        nut = hexp(bx, by, 5.0, 7.0, P["m2_nut_af"]); union(nut, box(bx + 4.0, by, 6.0, 8.0, P["m2_nut_af"], 2.0)); cutters.append(nut)
    tz0, tz1 = P["z_c"] - P["ring_t"] / 2 - 4.0, P["z_c"] - P["ring_t"] / 2
    for (cx, cy) in mount_pts():
        union(body, cyl((cx, cy, tz0), (cx, cy, tz1), 4.0))
        if abs(cx) > 1: ex, ey = math.copysign(P["case_x"] - 1.0, cx), 0.0
        else: ex, ey = 0.0, (P["case_y"] - 1.0 if cy > 0 else -yn + 1.0)
        L = math.hypot(cx - ex, cy - ey); dd = ((cx - ex) / L, (cy - ey) / L)
        union(body, box((cx + ex) / 2, (cy + ey) / 2, (tz0 + tz1) / 2, L, 6.0, tz1 - tz0, (dd[0], dd[1], 0), (-dd[1], dd[0], 0)))
        cutters.append(cyl((cx, cy, tz0 - 1), (cx, cy, tz1 + 1), P["m3_hole"] / 2))
    for c in cutters: cut(body, c)
    return body

def fasteners():
    out = []; zt = P["z_c"] + P["ring_t"] / 2; zb = P["z_c"] - P["ring_t"] / 2 - 4.0
    for k, (cx, cy) in enumerate(mount_pts()):
        scr = union(cyl((cx, cy, zb - 3.0), (cx, cy, zb), 2.75), cyl((cx, cy, zb), (cx, cy, zb + 10.0), 1.5))
        nut = cut(hexp(cx, cy, zt - P["m3_nut_t"], zt - P["m3_nut_t"] + 2.4, 5.5), cyl((cx, cy, zt - 5), (cx, cy, zt + 5), 1.5))
        out += [("M3x10_ORDERED_%d" % k, scr, None), ("M3_NUT_ORDERED_%d" % k, nut, None)]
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

def libmat(app, name):
    for l in app.materialLibraries:
        try: m = l.materials.itemByName(name)
        except Exception: m = None
        if m: return m
    raise RuntimeError("material not found")

def organise(app, doc, d):
    root = d.rootComponent
    groups = {"10_PRINTED_PLA_EQ": ("EQ_FRAME_RING_HUB", "EQ_CENTRAL_CASE"),
              "20_ELECTRONICS_IR_LED": ("04_", "05_", "06_", "LED_"),
              "30_FASTENERS_EQ": ("EQ_FASTENERS",)}
    made = {}
    for g in groups:
        o = root.occurrences.addNewComponent(adsk.core.Matrix3D.create()); o.component.name = g; made[g] = o
    for o in list(root.occurrences):
        nm = o.component.name
        if nm in groups: continue
        for g, keys in groups.items():
            if any(nm.startswith(k) for k in keys):
                o.moveToComponent(made[g]); break
    root = d.rootComponent
    pla = d.materials.itemByName("PLA")
    if not pla:
        pla = d.materials.addByCopy(libmat(app, "ABS \u30d7\u30e9\u30b9\u30c1\u30c3\u30af"), "PLA")
        pla.materialProperties.itemById("structural_Density").value = 1240.0
    lipo = d.materials.itemByName("LiPo_cell_approx")
    if not lipo:
        lipo = d.materials.addByCopy(libmat(app, "ABS \u30d7\u30e9\u30b9\u30c1\u30c3\u30af"), "LiPo_cell_approx")
        lipo.materialProperties.itemById("structural_Density").value = 2000.0
    fr4 = libmat(app, "FR4"); steel = libmat(app, "\u92fc")
    printed = ("EQ_FRAME_RING_HUB", "EQ_CENTRAL_CASE", "SELECTED_KEYED_SEAT_DEEP_IR_MOUNT", "clamp_M22", "IR_SPACER_RELIEVED_FOR_C1", "ORDERED_IR_PORT_MASK_TX4p4_RX6p2")
    for o in root.allOccurrences:
        if o.childOccurrences.count: continue
        for b in o.component.bRepBodies:
            nm = b.name; m = None
            if nm in printed: m = pla
            elif "PCB" in nm: m = fr4
            elif nm.startswith("BATTERY_MAX"): m = lipo
            elif any(k in nm for k in ("M2X", "M3X", "M3x", "SHNS", "PCW", "DIN934", "NUT")): m = steel
            if m: b.material = m
    tot = 0.0
    for o in root.allOccurrences:
        if o.childOccurrences.count: continue
        for b in o.bRepBodies:
            if b.name in ("EQ_FRAME_RING_HUB", "EQ_CENTRAL_CASE"):
                print(b.name, "mass_g %.1f" % (b.physicalProperties.mass * 1000))
    for c in d.allComponents:
        if c != d.rootComponent and c.name.endswith(" (1)"):
            try: c.name = c.name[:-4]
            except Exception: pass
    ok = doc.save("Battery-lead pocket moved to the -X corner (EEMB LP103454: lead at corner, 50 mm)")
    print("saved new version", ok)

def run(_context: str):
    app = adsk.core.Application.get()
    src = [x for x in app.documents if x.name.startswith("rgb-ph3-chain-8-r2-clean")][0]
    sd = adsk.fusion.Design.cast(src.products.itemByProductType("DesignProductType"))
    grp = [o for o in sd.rootComponent.occurrences if o.component.name == "20_ELECTRONICS_IR_LED_FROM_V64"][0]
    groups = []
    for o in grp.childOccurrences:
        groups.append((o.component.name, [(b.name, b, b.appearance) for b in o.bRepBodies]))
    sp = spots()
    doc = [x for x in app.documents if x.name.startswith("rgb-ph3-chain-8-eq-ring")][0]
    doc.activate()
    d = adsk.fusion.Design.cast(doc.products.itemByProductType("DesignProductType"))
    root = d.rootComponent
    for oc in list(root.occurrences): oc.deleteMe()
    order = ["LED_02_CONNECTOR_SET", "LED_01_CONNECTOR_SET", "LED_06_CONNECTOR_SET", "LED_03_CONNECTOR_SET",
             "LED_07_CONNECTOR_SET", "LED_04_CONNECTOR_SET", "LED_08_CONNECTOR_SET", "LED_05_CONNECTOR_SET"]
    def add_comp(name, items, mat=None):
        o = root.occurrences.addNewComponent(adsk.core.Matrix3D.create()); o.component.name = name
        if d.designType == adsk.fusion.DesignTypes.DirectDesignType:
            for nm, tb, ap in items: o.component.bRepBodies.add(tb)
        else:
            bf = o.component.features.baseFeatures.add(); bf.startEdit()
            for nm, tb, ap in items: o.component.bRepBodies.add(tb, bf)
            bf.finishEdit()
        for i, (nm, tb, ap) in enumerate(items):
            b = o.component.bRepBodies.item(i); b.name = nm
            if ap:
                try:
                    a2 = d.appearances.itemByName(ap.name) or d.appearances.addByCopy(ap, ap.name); b.appearance = a2
                except Exception: pass
        return o
    for name, bodies in groups:
        items = [(nm, TB.copy(b), ap) for nm, b, ap in bodies]
        if name in order:
            C, t, v, n, rp, up = sp[order.index(name)]
            c0, a0, b0, n0 = led_world_frame([b for nm, b, ap in bodies])
            M = adsk.core.Matrix3D.create(); M.setToAlignCoordinateSystems(c0, a0, b0, n0, P3(*C), V3(*t), V3(*v), V3(*n))
            for nm, tb, ap in items: TB.transform(tb, M)
        add_comp(name, items)
    add_comp("EQ_FRAME_RING_HUB", [("EQ_FRAME_RING_HUB", build_frame(), None)])
    add_comp("EQ_CENTRAL_CASE", [("EQ_CENTRAL_CASE", build_case(), None)])
    add_comp("EQ_FASTENERS", fasteners())
    organise(app, doc, d)
