# Build an M20x1.5 modeled external thread in a NEW temporary parametric document (EQ document untouched), export as .smt for reuse.
import adsk.core, adsk.fusion
OUT = "C:/path/to/m20x15_ext.smt"
def run(_context: str):
    app = adsk.core.Application.get()
    eq = [x for x in app.documents if x.name.startswith("rgb-ph3-chain-8-eq-ring")][0]
    doc = app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
    try:
        body_part(app, doc)
    finally:
        doc.close(False); eq.activate(); print("temp doc closed; EQ active:", app.activeDocument.name)
def body_part(app, doc):
    d = adsk.fusion.Design.cast(doc.products.itemByProductType("DesignProductType")); d.designType = adsk.fusion.DesignTypes.ParametricDesignType
    root = d.rootComponent
    sk = root.sketches.add(root.xYConstructionPlane); sk.sketchCurves.sketchCircles.addByCenterRadius(adsk.core.Point3D.create(0, 0, 0), 1.0)   # r 10 mm
    ext = root.features.extrudeFeatures.addSimple(sk.profiles.item(0), adsk.core.ValueInput.createByString("9 mm"), adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
    body = ext.bodies.item(0)
    side = [f for f in body.faces if f.geometry.surfaceType == adsk.core.SurfaceTypes.CylinderSurfaceType][0]
    tf = root.features.threadFeatures
    q = tf.threadDataQuery
    types = list(q.allThreadTypes); print("thread types sample:", [t for t in types if "Metric" in t][:4])
    ttype = "ISO Metric profile"
    sizes = list(q.allSizes(ttype)); print("has 20:", "20" in sizes or "20.0" in sizes, sizes[:3], "...")
    sz = "20" if "20" in sizes else [s for s in sizes if s.startswith("20")][0]
    des = [x for x in q.allDesignations(ttype, sz)]; print("designations for", sz, des)
    dsg = [x for x in des if "1.5" in x][0]
    cls = list(q.allClasses(False, ttype, dsg)); print("classes", cls)
    info = tf.createThreadInfo(False, ttype, dsg, "6g" if "6g" in cls else cls[0])
    fi = tf.createInput(side, info); fi.isModeled = True; fi.isFullLength = True
    th = tf.add(fi); b = th.bodies.item(0) if th.bodies.count else body
    bb = b.boundingBox
    print("thread ok, vol %.3f cm3, faces %d, bbox r %.3f..%.3f mm z %.2f..%.2f" % (b.volume, b.faces.count, bb.minPoint.x * -10, bb.maxPoint.x * 10, bb.minPoint.z * 10, bb.maxPoint.z * 10))
    TB = adsk.fusion.TemporaryBRepManager.get()
    t = TB.copy(b); print("export", TB.exportToFile([t], OUT))
    # scale test on a temporary copy
    m = adsk.core.Matrix3D.create(); m.setCell(0, 0, 1.015); m.setCell(1, 1, 1.015); m.setCell(2, 2, 1.015)
    t2 = TB.copy(b); ok = TB.transform(t2, m); bb2 = t2.boundingBox
    print("uniform scale transform ok:", ok, "new max x %.3f mm" % (bb2.maxPoint.x * 10))
