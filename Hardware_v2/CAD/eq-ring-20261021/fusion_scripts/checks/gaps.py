import adsk.core, adsk.fusion
def run(_context: str):
    app = adsk.core.Application.get()
    doc = [x for x in app.documents if x.name.startswith("rgb-ph3-chain-8-eq-ring")][0]
    d = adsk.fusion.Design.cast(doc.products.itemByProductType("DesignProductType")); root = d.rootComponent
    B = {}
    for o in root.allOccurrences:
        if o.childOccurrences.count or o.fullPathName.startswith("99_"): continue
        for b in o.bRepBodies: B[b.name] = b
    m = app.measureManager
    printed = ["ORDERED_IR_PORT_MASK_TX4p4_RX6p2", "clamp_M22", "SELECTED_KEYED_SEAT_DEEP_IR_MOUNT", "EQ_FRAME_RING_HUB"]
    elec = [n for n in B if n.startswith(("ORDERED_IR_PCB", "IR_RX", "IR_TX", "ORDERED_IR_C1", "ORDERED_IR_R", "IR_SPACER", "UNIFIED_IR_M2X10", "IR_M2_NUT", "IR_WIRE", "IR_TAIL", "UNIFIED_DEEP", "SELECTED_DEEP"))]
    for p in printed:
        res = sorted((m.measureMinimumDistance(B[p], B[e]).value * 10, e) for e in elec)
        print("%-34s nearest: %s" % (p, ", ".join("%s %.2f" % (e, v) for v, e in res[:5])))
    for a, b in (("ORDERED_IR_PORT_MASK_TX4p4_RX6p2", "clamp_M22"), ("ORDERED_IR_PORT_MASK_TX4p4_RX6p2", "SELECTED_KEYED_SEAT_DEEP_IR_MOUNT"), ("clamp_M22", "SELECTED_KEYED_SEAT_DEEP_IR_MOUNT"), ("SELECTED_KEYED_SEAT_DEEP_IR_MOUNT", "EQ_FRAME_RING_HUB"), ("clamp_M22", "EQ_FRAME_RING_HUB")):
        print("gap %s <-> %s: %.2f" % (a[:20], b[:20], m.measureMinimumDistance(B[a], B[b]).value * 10))
