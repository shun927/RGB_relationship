import adsk.core, adsk.fusion
OUT = "C:/Users/popco/project/2026/RGB_relationship/Hardware_v2/CAD/eq-ring-20261021/stl"
def run(_context: str):
    app = adsk.core.Application.get()
    doc = [x for x in app.documents if x.name.startswith("rgb-ph3-chain-8-eq-ring")][0]; doc.activate()
    d = adsk.fusion.Design.cast(doc.products.itemByProductType("DesignProductType"))
    em = d.exportManager
    for o in d.rootComponent.allOccurrences:
        for b in o.bRepBodies:
            if b.name in ("EQ_FRAME_RING_HUB", "EQ_CENTRAL_CASE", "SELECTED_KEYED_SEAT_DEEP_IR_MOUNT", "clamp_M22", "ORDERED_IR_PORT_MASK_TX4p4_RX6p2") and not o.fullPathName.startswith("99_"):
                fn = "%s/%s.stl" % (OUT, b.name)
                opt = em.createSTLExportOptions(b, fn)
                opt.isBinaryFormat = True
                opt.meshRefinement = adsk.fusion.MeshRefinementSettings.MeshRefinementHigh
                print(b.name, "exported", em.execute(opt), "vol_cm3 %.2f" % b.volume)
    print("doc", doc.name, "version", doc.dataFile.versionNumber)
