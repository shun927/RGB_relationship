# Move the EQ leg roots from r=17 to r=ROOT_R (hidden under the IR seat) and drop the hub leg pads.
# Edits only EQ_FRAME_RING_HUB. DRY=True: report only, no change.
import adsk.core, adsk.fusion, math
DRY = __DRY__
ROOT_R = 11.0
TB = adsk.fusion.TemporaryBRepManager.get()
UN = adsk.fusion.BooleanTypes.UnionBooleanType; DF = adsk.fusion.BooleanTypes.DifferenceBooleanType; IN = adsk.fusion.BooleanTypes.IntersectionBooleanType
def P3(x, y, z): return adsk.core.Point3D.create(x / 10, y / 10, z / 10)
def V3(x, y, z): return adsk.core.Vector3D.create(x, y, z)
def cyl(a, b, r): return TB.createCylinderOrCone(P3(*a), r / 10, P3(*b), r / 10)
def sph(c, r): return TB.createSphere(P3(*c), r / 10)
def box(cx, cy, cz, lx, ly, lz, xd=(1, 0, 0), yd=(0, 1, 0)):
    return TB.createBox(adsk.core.OrientedBoundingBox3D.create(P3(cx, cy, cz), V3(*xd), V3(*yd), lx / 10, ly / 10, lz / 10))
Z0, Z1, LEG_R, RING_TOP = 53.3, 57.0, 2.0, 7.0
def corners():
    for sx in (-1, 1):
        for sy in (-1, 1):
            cx, cy = sx * 28.4, sy * 38.1; az = math.atan2(cy, cx)
            yield az, (cx, cy, RING_TOP - 0.5)
def new_hub():
    h = cyl((0, 0, Z0), (0, 0, Z1), 14.5); zc = (Z0 + Z1) / 2; t = Z1 - Z0
    for sy in (-1, 1):
        TB.booleanOperation(h, cyl((0, sy * 18.0, Z0), (0, sy * 18.0, Z1), 3.5), UN)
        TB.booleanOperation(h, box(0, sy * 15.5, zc, 7.0, 5.0, t), UN)
    TB.booleanOperation(h, cyl((0, 0, Z0 - 1), (0, 0, Z1 + 1), 7.0), DF)
    for sy in (-1, 1): TB.booleanOperation(h, cyl((0, sy * 18.0, Z0 - 1), (0, sy * 18.0, Z1 + 1), 1.2), DF)
    return h
def run(_context: str):
    app = adsk.core.Application.get()
    doc = [x for x in app.documents if x.name.startswith("rgb-ph3-chain-8-eq-ring")][0]
    if app.activeDocument != doc: doc.activate()
    d = adsk.fusion.Design.cast(doc.products.itemByProductType("DesignProductType"))
    occ = [o for o in d.rootComponent.allOccurrences if o.component.name == "EQ_FRAME_RING_HUB"][0]
    comp = occ.component; old = comp.bRepBodies.itemByName("EQ_FRAME_RING_HUB")
    b = TB.copy(old); v0 = b.volume * 1000
    for az, Rc in corners():
        H = (17 * math.cos(az), 17 * math.sin(az), Z0)
        tool = cyl(H, Rc, LEG_R + 0.1); TB.booleanOperation(tool, sph(H, LEG_R + 0.1), UN)
        TB.booleanOperation(tool, box(0, 0, (RING_TOP + 0.05 + Z1 + 1) / 2, 200, 200, Z1 + 1 - RING_TOP - 0.05), IN)
        a = b.volume * 1000; TB.booleanOperation(b, tool, DF); rem = a - b.volume * 1000
        L = (Z0 - RING_TOP - 0.05) / ((Z0 - Rc[2]) / math.dist(H, Rc))
        print("old leg az %6.1f: removed %.0f mm3 (leg cylinder above ring ~%.0f mm3 + sphere/pad remnants)" % (math.degrees(az), rem, math.pi * LEG_R ** 2 * L))
    TB.booleanOperation(b, cyl((0, 0, Z0), (0, 0, Z1 + 0.05), 23.6), DF)
    TB.booleanOperation(b, new_hub(), UN)
    for az, Rc in corners():
        H2 = (ROOT_R * math.cos(az), ROOT_R * math.sin(az), Z0)
        leg = cyl(H2, Rc, LEG_R); TB.booleanOperation(leg, sph(H2, LEG_R), UN); TB.booleanOperation(leg, sph(Rc, LEG_R), UN)
        TB.booleanOperation(b, leg, UN)
        ang = math.degrees(math.atan2(math.hypot(Rc[0] - H2[0], Rc[1] - H2[1]), Z0 - Rc[2]))
        print("new leg az %6.1f root r %.1f, angle from vertical %.1f deg, length %.1f mm" % (math.degrees(az), ROOT_R, ang, math.dist(H2, Rc)))
    # nothing of the frame may poke above the hub top or into the IR hole
    probe = cyl((0, 0, Z0 - 6), (0, 0, Z1 + 3), 6.9); TB.booleanOperation(probe, b, IN)
    print("frame material inside IR hole r<6.9 (z %.1f..%.1f): %.2f mm3" % (Z0 - 6, Z1 + 3, probe.volume * 1000 if probe else 0))
    print("lumps", b.lumps.count, "volume %.0f -> %.0f mm3" % (v0, b.volume * 1000))
    assert b.lumps.count == 1
    if DRY: print("DRY run: nothing changed"); return
    nb = comp.bRepBodies.add(b); mat, ap = old.material, old.appearance
    old.deleteMe(); nb.name = "EQ_FRAME_RING_HUB"; nb.material = mat
    try: nb.appearance = ap
    except Exception: pass
    print("mass %.1f g" % (nb.physicalProperties.mass * 1000))
    print("saved", doc.save("Leg roots moved to r=11 under the IR seat; hub leg pads removed"))
