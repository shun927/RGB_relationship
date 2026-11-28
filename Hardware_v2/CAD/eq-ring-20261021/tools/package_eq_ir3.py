"""IR seat, port mask and clip print files (v46, 2026-10-31). The super-glued mask came off, so the clip is back
(compact rounded v39 clip; 2.5 / 2.6 / 2.7 mm, 2-4 dimples, still being compared) with the strengthened seat.

Made from the 1-plate project (package_eq_3mf.py), so the printer and filament settings are the template's.
Every other part is dropped; each kept part gets copies, each with its own mesh file and UUID.
v33 (seat, clamp ring, mask) is in backup/v33; v40-v45 (claws, glued mask) in backup/v40..v45.
"""
from pathlib import Path
import copy, hashlib, json, re, sys, uuid, zipfile
import xml.etree.ElementTree as E
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from package_eq_3mf import read_stl

HERE = Path(__file__).resolve().parent.parent   # tools/ -> the eq-ring folder
SRC = HERE / "print" / "RGB_EQ_RING_6_PARTS_Ender3V3_eSUN_PLA_Basic_ONE_PLATE.3mf"
OUT = HERE / "print" / "RGB_EQ_RING_IR_PARTS_x3_Ender3V3_eSUN_PLA_Basic.3mf"
TITLE = "RGB equator ring - IR seat, port mask x3 + clips 2.5/2.6/2.7 mm x3 (v46) - Ender3V3 eSUN PLA Basic"
NS = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
PN = "http://schemas.microsoft.com/3dmanufacturing/production/2015/06"
E.register_namespace("", NS); E.register_namespace("p", PN)
def tag(n): return "{" + NS + "}" + n
BED = 220.0
def clips(rows, xs, tag=True):
    """Clips 2.5 / 2.6 / 2.7 mm (25 x 23 mm): one row per thickness, one column per orb."""
    return [("IR_SLIDE_CLIP_%smm%s" % (t.replace("p", "."), "_%d" % (k + 1) if tag else ""), x, y, HERE / "stl" / ("IR_SLIDE_CLIP_T%s.stl" % t))
            for t, y in zip(("2p5", "2p6", "2p7"), rows) for k, x in enumerate(xs)]
# name in the source project -> list of (copy name, x, y, variant STL or None); seats 25 x 35.4, masks 24 x 24
LAYOUT = {
    "SELECTED_KEYED_SEAT_DEEP_IR_MOUNT": [("SELECTED_KEYED_SEAT_DEEP_IR_MOUNT_%d" % (k + 1), x, 35.0, None) for k, x in enumerate((30.0, 65.0, 100.0))],
    "ORDERED_IR_PORT_MASK_TX4p4_RX6p2": [("ORDERED_IR_PORT_MASK_TX4p4_RX6p2_%d" % (k + 1), x, 85.0, None) for k, x in enumerate((30.0, 65.0, 100.0))],
    "IR_SLIDE_CLIP": clips((30.0, 62.0, 94.0), (140.0, 172.0, 204.0)),
}
# test fit (2026-10-28, user request): one frame + one IR seat, port mask and one clip of each thickness, one plate
OUT_TEST = HERE / "print" / "RGB_EQ_RING_TEST_FIT_FRAME_IR_Ender3V3_eSUN_PLA_Basic.3mf"
TITLE_TEST = "RGB equator ring - test fit: frame + IR seat + port mask + clips 2.5/2.6/2.7 (v46) - Ender3V3 eSUN PLA Basic"
LAYOUT_TEST = {
    "EQ_FRAME_RING_HUB": [("EQ_FRAME_RING_HUB", 63.0, 63.0, None)],
    "SELECTED_KEYED_SEAT_DEEP_IR_MOUNT": [("SELECTED_KEYED_SEAT_DEEP_IR_MOUNT", 150.0, 40.0, None)],
    "ORDERED_IR_PORT_MASK_TX4p4_RX6p2": [("ORDERED_IR_PORT_MASK_TX4p4_RX6p2", 190.0, 40.0, None)],
    "IR_SLIDE_CLIP": clips((90.0, 122.0, 154.0), (160.0,), tag=False),
}


def mesh_xyz(data):
    v = re.findall(rb'<vertex x="([-\d.e]+)" y="([-\d.e]+)" z="([-\d.e]+)"', data)
    return np.array([[float(a), float(b), float(c)] for a, b, c in v])


def write_mesh(data, stl):
    """Replace the mesh in one object file with an STL, centred like package_eq_3mf.py does."""
    a = read_stl(stl); lo = a.min(axis=(0, 1)); hi = a.max(axis=(0, 1)); a -= (lo + hi) / 2
    verts, ids = np.unique(a.reshape(-1, 3).round(6), axis=0, return_inverse=True); tri = ids.reshape(-1, 3)
    tri = tri[(tri[:, 0] != tri[:, 1]) & (tri[:, 1] != tri[:, 2]) & (tri[:, 0] != tri[:, 2])]
    sub = E.fromstring(data); mesh = sub.find(".//" + tag("mesh")); mesh.clear()
    vs = E.SubElement(mesh, tag("vertices")); ts = E.SubElement(mesh, tag("triangles"))
    for p in verts: E.SubElement(vs, tag("vertex"), dict(zip("xyz", ("%.6f" % v for v in p))))
    for t in tri: E.SubElement(ts, tag("triangle"), dict(zip(("v1", "v2", "v3"), map(str, t))))
    return E.tostring(sub, encoding="utf-8", xml_declaration=True), float(hi[2] - lo[2])


def main(LAYOUT=LAYOUT, OUT=OUT, TITLE=TITLE, SETTINGS=None):
    with zipfile.ZipFile(SRC) as z: files = {n: z.read(n) for n in z.namelist()}
    if SETTINGS:                                      # print-setting overrides for this file only (same value types)
        ps = json.loads(files["Metadata/project_settings.config"])
        for k, v in SETTINGS.items():
            assert k in ps, k
            ps[k] = [v] * len(ps[k]) if isinstance(ps[k], list) else v
        files["Metadata/project_settings.config"] = json.dumps(ps, ensure_ascii=False, indent=2).encode()
    mo = E.fromstring(files["3D/3dmodel.model"]); mt = E.fromstring(files["Metadata/model_settings.config"])
    res, bld = mo.find(tag("resources")), mo.find(tag("build"))
    rels = E.fromstring(files["3D/_rels/3dmodel.model.rels"])
    plate = mt.find("plate"); assemble = mt.find("assemble")
    cfgs = {c.get("id"): c for c in mt.findall("object")}
    keep = {i: c.find("metadata[@key='name']").get("value") for i, c in cfgs.items() if c.find("metadata[@key='name']").get("value") in LAYOUT}
    assert sorted(keep.values()) == sorted(LAYOUT), keep
    def path_of(o): return o.find(tag("components")).find(tag("component")).get("{" + PN + "}path").lstrip("/")
    # drop every other part: objects, build items, settings, plate instances, assemble items, mesh files, rels
    for o in [o for o in res if o.get("id") not in keep]:
        p = path_of(o); files.pop(p, None); res.remove(o)
        for r in [r for r in rels if r.get("Target") == "/" + p]: rels.remove(r)
    for it in [it for it in bld if it.get("objectid") not in keep]: bld.remove(it)
    for i, c in cfgs.items():
        if i not in keep: mt.remove(c)
    for mi in [mi for mi in plate.findall("model_instance") if mi.find("metadata[@key='object_id']").get("value") not in keep]: plate.remove(mi)
    if assemble is not None:
        for a in [a for a in assemble if a.get("object_id") not in keep]: assemble.remove(a)

    def place(item, cfg, ai, x, y, z=None):
        tr = item.get("transform").split(); tr[9], tr[10] = "%.6f" % x, "%.6f" % y
        if z is not None: tr[11] = "%.6f" % z
        item.set("transform", " ".join(tr))
        for md in cfg.findall("part/metadata"):
            for k, i in (("source_offset_x", 9), ("source_offset_y", 10), ("source_offset_z", 11)):
                if md.get("key") == k: md.set("value", tr[i])
        if ai is not None:
            at = ai.get("transform").split(); at[9], at[10], at[11] = tr[9], tr[10], tr[11]; ai.set("transform", " ".join(at))

    next_id, ident = 200, 1000
    for sid, name in keep.items():
        obj = [o for o in res if o.get("id") == sid][0]; item = [it for it in bld if it.get("objectid") == sid][0]
        cfg0 = cfgs[sid]; ai0 = None if assemble is None else [a for a in assemble if a.get("object_id") == sid][0]
        src_path = path_of(obj); src_data = files[src_path]
        for k, (cname, x, y, stl) in enumerate(LAYOUT[name]):
            if k == 0:
                o2, it2, cfg, ai, path = obj, item, cfg0, ai0, src_path
            else:
                nid = str(next_id); next_id += 2
                path = src_path.replace(".model", "_copy%d.model" % (k + 1))
                head = src_data[:2000].decode("utf-8", "replace"); old_uuid = head.split('p:UUID="', 1)[1].split('"', 1)[0]
                files[path] = src_data.replace(old_uuid.encode(), str(uuid.uuid4()).encode(), 1)
                r = copy.deepcopy([r_ for r_ in rels if r_.get("Target") == "/" + src_path][0])
                r.set("Target", "/" + path); r.set("Id", "rel-%s-%d" % (sid, k + 1)); rels.append(r)
                o2 = copy.deepcopy(obj); o2.set("id", nid); o2.set("{" + PN + "}UUID", str(uuid.uuid4()))
                c2 = o2.find(tag("components")).find(tag("component"))
                c2.set("{" + PN + "}path", "/" + path); c2.set("{" + PN + "}UUID", str(uuid.uuid4()))
                res.append(o2)
                it2 = copy.deepcopy(item); it2.set("objectid", nid); it2.set("{" + PN + "}UUID", str(uuid.uuid4())); bld.append(it2)
                cfg = copy.deepcopy(cfg0); cfg.set("id", nid); mt.insert(list(mt).index(plate), cfg)
                ai = None
                if ai0 is not None:
                    ai = copy.deepcopy(ai0); ai.set("object_id", nid); assemble.append(ai)
                mi = E.SubElement(plate, "model_instance")
                for kk, vv in (("object_id", nid), ("instance_id", "0"), ("identify_id", str(ident))):
                    E.SubElement(mi, "metadata", {"key": kk, "value": vv})
                ident += 11
            cfg.find("metadata[@key='name']").set("value", cname)
            z = None
            if stl is not None:                      # clip variant: its own mesh, resting on the bed
                files[path], h = write_mesh(files[path], stl); z = h / 2
                for md in cfg.findall("part/metadata"):
                    if md.get("key") == "name": md.set("value", cname)
                    if md.get("key") == "source_file": md.set("value", stl.name)
            place(it2, cfg, ai, x, y, z)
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
    # check: every part on the bed, resting on it, unrotated, footprints at least 5 mm apart
    n_parts = sum(len(v) for v in LAYOUT.values())
    with zipfile.ZipFile(OUT) as z:
        assert z.testzip() is None
        mo2 = E.fromstring(z.read("3D/3dmodel.model")); mt2 = E.fromstring(z.read("Metadata/model_settings.config"))
        objs = {o.get("id"): path_of(o) for o in mo2.find(tag("resources"))}
        boxes, heights = [], []
        for it in mo2.find(tag("build")):
            tr = list(map(float, it.get("transform").split()))
            assert tr[:9] == [1, 0, 0, 0, 1, 0, 0, 0, 1], tr
            v = mesh_xyz(z.read(objs[it.get("objectid")]))
            assert abs(tr[11] + v[:, 2].min()) < 1e-3, ("not on the bed", tr[11], v[:, 2].min())
            boxes.append((tr[9] + v[:, 0].min(), tr[9] + v[:, 0].max(), tr[10] + v[:, 1].min(), tr[10] + v[:, 1].max()))
            heights.append(round(float(v[:, 2].max() - v[:, 2].min()), 2))
    assert len(boxes) == n_parts and len(mt2.find("plate").findall("model_instance")) == n_parts
    assert all(0 < a and b < BED and 0 < c and d < BED for a, b, c, d in boxes), boxes
    gap = min(max(p[0] - q[1], q[0] - p[1], p[2] - q[3], q[2] - p[3]) for i, p in enumerate(boxes) for q in boxes[i + 1:])
    assert gap >= 5, gap
    names = [c.find("metadata[@key='name']").get("value") for c in mt2.findall("object")]
    return {"output": OUT.name, "source": SRC.name, "objects": names, "heights_mm": heights, "min_gap_mm": round(gap, 1),
            "sha256": hashlib.sha256(OUT.read_bytes()).hexdigest()}


# what is left once the frames and cases are printed (2026-10-29, user): IR seat, port mask, IR spacer and clips x3
OUT_REST = HERE / "print" / "RGB_EQ_RING_REMAINING_IR_PARTS_x3_Ender3V3_eSUN_PLA_Basic.3mf"
TITLE_REST = "RGB equator ring - remaining parts x3: IR seat, port mask, IR spacer, clips 2.5/2.6/2.7 mm (v46) - Ender3V3 eSUN PLA Basic"
LAYOUT_REST = {
    "SELECTED_KEYED_SEAT_DEEP_IR_MOUNT": [("SELECTED_KEYED_SEAT_DEEP_IR_MOUNT_%d" % (k + 1), x, 35.0, None) for k, x in enumerate((30.0, 65.0, 100.0))],
    "ORDERED_IR_PORT_MASK_TX4p4_RX6p2": [("ORDERED_IR_PORT_MASK_TX4p4_RX6p2_%d" % (k + 1), x, 80.0, None) for k, x in enumerate((30.0, 65.0, 100.0))],
    "IR_SPACER_RELIEVED_FOR_C1": [("IR_SPACER_RELIEVED_FOR_C1_%d" % (k + 1), x, 110.0, None) for k, x in enumerate((30.0, 65.0, 100.0))],
    "IR_SLIDE_CLIP": clips((30.0, 62.0, 94.0), (140.0, 172.0, 204.0)),
}
# the IR seat and the clips only, 3 orbs (2026-10-31, user: the masks are printed)
OUT_SEAT = HERE / "print" / "RGB_EQ_RING_IR_SEAT_CLIPS_x3_Ender3V3_eSUN_PLA_Basic.3mf"
TITLE_SEAT = "RGB equator ring - IR seat x3 + clips 2.5/2.6/2.7 mm x3 (v46, strong settings) - Ender3V3 eSUN PLA Basic"
# stronger settings for these small parts (2026-10-31, user ok): solid infill, 6 walls, hotter nozzle and less fan
# so the layers fuse better (the seat columns are loaded across the layers)
SETTINGS_SEAT = {"sparse_infill_density": "100%", "wall_loops": "6", "nozzle_temperature": "225", "nozzle_temperature_initial_layer": "225",
                 "fan_min_speed": "50", "fan_max_speed": "60", "print_settings_id": "RGB EQ ring 0.16mm PLA Basic - strong small parts (100% infill, 6 walls, 225C, fan 50-60%)"}
LAYOUT_SEAT = {"SELECTED_KEYED_SEAT_DEEP_IR_MOUNT": [("SELECTED_KEYED_SEAT_DEEP_IR_MOUNT_%d" % (k + 1), x, 50.0, None) for k, x in enumerate((60.0, 100.0, 140.0))],
               "IR_SLIDE_CLIP": clips((100.0, 132.0, 164.0), (60.0, 100.0, 140.0))}

# one complete orb on one plate (2026-10-31, user): frame, case, IR seat, port mask, IR spacer and one clip of each thickness
OUT_1SET = HERE / "print" / "RGB_EQ_RING_1SET_ALL_PARTS_Ender3V3_eSUN_PLA_Basic.3mf"
TITLE_1SET = "RGB equator ring - 1 set: frame, case, IR seat, port mask, IR spacer, clips 2.5/2.6/2.7 (v46) - Ender3V3 eSUN PLA Basic"
LAYOUT_1SET = {
    "EQ_FRAME_RING_HUB": [("EQ_FRAME_RING_HUB", 62.0, 75.0, None)],
    "EQ_CENTRAL_CASE": [("EQ_CENTRAL_CASE", 168.0, 55.0, None)],
    "SELECTED_KEYED_SEAT_DEEP_IR_MOUNT": [("SELECTED_KEYED_SEAT_DEEP_IR_MOUNT", 140.0, 128.0, None)],
    "ORDERED_IR_PORT_MASK_TX4p4_RX6p2": [("ORDERED_IR_PORT_MASK_TX4p4_RX6p2", 140.0, 175.0, None)],
    "IR_SPACER_RELIEVED_FOR_C1": [("IR_SPACER_RELIEVED_FOR_C1", 190.0, 175.0, None)],
    "IR_SLIDE_CLIP": [("IR_SLIDE_CLIP_2.5mm", 190.0, 128.0, HERE / "stl" / "IR_SLIDE_CLIP_T2p5.stl"),
                      ("IR_SLIDE_CLIP_2.6mm", 190.0, 200.0, HERE / "stl" / "IR_SLIDE_CLIP_T2p6.stl"),
                      ("IR_SLIDE_CLIP_2.7mm", 60.0, 160.0, HERE / "stl" / "IR_SLIDE_CLIP_T2p7.stl")],
}

# IR seat x2 + one clip of each thickness, strong settings (2026-11-01, user)
# IR seat x2 + one clip of each thickness, strong settings (2026-11-01, user)
OUT_SEAT2 = HERE / "print" / "RGB_EQ_RING_IR_SEAT_x2_CLIPS_3TYPES_Ender3V3_eSUN_PLA_Basic.3mf"
TITLE_SEAT2 = "RGB equator ring - IR seat x2 + clips 2.5/2.6/2.7 mm x1 (v46, strong settings) - Ender3V3 eSUN PLA Basic"
LAYOUT_SEAT2 = {"SELECTED_KEYED_SEAT_DEEP_IR_MOUNT": [("SELECTED_KEYED_SEAT_DEEP_IR_MOUNT_%d" % (k + 1), x, 75.0, None) for k, x in enumerate((90.0, 130.0))],
                "IR_SLIDE_CLIP": [("IR_SLIDE_CLIP_%smm" % t.replace("p", "."), x, 125.0, HERE / "stl" / ("IR_SLIDE_CLIP_T%s.stl" % t))
                                  for t, x in zip(("2p5", "2p6", "2p7"), (70.0, 110.0, 150.0))]}

if __name__ == "__main__":
    print(json.dumps([main(), main(LAYOUT_TEST, OUT_TEST, TITLE_TEST), main(LAYOUT_REST, OUT_REST, TITLE_REST), main(LAYOUT_SEAT, OUT_SEAT, TITLE_SEAT, SETTINGS_SEAT), main(LAYOUT_1SET, OUT_1SET, TITLE_1SET), main(LAYOUT_SEAT2, OUT_SEAT2, TITLE_SEAT2, SETTINGS_SEAT)], ensure_ascii=False, indent=1))
