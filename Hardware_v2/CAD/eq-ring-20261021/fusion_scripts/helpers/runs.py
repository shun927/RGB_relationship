# usage: runs.py script.py out.txt [rw]
import json, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fmcp
s = open(sys.argv[1], encoding="utf-8").read()
ro = not (len(sys.argv) > 3 and sys.argv[3] == "rw")
raw = fmcp.call("tools/call", {"name": "fusion_mcp_execute", "arguments": {"featureType": "script", "object": {"readOnly": ro, "script": s}}})
j = json.loads(raw)
out = []
for c in j.get("result", {}).get("content", []):
    t = c.get("text", "")
    try:
        d = json.loads(t); out.append(d.get("message", t) if isinstance(d, dict) else t)
    except Exception:
        out.append(t)
if "error" in j: out.append(json.dumps(j["error"], ensure_ascii=False))
open(sys.argv[2], "w", encoding="utf-8").write("\n".join(out))
print("written", sum(len(x) for x in out), "chars")
