"""The large flow chart: steps are put on a table, joined, changed and watched. A stand-in AI on this computer: no account, no cost."""
import json, os, shutil, sys, tempfile, threading, time, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
R=Path(__file__).resolve().parent.parent; O=R/"tests"/"out"; O.mkdir(exist_ok=True); T=Path(tempfile.mkdtemp(prefix="crew-flow-")); bad=[]; heard=[]; seen=[]; systems=set()
part="".join(sys.argv[1:2]); os.environ.update(KIT_NO_TOUR="1",KIT_HOME=str(T/"home"),KIT_WORK=str(T/"work"),KIT_PORT="8898" if part=="2" else "8878",KIT_API_PORT="8738" if part=="2" else "8718"); sys.path.insert(0,str(R)); (T/"work").mkdir(parents=True)
def check(n,ok): print("ok  " if ok else "FAIL",n,flush=True); ok or bad.append(n)
def reply(m,model):
    txt=lambda x:x if isinstance(x,str) else " ".join(p.get("text","") for p in x or [] if isinstance(p,dict)); sysm=" ".join(txt(x.get("content")) for x in m if x["role"] in("system","developer")); u=next((txt(x["content"]) for x in reversed(m) if x["role"]=="user"),""); seen.append((model,u))
    if "check one finished step" in sysm or "check a finished job" in sysm: return "PASS | It is there",None,None
    if "Look around" in u:
        n=0
        for x in reversed(m):
            if x["role"]=="user": break
            n+=x["role"]=="tool"
        time.sleep(1.2); return ("First I make a list.","Now the second part.","Now a last look.")[n//2] if n<6 and n%2==0 else "Three lists are ready." if n>=6 else "",*(("write_file",dict(path=str(T/"work"/f"list{n}.txt"),content="one")) if n<6 else (None,None))
    if "Make this flow chart the best" in u: return ("","plan_work",dict(title="Better",goal="A number",steps=[dict(title="Short one",details="Find it",who="Researcher",goal="It is there")])) if m[-1]["role"]!="tool" else ("One step now, an easy one.",None,None)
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
threading.Thread(target=panel.main,daemon=True).start(); U=f"http://127.0.0.1:{os.environ['KIT_PORT']}/"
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
        fn=lambda t:g.locator("#fc .fn",has=g.locator(f'xpath=.//*[contains(text(),"{t}")] | .//input')).filter(has_text=t) ; ids=lambda i:g.locator(f'#fc .fn[data-id="{i}"]'); el=lambda t:ids(C(t)["id"]); cs=lambda:[c for c in b_.B["cards"] if c.get("plan")==PL()["id"]]
        def move(a,z,keep=""):
            (x,y),(u,v)=a,z; g.mouse.move(x,y); g.mouse.down(); g.mouse.move((x+u)/2,(y+v)/2,steps=5); g.mouse.move(u,v,steps=5); keep and g.screenshot(path=O/keep); g.mouse.up(); g.wait_for_timeout(350)
        def write(t,task,goal="",keep=""):
            x=g.locator("#fc .fn.sel"); x.locator("textarea").fill(task); x.locator(".fg").fill(goal); x.locator(".ft").fill(t); g.keyboard.press("Enter"); return ready(lambda:C(t)["task"]==task and C(t)["check"]==goal)
        if part!="2":
            g.goto(U); g.wait_for_timeout(900); g.click("#draw"); g.wait_for_timeout(400); check("the button shows the whole crew: the lead and everybody it hands work to",g.locator("#fc .fn").count()==len(b_.crew())+1 and g.locator("#fc .fcw text",has_text="hands over").count()==len(b_.crew())); g.screenshot(path=O/"flow-crew.png"); g.locator("#fc .fn",has_text="Writer").locator(".f").click(); check("a click on a member opens its settings",g.locator("#man[open]").count()==1); g.keyboard.press("Escape"); g.wait_for_timeout(200)
            q=g.locator("#fc .fn",has_text="Writer").bounding_box(); move((q["x"]+90,q["y"]+20),(q["x"]+150,q["y"]+20)); q2=g.locator("#fc .fn",has_text="Writer").bounding_box(); check("a member can be moved and stays there",40<q2["x"]-q["x"]<80 and g.locator("#man[open]").count()==0); g.locator("#fc .main").click(); g.wait_for_timeout(300); check("the button opens an empty table",g.locator("#fc").is_visible() and g.locator("#fc .fc0").is_visible() and g.locator("#fc .pm").count()==len(b_.crew())+1); g.screenshot(path=O/"flow-empty.png")
            pm=lambda n:mid(g.locator("#fc .pm",has_text=n)); move(pm("Researcher"),(560,330)); check("a member dropped on the table is the first step",ready(lambda:len(cs())==1 and cs()[0]["who"]==W("Researcher"))); g.wait_for_timeout(300); check("the new step waits for its words",g.evaluate("document.activeElement.tagName")=="TEXTAREA")
            g.locator("#fc .main").click(); g.wait_for_timeout(300); check("an empty step does not start",PL()["state"]=="draft" and g.locator("#fc .fcn").is_visible()); check("the words are kept",write("Alpha","Find a number","There is a number"))
            g.wait_for_timeout(200); o=mid(el("Alpha").locator(".pt0.out")); move(o,(960,300),"flow-pull.png"); check("a line into the open asks who",g.locator(".pop button").count()==len(b_.crew())+1); g.locator(".pop button",has_text="Writer").click(); check("and makes the next step",ready(lambda:len(cs())==2 and cs()[1]["after"]==[C("Alpha")["id"]] and cs()[1]["who"]==W("Writer"))); g.wait_for_timeout(300); check("it can be written too",write("Beta","Write it down","It is finished"))
            move(pm("Organizer"),(960,620)); ready(lambda:len(cs())==3); g.wait_for_timeout(300); write("Gamma","Sort the files"); move(mid(el("Alpha").locator(".pt0.out")),mid(el("Gamma").locator(".fh"))); check("a line can be pulled onto a step",ready(lambda:C("Gamma")["after"]==[C("Alpha")["id"]])); g.wait_for_timeout(200)
            move(mid(el("Beta").locator(".pt0.out")),mid(el("Alpha").locator(".ff"))); check("a circle is refused in words",C("Alpha")["after"]==[] and "circle" in g.inner_text("#fc .fcn"))
            x0=(C("Gamma")["x"],C("Gamma")["y"]); q=el("Gamma").locator(".f").bounding_box(); move((q["x"]+20,q["y"]+20),(q["x"]+110,q["y"]-30)); check("a step stays where it is put",ready(lambda:abs(C("Gamma")["x"]-x0[0]-90)<4 and abs(C("Gamma")["y"]-x0[1]+50)<4)); g.locator("#fc main").click(position=dict(x=30,y=30)); g.keyboard.press("Control+z"); check("undo puts it back",ready(lambda:(C("Gamma")["x"],C("Gamma")["y"])==x0)); g.wait_for_timeout(250)
            g.locator("#fc header button",has_text="Let the helper improve it").click(); check("the helper can be asked to improve it, in three ways",g.locator(".pop button").count()==3); g.keyboard.press("Escape"); k=lambda:g.evaluate("document.querySelector('.fcw').style.transform"); a=k(); g.mouse.move(700,700); g.mouse.wheel(0,-240); g.wait_for_timeout(150); b1=k(); move((700,760),(640,700)); check("the wheel zooms and the table moves",a!=b1 and b1!=k()); g.locator("#fc button",has_text="Show all").click(); g.wait_for_timeout(200); r=[x.bounding_box() for x in g.locator("#fc .fn").all()]; check("the lines say what is handed over",g.locator("#fc .fcw text",has_text="result").count()>0); check("everything can be seen at once",all(x["x"]>=218 and x["x"]+x["width"]<=1500 and x["y"]>=60 and x["y"]+x["height"]<=900 for x in r)); g.screenshot(path=O/"flow-draw.png")
            w=g.locator(f'#fc .wh[data-b="{C("Beta")["id"]}"]'); xy=w.evaluate("p=>{const q=p.getPointAtLength(p.getTotalLength()/2),m=p.getScreenCTM();return[q.x*m.a+m.e,q.y*m.d+m.f]}"); g.mouse.click(*xy); g.locator(".pop button").first.click(); g.locator(".pop button",has_text="Writer").click(); check("a step fits into a line",ready(lambda:len(cs())==4)); g.wait_for_timeout(300); write("Middle","Check it"); check("and both ends are joined",C("Middle")["after"]==[C("Alpha")["id"]] and C("Beta")["after"]==[C("Middle")["id"]])
            g.wait_for_timeout(200); el("Middle").locator(".fdel").click(); check("a step can be thrown away",ready(lambda:len(cs())==3 and C("Beta")["after"]==[C("Alpha")["id"]])); g.wait_for_timeout(200); g.locator("#fc button",has_text="Undo").click(); check("and brought back with its lines",ready(lambda:C("Middle")["task"]=="Check it" and C("Middle")["after"]==[C("Alpha")["id"]] and C("Beta")["after"]==[C("Middle")["id"]])); g.wait_for_timeout(300); el("Middle").locator(".fdel").click(); ready(lambda:len(cs())==3); g.wait_for_timeout(250)
            el("Beta").locator("select").select_option(label="Organizer"); check("who does it can be changed in the step",ready(lambda:C("Beta")["who"]==W("Organizer"))); el("Beta").locator(".ff button").click(); check("more settings open",g.locator("#man fieldset").is_visible()); g.keyboard.press("Escape"); g.wait_for_timeout(200); check("Escape closes only the window",g.locator("#fc").is_visible())
            g.locator("#fc button",has_text="Tidy up").click(); check("tidy up gives the places back",ready(lambda:all("x" not in c for c in cs()))); g.wait_for_timeout(300); r=[x.bounding_box() for x in g.locator("#fc .fn").all()]; check("no step lies on another",not any(a is not b and a["x"]<b["x"]+b["width"] and b["x"]<a["x"]+a["width"] and a["y"]<b["y"]+b["height"] and b["y"]<a["y"]+a["height"] for a in r for b in r)); g.screenshot(path=O/"flow-tidy.png")
            bad_=panel.act("/plan/at",dict(id=PL()["id"],at={C("Alpha")["id"]:["x",1]})); check("a wrong place is ignored",not bad_ and "x" not in C("Alpha")); check("nothing was sent to an AI while drawing",not seen)
            g.locator("#fc .main").click(); check("it runs, and the step lights up",ready(lambda:g.locator("#fc .fn.run").count()>0,10)); g.screenshot(path=O/"flow-run.png"); check("and to the end",ready(lambda:PL()["state"]=="done",80)); g.wait_for_timeout(500); check("all green",g.locator("#fc .fn.done").count()==4); g.screenshot(path=O/"flow-done.png")
            g.locator("#fc header button").first.click(); g.wait_for_timeout(200); check("Back closes it",not g.locator("#fc").is_visible())
        if part!="1":
            g.goto(U); g.wait_for_timeout(900); g.fill("#t","Look around the folder"); g.click("#go"); check("one job of the lead shows as a strip",ready(lambda:g.locator("#prog").is_visible() and g.locator("#prog i.run").count()==1,30)); g.locator("#prog").click(); g.wait_for_timeout(300); check("and as a flow that grows",ready(lambda:g.locator("#fc .fn.run").count()==1,10) and g.locator("#fc").evaluate("e=>e.classList.contains('ro')")); g.screenshot(path=O/"flow-solo-run.png")
            check("to its end",ready(lambda:g.locator('#fc .fn.done[data-id="z"]').count()==1,60) and g.locator("#fc .fn").count()==5); g.wait_for_timeout(300); g.screenshot(path=O/"flow-solo.png"); g.keyboard.press("Escape"); g.wait_for_timeout(200); check("Escape closes it",not g.locator("#fc").is_visible()); g.screenshot(path=O/"flow-strip.png"); g.click("#draw"); g.wait_for_timeout(300); g.locator("#fc .main").click(); g.wait_for_timeout(300); check("a new chart can be drawn after it",g.locator("#fc .fc0").is_visible())
            (x,y),(u,v)=mid(g.locator("#fc .pm",has_text="Researcher")),(600,400); g.mouse.move(x,y); g.mouse.down(); g.mouse.move(400,300,steps=5); g.mouse.move(u,v,steps=5); g.mouse.up(); ready(lambda:PL()["state"]=="draft"); g.wait_for_timeout(400); write("Alpha","Find a number"); old=PL()["id"]; c0=PL()["chat"]; g.locator("#fc header button",has_text="Let the helper improve it").click(); g.locator(".pop button",has_text="Least usage").click()
            check("the helper draws a better one, and it waits",ready(lambda:PL()["id"]!=old and PL()["title"]=="Better" and PL()["state"]=="draft" and len(cs())==1 and not any(p["id"]==old for p in b_.B["plans"]),40)); check("the wish was passed on",any("least usage" in str(x) for x in seen)); g.wait_for_timeout(600); g.screenshot(path=O/"flow-better.png"); panel.act("/plan/delete",dict(id=PL()["id"])); g.goto(U+"#"+c0); g.wait_for_timeout(600)
            q=b.new_page(viewport={"width":390,"height":800},has_touch=True); q.on("pageerror",lambda e:errs.append(str(e))); q.goto(U+"#"+panel.S["chat"]); q.wait_for_timeout(900); check("the conversation stays closed at first",not q.locator("#cw").is_visible()); q.click("#t"); q.wait_for_timeout(300); q.click("#prog"); q.wait_for_timeout(400); check("it fits a phone",q.evaluate("document.documentElement.scrollWidth<=innerWidth&&[...document.querySelectorAll('.fn')].every(x=>x.getBoundingClientRect().right<=innerWidth)")); q.screenshot(path=O/"flow-phone.png")
        check("no page errors",not errs); print(errs or ""); b.close()
finally:
    gateway.kill(panel.child); time.sleep(1); shutil.rmtree(T,ignore_errors=True)
sys.stdout.flush(); os._exit(bool(bad))
