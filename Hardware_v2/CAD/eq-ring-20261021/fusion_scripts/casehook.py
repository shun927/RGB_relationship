# Rebuild the central-case PCB hold-down hooks: move them to component-free edge zones, more engagement, zero gap, lead-in chamfer.
import adsk.core, adsk.fusion, math
DRY = __DRY__
TB = adsk.fusion.TemporaryBRepManager.get()
UN = adsk.fusion.BooleanTypes.UnionBooleanType; DF = adsk.fusion.BooleanTypes.DifferenceBooleanType; IN = adsk.fusion.BooleanTypes.IntersectionBooleanType
def P3(x, y, z): return adsk.core.Point3D.create(x / 10, y / 10, z / 10)
def V3(x, y, z): return adsk.core.Vector3D.create(x, y, z)
def bx(x0, x1, y0, y1, z0, z1, xd=(1, 0, 0), yd=(0, 1, 0)):
    return TB.createBox(adsk.core.OrientedBoundingBox3D.create(P3((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), V3(*xd), V3(*yd), (x1 - x0) / 10, (y1 - y0) / 10, (z1 - z0) / 10))
WALL_OUT, WALL_IN, TOP = -25.1, -23.3, 8.65
OLD_Y = (16.0, -5.0); NEW_Y = (24.0, -25.0); HW = 3.0
PCB_EDGE, PCB_TOP = -19.0, 10.25
LIP_TIP = PCB_EDGE + 2.5            # 2.5 mm over the board edge
LIP_Z0 = PCB_TOP - 0.05             # light preload on the soft insulating sheet below
LIP_T = 1.45; CH = 0.8              # lip thickness, lead-in chamfer on the tip underside
def hook(hy):
    h = bx(WALL_OUT, WALL_IN, hy - HW, hy + HW, TOP, LIP_Z0 + LIP_T)
    TB.booleanOperation(h, bx(WALL_OUT, LIP_TIP, hy - HW, hy + HW, LIP_Z0, LIP_Z0 + LIP_T), UN)
    s = math.sqrt(0.5)               # 45 deg cutter at the tip underside
    c = TB.createBox(adsk.core.OrientedBoundingBox3D.create(P3(LIP_TIP, hy, LIP_Z0), V3(s, 0, s), V3(0, 1, 0), 2 * CH * math.sqrt(2) / 10, (2 * HW + 1) / 10, 2 * CH * math.sqrt(2) / 10))
    TB.booleanOperation(h, c, DF); return h
def mm(b): bb = b.boundingBox; return "x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f" % (bb.minPoint.x * 10, bb.maxPoint.x * 10, bb.minPoint.y * 10, bb.maxPoint.y * 10, bb.minPoint.z * 10, bb.maxPoint.z * 10)
def run(_context: str):
    app = adsk.core.Application.get()
    doc = [x for x in app.documents if x.name.startswith("rgb-ph3-chain-8-eq-ring")][0]
    if app.activeDocument != doc: doc.activate()
    d = adsk.fusion.Design.cast(doc.products.itemByProductType("DesignProductType")); root = d.rootComponent
    comp = [o for o in root.allOccurrences if o.component.name == "EQ_CENTRAL_CASE"][0].component
    old = comp.bRepBodies.itemByName("EQ_CENTRAL_CASE"); b = TB.copy(old); v0 = b.volume * 1000
    for hy in OLD_Y:
        a = b.volume * 1000; TB.booleanOperation(b, bx(WALL_OUT - 0.1, -17.4, hy - HW - 0.05, hy + HW + 0.05, TOP, 12.0), DF)
        print("removed old hook y=%.0f: %.1f mm3" % (hy, a - b.volume * 1000))
    others = [(o.component.name, x) for o in root.allOccurrences if o.childOccurrences.count == 0 and not o.fullPathName.startswith("99_") and o.component.name != "EQ_CENTRAL_CASE" for x in o.bRepBodies]
    for hy in NEW_Y:
        h = hook(hy); print("new hook y=%.0f: %s, %.1f mm3" % (hy, mm(h), h.volume * 1000))
        zone = TB.copy(h)
        grow = bx(WALL_OUT - 1, LIP_TIP + 1, hy - HW - 1, hy + HW + 1, TOP, LIP_Z0 + LIP_T + 1)   # 1 mm margin box around the hook
        for nm, x in others:
            if not x.boundingBox.intersects(grow.boundingBox): continue
            t = TB.copy(x); TB.booleanOperation(t, TB.copy(grow), IN)
            if t and t.volume * 1000 > 0.001:
                t2 = TB.copy(x); TB.booleanOperation(t2, TB.copy(h), IN)
                print("   within 1 mm: %-28s %-36s overlap_with_hook %.3f mm3" % (nm[:28], x.name[:36], (t2.volume * 1000) if t2 else 0))
        TB.booleanOperation(b, h, UN)
    print("case %.0f -> %.0f mm3, lumps %d" % (v0, b.volume * 1000, b.lumps.count)); assert b.lumps.count == 1
    if DRY: print("DRY run: nothing changed"); return
    nb = comp.bRepBodies.add(b); mat, ap = old.material, old.appearance
    old.deleteMe(); nb.name = "EQ_CENTRAL_CASE"; nb.material = mat
    try: nb.appearance = ap
    except Exception: pass
    print("case mass %.1f g" % (nb.physicalProperties.mass * 1000))
    print("save", doc.save("Case PCB hooks moved to y=+24/-25 (clear of Q3 etc), 2.5 mm engagement, zero gap, lead-in chamfer"))
