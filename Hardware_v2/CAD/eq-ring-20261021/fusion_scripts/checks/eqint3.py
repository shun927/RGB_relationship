import adsk.core, adsk.fusion
def run(_context: str):
    app = adsk.core.Application.get()
    doc = [x for x in app.documents if x.name.startswith("rgb-ph3-chain-8-eq-ring")][0]
    d = adsk.fusion.Design.cast(doc.products.itemByProductType("DesignProductType"))
    TB = adsk.fusion.TemporaryBRepManager.get()
    bodies = [(o.component.name, b) for o in d.rootComponent.allOccurrences if o.childOccurrences.count == 0 for b in o.bRepBodies if not o.fullPathName.startswith("99_")]
    hits = []
    for i in range(len(bodies)):
        for j in range(i + 1, len(bodies)):
            (o1, b1), (o2, b2) = bodies[i], bodies[j]
            if o1 == o2 or not b1.boundingBox.intersects(b2.boundingBox): continue
            x = TB.copy(b1); TB.booleanOperation(x, TB.copy(b2), adsk.fusion.BooleanTypes.IntersectionBooleanType)
            if x.volume * 1000 > 0.05: hits.append((round(x.volume * 1000, 2), o1, b1.name, o2, b2.name))
    hits.sort(reverse=True); print("interferences", len(hits))
    for h in hits[:30]: print("  ", h)
