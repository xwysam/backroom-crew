"""Add a second AI, use it, remove it. The lead must keep its own throughout. A stand-in AI on this computer: no account, no cost."""
import json, os, shutil, sys, tempfile, threading, time, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
R=Path(__file__).resolve().parent.parent; O=R/"tests"/"out"; O.mkdir(exist_ok=True); T=Path(tempfile.mkdtemp(prefix="crew-add-")); bad=[]; heard=[]
os.environ.update(KIT_NO_TOUR="1",KIT_HOME=str(T/"home"),KIT_WORK=str(T/"work"),KIT_PORT="8855",KIT_API_PORT="8695"); sys.path.insert(0,str(R)); (T/"work").mkdir(parents=True)
T0=time.time()
def check(n,ok): print("ok  " if ok else "FAIL",n,f"({time.time()-T0:.0f}s)",flush=True); ok or bad.append(n)
def reply(m): return "OK",None,None
class AI(BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def do_GET(self):
        if self.path.startswith("/shut/"): self.send_response(401); self.send_header("Content-Length","0"); self.end_headers(); return
        if self.path.startswith("/quiet/"): self.send_response(404); self.send_header("Content-Length","0"); self.end_headers(); return
        self.send(json.dumps(dict(object="list",data=[dict(id=x,object="model",context_length=200000) for x in("stand-in","stand-in-2")])).encode(),"application/json")
    def send(self,b,t):
        self.send_response(200); self.send_header("Content-Type",t); self.send_header("Content-Length",str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_POST(self):
        d=json.loads(self.rfile.read(int(self.headers["Content-Length"]))); heard.append((self.headers.get("Authorization"),d.get("model"))); say,tool,args=reply(d.get("messages") or []); use=dict(prompt_tokens=1000,completion_tokens=50,total_tokens=1050)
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
    real(p,m)
    if p!="custom": return
    f=gateway.HOME/"config.yaml"; c=json.loads(f.read_text(encoding="utf-8")); c["model"]=dict(default="stand-in",provider="custom",base_url=f"http://127.0.0.1:{ai.server_port}/v1",api_key="stand-in-key",context_length=200000); f.write_text(json.dumps(c),encoding="utf-8")
setup.config=config; setup.save(lang="en",done=True,which="openrouter",provider="custom",model="stand-in",card="general",name="")
threading.Thread(target=panel.main,daemon=True).start(); U="http://127.0.0.1:8855/"
def until(f,t):
    e=time.time()+t
    while time.time()<e:
        if f(): return True
        time.sleep(.3)
    return False
from playwright.sync_api import sync_playwright
from playwright.sync_api import sync_playwright
KEY="sk-stand-in-"+"0"*40; env=lambda:(gateway.HOME/".env").read_text(encoding="utf-8") if (gateway.HOME/".env").exists() else ""; lead=lambda:(setup.load()["which"],setup.load()["provider"],setup.load()["model"])
try:
    check("the engine starts",until(lambda:panel.serving and panel.up(),120)); was=lead(); real_target=setup.target
    with sync_playwright() as p:
        b=p.chromium.launch(channel="chrome"); g=b.new_page(viewport={"width":1100,"height":860}); errs=[]; g.on("pageerror",lambda e:errs.append(str(e)))
        def ready(f,t):
            e=time.time()+t
            while time.time()<e:
                if f(): return True
                g.wait_for_timeout(200)
            return False
        g.goto(U+"ai"); g.wait_for_timeout(1200); g.click("#more button:has-text('DeepSeek')"); g.wait_for_timeout(900); check("adding starts at the key",g.locator("#k").count()==1); setup.target=lambda w:"custom"
        g.fill("#k",KEY); g.click("#next"); check("the new AI is tested and added",ready(lambda:"Now you can give it" in g.inner_text("body"),90)); g.screenshot(path=O/"add-ok.png"); setup.target=real_target
        check("the lead keeps its own AI",lead()==was and panel.up()); g.click("#next"); check("back on the page with the AIs",ready(lambda:"/ai" in g.url and g.locator("#ais h3:has-text('DeepSeek')").count()==1,10))
        a=panel.board.B["agents"][0]; r=panel.act("/ai/member",dict(id=a["id"],ai="deepseek|deepseek-chat")); check("a member can be given the new AI",not r and a["ai"]=="deepseek|deepseek-chat"); r=panel.act("/ai/member",dict(id=a["id"],ai="xai|grok-4.7")); check("an AI that is not connected is refused",bool(r) and a["ai"]=="deepseek|deepseek-chat")
        w=json.loads((chats.METER/"crew-ai.json").read_text(encoding="utf-8")); check("teammates in a chat follow the choice",w[panel.board.person(a)["name"]]["hard"]==["deepseek|deepseek-chat","high"])
        g.reload(); g.wait_for_timeout(1500); g.click("#ais section:has(h3:has-text('DeepSeek')) .del"); g.click("#d .del"); check("removing deletes the key",ready(lambda:KEY not in env() and g.locator("#ais h3:has-text('DeepSeek')").count()==0,60)); check("who used it goes back to automatic",a["ai"]=="" and lead()==was and until(lambda:panel.serving and panel.up(),60)); W="127.0.0.1:%d"%ai.server_port;
        def fill(url,key): g.goto("about:blank"); g.goto(U+"setup?add=own"); g.wait_for_timeout(700); g.fill("#ou",url); g.fill("#k",key); g.click("#next"); g.wait_for_timeout(400)
        def says(t): return ready(lambda:t in g.inner_text("#err"),20)
        fill("hello there",KEY); check("a wrong address is explained",says("Base URL")); g.screenshot(path=O/"own.png",full_page=True); fill("http://example.com/v1",KEY); check("a key never goes over an open line",says("not encrypted")); fill(f"http://{W}/shut",KEY); check("a refused key is explained",says("not accepted")); check("nothing is left behind",not setup.owns() and KEY not in env())
        fill(f"http://{W}/quiet/v1",KEY); check("without a list it asks for a model name",ready(lambda:g.is_visible("#om"),20) and not setup.owns())
        heard.clear(); fill(f"http://{W}/v1/chat/completions",KEY); check("another service is tested and added",ready(lambda:"Now you can give it" in g.inner_text("body"),90)); check("it was asked with the user's key",any(a=="Bearer "+KEY and m=="stand-in-2" or m=="stand-in" for a,m in heard)); i=next(iter(setup.owns()),""); check("the lead still keeps its own AI",lead()==was)
        l=panel.board.ais(True); check("its models can be chosen",any(x["id"]==i and "stand-in-2" in x["models"] for x in l)); r=panel.act("/ai/member",dict(id=a["id"],ai=i+"|stand-in-2")); check("a member can use it",not r and a["ai"]==i+"|stand-in-2"); g.goto(U+"ai"); g.wait_for_timeout(1500); g.screenshot(path=O/"own-list.png")
        r=panel.act("/ai/remove",dict(id=i)); check("removing it forgets address and key",not r and not setup.owns() and KEY not in env() and i not in setup.KEYS and a["ai"]=="" and lead()==was)
        g.goto(U+"setup?add=deepseek"); g.wait_for_timeout(600); g.screenshot(path=O/"key-guide.png",full_page=True); g.fill("#k","sk-ant-"+"0"*30); check("a key tells whose it is",ready(lambda:"Claude" in g.inner_text(".way p[role=status]") and g.input_value("#k").startswith("sk-ant-"),5)); g.click(".stuck summary"); g.click(".stuck .btn"); check("the lead can be asked for help",ready(lambda:g.locator("#t").count()==1 and "Claude" in g.input_value("#t"),10))
        check("no page errors",not errs); print(errs or ""); b.close()
finally:
    gateway.kill(panel.child); time.sleep(1); shutil.rmtree(T,ignore_errors=True)
sys.stdout.flush(); os._exit(bool(bad))
