"""Package the equator-ring frame + case into the v64 Creality Print project (settings unchanged).

Template: v64 ALL 7 (Ender-3 V3, 0.4 nozzle, eSUN PLA Basic, 0.16 mm, 4 walls, 25 %, tree(auto) supports).
Object 2 (upper frame) -> EQ_FRAME_RING_HUB (variant B, ring-down = assembly orientation)
Object 6 (central case) -> EQ_CENTRAL_CASE (floor on the bed)
Object 4 (lower frame)  -> removed (the equator ring has no lower frame)
Objects 8/10/12 (IR seat, clamp ring, IR port) -> slim tip 2026-10-22; 14 (IR spacer) unchanged from v64
Object 10 (clamp ring slot) -> IR_SLIDE_CLIP v34-v39 and again from v46 (2026-10-31: the glued mask did not hold); none in v40-v45
"""
from pathlib import Path
import json, zipfile, struct, hashlib, math
import xml.etree.ElementTree as E
import numpy as np

HERE = Path(__file__).resolve().parent.parent   # tools/ -> the eq-ring folder
CAD = HERE.parent
SOURCE = CAD / "v64-ender3v3-esun-20261021" / "RGB_v64_ALL_7_Ender3V3_eSUN_PLA_Basic_ONE_PLATE.3mf"
OUT_ALL = HERE / "print" / "RGB_EQ_RING_6_PARTS_Ender3V3_eSUN_PLA_Basic_ONE_PLATE.3mf"
OUT_NEW = HERE / "print" / "RGB_EQ_RING_NEW_2_PARTS_Ender3V3_eSUN_PLA_Basic.3mf"

NS = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
PN = "http://schemas.microsoft.com/3dmanufacturing/production/2015/06"
E.register_namespace("", NS); E.register_namespace("p", PN)
def tag(n): return "{" + NS + "}" + n

FLIP_X = np.diag([1.0, -1.0, -1.0])
# Variant B (adopted 2026-10-22): frame printed ring-down = assembly orientation (no flip); FLIP_X was variant A (hub-down)
REPLACE = {"2": (HERE / "stl" / "EQ_FRAME_RING_HUB.stl", np.eye(3)), "6": (HERE / "stl" / "EQ_CENTRAL_CASE.stl", np.eye(3)),
           # 2026-10-22 slim IR tip (hole D21, M20x1.5): seat / clamp / port mask replaced, same print orientation as v64 (assembly orientation)
           "8": (HERE / "stl" / "SELECTED_KEYED_SEAT_DEEP_IR_MOUNT.stl", np.eye(3)), "10": (HERE / "stl" / "IR_SLIDE_CLIP.stl", np.eye(3)),
           "12": (HERE / "stl" / "ORDERED_IR_PORT_MASK_TX4p4_RX6p2.stl", np.eye(3))}
REMOVE = "4"

def read_stl(p):
    raw = p.read_bytes(); n = struct.unpack_from("<I", raw, 80)[0]
    dt = np.dtype([("n", "<f4", (3,)), ("v", "<f4", (3, 3)), ("a", "<u2")])
    assert len(raw) == 84 + 50 * n, p
    return np.frombuffer(raw, dtype=dt, offset=84)["v"].astype(float)

def manifold(tri):
    edges = np.sort(np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]]), axis=1)
    _, counts = np.unique(edges, axis=0, return_counts=True)
    return bool(np.all(counts == 2))

def matrix(s):
    a = list(map(float, s.split())) if s else [1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0]
    m = np.eye(4); m[:3, :3] = np.array(a[:9]).reshape(3, 3).T; m[:3, 3] = a[9:]; return m

def build(positions, keep_ids, out_path, title):
    with zipfile.ZipFile(SOURCE) as z: files = {n: z.read(n) for n in z.namelist()}
    settings = json.loads(files["Metadata/project_settings.config"])
    assert settings["printer_model"] == "Creality Ender-3 V3"
    mo = E.fromstring(files["3D/3dmodel.model"]); mt = E.fromstring(files["Metadata/model_settings.config"])
    res = mo.find(tag("resources")); bld = mo.find(tag("build"))
    objects = {x.get("id"): x for x in res}; items = {x.get("objectid"): x for x in bld}
    configs = {x.get("id"): x for x in mt.findall("object")}
    rels = E.fromstring(files["3D/_rels/3dmodel.model.rels"])
    report = []
    # replace meshes
    for oid, (stl, rot) in REPLACE.items():
        if oid not in keep_ids: continue
        a = read_stl(stl) @ rot.T
        lo = a.min(axis=(0, 1)); hi = a.max(axis=(0, 1)); size = hi - lo; a -= (lo + hi) / 2
        verts, ids = np.unique(a.reshape(-1, 3).round(6), axis=0, return_inverse=True); tri = ids.reshape(-1, 3)
        tri = tri[(tri[:, 0] != tri[:, 1]) & (tri[:, 1] != tri[:, 2]) & (tri[:, 0] != tri[:, 2])]
        comp = objects[oid].find(tag("components")).find(tag("component"))
        mp = comp.get("{" + PN + "}path").lstrip("/")
        sub = E.fromstring(files[mp]); mesh = sub.find(".//" + tag("mesh")); mesh.clear()
        vs = E.SubElement(mesh, tag("vertices")); ts = E.SubElement(mesh, tag("triangles"))
        for p in verts: E.SubElement(vs, tag("vertex"), dict(zip("xyz", ("%.6f" % v for v in p))))
        for t in tri: E.SubElement(ts, tag("triangle"), dict(zip(("v1", "v2", "v3"), map(str, t))))
        files[mp] = E.tostring(sub, encoding="utf-8", xml_declaration=True)
        name = stl.stem
        configs[oid].find("metadata[@key='name']").set("value", name)
        for md in configs[oid].findall("part/metadata"):
            if md.get("key") == "name": md.set("value", name)
            if md.get("key") == "source_file": md.set("value", stl.name)
        report.append({"object_id": oid, "source": stl.name, "sha256": hashlib.sha256(stl.read_bytes()).hexdigest(),
                       "triangles": int(len(tri)), "manifold": manifold(tri), "oriented_size_mm": [round(float(x), 2) for x in size]})
    # drop objects not kept
    for oid in list(objects):
        if oid in keep_ids: continue
        comp = objects[oid].find(tag("components")).find(tag("component")); mp = comp.get("{" + PN + "}path")
        res.remove(objects[oid]); bld.remove(items[oid]); mt.remove(configs[oid])
        del files[mp.lstrip("/")]
        for r in list(rels):
            if r.get("Target") == mp: rels.remove(r)
        for inst in list(mt.find("plate").findall("model_instance")):
            if inst.find("metadata[@key='object_id']").get("value") == oid: mt.find("plate").remove(inst)
        for ai in list(mt.find("assemble")):
            if ai.get("object_id") == oid: mt.find("assemble").remove(ai)
    # place items (x, y) and rest them on the bed
    def world_vertices(oid, T):
        comp = objects[oid].find(tag("components")).find(tag("component"))
        sub = E.fromstring(files[comp.get("{" + PN + "}path").lstrip("/")])
        obj = [x for x in sub.find(tag("resources")) if x.get("id") == comp.get("objectid")][0]
        v = np.array([[float(p.get(k)) for k in "xyz"] for p in obj.find(tag("mesh")).find(tag("vertices"))])
        M = T @ matrix(comp.get("transform"))
        return v @ M[:3, :3].T + M[:3, 3]
    rows = []
    for oid in keep_ids:
        it = items[oid]; tr = it.get("transform").split()
        v0 = world_vertices(oid, matrix(" ".join(tr[:9] + ["0", "0", "0"])))
        x, y = positions[oid]; z = -v0[:, 2].min()
        tr[9], tr[10], tr[11] = "%.6f" % x, "%.6f" % y, "%.6f" % z
        it.set("transform", " ".join(tr))
        for ai in mt.find("assemble"):
            if ai.get("object_id") == oid:
                at = ai.get("transform").split(); at[9], at[10], at[11] = tr[9], tr[10], tr[11]; ai.set("transform", " ".join(at))
        for md in configs[oid].findall("part/metadata"):
            if md.get("key") == "source_offset_x": md.set("value", tr[9])
            if md.get("key") == "source_offset_y": md.set("value", tr[10])
            if md.get("key") == "source_offset_z": md.set("value", tr[11])
        v = world_vertices(oid, matrix(" ".join(tr)))
        lo, hi = v.min(axis=0), v.max(axis=0)
        assert lo[0] >= 3 and lo[1] >= 3 and hi[0] <= 217 and hi[1] <= 217, (oid, lo, hi)
        assert abs(lo[2]) < 1e-3, (oid, lo)
        rows.append({"id": oid, "name": configs[oid].find("metadata[@key='name']").get("value"),
                     "bounds_mm": [[round(float(a), 2) for a in lo], [round(float(a), 2) for a in hi]]})
    gaps = []
    for i, a in enumerate(rows):
        for b in rows[i + 1:]:
            sep = [max(a["bounds_mm"][0][k] - b["bounds_mm"][1][k], b["bounds_mm"][0][k] - a["bounds_mm"][1][k], 0) for k in (0, 1)]
            g = math.hypot(*sep); assert g >= 6, (a["name"], b["name"], g); gaps.append({"pair": [a["name"], b["name"]], "AABB_gap_mm": round(g, 1)})
    for md in mo.findall(tag("metadata")):
        if md.get("name") in ("CreationDate", "ModificationDate"): md.text = "2026-10-21"
        if md.get("name") == "Title": md.text = title
    settings["print_settings_id"] = "RGB EQ ring 0.16mm PLA Basic - standard supports"
    files["Metadata/project_settings.config"] = json.dumps(settings, ensure_ascii=False, indent=2).encode()
    files["3D/3dmodel.model"] = E.tostring(mo, encoding="utf-8", xml_declaration=True)
    files["Metadata/model_settings.config"] = E.tostring(mt, encoding="utf-8", xml_declaration=True)
    # write the rels without a namespace prefix: Creality Print matches the literal tag "Relationship"
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">']
    lines += [' <Relationship Target="%s" Id="%s" Type="%s"/>' % (r.get("Target"), r.get("Id"), r.get("Type")) for r in rels]
    lines.append("</Relationships>")
    files["3D/_rels/3dmodel.model.rels"] = "\n".join(lines).encode()
    for n in list(files):
        if n.endswith(".gcode") or n == "Metadata/slice_info.config" or (n.startswith(("Metadata/plate_", "Metadata/top_", "Metadata/pick_")) and n.endswith(".png")):
            del files[n]
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as z:
        for n, data in files.items(): z.writestr(n, data)
    with zipfile.ZipFile(out_path) as z: assert z.testzip() is None
    return {"output": out_path.name, "objects": rows, "pairwise_gaps": gaps, "mesh_replacements": report,
            "settings_changed": ["print_settings_id (label only)"], "sha256": hashlib.sha256(out_path.read_bytes()).hexdigest()}

if __name__ == "__main__":
    pos_all = {"2": (62.0, 75.0), "6": (168.0, 55.0), "8": (140.0, 128.0), "10": (190.0, 128.0), "12": (140.0, 175.0), "14": (190.0, 175.0)}
    r_all = build(pos_all, ["2", "6", "8", "10", "12", "14"], OUT_ALL, "RGB equator ring - 6 parts - Ender3V3 eSUN PLA Basic")
    pos_new = {"2": (70.0, 110.0), "6": (168.0, 110.0)}
    r_new = build(pos_new, ["2", "6"], OUT_NEW, "RGB equator ring - new 2 parts - Ender3V3 eSUN PLA Basic")
    out = {"status": "passed", "fusion_file": "rgb-ph3-chain-8-eq-ring v46 (v2 2026-10-25: smaller case, recessed PCB, even LEDs, LED tilt 60 deg, IR block on the LED side, top-loaded case nuts; v32 seat keyhole 0.35 mm + roofed nut slots; v33 flatted mask threads, 6.5 mm clamp ring, pared seat arms; v34-36 slide-in IR clip replaces ring and threads, seat columns, 2.0 mm clip + rubber strip, v34-39 slide-in clip; v40 snap claws; v41 plain seat, port mask glued, no clip; v42-43 thick column-to-ring joints, ear stub trimmed; v44-45 nut-slot crush ribs 0.15 mm; v46 back to the clip with the strengthened seat) + slim IR tip (hole D21)", "template": str(SOURCE.relative_to(CAD)),
           "template_sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest(), "slicer_run": False,
           "all_6": r_all, "new_2": r_new}
    (HERE / "validation" / "3mf-validation.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"all_6": [(o["name"], o["bounds_mm"]) for o in r_all["objects"]],
                      "min_gap_all_6": min(g["AABB_gap_mm"] for g in r_all["pairwise_gaps"]),
                      "meshes": r_all["mesh_replacements"]}, ensure_ascii=False, indent=1))
