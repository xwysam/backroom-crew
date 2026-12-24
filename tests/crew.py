"""A whole crew at work, with a stand-in AI on this computer: no account, no cost. Set HERMES_PY to test with a particular engine."""
import json, os, re, shutil, sys, tempfile, threading, time, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
R=Path(__file__).resolve().parent.parent; O=R/"tests"/"out"; O.mkdir(exist_ok=True); T=Path(tempfile.mkdtemp(prefix="crew-team-")); bad=[]; calls=[]; told=[]
os.environ.update(KIT_HOME=str(T/"home"),KIT_WORK=str(T/"work"),KIT_PORT="8859",KIT_API_PORT="8699"); sys.path.insert(0,str(R)); (T/"work"/"old-draft").mkdir(parents=True); (T/"work"/"old-draft"/"keep.txt").write_text("keep")
def check(n,ok): print("ok  " if ok else "FAIL",n,flush=True); ok or bad.append(n)
JOBS=["PART-A: look up prices","PART-B: write the shopping list","PART-C: clear the old draft folder"]
def reply(m):
    """What the stand-in AI does next: (words, tool, arguments)."""
    txt=lambda x:x if isinstance(x,str) else " ".join(p.get("text","") for p in x or [] if isinstance(p,dict)); users=[txt(x.get("content")) for x in m if x["role"]=="user"]; u=users[-1] if users else ""; done=[x for x in m[max((i for i,x in enumerate(m) if x["role"]=="user"),default=0):] if x["role"]=="tool"]
    if "PLAN THE STALL" in u:
        if not done: return "I will split this in three.","delegate_task",dict(tasks=[dict(goal=g,context="Work folder: "+str(T/"work")) for g in JOBS])
        calls.append(txt(done[-1]["content"])); return "All parts are in. The list is in shopping-list.txt.",None,None
    time.sleep(2)
    if "PART-A" in u: return ("","write_file",dict(path=str(T/"work"/"prices.txt"),content="soup 5")) if not done else ("Prices are in prices.txt.",None,None)
    if "PART-B" in u: return ("","write_file",dict(path=str(T/"work"/"shopping-list.txt"),content="leeks")) if not done else ("The list is written.",None,None)
    if "PART-C" in u: return ("","terminal",dict(command="rm -rf old-draft")) if not done else ("I was not allowed to delete the folder.",None,None)
    if "SLOW" in u and not done: return "","delegate_task",dict(tasks=[dict(goal="WAIT-1: read the slow supplier page",context="none"),dict(goal="WAIT-2: read the slow market page",context="none")])
    if "WAIT-" in u: time.sleep(25); return "late",None,None
    return "OK",None,None
class AI(BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def do_GET(self): self.send(json.dumps(dict(object="list",data=[dict(id="stand-in",object="model",context_length=200000)])).encode(),"application/json")
    def send(self,b,t):
        self.send_response(200); self.send_header("Content-Type",t); self.send_header("Content-Length",str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_POST(self):
        d=json.loads(self.rfile.read(int(self.headers["Content-Length"]))); told.extend(t["function"]["description"] for t in d.get("tools") or [] if t["function"]["name"]=="delegate_task" and not told); say,tool,args=reply(d.get("messages") or []); use=dict(prompt_tokens=1000,completion_tokens=50,total_tokens=1050)
        call=[dict(index=0,id="call_"+os.urandom(4).hex(),type="function",function=dict(name=tool,arguments=json.dumps(args)))] if tool else None; end="tool_calls" if tool else "stop"; base=dict(id="x",created=int(time.time()),model="stand-in")
        try:
            if not d.get("stream"): return self.send(json.dumps(dict(base,object="chat.completion",choices=[dict(index=0,message=dict(role="assistant",content=say,**(dict(tool_calls=call) if call else {})),finish_reason=end)],usage=use)).encode(),"application/json")
            c=lambda **k:b"data: "+json.dumps(dict(base,object="chat.completion.chunk",**k)).encode()+b"\n\n"
            self.send(c(choices=[dict(index=0,delta=dict(role="assistant",content=say,**(dict(tool_calls=call) if call else {})),finish_reason=None)])+c(choices=[dict(index=0,delta={},finish_reason=end)])+c(choices=[],usage=use)+b"data: [DONE]\n\n","text/event-stream")
        except OSError: pass
ai=ThreadingHTTPServer(("127.0.0.1",0),AI); threading.Thread(target=ai.serve_forever,daemon=True).start()
import setup, panel, chats, gateway
real=setup.config
def config(p,m):
    real(p,m); f=gateway.HOME/"config.yaml"; c=json.loads(f.read_text(encoding="utf-8")); c["model"]=dict(default="stand-in",provider="custom",base_url=f"http://127.0.0.1:{ai.server_port}/v1",api_key="stand-in-key",context_length=200000); f.write_text(json.dumps(c),encoding="utf-8")
setup.config=config; setup.save(lang="en",done=True,which="openrouter",provider="custom",model="stand-in",card="general",name="")
threading.Thread(target=panel.main,daemon=True).start(); U="http://127.0.0.1:8859/"
def until(f,t):
    e=time.time()+t
    while time.time()<e:
        if f(): return True
        time.sleep(.3)
    return False
from playwright.sync_api import sync_playwright
try:
    check("the engine starts",until(panel.up,120) and until(lambda:any(True for _ in [urllib.request.urlopen(U+"words")]),20))
    with sync_playwright() as p:
        b=p.chromium.launch(channel="chrome"); g=b.new_page(viewport={"width":1200,"height":900}); errs=[]; g.on("pageerror",lambda e:errs.append(str(e))); g.goto(U); g.wait_for_timeout(800); g.fill("#t","PLAN THE STALL for Saturday"); g.click("#go")
        def ready(f,t):
            e=time.time()+t
            while time.time()<e:
                if f(): return True
                g.wait_for_timeout(150)
            return False
        check("three teammates start, side by side",ready(lambda:g.locator(".mate.busy").count()==3,60)); check("the desk says how many are working",ready(lambda:"3 teammates" in g.inner_text("#h"),5)); g.wait_for_timeout(700); g.screenshot(path=O/"crew-working.png")
        check("each card shows what that teammate is doing",ready(lambda:"riting" in " ".join(g.locator(".mate em").all_inner_texts()),20))
        check("a teammate's risky step asks the user",ready(lambda:panel.S["state"]=="ask",20)); g.wait_for_timeout(600); g.screenshot(path=O/"crew-ask.png"); g.click("#no")
        check("the lead waits, then finishes",ready(lambda:panel.S["state"]=="done",90)); g.wait_for_timeout(500); g.screenshot(path=O/"crew-done.png"); its=chats.items(panel.S["chat"]); m=[i for i in its if i["kind"]=="mate"]
        check("all three handed in",len(m)==3 and not any(i.get("busy") for i in m)); check("their files are there",(T/"work"/"prices.txt").exists() and (T/"work"/"shopping-list.txt").exists())
        check("after a no, the folder is still there",(T/"work"/"old-draft"/"keep.txt").exists()); (O/"crew-result.txt").write_text(str(calls)+"\n"+str(told)+"\n"+"\n".join(x for _,x in panel.raw)+"\n"+json.dumps(chats.idx,indent=1)+"\n"+"\n".join(f"{x.name} {x.read_text()}" for x in chats.METER.glob("*")),encoding="utf-8"); check("the lead got every result",calls and "prices.txt" in calls[-1] and "not allowed" in calls[-1])
        c=panel.S["chat"]; panel.measure(c); check("teammates count in the usage",chats.idx[c]["total"]>=1050*8); print("     used",chats.idx[c]["total"])
        g.fill("#t","SLOW one"); g.click("#go"); ready(lambda:g.locator(".mate.busy").count()==2,60);  g.click("#stop",timeout=4000); check("Stop also stops the teammates",ready(lambda:panel.S["state"]=="stopped",20) and g.locator(".mate.busy").count()==0)
        kids=chats.idx[c]["kids"][:]; check("deleting the chat deletes the teammates' notes",until(lambda:panel.forget(c)=="",60) and not any((chats.METER/(k+".json")).exists() for k in kids)); check("no page errors",not errs); b.close()
finally:
    (O/"crew-raw.txt").write_text("\n".join(x for _,x in panel.raw)+"\n"+"\n".join(f"{x.name}: {x.read_text(encoding='utf-8')}" for x in chats.METER.glob("*")),encoding="utf-8")
    gateway.kill(panel.child); (O/"crew-engine.txt").write_bytes((gateway.LOGS/"gateway.txt").read_bytes() if (gateway.LOGS/"gateway.txt").exists() else b""); time.sleep(1); shutil.rmtree(T,ignore_errors=True)
sys.stdout.flush(); os._exit(bool(bad))
