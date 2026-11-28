import adsk.core, adsk.fusion, math
OUT="C:/Users/popco/project/2026/RGB_relationship/portfolio/cosense/images/"
def run(_c):
    app = adsk.core.Application.get()
    d=[d for d in app.documents if d.name.startswith("rgb-ph3-chain-8-eq-ring")][0]
    d.activate()
    des=adsk.fusion.Design.cast(d.products.itemByProductType("DesignProductType"))
    r=des.rootComponent
    vp=app.activeViewport
    vp.visualStyle=adsk.core.VisualStyles.ShadedVisualStyle
    def bb(occs):
        lo=[1e9]*3; hi=[-1e9]*3
        for o in occs:
            b=o.boundingBox
            for i,v in enumerate((b.minPoint.x,b.minPoint.y,b.minPoint.z)): lo[i]=min(lo[i],v)
            for i,v in enumerate((b.maxPoint.x,b.maxPoint.y,b.maxPoint.z)): hi[i]=max(hi[i],v)
        return lo,hi
    vis=[o for o in r.occurrences if o.isLightBulbOn]
    lo,hi=bb(vis); print("bbox cm",lo,hi)
    allocc=r.allOccurrences
    case=[o for o in allocc if o.name.startswith("EQ_CENTRAL_CASE")]
    ir=[o for o in allocc if o.name.startswith("05_IR_COMPLETE_SET")]
    def shot(fn, c, dirv, up, ext):
        cam=vp.camera; cam.isSmoothTransition=False; cam.isFitView=False
        cam.cameraType=adsk.core.CameraTypes.OrthographicCameraType
        n=math.sqrt(sum(x*x for x in dirv)); D=60.0
        cam.target=adsk.core.Point3D.create(*c)
        cam.eye=adsk.core.Point3D.create(*[c[i]+dirv[i]/n*D for i in range(3)])
        cam.upVector=adsk.core.Vector3D.create(*up)
        vp.camera=cam; vp.refresh(); adsk.doEvents()
        cam=vp.camera; cam.isSmoothTransition=False; cam.viewExtents=ext
        vp.camera=cam; vp.refresh(); adsk.doEvents()
        cam=vp.camera; print(' ext set',ext,'got',round(cam.viewExtents,2))
        print(fn, vp.saveAsImageFile(OUT+fn,1920,1440))
    C=[(lo[i]+hi[i])/2 for i in range(3)]
    E=max(hi[i]-lo[i] for i in range(3))*1.0
    Z=(0,0,1)
    shot("fusion_01_iso.png",C,(1,-1.1,0.75),Z,E)
    shot("fusion_01_iso.png",C,(1,-1.1,0.75),Z,E)
    shot("fusion_02_side.png",C,(0,-1,0.05),Z,E)
    shot("fusion_03_top.png",C,(0.001,-0.001,1),(0,1,0),E)
    shot("fusion_04_iso_low.png",C,(-1,-0.8,-0.45),Z,E)
    shot("fusion_05_iso_back.png",C,(-1,1,0.6),Z,E)
    l2,h2=bb(case); c2=[(l2[i]+h2[i])/2 for i in range(3)]
    shot("fusion_06_case_closeup.png",c2,(0.8,-1,0.9),Z,max(h2[i]-l2[i] for i in range(3))*1.15)
    l3,h3=bb(ir); c3=[(l3[i]+h3[i])/2 for i in range(3)]
    shot("fusion_07_ir_tip_closeup.png",c3,(1,-1,0.35),Z,6.0)
    print("modified",d.isModified)
