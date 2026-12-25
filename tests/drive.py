"""A longer job with mouse and keyboard: one yes, then on by itself; it asks before Send and Delete, waits for the user's mouse, and can be looked at again. No engine, no AI, no real mouse."""
import importlib.util, io, json, os, queue, shutil, sys, tempfile, threading, time, types, urllib.error, urllib.request
from pathlib import Path
from PIL import Image, ImageDraw
R=Path(__file__).resolve().parent.parent; O=R/"tests"/"out"; O.mkdir(exist_ok=True); T=Path(tempfile.mkdtemp(prefix="crew-drive-")); bad=[]
os.environ.update(KIT_NO_TOUR="1",KIT_NO_BROWSER="1",KIT_HOME=str(T/"home"),KIT_WORK=str(T/"work"),KIT_PORT="8877",KIT_API_PORT="8717",KIT_DESK="8877",KIT_PHONE_HOST="127.0.0.1"); sys.path.insert(0,str(R)); sys.path.insert(0,str(R/"plugins"/"kit-meter"))
def check(n,ok): print("ok  " if ok else "FAIL",n,flush=True); ok or bad.append(n)
import setup, panel, gateway, post, board, chats, drive, phone, slim
gateway.python=lambda:None; l=os.environ.get("SHOT_LANG","en"); setup.save(lang=l,done=True,which="openrouter",provider="openrouter",model="x",card="general",name=""); U="http://127.0.0.1:8877"; place=[(5,5)]; drive.cursor=lambda:place[0]; drive.REST=1.5
threading.Thread(target=panel.main,daemon=True).start(); tr=panel.tr
def raw(p,d,u=U,h={}):
    try: return json.load(urllib.request.urlopen(urllib.request.Request(u+p,json.dumps(d).encode(),{"X-Kit":"1",**h}),timeout=60))
    except urllib.error.HTTPError as x: return json.load(x)
def until(f,s=8):
    e=time.time()+s
    while time.time()<e:
        if f(): return True
        time.sleep(.05)
    return False
until(lambda:panel.serving,20); board.B["paused"]=True; sys.modules["hermes_constants"]=types.SimpleNamespace(get_hermes_home=lambda:gateway.HOME); sp=importlib.util.spec_from_file_location("meter",R/"plugins"/"kit-meter"/"__init__.py"); m=importlib.util.module_from_spec(sp); sys.modules["meter"]=m; sp.loader.exec_module(m)
c=chats.new("Computer"); ev=queue.Queue(); gave=[]; real=panel.api
class Flow:   # what the engine tells the desk while the lead works
    def __enter__(s): return s
    def __exit__(s,*a): pass
    def __iter__(s):
        while (e:=ev.get()) is not None: yield b"data: "+json.dumps(e).encode()
def api(path,data=None,timeout=30,method=None):
    if path.endswith("/events"): return Flow()
    if path.endswith("/approval"): gave.append(data["choice"]); return io.BytesIO(b"{}")
    if path.endswith("/stop"): ev.put(dict(event="run.cancelled")); return io.BytesIO(b"{}")
    return io.BytesIO(b'{"session_id":"s1","pending_controls":[]}')
panel.api=api; done=[]
def work():
    panel.state(state="working",chat=c,task="Clean up",start=time.time(),last=time.time(),steps=0,run="r1"); t=threading.Thread(target=panel.follow,args=("r1",),daemon=True); t.start(); return t
def picture(n):
    i=Image.new("RGB",(1200,700),(232,238,240)); d=ImageDraw.Draw(i); d.rectangle((0,0,1200,56),fill=(40,90,110)); [d.rectangle((60,110+k*92,1140,180+k*92),fill=(255,255,255)) for k in range(5)]; d.rectangle((500,300,700,360),fill=(255,210,63)); d.text((560,320),f"step {n}",fill=(0,0,0)); b=io.BytesIO(); i.save(b,"PNG"); import base64; return "data:image/png;base64,"+base64.b64encode(b.getvalue()).decode()
SEE="""capture mode=som 1200x700 app=shop.exe window='Stall orders'
3 interactable element(s):
  #1 Button 'OK' @ (500, 300, 200, 60)
  #2 Button "Delete all" @ (60, 110, 200, 70)
  #3 Button 'Send' @ (900, 600, 200, 60)"""
k=[0]
def look(text=SEE,**a):
    k[0]+=1; i=f"t{k[0]}"; a=a or dict(action="capture",app="shop"); m.doing(session_id="chat_1",tool_name="computer_use",args=a,tool_call_id=i); m.did(session_id="chat_1",tool_name="computer_use",args=a,tool_call_id=i,status="ok",result=dict(summary=text,meta=dict(width=1200,height=700),content=[dict(type="text",text=text),dict(type="image_url",image_url=dict(url=picture(k[0])))]))
def wants(end=True,**a):
    """The lead acts: the plugin tells the desk, the engine asks for consent."""
    k[0]+=1; i=f"t{k[0]}"; n=len(gave); m.doing(session_id="chat_1",tool_name="computer_use",args=a,tool_call_id=i); ev.put(dict(event="approval.request",command=f"computer_use: {a['action']} element #{a.get('element')}",description="desktop",request_id=i)); return n,i,a
def acted(w): m.did(session_id="chat_1",tool_name="computer_use",args=w[2],tool_call_id=w[1],status="ok",result=dict(summary=SEE,meta=dict(width=1200,height=700),content=[dict(type="text",text=SEE),dict(type="image_url",image_url=dict(url=picture(k[0])))]))
def got(w,s=4): return gave[w[0]] if until(lambda:len(gave)>w[0],s) else ""
JOB=dict(goal="Tidy up the orders of last week",steps=["Open the shop program","Close the finished orders","Save the list as a file"],programs=["Shop","Excel"])
class Ask:
    def __init__(self,d): self.r=None; self.t=threading.Thread(target=self.go,args=(d,),daemon=True); self.t.start()
    def go(self,d): self.r=raw("/drive/start",d)
    def end(self): until(lambda:(g.wait_for_timeout(50),not self.t.is_alive())[1],10); return self.r or {}
try:
    from playwright.sync_api import sync_playwright
    have=lambda o:"drive_start" in [t["name"] for t in slim.slim(dict(tools=[dict(name="drive_start"),dict(name="read_file")]),"chat",o)["tools"]]; check("the tools travel only when needed",not have(()) and have(("screen",)))
    check("cards on the board cannot do it","board" in (m.doing(session_id="card_1",tool_name="drive_start",args={}) or {}).get("message","")); check("not while nothing was asked","Only while" in raw("/drive/start",JOB)["error"]); setup.save(screen=True)
    with sync_playwright() as pw:
        x=pw.chromium.launch(channel="chrome").new_context(viewport=dict(width=1200,height=850)); g=x.new_page(); errs=[]; g.on("pageerror",lambda e:errs.append(str(e))); sh=lambda n,**q:g.screenshot(path=str(O/f"drive-{n}-{l}.png"),**q); g.goto(f"{U}#{c}"); g.wait_for_timeout(700); run=work()
        look(); w=wants(action="click",element=1); check("without it every click asks, as before",until(lambda:panel.S["state"]=="ask") and panel.S["ask"]["more"]); raw("/answer",dict(yes=True,all=True)); check("allowed until the app closes",got(w)=="once"); acted(w); w=wants(action="click",element=1); check("then clicks are free",got(w)=="once" and panel.S["state"]=="working"); acted(w); w=wants(action="type",text="x"); check("another kind of action asks again",until(lambda:panel.S["state"]=="ask")); raw("/answer",dict(yes=False)); check("no means no",got(w)=="deny")
        a=Ask(JOB); g.wait_for_selector("#po"); g.wait_for_timeout(400); sh("ask"); q=g.locator("#po").inner_text(); check("the window shows goal, steps, programs and what it can cost",all(z in q for z in(JOB["goal"],*JOB["steps"],"Shop, Excel",tr("dr_risk"),tr("dr_rules")))); g.locator("#po .g button").last.click(); r=a.end(); check("not now: nothing begins","does not want" in r["result"] and not drive.ON)
        a=Ask(JOB); g.wait_for_selector("#po"); g.locator("#po .main").click(); r=a.end(); check("one yes, and it begins",r.get("steps")==JOB["steps"] and drive.live()); check("only one at a time","at it already" in raw("/drive/start",JOB)["error"])
        look(); w=wants(action="click",element=1); check("a harmless click goes through by itself",got(w)=="once"); acted(w); g.wait_for_timeout(1500); check("the line above the chat counts",g.locator("#dr").is_visible() and tr("dr_bar",2,"0") in g.locator("#dr").inner_text()); sh("on"); b=urllib.request.urlopen(U+"/drive/bar").read().decode().split("\n"); check("the bar of the app has its words",len(b)==5 and b[1]==tr("dr_hold") and b[3]==panel.T["_code"])
        w=wants(action="click",element=2); check("Delete asks the user",until(lambda:panel.S["state"]=="ask") and "Delete all" in panel.S["ask"]["what"] and panel.S["ask"]["why"]==tr("dr_risky") and not panel.S["ask"]["more"]); g.wait_for_timeout(400); check("no button that allows everything",not g.locator("#all").is_visible()); sh("risky"); raw("/answer",dict(yes=False,all=True)); check("no stops this click only",got(w)=="deny" and drive.live())
        w=wants(action="click",coordinate=[1000,630]); check("a click by place is recognized too",until(lambda:panel.S["state"]=="ask") and "Send" in panel.S["ask"]["what"]); raw("/answer",dict(yes=True)); check("yes lets it through",got(w)=="once"); acted(w); w=wants(action="key",keys="ctrl+a"); check("ordinary keys are free",got(w)=="once"); acted(w); w=wants(action="key",keys="Delete"); check("the Delete key asks",until(lambda:panel.S["state"]=="ask")); raw("/answer",dict(yes=False)); got(w)
        look(SEE.replace("Stall orders","WhatsApp")); w=wants(action="key",keys="return"); check("Enter in a chat program asks",until(lambda:panel.S["state"]=="ask")); raw("/answer",dict(yes=False)); got(w); look()
        until(lambda:False,2.2); place[0]=(300,300); time.sleep(.4); w=wants(action="click",element=1); time.sleep(.7); check("it waits while the user moves the mouse",len(gave)==w[0] and drive.still(drive.ON)=="mouse"); g.wait_for_timeout(200); check("and says so",tr("dr_mouse") in g.locator("#dr").inner_text()); sh("mouse"); check("goes on when the mouse rests",got(w,6)=="once"); acted(w)
        g.wait_for_timeout(1300); g.locator("#dr button").click(); g.wait_for_timeout(300); w=wants(action="click",element=1); time.sleep(.6); check("pause holds it",len(gave)==w[0] and tr("dr_hold_s") in g.locator("#dr").inner_text()); g.locator("#dr button").click(); check("go on",got(w)=="once"); acted(w); until(lambda:drive.ON["act"]==0)
        drive.ON["limit"]=drive.ON["n"]; w=wants(action="click",element=1); check("many steps: it asks whether to go on",until(lambda:panel.S["state"]=="ask") and panel.S["ask"]["why"].startswith(tr("dr_more",drive.ON["n"],"0")[:12])); raw("/answer",dict(yes=True)); check("a hundred more",got(w)=="once" and drive.ON["limit"]==drive.ON["n"]+100); acted(w)
        panel.S["paused"]=True; panel.S["steps"]=24; ev.put(dict(event="run.completed",output="So far.")); check("cut off by the engine: the desk calls it again",until(lambda:len(panel.waiting)==1) and JOB["goal"] in panel.waiting[0][1] and drive.live() and drive.ON["rounds"]==1); panel.waiting.clear(); run.join(5); run=work()
        r=raw("/drive/done",dict(finished=True,said="All orders of last week are closed.")); check("finished: the user's OK is needed again","again from now on" in r["result"] and not drive.ON); panel.FREE.clear(); w=wants(action="click",element=1); check("really",until(lambda:panel.S["state"]=="ask")); raw("/answer",dict(yes=False)); got(w); n=drive.D["drives"][0]; check("every step is kept",n["how"]=="ok" and len(n["shots"])>=8 and all((drive.R/n["id"]/s["f"]).is_file() for s in n["shots"]) and n["shots"][1]["win"]=="Stall orders")
        ev.put(dict(event="run.completed",output="Done.")); run.join(5); g.wait_for_timeout(500); check("the menu has the button",g.locator("#drives").is_visible()); g.click("#drives"); g.wait_for_selector("figure img"); g.wait_for_timeout(500); sh("replays",full_page=True); check("the steps can be turned",g.locator(".cap span").inner_text().startswith("1 /")); g.locator("article .g button").nth(2).click(); g.wait_for_timeout(200); check("next, with the place of the click",g.locator(".cap span").inner_text().startswith("2 /") and g.locator("figure i").is_visible() and abs(float(g.locator("figure i").evaluate("e=>parseFloat(e.style.left)"))-50)<1); g.locator("article .g .main").click(); g.wait_for_timeout(1500); check("it plays",g.locator(".cap span").inner_text().startswith("3 /"))
        g.set_viewport_size(dict(width=390,height=760)); g.wait_for_timeout(300); check("fits a phone",g.evaluate("document.documentElement.scrollWidth<=innerWidth"))
        run=work(); a=Ask(JOB); g.goto(f"{U}#{c}"); g.wait_for_selector("#po"); g.wait_for_timeout(300); sh("ask-small"); check("the question fits too",g.evaluate("document.documentElement.scrollWidth<=innerWidth&&document.getElementById('po').scrollWidth<=document.getElementById('po').clientWidth+1")); g.locator("#po .main").click(); a.end(); key="k"*43; phone.save(dict(on=True,phones=[dict(id="p1",name="iPhone",key=phone.h(key),t=1)])); phone.start(); V="http://127.0.0.1:8878"; H=dict(Cookie="desk="+key)
        check("the phone can pause",raw("/drive/hold",dict(on=True),V,H).get("error")=="" and drive.ON["hold"]); check("the phone cannot delete a replay",raw("/drive/drop",dict(id=n["id"]),V,H).get("error")!="" and len(drive.D["drives"])==1); w=wants(action="click",element=1); time.sleep(.3); raw("/stop",{}); check("stop ends it, also while it waits",until(lambda:not drive.ON) and len(gave)==w[0]); run.join(5); check("nothing done, nothing kept",len(drive.D["drives"])==1)
        setup.save(screen=False); old=panel.guide; panel.guide=lambda p,d:(setup.save(screen=True),"")[1]; run=work(); a=Ask(JOB); g.wait_for_selector("#po"); g.locator("#po .main").click(); r=a.end(); check("mouse and keyboard are set up by themselves","by itself" in r["result"]); ev.put(dict(event="run.completed",output="")); run.join(5); check("and it goes on by itself",until(lambda:len(panel.waiting)==1,15)); panel.waiting.clear(); run=work(); r=raw("/drive/start",JOB); check("without asking twice",r.get("steps")==JOB["steps"]); panel.guide=old; ev.put(dict(event="run.failed",output="")); run.join(5); check("a broken answer ends it",not drive.ON)
        g.set_viewport_size(dict(width=1200,height=850)); g.goto(U+"/replays"); g.wait_for_selector("article"); b=g.locator("article .g").last.locator("button"); b.click(); b.click(); check("a replay can be deleted, with its pictures",until(lambda:(g.wait_for_timeout(50),not drive.D["drives"])[1]) and not (drive.R/n["id"]).exists()); check("no errors on the pages",not errs); errs and print(errs)
finally:
    print(f"{len(bad)} failed" if bad else "all ok",flush=True); shutil.rmtree(T,ignore_errors=True); os._exit(1 if bad else 0)
