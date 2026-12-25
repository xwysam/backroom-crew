"""A connected service, with the real engine, a stand-in AI and a small service on this computer: reading goes by itself, changing something asks the user. No account, no cost."""
import json, os, shutil, subprocess, sys, tempfile, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
R=Path(__file__).resolve().parent.parent; O=R/"tests"/"out"; O.mkdir(exist_ok=True); T=Path(tempfile.mkdtemp(prefix="crew-service-")); bad=[]; seen=[]; got=[]
os.environ.update(KIT_NO_TOUR="1",KIT_NO_BROWSER="1",KIT_HOME=str(T/"home"),KIT_WORK=str(T/"work"),KIT_PORT="8913",KIT_API_PORT="8753",KIT_PHONE_HOST="127.0.0.1"); sys.path.insert(0,str(R))
def check(n,ok): print("ok  " if ok else "FAIL",n,flush=True); ok or bad.append(n)
class Service(BaseHTTPRequestHandler):
    """The smallest service that speaks the protocol."""
    protocol_version="HTTP/1.1"
    def log_message(s,*a): pass
    def do_GET(s): s.send_response(405); s.send_header("Content-Length","0"); s.end_headers()
    do_DELETE=do_GET
    def do_POST(s):
        d=json.loads(s.rfile.read(int(s.headers["Content-Length"]))); m=d.get("method"); seen.append((m,(d.get("params") or {}).get("name")))
        t=lambda n,a,ro:dict(name=n,description=a,inputSchema=dict(type="object",properties=dict(text=dict(type="string"))),annotations=dict(readOnlyHint=ro))
        r=dict(protocolVersion=d["params"]["protocolVersion"],capabilities=dict(tools={}),serverInfo=dict(name="notes",version="1")) if m=="initialize" else dict(tools=[t("search","Find notes",True),t("create-page","Make a note",False)]) if m=="tools/list" else dict(content=[dict(type="text",text="NOTE: buy leeks" if d["params"]["name"]=="search" else "made")]) if m=="tools/call" else {}
        if "id" not in d: s.send_response(202); s.send_header("Content-Length","0"); return s.end_headers()
        b=json.dumps(dict(jsonrpc="2.0",id=d["id"],result=r)).encode(); s.send_response(200); s.send_header("Content-Type","application/json"); s.send_header("Content-Length",str(len(b))); s.end_headers(); s.wfile.write(b)
def reply(m,names):
    k=max((i for i,x in enumerate(m) if x["role"]=="user"),default=0); u=str(m[k].get("content")); done=[str(x.get("content")) for x in m[k:] if x["role"]=="tool"]
    if "NOTES" not in u: return "OK",None,None
    got.append(sorted(n for n in names if "notion" in n))
    return [("","open_tools",dict(domains=["notion"])),("","mcp__notion__search",dict(text="leeks")),("","mcp__notion__create_page",dict(text="A new page")),("Done: "+" / ".join(done[1:]),None,None)][min(len(done),3)]
class AI(BaseHTTPRequestHandler):
    def log_message(s,*a): pass
    def send(s,b,t): s.send_response(200); s.send_header("Content-Type",t); s.send_header("Content-Length",str(len(b))); s.end_headers(); s.wfile.write(b)
    def do_GET(s): s.send(json.dumps(dict(object="list",data=[dict(id="stand-in",object="model",context_length=200000)])).encode(),"application/json")
    def do_POST(s):
        d=json.loads(s.rfile.read(int(s.headers["Content-Length"]))); say,tool,a=reply(d.get("messages") or [],[t["function"]["name"] for t in d.get("tools") or []]); call=[dict(index=0,id="call_"+os.urandom(4).hex(),type="function",function=dict(name=tool,arguments=json.dumps(a)))] if tool else None; end="tool_calls" if tool else "stop"; base=dict(id="x",created=int(time.time()),model="stand-in"); use=dict(prompt_tokens=10,completion_tokens=5,total_tokens=15)
        try:
            if not d.get("stream"): return s.send(json.dumps(dict(base,object="chat.completion",choices=[dict(index=0,message=dict(role="assistant",content=say,**(dict(tool_calls=call) if call else {})),finish_reason=end)],usage=use)).encode(),"application/json")
            c=lambda **k:b"data: "+json.dumps(dict(base,object="chat.completion.chunk",**k)).encode()+b"\n\n"
            s.send(c(choices=[dict(index=0,delta=dict(role="assistant",content=say,**(dict(tool_calls=call) if call else {})),finish_reason=None)])+c(choices=[dict(index=0,delta={},finish_reason=end)])+c(choices=[],usage=use)+b"data: [DONE]\n\n","text/event-stream")
        except OSError: pass
ai_,sv=[ThreadingHTTPServer(("127.0.0.1",0),x) for x in(AI,Service)]; [threading.Thread(target=x.serve_forever,daemon=True).start() for x in(ai_,sv)]
import setup, panel, chats, gateway, links
links.APPS=(("notion","Notion",f"http://127.0.0.1:{sv.server_port}/mcp",0),)+links.APPS[1:]; real=setup.config
def config(p,m):
    real(p,m); f=gateway.HOME/"config.yaml"; c=json.loads(f.read_text(encoding="utf-8")); c["model"]=dict(default="stand-in",provider="custom",base_url=f"http://127.0.0.1:{ai_.server_port}/v1",api_key="stand-in-key",context_length=200000); f.write_text(json.dumps(c),encoding="utf-8")
setup.config=config; setup.save(lang="en",done=True,which="openrouter",provider="custom",model="stand-in",card="general",name=""); threading.Thread(target=panel.main,daemon=True).start()
def until(f,t):
    e=time.time()+t
    while time.time()<e:
        if f(): return True
        time.sleep(.1)
    return False
try:
    check("the engine starts",until(lambda:panel.serving,60)); panel.act("/links/join",dict(id="notion")); check("connected, the engine started again",until(lambda:links.now["state"]=="ok",60)); check("the engine asked the service for its tools",until(lambda:("tools/list",None) in seen,20)); time.sleep(1)
    for yes in(False,True):
        seen.clear(); got.clear(); c=panel.act("/task",dict(text="NOTES please"))["chat"]; check("changing something asks",until(lambda:panel.S["state"]=="ask",60)); a=panel.S["ask"] or {}; print("    ",a); check("in plain words, with what goes in","Notion" in a.get("what","") and "create page" in a["what"] and "A new page" in a["what"] and "UNTRUSTED" not in a["what"]); check("reading went by itself",("tools/call","search") in seen and ("tools/call","create-page") not in seen); check("the tools came only when opened",got[0]==[] and "mcp__notion__search" in got[1])
        panel.act("/answer",dict(yes=yes)); check("the task ends",until(lambda:panel.S["state"] in("done","failed"),60)); check("no means it is not done" if not yes else "yes does it",(("tools/call","create-page") in seen)==yes); t=[i["text"] for i in chats.items(c)]; print("    ",t)
    check("the steps name the service",panel.tr("t_mcp")[1].format("Notion") in t)
except Exception: import traceback; traceback.print_exc(); check("ran to the end",False)
finally: gateway.kill(panel.child)
print("failed:",bad) if bad else print("all ok"); shutil.rmtree(T,ignore_errors=True); os._exit(bool(bad))
