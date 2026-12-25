"""The first start: the walk around the desk, the guide page, its examples and the switches. A stand-in AI on this computer: no account, no cost."""
import json, os, shutil, sys, tempfile, threading, time, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
R=Path(__file__).resolve().parent.parent; O=R/"tests"/"out"; O.mkdir(exist_ok=True); T=Path(tempfile.mkdtemp(prefix="crew-guide-")); bad=[]; heard=[]; seen=[]; systems=set()
os.environ.update(KIT_NO_BROWSER="1",KIT_HOME=str(T/"home"),KIT_WORK=str(T/"work"),KIT_PORT="8859",KIT_API_PORT="8699"); sys.path.insert(0,str(R)); (T/"work").mkdir(parents=True)
def check(n,ok): print("ok  " if ok else "FAIL",n,flush=True); ok or bad.append(n)
def reply(m,model):
    txt=lambda x:x if isinstance(x,str) else " ".join(p.get("text","") for p in x or [] if isinstance(p,dict)); u=next((txt(x["content"]) for x in reversed(m) if x["role"]=="user"),""); seen.append((u," ".join(txt(x.get("content")) for x in m if x["role"] in("system","developer")))); return "Fine.",None,None
class AI(BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def do_GET(self): self.send(json.dumps(dict(object="list",data=[dict(id=x,object="model",context_length=200000) for x in("stand-in","stand-in-2")])).encode(),"application/json")
    def send(self,b,t):
        self.send_response(200); self.send_header("Content-Type",t); self.send_header("Content-Length",str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_POST(self):
        d=json.loads(self.rfile.read(int(self.headers["Content-Length"]))); heard.append((self.headers.get("Authorization"),d.get("model"))); say,tool,args=reply(d.get("messages") or [],d.get("model")); use=dict(prompt_tokens=1000,completion_tokens=50,total_tokens=1050)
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
G=lambda:setup.guide(panel.AGENT["name"])
try:
    check("the engine starts",until(lambda:panel.serving and panel.up(),120))
    with sync_playwright() as p:
        b=p.chromium.launch(channel="chrome"); g=b.new_page(viewport={"width":1366,"height":768}); errs=[]; g.on("pageerror",lambda e:errs.append(str(e)))
        def ready(f,t=8):
            e=time.time()+t
            while time.time()<e:
                if f(): return True
                g.wait_for_timeout(150)
            return False
        FIT="""()=>{const b=document.querySelector('#tour .say').getBoundingClientRect(),h=document.querySelector('#tour .hole').getBoundingClientRect(),o=!(b.right<=h.left||b.left>=h.right||b.bottom<=h.top||b.top>=h.bottom);return [b.left>=0&&b.top>=0&&b.right<=innerWidth&&b.bottom<=innerHeight,o,h.width]}"""
        def walk(name,most):
            out=[]
            for n in range(most):
                g.wait_for_timeout(330); a=g.evaluate(FIT); out.append((g.inner_text("#tour h2"),*a)); n in(1,3,5,7) and g.screenshot(path=O/f"tour-{name}-{n}.png")
                if g.locator("#tour .go").inner_text()==G()["end"]: break
                g.click("#tour .go")
            return out
        g.goto(U); check("the walk starts by itself the first time",ready(lambda:g.locator("#tour[open]").count()==1)); w=walk("pc",12); print("    ",[x[0] for x in w]); check("it shows all nine places",len(w)==9); check("the text is always inside the window",all(x[1] for x in w)); check("it covers what it explains only on the big screen",sum(bool(x[2] and x[3]) for x in w)<=1)
        g.click("#tour .go"); check("it is remembered",ready(lambda:setup.load().get("tour") is True)); g.reload(); g.wait_for_timeout(1500); check("and does not come back",g.locator("#tour[open]").count()==0); g.screenshot(path=O/"start.png")
        g.locator("#empty .ex button").first.click(); check("an example on the start screen fills the box",g.input_value("#t")==G()["can"][1][3][0])
        g.click("#guide"); g.wait_for_timeout(700); check("the guide opens","/guide" in g.url and g.inner_text("h1")==G()["t"]); g.screenshot(path=O/"guide.png",full_page=True); check("names of buttons are the real ones","{" not in g.inner_text("body") and panel.T["send"] in g.inner_text("body"))
        g.locator(".ex button").first.click(); g.wait_for_timeout(1500); check("an example is put into a new chat, not started",g.input_value("#t")==G()["can"][0][3][0] and not seen and panel.S["state"]=="idle")
        tools=lambda:{t.get("function",{}).get("name") or t.get("name") for t in heard[-1].get("tools") or []}
        def ask(x):
            n=len(seen); g.goto(U+"#new"); g.reload(); g.wait_for_timeout(700); g.fill("#t",x); g.click("#go"); return ready(lambda:any(x in u for u,_ in seen[n:]) and panel.S["state"]=="done",40)
        import board
        g.goto(U+"guide"); g.wait_for_timeout(500); sw=lambda i:g.locator("#can article").nth(i).locator(".sw"); check("files and team cannot be turned off",sw(2).count()==0 and sw(3).count()==0 and sw(6).count()==0); sw(4).click(); check("commands can be turned off",ready(lambda:setup.load().get("off")==["terminal"] and sw(4).get_attribute("aria-checked")=="false" and g.locator("#st").inner_text()==G()["saved"],60)); g.screenshot(path=O/"guide-off.png")
        c=json.loads((T/"home"/"config.yaml").read_text())["platform_toolsets"]["api_server"]; check("the engine no longer has them","terminal" not in c and "web" in c and "file" in c); check("the AI is told",ask("FIRST QUESTION") and any("turned off: running commands" in s for u,s in seen if "FIRST QUESTION" in u))
        g.goto(U+"guide"); g.wait_for_timeout(500); sw(4).click(); check("and on again",ready(lambda:setup.load().get("off")==[] and sw(4).get_attribute("aria-checked")=="true" and not panel.S.get("_cfg"),60)); check("then the note is gone",ask("SECOND QUESTION") and not any("turned off:" in s for u,s in seen if "SECOND QUESTION" in u))
        r=panel.act("/guide/switch",dict(id="file",on=False)); check("nothing else can be switched",bool(r)); check("the folder button answers",panel.act("/guide/folder",{})=="")
        g.goto(U+"setup"); g.wait_for_timeout(700); row=lambda i:g.locator("#b>.pick").nth(i); check("settings are a list of separate things",g.locator("#b>.pick").count()==5 and "Step" not in g.inner_text("main")); g.screenshot(path=O/"settings.png"); pid=panel.child.pid; old=setup.load()
        row(0).click(); g.wait_for_timeout(400); g.click(".pick:has-text('简体中文')"); check("a new language leads straight back to the list",ready(lambda:g.inner_text("h1")=="设置")); now=setup.load(); check("the AI stays as it was",now["lang"]=="zh" and all(now.get(x)==old.get(x) for x in("which","provider","model","card","name")) and panel.child.pid==pid); g.screenshot(path=O/"settings-zh.png")
        row(1).click(); g.wait_for_timeout(400); check("the AI has its own page",g.locator("#b>.pick").count()==2); g.click("#back"); check("back leads to the list",ready(lambda:g.inner_text("h1")=="设置")); row(2).click(); g.wait_for_timeout(700); g.fill("#nm","阿星"); g.click("#next"); check("the name is saved by itself",ready(lambda:setup.load().get("name")=="阿星" and g.inner_text("h1")=="设置") and "阿星" in g.inner_text("#b") and setup.load()["lang"]=="zh")
        row(0).click(); g.wait_for_timeout(400); g.click(".pick:has-text('English')"); ready(lambda:g.inner_text("h1")=="Settings"); g.click("#back"); check("and back to the desk",ready(lambda:g.url.rstrip("/").split("#")[0]==U.rstrip("/") or "/setup" not in g.url)); g.goto(U+"setup#ai"); g.wait_for_timeout(700); check("the installer window opens the AI page directly",g.locator("#b>.pick").count()==2)
        g.goto(U+"guide"); g.wait_for_timeout(500); g.set_viewport_size({"width":390,"height":780}); g.wait_for_timeout(300); check("the guide fits a phone",g.evaluate("document.documentElement.scrollWidth<=innerWidth")); g.screenshot(path=O/"guide-phone.png",full_page=True)
        g.click("#tour"); check("the walk can be seen again",ready(lambda:g.locator("#tour[open]").count()==1)); w=walk("phone",12); print("    ",[x[0] for x in w]); check("on a phone it stays inside the window",all(x[1] for x in w) and len(w)>=7); g.keyboard.press("Escape"); check("Escape closes it",ready(lambda:g.locator("#tour[open]").count()==0))
        check("no page errors",not errs); print(errs or ""); b.close()
finally:
    gateway.kill(panel.child); time.sleep(1); shutil.rmtree(T,ignore_errors=True)
sys.stdout.flush(); os._exit(bool(bad))
