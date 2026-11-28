# Variant B: make the hub underside self-supporting for ring-down printing (45 deg V ridge + 45 deg ear gussets + M2 head counterbores).
# Keeps an exact copy of variant A in component 99_COMPARE_A_BACKUP (hidden). DRY=True: report only.
import adsk.core, adsk.fusion, math
DRY = __DRY__
TB = adsk.fusion.TemporaryBRepManager.get()
UN = adsk.fusion.BooleanTypes.UnionBooleanType; DF = adsk.fusion.BooleanTypes.DifferenceBooleanType; IN = adsk.fusion.BooleanTypes.IntersectionBooleanType
def P3(x, y, z): return adsk.core.Point3D.create(x / 10, y / 10, z / 10)
def V3(x, y, z): return adsk.core.Vector3D.create(x, y, z)
def cone(a, ra, b, rb): return TB.createCylinderOrCone(P3(*a), ra / 10, P3(*b), rb / 10)
def cyl(a, b, r): return cone(a, r, b, r)
def obox(c, l, w, L, W, H): return TB.createBox(adsk.core.OrientedBoundingBox3D.create(P3(*c), V3(*l), V3(*w), L / 10, W / 10, H / 10))
Z0, R_OUT, R_IN = 53.3, 14.5, 7.0
EAR_Y, EAR_R, EAR_TIP = 18.0, 3.5, 21.5
def v_ridge():
    zb = 49.75                                        # 45 deg both sides, 0.4 mm flat at the bottom
    outer = cone((0, 0, Z0), R_OUT, (0, 0, zb), R_OUT - (Z0 - zb))
    inner = cone((0, 0, Z0 + 0.1), R_IN - 0.1, (0, 0, zb - 0.1), R_IN + (Z0 - zb) + 0.1)
    TB.booleanOperation(outer, inner, DF); return outer
def ear_gusset(sy):
    blk = cyl((0, sy * EAR_Y, 38.0), (0, sy * EAR_Y, Z0), EAR_R)
    TB.booleanOperation(blk, obox((0, sy * (10.75 + EAR_Y) / 2, (38.0 + Z0) / 2), (1, 0, 0), (0, 1, 0), 2 * EAR_R, EAR_Y - 10.75, Z0 - 38.0), UN)
    n = (0, -sy / math.sqrt(2), 1 / math.sqrt(2)); w = (0, 1 / math.sqrt(2), sy / math.sqrt(2)); p0 = (0, sy * EAR_TIP, Z0)
    half = obox(tuple(p0[i] + n[i] * 50 for i in range(3)), (1, 0, 0), w, 100, 100, 100)   # keep z >= Z0 - (EAR_TIP - |y|)
    TB.booleanOperation(blk, half, IN); return blk
def run(_context: str):
    app = adsk.core.Application.get()
    doc = [x for x in app.documents if x.name.startswith("rgb-ph3-chain-8-eq-ring")][0]
    if app.activeDocument != doc: doc.activate()
    d = adsk.fusion.Design.cast(doc.products.itemByProductType("DesignProductType")); root = d.rootComponent
    occ = [o for o in root.allOccurrences if o.component.name == "EQ_FRAME_RING_HUB"][0]
    comp = occ.component; old = comp.bRepBodies.itemByName("EQ_FRAME_RING_HUB")
    assert abs(old.volume * 1000 - 21813) < 5, "frame is not variant A (vol %.0f)" % (old.volume * 1000)
    b = TB.copy(old); v0 = b.volume * 1000
    add = v_ridge(); va = add.volume * 1000
    for sy in (-1, 1):
        g = ear_gusset(sy); print("ear gusset %+d: %.0f mm3, z %.1f..%.1f" % (sy, g.volume * 1000, g.boundingBox.minPoint.z * 10, g.boundingBox.maxPoint.z * 10))
        TB.booleanOperation(add, g, UN)
    TB.booleanOperation(b, add, UN)
    for sy in (-1, 1):
        TB.booleanOperation(b, cyl((0, sy * EAR_Y, 30.0), (0, sy * EAR_Y, Z0), 2.2), DF)          # M2 head clearance, head seat stays at the old hub underside
        TB.booleanOperation(b, cyl((0, sy * EAR_Y, Z0 - 1), (0, sy * EAR_Y, Z0 + 5), 1.2), DF)     # keep the through hole
    print("V ridge %.0f mm3; frame %.0f -> %.0f mm3 (+%.0f), lumps %d" % (va, v0, b.volume * 1000, b.volume * 1000 - v0, b.lumps.count))
    assert b.lumps.count == 1
    if DRY: print("DRY run: nothing changed"); return
    bk = root.occurrences.addNewComponent(adsk.core.Matrix3D.create()); bk.component.name = "99_COMPARE_A_BACKUP"
    a_copy = bk.component.bRepBodies.add(TB.copy(old)); a_copy.name = "EQ_FRAME_RING_HUB_A"; a_copy.material = old.material
    bk.isLightBulbOn = False
    nb = comp.bRepBodies.add(b); mat, ap = old.material, old.appearance
    old.deleteMe(); nb.name = "EQ_FRAME_RING_HUB"; nb.material = mat
    try: nb.appearance = ap
    except Exception: pass
    print("B mass %.1f g (A 27.0 g)" % (nb.physicalProperties.mass * 1000))
    em = d.exportManager
    print("f3d", em.execute(em.createFusionArchiveExportOptions("C:/Users/popco/project/2026/RGB_relationship/Hardware_v2/CAD/eq-ring-20261021/compare_A_B/B/rgb-ph3-chain-8-eq-ring_B_selfsupport_hub.f3d")))
    print("cloud save", doc.save("Variant B for comparison: self-supporting hub underside (ring-down print); A kept in 99_COMPARE_A_BACKUP"))
