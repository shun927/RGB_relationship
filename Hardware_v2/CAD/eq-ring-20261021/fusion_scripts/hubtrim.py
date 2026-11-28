# Trim the EQ hub disc (R23) to the IR seat footprint + M2 screw ears + leg roots. Edits only EQ_FRAME_RING_HUB.
import adsk.core, adsk.fusion, math
TB = adsk.fusion.TemporaryBRepManager.get()
UN = adsk.fusion.BooleanTypes.UnionBooleanType; DF = adsk.fusion.BooleanTypes.DifferenceBooleanType
def P3(x, y, z): return adsk.core.Point3D.create(x / 10, y / 10, z / 10)
def V3(x, y, z): return adsk.core.Vector3D.create(x, y, z)
def cyl(a, b, r): return TB.createCylinderOrCone(P3(*a), r / 10, P3(*b), r / 10)
def box(cx, cy, cz, lx, ly, lz, xd=(1, 0, 0), yd=(0, 1, 0)):
    return TB.createBox(adsk.core.OrientedBoundingBox3D.create(P3(cx, cy, cz), V3(*xd), V3(*yd), lx / 10, ly / 10, lz / 10))
Z0, Z1 = 53.3, 57.0
SEAT_R, HOLE_R, EAR_R, PAD_R, NECK_W = 14.5, 7.0, 3.5, 3.5, 7.0
def new_hub():
    h = cyl((0, 0, Z0), (0, 0, Z1), SEAT_R)
    zc = (Z0 + Z1) / 2; t = Z1 - Z0
    for sy in (-1, 1):                                   # M2 ears under the IR seat ears (screws at y = +-18)
        TB.booleanOperation(h, cyl((0, sy * 18.0, Z0), (0, sy * 18.0, Z1), EAR_R), UN)
        TB.booleanOperation(h, box(0, sy * 15.5, zc, 2 * EAR_R, 5.0, t), UN)
    for sx in (-1, 1):                                   # leg roots (legs start at r = 17 towards the ring corners)
        for sy in (-1, 1):
            az = math.atan2(sy * 38.1, sx * 28.4); c, s = math.cos(az), math.sin(az)
            TB.booleanOperation(h, cyl((17 * c, 17 * s, Z0), (17 * c, 17 * s, Z1), PAD_R), UN)
            TB.booleanOperation(h, box(15.0 * c, 15.0 * s, zc, 5.0, NECK_W, t, (c, s, 0), (-s, c, 0)), UN)
    TB.booleanOperation(h, cyl((0, 0, Z0 - 1), (0, 0, Z1 + 1), HOLE_R), DF)
    for sy in (-1, 1):
        TB.booleanOperation(h, cyl((0, sy * 18.0, Z0 - 1), (0, sy * 18.0, Z1 + 1), 1.2), DF)
    return h
def run(_context: str):
    app = adsk.core.Application.get()
    doc = [x for x in app.documents if x.name.startswith("rgb-ph3-chain-8-eq-ring")][0]
    if app.activeDocument != doc: doc.activate()
    d = adsk.fusion.Design.cast(doc.products.itemByProductType("DesignProductType"))
    assert d.designType == adsk.fusion.DesignTypes.DirectDesignType
    occ = [o for o in d.rootComponent.allOccurrences if o.component.name == "EQ_FRAME_RING_HUB"][0]
    comp = occ.component; old = comp.bRepBodies.itemByName("EQ_FRAME_RING_HUB")
    v0 = old.volume
    b = TB.copy(old)
    TB.booleanOperation(b, cyl((0, 0, Z0), (0, 0, Z1 + 0.05), 23.6), DF)    # remove the old hub slab (legs keep their tops at Z0)
    hub = new_hub(); top_area = hub.volume / ((Z1 - Z0) / 10)
    TB.booleanOperation(b, hub, UN)
    print("lumps", b.lumps.count, "shells", b.shells.count)
    assert b.lumps.count == 1, "frame split into pieces"
    nb = comp.bRepBodies.add(b)
    mat, app_ = old.material, old.appearance
    old.deleteMe(); nb.name = "EQ_FRAME_RING_HUB"; nb.material = mat
    try: nb.appearance = app_
    except Exception: pass
    print("frame vol %.3f -> %.3f cm3, mass %.1f g, hub top area %.0f mm2 (was 1499)" % (v0, nb.volume, nb.physicalProperties.mass * 1000, top_area * 100))
    print("saved", doc.save("Hub trimmed to IR seat footprint + M2 ears + leg roots (less top shadow)"))
