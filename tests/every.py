"""Every change the lead can make is really made once. What would reach the network, delete a login or start an update is only followed to the desk's own entry. No engine, no AI."""
import importlib.util, json, os, re, shutil, sys, tempfile, threading, time, types
from pathlib import Path
R=Path(__file__).resolve().parent.parent; T=Path(tempfile.mkdtemp(prefix="crew-every-")); bad=[]; sent=[]; tried=set()
os.environ.update(KIT_NO_TOUR="1",KIT_NO_BROWSER="1",KIT_HOME=str(T/"home"),KIT_WORK=str(T/"work"),KIT_PORT="8929",KIT_API_PORT="8769",KIT_DESK="8929",KIT_PHONE_HOST="127.0.0.1",HERMES_HOME=str(T/"home")); sys.path[:0]=[str(R),str(R/"plugins"/"kit-meter")]
def check(n,ok): print("ok  " if ok else "FAIL",n,flush=True); ok or bad.append(n)
import setup, panel, gateway, chats, board, plan, widget, hands, ai, better, post, drive, move, times, ring, links, able
gateway.python=lambda:None; panel.restart=lambda *a:True; setup.config=lambda *a:None; setup.save(lang="en",done=True,which="openrouter",provider="custom",model="stand-in",card="general",name=""); threading.Thread(target=panel.main,daemon=True).start()
board.ais=lambda *a:[dict(id="custom",name="Stand-in",models=["stand-in","big-one"])]; ai.which=lambda p:"openrouter" if p=="custom" else p if p in setup.KEYS else ""; ai.mine=lambda:["openrouter","deepseek"]
sp=importlib.util.spec_from_file_location("files",R/"plugins"/"kit-files"/"__init__.py"); m=importlib.util.module_from_spec(sp); sp.loader.exec_module(m); K={}; m.register(types.SimpleNamespace(register_hook=lambda *a:None,register_tool=lambda **k:K.update({k["name"]:k})))
FAR=("/ai/remove","/ai/seat","/ai/refresh","/links/drop","/skill/add","/skill/remove","/better/look","/update/go","/file/ears","/ai/lead","/compact"); real=panel.act
def act(p,d):
    if p in FAR: sent.append((p,d)); return ""
    return real(p,d)
panel.act=act; ai_act=ai.act; ai.act=lambda p,d:sent.append((p,d)) or "" if p in FAR else ai_act(p,d); ring.act_=ring.act; ring.act=lambda p,d:sent.append((p,d)) or ""
board.erase=plan.board.erase=lambda s:True
def until(f,s=8):
    e=time.time()+s
    while time.time()<e:
        if f(): return True
        time.sleep(.05)
    return False
def yes():
    while True:
        if panel.S["state"]=="ask" and hands.ask_["ev"]: real("/answer",dict(yes=True))
        time.sleep(.05)
threading.Thread(target=yes,daemon=True).start()
def do(**x):
    tried.add(x["do"]); r=json.loads(K["desk_do"]["handler"](dict(changes=[x]))); good=r.get("done")==[x["do"]] or r.get("after_your_answer")==[x["do"]] or bool(r.get("found") or (r.get("results") or [{}])[0]); good or print("    ",x,r); return good and not r.get("not_done")
def after(p): return until(lambda:any(a==p for a,_ in sent)) and [d for a,d in sent if a==p][-1]
try:
    until(lambda:panel.serving,20); board.B["paused"]=True; c=chats.new("Desk"); work=lambda:panel.state(state="working",chat=c,task="Arrange",start=time.time(),last=time.time()); idle=lambda:panel.state(state="done"); work()
    # at once
    who=board.crew()[0]["name"]; check("widget kept as a template",do(do="widget_add",kind="clock") and do(do="widget_keep",name="Mine") and widget.D["mine"][0]["name"]=="Mine")
    check("schedule",do(do="schedule_add",title="Water",kind="remind",text="Drink",every="day",at="08:00")); j=times.D[0] if isinstance(times.D,list) else next(iter(times.D.values()))[0]; check("schedule changed",do(do="schedule_change",id=j["id"],at="09:00") and times.get(j["id"])["at"]=="09:00")
    check("details, folder, pause",do(do="details",on=True) and do(do="open_folder") and do(do="pause_new_tasks",on=True) and panel.S["paused"] and do(do="pause_new_tasks",on=False) and not panel.S["paused"])
    ring.D.update(on=True,topic="x"); check("phone",do(do="phone_test") and do(do="phone_messages",on=True) and ("/ring/test",{}) in sent); ring.D.update(on=False,topic="")
    e=plan.new(dict(title="Files",goal="One file",wait=True,steps=[dict(title="Write",details="Write it",files=["draft.md"])])); import purse, vault; vault.K.append(dict(id="kb",name="Clip Shop",hosts=["api.clip.example"],header="Authorization",before="",key="",n=1)); vf,vp,vault.public,vault.fetch=vault.fetch,vault.public,lambda u:u.split("/")[2],lambda *a:(200,"",b'{"wallet":{"left":12}}'); check("where a balance is",do(do="balance_from",name="Clip Shop",url="https://api.clip.example/me",field="wallet.left") and purse.D["s"]["k:kb"]["left"]==12); vault.K.pop(); vault.fetch,vault.public=vf,vp; check("chart skipped",do(do="flow_skip") and hands.chart()["skip"] and hands.chart()["state"]=="stop"); check("chart kept, deleted, used again",do(do="flow_keep") and len(better.D["charts"])==1 and do(do="flow_delete") and not hands.chart() and do(do="flow_again",title="Files"))
    board.B["cards"].append(dict(board.B["cards"][0],id="loose1",title="Loose card",plan="",state="wait") if board.B["cards"] else {}); print("     card keys",list(board.B["cards"][-1])[:30]); check("card stopped, again, removed",do(do="card_again",title="Loose card",text="Do it better") and "No task" in json.dumps(json.loads(K["desk_do"]["handler"](dict(changes=[dict(do="card_stop",title="Loose card")])))) and do(do="card_remove",title="Loose card") and not any(x["title"]=="Loose card" for x in board.B["cards"]))
    better.D["ideas"]+=[dict(id="i1",kind="note",who="lead",what="Short",why="x",at=time.time()),dict(id="i2",kind="note",who="lead",what="Long",why="x",at=time.time())]; check("suggestions",do(do="suggestion_use",id="i1") and do(do="suggestion_undo",id="i1") and do(do="suggestion_drop",id="i2") and not better.D["ideas"] and not better.D["lead"])
    post.D["posts"].append(dict(id="p1",site="Facebook",where="",title="T",text="x",pics=[],sent="")); check("posts",do(do="post_sent",id="p1") and post.D["posts"][0]["sent"] and do(do="post_remove",id="p1") and not post.D["posts"])
    (drive.R/"d1").mkdir(parents=True); drive.D["drives"].append(dict(id="d1",t=1,sec=1,goal="g",steps=[],n=0,used=0,how="ok",said="",shots=[])); check("recording",do(do="recording_remove",id="d1") and not drive.D["drives"])
    move.D["habits"].append(dict(id="h1",text="Likes tea",src="Claude")); check("brought over",do(do="imported_use",on=False) and not move.D["on"] and do(do="imported_remove",id="h1") and not move.D["habits"]); check("AI list read again",do(do="ai_refresh") and after("/ai/refresh")=={}); check("hearing",do(do="hearing") and after("/file/ears")=={})
    hands.fetch=lambda k,q:[dict(id="a/b",name="slides",about="Slides")] if k=="search" else dict(ok=True,name="slides",verdict="safe"); check("skills found",do(do="skill_find",words="slides")); better.D["new"]="99.0.0"; tried.add("card_stop")
    # after the answer, because the engine starts again
    v0=able.view; able.view=lambda:dict(v0(),skills=[dict(id="s",name="slides",title="Slides",kind="added",on=True,about="")]); D0=links.view; links.view=lambda:dict(D0(),mail=[dict(id="m1",addr="me@x.com")])
    ai.seats=lambda:[dict(id=i,label=n,plan="Plus",windows=[dict(name="Session",used=u,reset=0)]) for i,n,u in(("s1","first",50),("s2","account-2",0))]
    for x,p,want in((dict(do="lead_name",name="Mei"),"",None),(dict(do="lead_kind",card=next(k for k in setup.CARDS if k!="general")),"",None),(dict(do="lead_ai",ai="custom|big-one",thinking="low"),"/ai/lead",dict(ai="custom|big-one",effort="low")),(dict(do="account_use",number=2),"/ai/seat",dict(do="first",seat="s2")),(dict(do="ai_remove",company="deepseek"),"/ai/remove",dict(id="deepseek")),(dict(do="account_remove",name="me@x.com"),"/links/drop",dict(id="m1")),(dict(do="skill_add",id="a/b"),"/skill/add",dict(q="a/b")),(dict(do="skill_remove",name="slides"),"/skill/remove",dict(name="slides")),(dict(do="improve_now"),"/better/look",{}),(dict(do="long_conversations",tokens=list(setup.CAPS)[0]),"/compact",dict(cap=list(setup.CAPS)[0])),(dict(do="update"),"/update/go",{}),(dict(do="schedule_now",id=j["id"]),None,None)):
        work(); r=do(**x); idle(); time.sleep(.1)
        if p: check(x["do"],r and after(p)==want)
        elif p=="": check(x["do"],r and until(lambda:setup.load().get("name")=="Mei" and (x["do"]!="lead_kind" or setup.load()["card"]==x["card"])))
        else: check(x["do"],r and until(lambda:not hands.later))
    work(); check("schedule entry removed",do(do="schedule_remove",id=j["id"]) and not times.get(j["id"]))
    # nothing may be forgotten: every name in hands.one is tried here or in one of the other two
    s=(R/"hands.py").read_text(encoding="utf-8"); all_={*re.findall(r'\bdo=="([a-z_]+)"',s),*(y for g in re.findall(r'\bdo in\(([^)]*)\)',s) for y in re.findall(r'"([a-z_]+)"',g))}; t="".join((R/"tests"/f).read_text(encoding="utf-8") for f in("hands.py","vault.py")); left={x for x in all_ if x not in tried and f'"{x}"' not in t}; check(f"all {len(all_)} changes are tested {sorted(left) or ''}",not left)
except Exception: import traceback; traceback.print_exc(); check("ran to the end",False)
print("failed:",bad) if bad else print("all ok"); sys.stdout.flush(); shutil.rmtree(T,ignore_errors=True); os._exit(bool(bad))
