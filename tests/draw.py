"""The user draws and changes a flow chart with the mouse. A stand-in AI on this computer: no account, no cost."""
import json, os, shutil, sys, tempfile, threading, time, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
R=Path(__file__).resolve().parent.parent; O=R/"tests"/"out"; O.mkdir(exist_ok=True); T=Path(tempfile.mkdtemp(prefix="crew-draw-")); bad=[]; heard=[]; seen=[]; systems=set()
os.environ.update(KIT_NO_TOUR="1",KIT_HOME=str(T/"home"),KIT_WORK=str(T/"work"),KIT_PORT="8858",KIT_API_PORT="8698"); sys.path.insert(0,str(R)); (T/"work").mkdir(parents=True)
def check(n,ok): print("ok  " if ok else "FAIL",n,flush=True); ok or bad.append(n)
def reply(m,model):
    txt=lambda x:x if isinstance(x,str) else " ".join(p.get("text","") for p in x or [] if isinstance(p,dict)); sysm=" ".join(txt(x.get("content")) for x in m if x["role"] in("system","developer")); u=next((txt(x["content"]) for x in reversed(m) if x["role"]=="user"),""); seen.append((model,u))
    if "check one finished step" in sysm or "check a finished job" in sysm: return "PASS | It is there",None,None
    if "All steps of the plan" in u: return "All put together.",None,None
    time.sleep(1.5); return "Done with it.",None,None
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
threading.Thread(target=panel.main,daemon=True).start(); U="http://127.0.0.1:8858/"
def until(f,t):
    e=time.time()+t
    while time.time()<e:
        if f(): return True
        time.sleep(.3)
    return False
from playwright.sync_api import sync_playwright
import board as b_, plan as pl
C=lambda t:next(c for c in b_.B["cards"] if c["title"]==t); PL=lambda:b_.B["plans"][-1]; W=lambda n:next(a for a in b_.crew() if a["name"]==n)["id"]
try:
    check("the engine starts",until(lambda:panel.serving and panel.up(),120)); setup.save(levels=dict(easy="custom|light",normal="custom|middle",hard="custom|strong"))
    with sync_playwright() as p:
        b=p.chromium.launch(channel="chrome"); g=b.new_page(viewport={"width":1500,"height":900}); errs=[]; g.on("pageerror",lambda e:errs.append(str(e)))
        def ready(f,t=6):
            e=time.time()+t
            while time.time()<e:
                try:
                    if f(): return True
                except (StopIteration,IndexError): pass
                g.wait_for_timeout(120)
            return False
        nd=lambda t:g.locator("#map .nd",has_text=t); mid=lambda l:(lambda r:(r["x"]+r["width"]/2,r["y"]+r["height"]/2))(l.bounding_box())
        def drag(a,z,keep=""):
            g.wait_for_timeout(250); (x,y),(u,v)=mid(a),mid(z); g.mouse.move(x,y); g.mouse.down(); g.mouse.move((x+u)/2,(y+v)/2,steps=6); g.mouse.move(u,v,steps=6); keep and g.screenshot(path=O/keep); g.mouse.up(); g.wait_for_timeout(350)
        def step(title,goal="",who="",**k):
            g.locator("#man input").first.fill(title); a=g.locator("#man textarea"); a.nth(0).fill("Task of "+title); a.nth(1).fill(goal)
            if who: g.evaluate("n=>{const w=document.querySelector('#man select');w.value=[...w.options].find(o=>o.text.startsWith(n)).value}",who)
        g.set_viewport_size({"width":690,"height":900}); g.goto(U); g.wait_for_timeout(900); g.click("#draw"); g.locator("#fc .main").click(); g.wait_for_timeout(200); g.set_viewport_size({"width":1500,"height":900}); step("Alpha","There is a number","Researcher"); g.screenshot(path=O/"draw-form.png"); g.locator("#man .go").click()
        check("the user can draw a chart without the lead",ready(lambda:PL()["state"]=="draft" and nd("Alpha").count()==1)); check("a step has a task and a goal",C("Alpha")["task"]=="Task of Alpha" and C("Alpha")["check"]=="There is a number" and C("Alpha")["who"]==W("Researcher"))
        add=g.locator("#plan button",has_text="Add a step")
        for n in("Beta","Gamma","Delta"): add.click(); step(n,"It is finished","Writer"); g.locator("#man .go").click(); ready(lambda:nd(n).count()==1); g.wait_for_timeout(250)
        drag(nd("Beta"),nd("Alpha"),"draw-drag.png"); check("dragging a step onto another puts it after it",C("Beta")["after"]==[C("Alpha")["id"]])
        drag(nd("Beta").locator(".port"),nd("Delta"),"draw-line.png"); check("a line can be pulled to the next step",C("Delta")["after"]==[C("Beta")["id"]])
        drag(nd("Delta").locator(".port"),nd("Alpha"),"draw-ring.png"); check("a circle is refused",C("Alpha")["after"]==[] and "circle" in g.inner_text("#err"))
        drag(nd("Gamma"),g.locator("#small .pc",has_text="Organizer")); check("dragging a step onto a member hands it over",C("Gamma")["who"]==W("Organizer"))
        g.locator("#map .mid").first.click(); g.wait_for_timeout(150); g.screenshot(path=O/"draw-plus.png"); g.locator(".pop button").first.click(); step("Middle","","Writer"); g.locator("#man .go").click(); check("a step fits into the middle of a line",ready(lambda:C("Middle")["after"]==[C("Alpha")["id"]] and C("Beta")["after"]==[C("Middle")["id"]])); g.wait_for_timeout(300)
        nd("Gamma").click(); g.locator("#man fieldset label",has_text="Delta").locator("input").check(); g.locator("#man fieldset ~ select").first.select_option(label="Beta"); g.locator("#man fieldset ~ select").nth(1).select_option("3"); g.screenshot(path=O/"draw-loop-form.png"); g.locator("#man .go").click(); check("a loop can be set in the step",ready(lambda:C("Gamma")["back"]==C("Beta")["id"] and C("Gamma")["max"]==3)); g.wait_for_timeout(300); g.screenshot(path=O/"draw.png")
        g.fill(".pt","My own chart"); g.keyboard.press("Enter"); check("the chart can be renamed",ready(lambda:PL()["title"]=="My own chart")); n=len(b_.B["cards"]); g.locator("#map .mid[aria-label$='Delta, Gamma']").click(); g.locator(".pop button").last.click(); check("a line can be taken away, and a loop without its line goes too",ready(lambda:C("Gamma")["after"]==[] and C("Gamma")["back"]=="") and len(b_.B["cards"])==n)
        g.wait_for_timeout(300); nd("Middle").click(); g.locator("#man button",has_text="Take this step out").click(); check("a step can be taken out and the rest stays joined",ready(lambda:not any(c["title"]=="Middle" for c in b_.B["cards"]) and C("Beta")["after"]==[C("Alpha")["id"]])); g.wait_for_timeout(300)
        check("nothing is sent to an AI before the start",not seen); g.click("#plan .main"); check("the chart runs",ready(lambda:C("Alpha")["state"]=="run",10)); g.locator("#plan button",has_text="Change").click(); g.wait_for_timeout(300)
        r=panel.act("/plan/step",dict(id=PL()["id"],card=C("Alpha")["id"],title="Hacked")); check("a step that has begun cannot change",bool(r) and C("Alpha")["title"]=="Alpha")
        add.click(); step("Late","It is finished"); g.locator("#man .go").click(); check("a step can be added while the crew works",ready(lambda:C("Late")["plan"]==PL()["id"])); g.wait_for_timeout(300); g.screenshot(path=O/"draw-run.png")
        check("everything runs to the end",ready(lambda:PL()["state"]=="done" and all(c["state"]=="done" for c in b_.B["cards"]),80)); check("members get task and goal",any("Task of Alpha" in u and "There is a number" in u for _,u in seen)); check("the summary arrives","All put together." in g.inner_text("#flow"))
        g.goto(U+"board"); g.wait_for_timeout(800); g.fill("#t","Single job"); g.fill("#goal","A single fact"); g.screenshot(path=O/"board-goal.png"); g.click("#add"); check("a card on the board has a goal and is checked by it",ready(lambda:C("Single job")["state"]=="done" and C("Single job")["checked"]=="ok",40) and any("A single fact" in u and "The step:" in u for _,u in seen))
        q=b.new_page(viewport={"width":390,"height":800},has_touch=True); q.goto(U+"#"+PL()["chat"]); q.wait_for_timeout(900); check("nothing sticks out on a phone",q.evaluate("document.documentElement.scrollWidth<=innerWidth")); q.screenshot(path=O/"draw-phone.png")
        check("no page errors",not errs); print(errs or ""); b.close()
finally:
    gateway.kill(panel.child); time.sleep(1); shutil.rmtree(T,ignore_errors=True)
sys.stdout.flush(); os._exit(bool(bad))
