"""The task board with a stand-in AI on this computer: no account, no cost. Set HERMES_PY to test with a particular engine."""
import json, os, re, shutil, sys, tempfile, threading, time, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
R=Path(__file__).resolve().parent.parent; O=R/"tests"/"out"; O.mkdir(exist_ok=True); T=Path(tempfile.mkdtemp(prefix="crew-board-")); bad=[]; seen=[]; tools=set()
os.environ.update(KIT_NO_TOUR="1",KIT_HOME=str(T/"home"),KIT_WORK=str(T/"work"),KIT_PORT="8861",KIT_API_PORT="8701"); sys.path.insert(0,str(R)); (T/"work"/"old-draft").mkdir(parents=True); (T/"work"/"old-draft"/"keep.txt").write_text("keep")
def check(n,ok): print("ok  " if ok else "FAIL",n,flush=True); ok or bad.append(n)
def reply(m,model):
    txt=lambda x:x if isinstance(x,str) else " ".join(p.get("text","") for p in x or [] if isinstance(p,dict)); n=max((i for i,x in enumerate(m) if x["role"]=="user"),default=0); u=txt(m[n]["content"]); done=[txt(x["content"]) for x in m[n:] if x["role"]=="tool"]; seen.append((model,u,done))
    w=lambda f,c:("","write_file",dict(path=str(T/"work"/f),content=c))
    if "Who should do this task?" in u: return ("2 | easy | it is about writing" if re.search("Task: Write",u) else "1 | it needs looking up"),None,None
    if "USE THE BOARD" in u: return ("I will put this on the board.","board_add",dict(tasks=[dict(title="Look up soup prices",details="LOOKUP soup prices"),dict(title="Write the menu",details="MENU for the stall",who="Mia",after=[1])])) if not done else ("Two cards are on the board.",None,None)
    if "HOW IS IT GOING" in u: return ("","board_look",{}) if not done else ("Seen: "+done[-1],None,None)
    time.sleep(1.2)
    if "make it shorter" in u: return w("poem-short.txt","short") if not done else ("Shorter now.",None,None)
    if "LOOKUP" in u and "MENU" not in u: return w("prices.txt","soup 5") if not done else ("Soup sells for 5.",None,None)
    if "MENU" in u: return w("menu.txt","soup") if not done else ("The menu is ready.",None,None)
    if "POEM" in u: return w("poem.txt","a long poem") if not done else ("The poem is written.",None,None)
    if "TIDY" in u: return ("","terminal",dict(command="rm -rf old-draft")) if not done else ("I was not allowed to delete it.",None,None)
    if "SLOW" in u: time.sleep(20); return "late",None,None
    if "SNEAKY" in u: return ("","board_add",dict(tasks=[dict(title="extra",details="extra")])) if not done else ("Could not: "+done[-1][:80],None,None)
    return "OK",None,None
think=set()
class AI(BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def do_GET(self): self.send(json.dumps(dict(object="list",data=[dict(id="stand-in",object="model",context_length=200000),dict(id="stand-in-2",object="model",context_length=200000)])).encode(),"application/json")
    def send(self,b,t):
        self.send_response(200); self.send_header("Content-Type",t); self.send_header("Content-Length",str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_POST(self):
        d=json.loads(self.rfile.read(int(self.headers["Content-Length"])));
        if not d.get("messages"): print("     other request:",self.path,str(d)[:200],flush=True); return self.send(b"{}","application/json")
        think.update((x,d.get("reasoning_effort")) for x in("MENU hard","POEM light") if d.get("tools") and x in str(d["messages"]) and "Who should" not in str(d["messages"])); tools.update(t["function"]["name"] for t in d.get("tools") or []); say,tool,args=reply(d.get("messages") or [],d.get("model")); use=dict(prompt_tokens=1000,completion_tokens=50,total_tokens=1050)
        call=[dict(index=0,id="call_"+os.urandom(4).hex(),type="function",function=dict(name=tool,arguments=json.dumps(args)))] if tool else None; end="tool_calls" if tool else "stop"; base=dict(id="x",created=int(time.time()),model=d.get("model")); more=dict(tool_calls=call) if call else {}
        try:
            if not d.get("stream"): return self.send(json.dumps(dict(base,object="chat.completion",choices=[dict(index=0,message=dict(role="assistant",content=say,**more),finish_reason=end)],usage=use)).encode(),"application/json")
            c=lambda **k:b"data: "+json.dumps(dict(base,object="chat.completion.chunk",**k)).encode()+b"\n\n"
            self.send(c(choices=[dict(index=0,delta=dict(role="assistant",content=say,**more),finish_reason=None)])+c(choices=[dict(index=0,delta={},finish_reason=end)])+c(choices=[],usage=use)+b"data: [DONE]\n\n","text/event-stream")
        except OSError: pass
ai=ThreadingHTTPServer(("127.0.0.1",0),AI); threading.Thread(target=ai.serve_forever,daemon=True).start()
import setup, panel, chats, gateway, board
real=setup.config
def config(p,m):
    real(p,m); f=gateway.HOME/"config.yaml"; c=json.loads(f.read_text(encoding="utf-8")); c["model"]=dict(default="stand-in",provider="custom",base_url=f"http://127.0.0.1:{ai.server_port}/v1",api_key="stand-in-key",context_length=200000); f.write_text(json.dumps(c),encoding="utf-8")
setup.config=config; setup.save(lang="en",done=True,which="openrouter",provider="custom",model="stand-in",card="general",name="")
threading.Thread(target=panel.main,daemon=True).start(); U="http://127.0.0.1:8861/"
def until(f,t):
    e=time.time()+t
    while time.time()<e:
        if f(): return True
        time.sleep(.3)
    return False
from playwright.sync_api import sync_playwright
C=lambda title:next((c for c in board.B["cards"] if title in c["title"]),None)
try:
    check("the engine starts",until(lambda:panel.serving and panel.up(),120) and until(lambda:any(True for _ in [urllib.request.urlopen(U+"words")]),20))
    with sync_playwright() as p:
        b=p.chromium.launch(channel="chrome"); g=b.new_page(viewport={"width":1360,"height":860}); errs=[]; g.on("pageerror",lambda e:errs.append(str(e))); g.goto(U+"board"); g.wait_for_timeout(900)
        def ready(f,t):
            e=time.time()+t
            while time.time()<e:
                if f(): return True
                g.wait_for_timeout(120)
            return False
        def put(x,who=None): g.fill("#t",x); who and g.select_option("#who",label=who); g.click("#add"); g.wait_for_timeout(250)
        g.screenshot(path=O/"board-empty.png"); g.click(".plus"); g.fill("#an","Mia"); g.fill("#aj","menus and signs for food stalls"); g.wait_for_timeout(600); g.screenshot(path=O/"board-agent.png"); models=g.locator("#aw option").all_inner_texts(); print("     AIs offered:",models); g.click("dialog .main"); g.wait_for_timeout(500)
        check("a new crew member appears",any(a["name"]=="Mia" for a in board.crew()) and "Mia" in g.inner_text("#crew"))
        put("Write a POEM about soup"); put("Find LOOKUP numbers"); put("TIDY the work folder","Organizer")
        check("the best member is chosen from what each is good at",ready(lambda:C("POEM")["who"] and C("LOOKUP")["who"],40) and board.person(next(a for a in board.B["agents"] if a["id"]==C("POEM")["who"]))["name"]=="Writer" and C("POEM")["why"]=="it is about writing")
        most=[0]; ready(lambda:(most.__setitem__(0,max(most[0],sum(c["state"]=="run" for c in board.B["cards"]))),C("TIDY")["state"]=="ask")[1],60); g.wait_for_timeout(500); g.screenshot(path=O/"board-ask.png")
        check("two cards run side by side",most[0]==2); check("a risky step asks on the card",C("TIDY")["state"]=="ask" and "old-draft" in g.inner_text(".card.wait")); g.click(".card.wait .line")
        check("all three finish",ready(lambda:all(c["state"]=="done" for c in board.B["cards"]),60)); check("after a no, the folder is still there",(T/"work"/"old-draft"/"keep.txt").exists()); check("the files are there and linked",(T/"work"/"poem.txt").read_text()=="a long poem" and C("POEM")["files"]==["poem.txt"]); check("the card keeps what each step did",any("a long poem" in (x.get("detail") or "") for x in C("POEM")["log"])); check("tokens are counted, choosing included",C("POEM")["total"]>=3150)
        g.wait_for_timeout(400); g.click(".card .t >> text=POEM"); g.wait_for_timeout(400); g.screenshot(path=O/"board-card.png"); g.fill("#dt","make it shorter"); g.click("dialog .main"); check("sent back with a note, it does better",ready(lambda:C("POEM")["state"]=="done" and C("POEM")["files"]==["poem.txt","poem-short.txt"] and C("POEM")["result"]=="Shorter now.",60))
        # dragging: the board is paused so that nothing starts by itself
        g.click("#pause"); g.wait_for_timeout(300); [put(x,"Writer") for x in("LOOKUP one","LOOKUP two","LOOKUP three")]; Q=lambda:[c["title"][-3:] for c in board.B["cards"] if c["state"]=="todo"]
        def drag(a,to,dy=0,shot=None):
            p,q=g.locator(a).bounding_box(),g.locator(to).bounding_box(); x,y=q["x"]+q["width"]/2,q["y"]+q["height"]/2+dy; g.mouse.move(p["x"]+60,p["y"]+p["height"]-8); g.mouse.down(); g.mouse.move(p["x"]+90,p["y"]+30,steps=4); g.mouse.move(x,y,steps=8); g.wait_for_timeout(150); shot and g.screenshot(path=O/shot); g.mouse.up(); g.wait_for_timeout(500)
        K=lambda w:f".col[data-k=todo] .card:has-text('LOOKUP {w}')"
        drag(K("three"),K("one"),-30,"board-drag-order.png"); check("dragging up changes what is done first",Q()==["ree","one","two"] and not g.locator("dialog[open]").count())
        drag(K("three"),K("two"),90); check("and dragging down puts it last",Q()==["one","two","ree"])
        drag(K("two"),"#crew li:has-text('Mia')",0,"board-drag-give.png"); check("dropping a card on a member gives it to that member",board.person(next(a for a in board.B["agents"] if a["id"]==C("LOOKUP two")["who"]))["name"]=="Mia")
        g.locator(K("two")+" .t").click(); g.wait_for_timeout(300); g.click("dialog button:has-text('Do this first')"); g.wait_for_timeout(400); g.keyboard.press("Escape"); check("the order can be changed without dragging",Q()==["two","one","ree"])
        check("the lead can change it too",board.act("/board/move",dict(title="lookup three",place="first",who="Mia"))=="" and Q()[0]=="ree" and C("LOOKUP three")["who"]==C("LOOKUP two")["who"]); board.act("/board/slots",dict(n=1)); g.click("#pause"); ready(lambda:all(C("LOOKUP "+x)["state"]=="done" for x in("one","two","three")),60); check("cards start in that order",C("LOOKUP three")["start"]<C("LOOKUP two")["start"]<C("LOOKUP one")["start"]); board.act("/board/slots",dict(n=2))
        put("SLOW thing","Writer"); ready(lambda:C("SLOW")["state"]=="run",20); g.wait_for_timeout(800); g.click(".card .t >> text=SLOW"); g.wait_for_timeout(300); g.click("dialog .main"); check("Stop stops a card",ready(lambda:C("SLOW")["state"]=="stop",25)); g.keyboard.press("Escape")
        put("SNEAKY card","Writer"); ready(lambda:C("SNEAKY")["state"]=="done",40); check("a crew member cannot add cards",not C("extra") and "Not available" in C("SNEAKY")["result"])
        g.goto(U); g.wait_for_timeout(700); g.fill("#t","USE THE BOARD please"); g.click("#go"); check("the lead puts cards on the board",ready(lambda:C("Write the menu"),40) and C("Write the menu")["by"]=="lead"); m=C("Write the menu")
        check("the user's choice of member is kept",board.person(next(a for a in board.B["agents"] if a["id"]==m["who"]))["name"]=="Mia"); early=ready(lambda:m["state"]!="todo",60) and C("soup prices")["state"]=="done"; check("a card waits for the earlier one",early); check("and gets its result",ready(lambda:m["state"]=="done",40) and any("Soup sells for 5." in u for _,u,_ in seen if "MENU" in u))
        ready(lambda:panel.S["state"]=="done",30); g.fill("#t","HOW IS IT GOING"); g.click("#go"); check("the lead can see the board",ready(lambda:any("The menu is ready." in x for _,u,d in seen if "HOW IS" in u for x in d),40)); g.wait_for_timeout(600); g.screenshot(path=O/"board-chat.png")
        aid=next(a["id"] for a in board.crew() if a["name"]=="Mia"); panel.act("/board/agent",dict(id=aid,name="Mia",job="signs",ai="custom|stand-in-2")); board.act("/board/add",dict(text="MENU two",who="Mia")); ready(lambda:C("MENU two")["state"] in("done","bad"),60); print("     own AI:",C("MENU two")["state"],C("MENU two")["now"],{x for x,u,_ in seen if "MENU two" in u}); check("a member can use its own AI",{x for x,u,_ in seen if "MENU two" in u and "Who should" not in u}=={"stand-in-2"})
        g.goto(U+"board"); g.wait_for_timeout(800); g.screenshot(path=O/"board-done.png"); sids=[x for c in board.B["cards"] for x in c["sids"] if c["state"]=="done"]; g.click(".col[data-k=done] h2 button"); g.wait_for_timeout(300); g.click("dialog .del.line"); check("finished cards can be cleared, notes too",ready(lambda:not any(c["state"]=="done" for c in board.B["cards"]),40) and not any((chats.METER/(x+".json")).exists() for x in sids))
        check("the card says how demanding it is",any(c.get("level")=="easy" for c in board.B["cards"]) or C("POEM") is None); setup.save(levels=dict(easy="custom|stand-in-light",hard="custom|stand-in-strong")); panel.ai.write(); board.act("/board/add",dict(tasks=[dict(title="MENU hard",details="MENU hard",who="Organizer",difficulty="hard"),dict(title="Write POEM light",details="Write POEM light",who="Writer")],by="lead")); ready(lambda:all(C(x) and C(x)["state"]=="done" for x in("MENU hard","POEM light")),60); by=lambda w:{x for x,u,_ in seen if w in u and "Who should" not in u}; print("     by level:",by("MENU hard"),by("POEM light")); print("     thinking:",think); check("hard cards think longer",think=={("MENU hard","high"),("POEM light","low")}); check("a card runs on the model for its difficulty",by("MENU hard")=={"stand-in-strong"} and by("POEM light")=={"stand-in-light"})
        check("no page errors",not errs); print(errs); b.close()
finally:
    gateway.kill(panel.child); (O/"board-engine.txt").write_bytes((gateway.LOGS/"gateway.txt").read_bytes() if (gateway.LOGS/"gateway.txt").exists() else b""); (O/"board-raw.txt").write_text(json.dumps(board.B,ensure_ascii=False,indent=1)+"\n"+"\n".join(map(str,seen)),encoding="utf-8"); time.sleep(1); shutil.rmtree(T,ignore_errors=True)
sys.stdout.flush(); os._exit(bool(bad))
