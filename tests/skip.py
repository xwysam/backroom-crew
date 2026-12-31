"""A job that waits for the user can be skipped, and an outdated one goes away by itself. No engine, no AI."""
import importlib.util, json, os, shutil, sys, tempfile, threading, time, types, urllib.error, urllib.request
from pathlib import Path
R=Path(__file__).resolve().parent.parent; O=R/"tests"/"out"; O.mkdir(exist_ok=True); T=Path(tempfile.mkdtemp(prefix="crew-skip-")); bad=[]
os.environ.update(KIT_NO_TOUR="1",KIT_NO_BROWSER="1",KIT_HOME=str(T/"home"),KIT_WORK=str(T/"work"),KIT_PORT="8903",KIT_API_PORT="8743",KIT_DESK="8903",KIT_PHONE_HOST="127.0.0.1",HERMES_HOME=str(T/"home")); sys.path[:0]=[str(R),str(R/"plugins"/"kit-meter")]
def check(n,ok): print("ok  " if ok else "FAIL",n,flush=True); ok or bad.append(n)
import setup, panel, gateway, chats, board, plan, widget, hands, ai, slim, phone
gateway.python=lambda:None; panel.restart=lambda *a:True; setup.config=lambda *a:None; setup.save(lang="en",done=True,which="openrouter",provider="custom",model="stand-in",card="general",name=""); threading.Thread(target=panel.main,daemon=True).start(); U="http://127.0.0.1:8903/"; tr=panel.tr
AIS=[dict(id="custom",name="Stand-in",models=["stand-in","big-one"])]; board.ais=lambda *a:AIS; ai.mine=lambda:["openrouter"]; ai.which=lambda p:"openrouter"
sp=importlib.util.spec_from_file_location("files",R/"plugins"/"kit-files"/"__init__.py"); m=importlib.util.module_from_spec(sp); sp.loader.exec_module(m); K={}
m.register(types.SimpleNamespace(register_hook=lambda *a:None,register_tool=lambda **k:K.update({k["name"]:k})))
do=lambda *c:json.loads(K["desk_do"]["handler"](dict(changes=list(c)))); look=lambda *a:json.loads(K["desk_look"]["handler"](dict(about=list(a))))
def until(f,s=8):
    e=time.time()+s
    while time.time()<e:
        if f(): return True
        time.sleep(.05)
    return False
def later(yes,*c):   # the user presses a button while the lead waits
    r={}; t=threading.Thread(target=lambda:r.update(do(*c)),daemon=True); t.start(); check("the user is asked",until(lambda:panel.S["state"]=="ask")); what=panel.S["ask"]["what"]; g_shot(); panel.act("/answer",dict(yes=yes)); t.join(10); (r.get("not_done") or r.get("done")) or print("    ",r,t.is_alive(),panel.S["state"]); return r,what
def g_shot(): pass
work=lambda:panel.state(state="working",chat=c,task="Arrange",start=time.time(),last=time.time())
from playwright.sync_api import sync_playwright
try:
    until(lambda:panel.serving,20); board.B["paused"]=True; c=chats.new("Desk"); other=chats.new("Old talk"); chats.idx[other]["sids"]=[]; check("not without a task",do(dict(do="widget_add",kind="clock")).get("error")!=None); work()
    
    def job(title,chat,state,t,s="bad"):
        panel.S.update(chat=chat); i="p"+str(len(plan.plans()))+"x"; plan.plans().append(dict(id=i,title=title,goal="g",chat=chat,t=t,state=state,start=t,end=0)); n=len(board.B["cards"]); board.B["cards"].append(dict(id="c"+i,plan=i,title="Write",task="w",body="w",check="ok",who=board.crew()[0]["id"],state=s,now=tr("p_fail",2,"Too long. "*30) if s=="bad" else "",tries=2,after=[],back="",max=3,level="easy",model="",result="x",files=[],sids=[],fix=[],log=[],seen="",checked="",report="",saved="",waits=[],round=0,t=t)); return plan.get(i)
    now=time.time(); a=job("Release texts",c,"hold",now-90); b=job("Release  Texts!",other,"hold",now-50); d=job("Other job",other,"hold",now-40)
    check("a card that is still wanted stays",a["state"]=="hold" and not a.get("skip"))
    b["state"]="done"; plan.over(b); check("a newer finished one clears the old one with the same title",a["state"]=="stop" and a["skip"]); check("nothing else is touched",d["state"]=="hold" and not d.get("skip") and plan.cards(a))
    check("starting it again brings it back",panel.act("/plan/go",dict(id=a["id"]))=="" and a["state"] in("run","hold") and not a.get("skip")); a["state"]="hold"; plan.cards(a)[0]["state"]="bad"
    check("a running job cannot be skipped",[a.update(state="run"),panel.act("/plan/skip",dict(id=a["id"])),a.update(state="hold")][1]!="")
    panel.S.update(chat=other,state="working"); check("the lead can skip",do(dict(do="flow_skip"))["done"]==["flow_skip"]); d.update(state="hold"); d.pop("skip",None); panel.S.update(state="idle",task="")
    with sync_playwright() as p:
        w=p.chromium.launch(); g=w.new_page(viewport=dict(width=390,height=844)); err=[]; g.on("pageerror",lambda e:err.append(str(e))); g.goto(U); g.evaluate("()=>document.documentElement.dataset.phone||(document.documentElement.dataset.phone=1)"); k=g.locator("#flows .sk"); check("the list offers to skip",until(lambda:(g.wait_for_timeout(100),k.count()>0)[1],10)); g.wait_for_timeout(500); g.screenshot(path=O/"skip.png")
        li=g.locator("#flows li.bad").first; x=li.bounding_box(); check("the note is as wide as the phone",x and x["width"]>280 and x["height"]<260); n=k.count(); k.first.click(); check("one press and it is gone",until(lambda:(g.wait_for_timeout(100),k.count()==n-1)[1],8)); check("no page errors",not err); print(err or ""); w.close()
    check("still there, not deleted",len(plan.plans())==3 and len(board.B["cards"])==3)
finally:
    shutil.rmtree(T,ignore_errors=True)
print("bad:",bad); sys.stdout.flush(); os._exit(bool(bad))
