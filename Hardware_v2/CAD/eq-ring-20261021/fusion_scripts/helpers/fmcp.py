import json, sys, urllib.request, os
URL = "http://127.0.0.1:27182/mcp"
SF = os.path.join(os.path.dirname(os.path.abspath(__file__)), "session.txt")
def post(body, sid=None):
    h = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
    if sid: h["MCP-Session-Id"] = sid
    req = urllib.request.Request(URL, data=json.dumps(body).encode(), headers=h, method="POST")
    with urllib.request.urlopen(req, timeout=300) as r:
        return r.headers.get("MCP-Session-Id"), r.read().decode("utf-8", "replace")
def session():
    if os.path.exists(SF):
        return open(SF).read().strip()
    sid, _ = post({"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"fusion-mcp-client","version":"1.0"}}})
    post({"jsonrpc":"2.0","method":"notifications/initialized"}, sid)
    open(SF,"w").write(sid); return sid
def call(method, params):
    sid = session()
    try:
        _, txt = post({"jsonrpc":"2.0","id":2,"method":method,"params":params}, sid)
    except Exception as e:
        os.remove(SF); sid = session()
        _, txt = post({"jsonrpc":"2.0","id":2,"method":method,"params":params}, sid)
    return txt
if __name__ == "__main__":
    method = sys.argv[1]
    params = json.loads(sys.argv[2]) if len(sys.argv) > 2 else {}
    if len(sys.argv) > 3:  # file containing script argument
        params["arguments"][sys.argv[3]] = open(sys.argv[4], encoding="utf-8").read()
    out = call(method, params)
    try:
        j = json.loads(out)
        if "result" in j and "content" in j["result"]:
            for c in j["result"]["content"]:
                print(c.get("text", json.dumps(c)[:500]))
        else:
            print(json.dumps(j, ensure_ascii=False, indent=1))
    except Exception:
        print(out)
