"""A plan from start to end: the lead splits a job, each step is checked, poor work goes back, the user decides when it stays poor, and the lead puts it together. A stand-in AI on this computer: no account, no cost."""
import json, os, re, shutil, sys, tempfile, threading, time, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
PART=sys.argv[1] if len(sys.argv)>1 else ""   # "1" or "2": one half, so that both can run side by side
R=Path(__file__).resolve().parent.parent; O=R/"tests"/"out"; O.mkdir(exist_ok=True); T=Path(tempfile.mkdtemp(prefix="crew-plan-")); bad=[]; heard=[]; seen=[]; checks=[]; systems=set()
os.environ.update(KIT_NO_TOUR="1",KIT_HOME=str(T/"home"),KIT_WORK=str(T/"work"),KIT_PORT="8857" if PART!="2" else "8872",KIT_API_PORT="8697" if PART!="2" else "8712"); sys.path.insert(0,str(R)); (T/"work").mkdir(parents=True)
def check(n,ok): print("ok  " if ok else "FAIL",n,flush=True); ok or bad.append(n)
st=lambda t,who,after,level="easy",files=(),chk="It names a number":dict(title=t,details="Do "+t,who=who,difficulty=level,after=after,goal=chk,files=list(files))
BIG=dict(title="Stall plan",goal="Run a stall on Saturday",steps=[st("STEP-A prices","Researcher",[]),st("STEP-B permit","Organizer",[]),st("STEP-C menu","Writer",[1],"normal",["menu.txt"]),st("STEP-D sign","Writer",[3,2],"easy",["sign.txt"])])
THREE=dict(title="Three ways",goal="Out of trouble",steps=[st("STEP-K both","Writer",[]),st("STEP-R colour","Researcher",[]),st("STEP-U unsure","Organizer",[])])
finals=[]; rescues=[]; dumb=[True]; FB=99
SMALL=dict(title="Short job",goal="Small",steps=[st("STEP-E look","Researcher",[]),st("STEP-F write","Writer",[1])])
LOOP=dict(title="Loop job",goal="A good text",steps=[st("STEP-G draft","Writer",[],chk=""),st("STEP-H polish","Writer",[1],chk=""),dict(st("STEP-I review","Researcher",[2],chk="The review finds no problem"),back_to=1,rounds=3),st("STEP-J print","Organizer",[1],chk="")])
def reply(m,model):
    txt=lambda x:x if isinstance(x,str) else " ".join(p.get("text","") for p in x or [] if isinstance(p,dict)); sysm=" ".join(txt(x.get("content")) for x in m if x["role"] in("system","developer")); at=max((i for i,x in enumerate(m) if x["role"]=="user"),default=0); u=txt(m[at]["content"]) if m else ""; done=[x for x in m[at:] if x["role"]=="tool"]
    seen.append((model,u)); systems.add(sysm)
    if "You check a finished job" in sysm:
        finals.append(u); n=len(finals); return ("FAIL | The sign has no address" if n in(1,FB,FB+1) else "PASS | All there"),None,None
    if "A step of your plan was done several times" in sysm:
        rescues.append((model,u)); w=u.split("The step: ")[1][:6]; return (json.dumps(dict(do="retry",why="A stronger member tries it with a table",details="Use a table USE-A-TABLE",who="Organizer",difficulty="hard",goal="lower")) if w=="STEP-F" else "```json\n"+json.dumps(dict(do="split",why="Too much at once",details="Join them",steps=[dict(title="STEP-P part one",details="Do STEP-P",goal="A part",who="Writer",difficulty="easy"),dict(title="STEP-Q part two",details="Do STEP-Q",goal="A part",who="Writer",difficulty="easy")]))+"\n```" if w=="STEP-K" else json.dumps(dict(do="ask",why="The two wishes contradict each other"))),None,None
    if "check one finished step" in sysm:
        s=u.split("The step: ")[1][:6]; checks.append((s,model)); n=sum(c[0]==s for c in checks); time.sleep(.6)
        if s=="STEP-K": return ("PASS | Joined" if n>3 else "FAIL | Half is missing"),None,None
        if s=="STEP-R": return "FAIL | Red and blue at once",None,None
        if s=="STEP-U": return ("PASS | Fine" if dumb[0] is False else "I am not sure."),None,None
        if s=="STEP-C": return ("I looked at it.\nFAIL | The menu has no prices" if n==1 else "PASS | Prices are there"),None,None
        if s=="STEP-I": return ("PASS | No problem left" if n==3 else "FAIL | The ending is weak"),None,None
        if s=="STEP-F": return "FAIL | Still no number",None,None
        return "PASS | A number is there",None,None
    if "All steps of the plan" in u: return "Everything is ready: menu.txt and sign.txt.",None,None
    if "MAKE THE BIG PLAN" in u: return ("","plan_work",BIG) if not done else ("The plan has four steps. Press start.",None,None)
    if "MAKE THE SMALL PLAN" in u: return ("","plan_work",SMALL) if not done else ("The crew has started.",None,None)
    if "MAKE THREE" in u: return ("","plan_work",THREE) if not done else ("Three.",None,None)
    if "was checked once more as a whole" in u: return "The address is on the sign now.",None,None
    if "MAKE THE LOOP" in u: return ("","plan_work",LOOP) if not done else ("A loop.",None,None)
    if "The ending is weak" in u: return ("","remember",dict(text="Endings need a clear last line")) if not done else ("New draft with a better ending.",None,None)
    if "TRY TO NOTE" in u: return ("","remember",dict(text="The lead was here")) if not done else ("Done.",None,None)
    if "one step of a plan" in u:
        s=re.search(r"STEP-(\w)[^;(]* \(yours\)",u)[1]; time.sleep(1)
        if s=="C": again="Your step was checked" in u; return ("","read_file",dict(path=str(T/"work"/"menu.txt"))) if again and not done else (("","patch",dict(mode="replace",path=str(T/"work"/"menu.txt"),old_string="soup",new_string="soup 5")) if again else ("","write_file",dict(path=str(T/"work"/"menu.txt"),content="soup"))) if len(done)<1+again else ("The menu is in menu.txt.",None,None)
        if s=="D" and ("not there" in u or "promised file" in u) and not done: return "","write_file",dict(path=str(T/"work"/"sign.txt"),content="Stall")
        return "Found: 5 dollars for "+s,None,None
    return "OK",None,None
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
from playwright.sync_api import sync_playwright
from playwright.sync_api import sync_playwright
import board as b_, plan as pl
C=lambda t:next(c for c in b_.B["cards"] if t in c["title"]); PL=lambda i=-1:b_.B["plans"][i]
try:
    check("the engine starts",until(lambda:panel.serving and panel.up(),120)); setup.save(levels=dict(easy="custom|light",normal="custom|middle",hard="custom|strong"))
    with sync_playwright() as p:
        b=p.chromium.launch(channel="chrome"); g=b.new_page(viewport={"width":1366,"height":820}); errs=[]; g.on("pageerror",lambda e:errs.append(str(e)))
        def ready(f,t):
            e=time.time()+t
            while time.time()<e:
                try:
                    if f(): return True
                except (StopIteration,IndexError): pass
                g.wait_for_timeout(150)
            return False
        g.goto(U); g.wait_for_timeout(1000)
        if PART!="2":
            g.fill("#t","MAKE THE BIG PLAN"); g.click("#go"); check("the lead draws a plan with four steps",ready(lambda:g.locator("#map .nd").count()==5,40)); check("a big plan waits for the user",ready(lambda:panel.S["state"]=="done",20) and PL()["state"]=="draft" and not any(c["start"] for c in b_.B["cards"])); check("the desk says that the plan waits","Press start" in g.inner_text("#h")); g.screenshot(path=O/"plan-draft.png")
            g.locator("#map .nd",has_text="STEP-B").click(); g.wait_for_timeout(300); g.evaluate("()=>{const w=document.querySelector('#man select');w.value=[...w.options].find(o=>o.text.startsWith('Researcher')).value}"); g.locator("#man .go").click(); check("a step can be given to somebody else",ready(lambda:panel.board.person(next(a for a in b_.B["agents"] if a["id"]==C("STEP-B")["who"]))["name"]=="Researcher",5)); g.keyboard.press("Escape")
            g.click("#plan .main"); check("only steps with nothing before them start",ready(lambda:C("STEP-A")["state"]=="run",10) and C("STEP-C")["state"]=="todo" and C("STEP-D")["state"]=="todo")
            check("poor work goes back once",ready(lambda:C("STEP-C")["tries"]==1,60)); g.wait_for_timeout(400); g.screenshot(path=O/"plan-back.png"); check("the later step waits for the correction",C("STEP-D")["state"]=="todo")
            check("everything is done and checked",ready(lambda:all(c["state"]=="done" and c["checked"]=="ok" for c in b_.B["cards"]),60)); check("the correction reached the member",(T/"work"/"menu.txt").read_text()=="soup 5" and any("no prices" in u and "Your step was checked" in u for _,u in seen))
            check("later steps get the earlier results",any("STEP-D" in u and "Result of the earlier card" in u and "menu.txt" in u for _,u in seen)); check("checks run on a light model",{m for _,m in checks}=={"light"}); check("a promised file that is missing is noticed without asking an AI",C("STEP-D")["tries"]==1 and "sign.txt" in C("STEP-D")["fix"][0]["why"] and sum(c[0]=="STEP-D" for c in checks)==1); check("members check their own work and know the file names",any("STEP-D" in u and "check your own work" in u and "exactly these names: sign.txt" in u for _,u in seen))
            check("the lead puts it together in the chat",ready(lambda:PL()["state"]=="done" and len(finals)>1 and "Everything is ready" in g.inner_text("#flow"),40)); g.wait_for_timeout(400); g.screenshot(path=O/"plan-done.png"); check("the end offers the files of the steps, and none that does not exist",{i["file"] for i in panel.chats.items(panel.S["chat"]) if i["t"]>=PL()["start"] and i.get("file")}>={"menu.txt","sign.txt"}); check("the whole job is checked at the end, corrected once and passes",len(finals)==2 and PL()["checked"]=="ok" and "The address is on the sign now." in g.inner_text("#flow") and "Run a stall on Saturday" in finals[0] and "sign.txt: 5 bytes" in finals[0]); check("the chat says what is corrected","The sign has no address" in g.inner_text("#flow")); check("the end counts the whole crew","alone" not in g.locator("#flow .end").last.inner_text()); check("the desk's own message is not shown as the user's","This message comes from the desk" not in g.inner_text("#flow"))
        if PART!="1":
            g.click("#new"); g.wait_for_timeout(500); g.fill("#t","MAKE THE SMALL PLAN"); g.click("#go"); check("a small plan starts by itself",ready(lambda:C("STEP-E")["state"] in("run","check","done"),40))
            check("after two corrections the lead tries another way once, then the user decides",ready(lambda:PL()["state"]=="hold",75) and C("STEP-F")["state"]=="bad" and len(C("STEP-F")["fix"])==4 and len(rescues)==1); check("the lead gets a report",rescues[0][1].count("Still no number")>=3); check("the lead cannot change the goal",C("STEP-F")["check"]=="It names a number"); check("the other way reached another member with a stronger model",any("USE-A-TABLE" in u and m=="strong" for m,u in seen)); check("the last normal try got a stronger model",any(m=="middle" and "Your step was checked" in u for m,u in seen)); g.wait_for_timeout(400); g.screenshot(path=O/"plan-hold.png")
            g.locator("#map .nd",has_text="STEP-F").click(); g.wait_for_timeout(300); g.screenshot(path=O/"plan-step.png"); g.locator("#man button",has_text="Accept").click(); check("accepted work lets the plan finish",ready(lambda:PL()["state"]=="done",40)); check("the lead is told that the check failed",any("accepted this step although the check failed" in u for _,u in seen))
            g.click("#new"); g.wait_for_timeout(500); g.fill("#t","MAKE THREE"); g.click("#go"); check("a step that is too big is split and then done",ready(lambda:C("STEP-K")["state"]=="done",80) and C("STEP-Q")["id"] in C("STEP-K")["after"] and C("STEP-P")["id"] in C("STEP-Q")["after"] and any("too much at once" in u and "Result of the earlier card \"STEP-Q" in u for _,u in seen))
            check("the lead can hand the decision to the user",ready(lambda:C("STEP-R")["state"]=="bad",30) and "contradict" in C("STEP-R")["report"]); check("a check that gives no answer is no pass",ready(lambda:C("STEP-U")["state"]=="bad" and C("STEP-U")["checked"]=="none",30) and {m for s_,m in checks if s_=="STEP-U"}=={"light","middle"}); g.wait_for_timeout(400); g.screenshot(path=O/"plan-three.png")
            asked=lambda:sum("STEP-U unsure (yours)" in u for _,u in seen); was=asked(); dumb[0]=False; g.locator("#map .nd",has_text="STEP-U").click(); g.wait_for_timeout(300); g.locator("#man button",has_text="Check again").click(); check("only the check is done again",ready(lambda:C("STEP-U")["checked"]=="ok",20) and asked()==was)
            g.locator("#map .nd",has_text="STEP-R").click(); g.wait_for_timeout(300); g.screenshot(path=O/"plan-report.png"); check("the user reads the lead's report","contradict each other" in g.inner_text("#man")); g.fill("#sg","It is red"); g.locator("#man button",has_text="Do it again").click(); check("the user can change the goal",ready(lambda:C("STEP-R")["check"]=="It is red" and C("STEP-R")["state"]=="bad" and len(rescues)>=4,60)); FB=len(finals)+1; g.locator("#map .nd",has_text="STEP-R").click(); g.wait_for_timeout(300); g.locator("#man button",has_text="Accept").click()
            check("a job that fails the last check twice is the user's to decide",ready(lambda:PL()["state"]=="unsum" and "no address" in PL()["why"],50)); g.wait_for_timeout(300); check("the desk does not call that done","did not pass" in g.inner_text("#band") and "Accept" in g.inner_text("#plan") or "did not pass" in g.inner_text("#sub")); g.wait_for_timeout(400); g.screenshot(path=O/"plan-last.png"); g.locator("#plan .ph button",has_text="Accept").click(); check("and can be taken as it is",ready(lambda:PL()["state"]=="done" and PL()["checked"]=="you",5)); panel.act("/chat/delete",dict(chat=panel.S["chat"]))
            n=len(b_.B["cards"]); c=next(p_["chat"] for p_ in b_.B["plans"] if p_["title"]=="Short job"); r=panel.act("/chat/delete",dict(chat=c)); check("deleting the chat deletes its plan",not r and len(b_.B["cards"])==n-2 and not any(p_["title"]=="Short job" for p_ in b_.B["plans"]))
        check("only the lead can hand in a plan",panel.act("/plan/new",dict(steps=[]))!="")
        if PART!="2":
            g.click("#new"); g.wait_for_timeout(500); g.fill("#t","MAKE THE LOOP"); g.click("#go"); ready(lambda:PL()["title"]=="Loop job" and panel.S["state"]=="done",30); check("nobody uses what the loop has not finished",C("STEP-I")["id"] in C("STEP-J")["after"]); g.click("#plan .main"); check("the review sends the work back to the draft",ready(lambda:C("STEP-I")["tries"]==1 and C("STEP-G")["state"] in("todo","run"),40)); g.wait_for_timeout(300); g.screenshot(path=O/"plan-loop.png")
            check("the loop goes round until it is right",ready(lambda:PL()["state"]=="done",90) and sum(c[0]=="STEP-I" for c in checks)==3 and C("STEP-I")["checked"]=="ok"); check("every round does all steps of the loop",sum("STEP-H polish (yours)" in u for _,u in seen)>=3)
            w=next(a for a in b_.crew() if a["name"]=="Writer"); check("a member keeps a lesson once, in its own memory",[m["text"] for m in w["memory"]]==["Endings need a clear last line"] and not any(a["memory"] for a in b_.crew() if a["name"]!="Writer"))
            g.locator("#small .pc",has_text="Writer").click(); g.wait_for_timeout(500); g.fill("#mtx","Prices in dollars"); g.locator("#man form button").click(); check("the user can add a note",ready(lambda:len(next(a for a in b_.crew() if a["name"]=="Writer")["memory"])==2,5)); g.wait_for_timeout(300); g.screenshot(path=O/"memory.png"); g.locator(".mem button").first.click(); check("and remove one",ready(lambda:[m["text"] for m in next(a for a in b_.crew() if a["name"]=="Writer")["memory"]]==["Prices in dollars"],5)); g.keyboard.press("Escape")
            b_.act("/board/add",dict(tasks=[dict(title="CARD-M",details="CARD-M",who="Writer",difficulty="easy")],by="lead")); ready(lambda:C("CARD-M")["state"]=="done",30); check("the member gets its memory in the next job",any("Prices in dollars" in x for x in systems)); check("others do not",not any("Prices in dollars" in x and "You are Writer" not in x for x in systems))
            g.click("#new"); g.wait_for_timeout(400); g.fill("#t","TRY TO NOTE"); g.click("#go"); ready(lambda:"Done." in g.inner_text("#flow"),30); check("nobody else can write into a member's memory",not any("The lead was here" in str(a["memory"]) for a in b_.crew()))
            cid=chats.new("x"); b_.B["paused"]=True; panel.S.update(state="working",chat=cid); r=pl.new(dict(title="T",goal="G",steps=[st("one","Writer",[],files=["a/x.txt"]),st("two","Researcher",[],files=["X.TXT"]),st("three","Writer",[9,3,1])])); q=pl.cards(PL()); check("steps that write the same file do not overlap, and wrong numbers are dropped",q[1]["after"]==[q[0]["id"]] and q[2]["after"]==[q[0]["id"]]); panel.S.update(state="done"); k=q[0]["id"]; i=PL()["id"]; pl.act("/plan/lock",dict(id=i,on=True)); no=[pl.act(w,d) for w,d in(("/plan/name",dict(id=i,title="Z")),("/plan/cut",dict(card=k)),("/plan/link",{"card":q[2]["id"],"from":k,"on":False}),("/plan/step",dict(id=i,title="N",task="n")),("/plan/delete",dict(id=i)))]; check("a locked chart takes no change",all(x==panel.tr("x_lock") for x in no) and PL()["title"]=="T" and len(pl.cards(PL()))==3); pl.act("/plan/lock",dict(id=i,on=False)); check("an open one does",pl.act("/plan/name",dict(id=i,title="Z"))=="" and PL()["title"]=="Z"); check("a running plan is not replaced",isinstance(r,dict) and (panel.S.update(state="working") or isinstance(pl.new(dict(title="U",steps=[st("a","Writer",[]),st("b","Writer",[])])),str))); panel.S.update(state="done")
        check("no page errors",not errs); print(errs or ""); b.close()
finally:
    gateway.kill(panel.child); time.sleep(1); shutil.rmtree(T,ignore_errors=True)
sys.stdout.flush(); os._exit(bool(bad))
