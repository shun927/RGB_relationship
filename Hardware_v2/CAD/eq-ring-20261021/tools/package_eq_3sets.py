"""3 sets on 3 plates (one orb per plate), from the 1-plate projects made by package_eq_3mf.py (2026-10-25).

One plate per set: a frame (117 x 117 mm) needs most of the 220 x 220 bed, so 3 frames need 3 plates whatever the
layout, and putting each case next to its frame gives 3 equal plates with nothing left over.
Plate origins follow the Bambu / Orca rule that Creality Print uses: stride = bed x 1.2, 2 columns for 3 plates
(plate 2 to the right, plate 3 below plate 1). Settings are the template's (only the title changes).
"""
from pathlib import Path
import copy, hashlib, json, uuid, zipfile
import xml.etree.ElementTree as E

HERE = Path(__file__).resolve().parent.parent   # tools/ -> the eq-ring folder
# (source plate, output, title): every part of one orb per plate, and frame + case only
JOBS = [(HERE / "print" / "RGB_EQ_RING_6_PARTS_Ender3V3_eSUN_PLA_Basic_ONE_PLATE.3mf", HERE / "print" / "RGB_EQ_RING_3SETS_ALL_PARTS_3PLATES_Ender3V3_eSUN_PLA_Basic.3mf",
         "RGB equator ring - 3 sets, all 6 parts per plate - Ender3V3 eSUN PLA Basic"),
        (HERE / "print" / "RGB_EQ_RING_NEW_2_PARTS_Ender3V3_eSUN_PLA_Basic.3mf", HERE / "print" / "RGB_EQ_RING_3SETS_3PLATES_Ender3V3_eSUN_PLA_Basic.3mf",
         "RGB equator ring - 3 sets on 3 plates - Ender3V3 eSUN PLA Basic")]
NS = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
PN = "http://schemas.microsoft.com/3dmanufacturing/production/2015/06"
E.register_namespace("", NS); E.register_namespace("p", PN)
def tag(n): return "{" + NS + "}" + n
BED, STRIDE = 220.0, 220.0 * 1.2
PLATES = 3
OFFSETS = [(0.0, 0.0), (STRIDE, 0.0), (0.0, -STRIDE)]          # plate 1, 2, 3


def main(SRC, OUT, TITLE):
    with zipfile.ZipFile(SRC) as z: files = {n: z.read(n) for n in z.namelist()}
    mo = E.fromstring(files["3D/3dmodel.model"]); mt = E.fromstring(files["Metadata/model_settings.config"])
    res, bld = mo.find(tag("resources")), mo.find(tag("build"))
    rels = E.fromstring(files["3D/_rels/3dmodel.model.rels"])
    base_objs = list(res); base_items = list(bld)
    plate1 = mt.find("plate"); assemble = mt.find("assemble")
    base_cfg = {c.get("id"): c for c in mt.findall("object")}
    next_id = max(int(x.get("id")) for x in base_objs) + 100
    ident = 1000
    for k in range(1, PLATES):
        dx, dy = OFFSETS[k]
        plate = copy.deepcopy(plate1)
        plate.find("metadata[@key='plater_id']").set("value", str(k + 1))
        for key in ("thumbnail_file", "thumbnail_no_light_file", "top_file", "pick_file"):
            md = plate.find("metadata[@key='%s']" % key)
            if md is not None: md.set("value", md.get("value").replace("_1.png", "_%d.png" % (k + 1)))
        for mi in list(plate.findall("model_instance")): plate.remove(mi)
        for obj, item in zip(base_objs, base_items):
            oid, nid = obj.get("id"), str(next_id); next_id += 2
            comp = obj.find(tag("components")).find(tag("component"))
            src_path = comp.get("{" + PN + "}path").lstrip("/")
            new_path = src_path.replace(".model", "_set%d.model" % (k + 1))
            data = files[src_path]; head = data[:2000].decode("utf-8", "replace")
            old_uuid = head.split('p:UUID="', 1)[1].split('"', 1)[0]
            files[new_path] = data.replace(old_uuid.encode(), str(uuid.uuid4()).encode(), 1)   # own mesh file and UUID per object
            r = copy.deepcopy([x for x in rels if x.get("Target") == "/" + src_path][0])
            r.set("Target", "/" + new_path); r.set("Id", "rel-set%d-%s" % (k + 1, oid)); rels.append(r)
            o2 = copy.deepcopy(obj); o2.set("id", nid); o2.set("{" + PN + "}UUID", str(uuid.uuid4()))
            c2 = o2.find(tag("components")).find(tag("component"))
            c2.set("{" + PN + "}path", "/" + new_path); c2.set("{" + PN + "}UUID", str(uuid.uuid4()))
            res.append(o2)
            tr = item.get("transform").split(); tr[9] = "%.6f" % (float(tr[9]) + dx); tr[10] = "%.6f" % (float(tr[10]) + dy)
            it2 = copy.deepcopy(item); it2.set("objectid", nid); it2.set("transform", " ".join(tr)); it2.set("{" + PN + "}UUID", str(uuid.uuid4()))
            bld.append(it2)
            cfg = copy.deepcopy(base_cfg[oid]); cfg.set("id", nid)
            name = cfg.find("metadata[@key='name']"); name.set("value", name.get("value") + "_set%d" % (k + 1))
            for md in cfg.findall("part/metadata"):
                if md.get("key") == "source_offset_x": md.set("value", tr[9])
                if md.get("key") == "source_offset_y": md.set("value", tr[10])
            mt.insert(list(mt).index(plate1), cfg)
            mi = E.SubElement(plate, "model_instance")
            for kk, vv in (("object_id", nid), ("instance_id", "0"), ("identify_id", str(ident))):
                E.SubElement(mi, "metadata", {"key": kk, "value": vv})
            ident += 11
            ai = copy.deepcopy([a for a in assemble if a.get("object_id") == oid][0]); ai.set("object_id", nid)
            at = ai.get("transform").split(); at[9], at[10] = tr[9], tr[10]; ai.set("transform", " ".join(at))
            assemble.append(ai)
        mt.insert(list(mt).index(assemble), plate)
    for md in mo.findall(tag("metadata")):
        if md.get("name") == "Title": md.text = TITLE
    files["3D/3dmodel.model"] = E.tostring(mo, encoding="utf-8", xml_declaration=True)
    files["Metadata/model_settings.config"] = E.tostring(mt, encoding="utf-8", xml_declaration=True)
    lines = ['<?xml version="1.0" encoding="UTF-8"?>', '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">']
    lines += [' <Relationship Target="%s" Id="%s" Type="%s"/>' % (r.get("Target"), r.get("Id"), r.get("Type")) for r in rels]
    lines.append("</Relationships>")
    files["3D/_rels/3dmodel.model.rels"] = "\n".join(lines).encode()   # no ns0: prefix (Creality Print shows an empty plate otherwise)
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        for n, data in files.items(): z.writestr(n, data)
    with zipfile.ZipFile(OUT) as z: assert z.testzip() is None
    # check: every plate holds one frame and one case inside its own bed area
    mo2 = E.fromstring(zipfile.ZipFile(OUT).read("3D/3dmodel.model")); mt2 = E.fromstring(zipfile.ZipFile(OUT).read("Metadata/model_settings.config"))
    pos = {it.get("objectid"): tuple(map(float, it.get("transform").split()[9:11])) for it in mo2.find(tag("build"))}
    names = {c.get("id"): c.find("metadata[@key='name']").get("value") for c in mt2.findall("object")}
    report = []
    for p, (ox, oy) in zip(mt2.findall("plate"), OFFSETS):
        ids = [mi.find("metadata[@key='object_id']").get("value") for mi in p.findall("model_instance")]
        rows = [(names[i], round(pos[i][0] - ox, 1), round(pos[i][1] - oy, 1)) for i in ids]
        assert all(0 < x < BED and 0 < y < BED for _, x, y in rows), rows
        report.append({"plate": p.find("metadata[@key='plater_id']").get("value"), "objects_centre_on_plate_mm": rows})
    out = {"output": OUT.name, "source": SRC.name, "plates": report, "plate_origin_rule": "stride bed*1.2, 2 columns",
           "sha256": hashlib.sha256(OUT.read_bytes()).hexdigest()}
    return out


if __name__ == "__main__":
    results = [main(*job) for job in JOBS]
    (HERE / "validation" / "3mf-3sets-validation.json").write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    for r in results:
        print(r["output"], [(p["plate"], [n for n, x, y in p["objects_centre_on_plate_mm"]]) for p in r["plates"]])
