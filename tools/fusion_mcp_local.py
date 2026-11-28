"""Call the user-enabled Fusion MCP endpoint over local Streamable HTTP."""
import json,sys,urllib.request
from pathlib import Path
ENDPOINT='http://127.0.0.1:27182/mcp'
def request(payload,session=None):
    headers={'Content-Type':'application/json','Accept':'application/json, text/event-stream'}
    if session:headers['MCP-Session-Id']=session
    req=urllib.request.Request(ENDPOINT,json.dumps(payload).encode(),headers)
    with urllib.request.urlopen(req,timeout=900) as r:
        data=r.read().decode();sid=r.headers.get('MCP-Session-Id',session)
    if data.startswith('event:') or data.startswith('data:'):
        messages=[line[5:].strip() for line in data.splitlines() if line.startswith('data:')]
        data=messages[-1] if messages else ''
    return (json.loads(data) if data else None),sid
def call(name,args):
    init,sid=request({'jsonrpc':'2.0','id':1,'method':'initialize','params':{'protocolVersion':'2024-11-05','capabilities':{},'clientInfo':{'name':'Codex local Fusion review','version':'1.0'}}})
    request({'jsonrpc':'2.0','method':'notifications/initialized'},sid)
    result,_=request({'jsonrpc':'2.0','id':2,'method':'tools/call','params':{'name':name,'arguments':args}},sid)
    return result
if __name__=='__main__':
    tool=sys.argv[1];argpath=Path(sys.argv[2]);args=json.loads(argpath.read_text(encoding='utf-8-sig'))
    result=call(tool,args)
    text=json.dumps(result,ensure_ascii=False,indent=2)
    if len(sys.argv)>3:Path(sys.argv[3]).write_text(text,encoding='utf-8')
    print(text)
