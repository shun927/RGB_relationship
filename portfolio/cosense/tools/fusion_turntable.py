import adsk.core, adsk.fusion, math
OUT = "C:/path/to/output/turn/"
def run(_c):
    app = adsk.core.Application.get()
    d = [d for d in app.documents if d.name.startswith("rgb-ph3-chain-8-eq-ring")][0]
    d.activate()
    des = adsk.fusion.Design.cast(d.products.itemByProductType("DesignProductType"))
    r = des.rootComponent
    vp = app.activeViewport
    vp.visualStyle = adsk.core.VisualStyles.ShadedVisualStyle
    lo = [1e9]*3; hi = [-1e9]*3
    for o in r.occurrences:
        if not o.isLightBulbOn: continue
        b = o.boundingBox
        for i, v in enumerate((b.minPoint.x, b.minPoint.y, b.minPoint.z)): lo[i] = min(lo[i], v)
        for i, v in enumerate((b.maxPoint.x, b.maxPoint.y, b.maxPoint.z)): hi[i] = max(hi[i], v)
    C = [(lo[i]+hi[i])/2 for i in range(3)]
    E = max(hi[i]-lo[i] for i in range(3)) * 1.05
    N = 90; D = 60.0; el = math.radians(28)
    ok = 0
    for k in range(-1, N):
        a = 2*math.pi*max(k, 0)/N - math.pi/4
        cam = vp.camera; cam.isSmoothTransition = False; cam.isFitView = False
        cam.cameraType = adsk.core.CameraTypes.OrthographicCameraType
        cam.target = adsk.core.Point3D.create(*C)
        cam.eye = adsk.core.Point3D.create(C[0]+D*math.cos(el)*math.cos(a), C[1]+D*math.cos(el)*math.sin(a), C[2]+D*math.sin(el))
        cam.upVector = adsk.core.Vector3D.create(0, 0, 1)
        vp.camera = cam; vp.refresh(); adsk.doEvents()
        cam = vp.camera; cam.isSmoothTransition = False; cam.viewExtents = E
        vp.camera = cam; vp.refresh(); adsk.doEvents()
        if k >= 0 and vp.saveAsImageFile(OUT + "t%03d.png" % k, 1280, 960): ok += 1
    print("frames", ok, "modified", d.isModified)
