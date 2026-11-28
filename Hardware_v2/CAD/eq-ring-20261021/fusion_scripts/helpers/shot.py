import json, sys, os, base64
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fmcp
d = sys.argv[1]; out = sys.argv[2]
raw = fmcp.call("tools/call", {"name": "fusion_mcp_read", "arguments": {"queryType": "screenshot", "direction": d, "width": 1400, "height": 1000, "transparentBackground": False}})
j = json.loads(raw)
for c in j.get("result", {}).get("content", []):
    if c.get("type") == "image":
        open(out, "wb").write(base64.b64decode(c["data"])); print("ok image", out); break
    t = c.get("text", "")
    try:
        dd = json.loads(t)
        if "base64Data" in dd:
            open(out, "wb").write(base64.b64decode(dd["base64Data"])); print("ok", out); break
        print(t[:500])
    except Exception:
        print(t[:500])
else:
    print(raw[:800])
