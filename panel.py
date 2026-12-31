"""Backroom Crew desk: shows live, in plain words, what the Hermes engine is doing. Open on this computer only: http://127.0.0.1:8841"""
import json, os, queue, re, sys, threading, time, urllib.error, urllib.request as U
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import able, ai, better, board, chats, gateway, media, move, phone, plan, post, drive, proof, setup, widget, hands, need, times, ring, mind, links, film, update, purse, vault
U.install_opener(U.build_opener(U.ProxyHandler({})))   # the desk only talks to this computer; a VPN or proxy must not get in between
R=Path(__file__).resolve().parent; W=gateway.WORK; PORT=int(os.environ.get("KIT_PORT","8841")); API=f"http://127.0.0.1:{gateway.PORT}"
STUCK=int(os.environ.get("KIT_STUCK","180")); AGENT={}; T={}; child=None; mates={}; test=dict(state="",why="",detail="")
def reload_words():
    for d,n in((T,setup.words()),(AGENT,setup.card())):   # never empty in between: other pages read them all the time
        d.update(n); [d.pop(k,None) for k in list(d) if k not in n]
def tr(k,*a):
    v=T.get(k,k); return v.format(*a) if a else v
def own_():
    """Extra screens of the user's own, from home/own/screens.py: view() gives a list, pic(name) gives (bytes, type). Not there for most people."""
    f=gateway.HOME/"own"/"screens.py"
    if not f.is_file(): return None
    try:
        import importlib.util as iu
        s=iu.spec_from_file_location("own_screens",f); m=iu.module_from_spec(s); s.loader.exec_module(m); return m
    except Exception as e: print("own screens:",type(e).__name__,e,file=sys.stderr); return None
own=own_()
def guests():
    """AIs those screens bring along: ais() lists them, api(path, data, method, lead) answers for them the way Hermes does, or gives None."""
    try: return own.ais() if own and hasattr(own,"ais") else []
    except Exception as e: print("own screens:",type(e).__name__,e,file=sys.stderr); return []
setup.GUESTS=guests
def own_tell():
    """What those screens want the lead to know, fresh for every job."""
    try: return "\n"+str(own.tell())[:4000] if own and hasattr(own,"tell") else ""
    except Exception as e: print("own screens:",type(e).__name__,e,file=sys.stderr); return ""
def own_links(phone=False):
    """Pages they bring along: name, about, path, icon."""
    try: return own.links(bool(phone)) if own and hasattr(own,"links") else []
    except Exception as e: print("own screens:",type(e).__name__,e,file=sys.stderr); return []
def own_start():
    try: own and hasattr(own,"start") and own.start(sys.modules[__name__])
    except Exception as e: print("own screens:",type(e).__name__,e,file=sys.stderr)
BOOT=str(time.time())   # another one after every start: a page that is still open then loads itself again
L=threading.RLock(); subs=[]; raw=[]; waiting=[]; S=dict(state="idle",paused=False,task="",now="",steps=0,start=0,last=0,run="",ask=None,chat=""); wake=threading.Event()

SECRET=[(re.compile(p,re.I),r) for p,r in ((r"\b(sk|pk|ghp|gho|hf|xox[abp]|AKIA|AIza)[-_A-Za-z0-9]{12,}","***"),(r"(bearer\s+)\S{8,}",r"\1***"),
  (r"((?:api[_-]?key|token|secret|password|passwd)\W{0,4})(?=[!-~])[^\s\"',;]{4,}",r"\1***"),(r"((?:密码|密钥)\W{0,4})[^\s\"',;]{4,}",r"\1***"),(r"\b[0-9a-f]{40,}\b","***"),(r"[\w.+-]+@[\w-]+\.[\w.]+","***@***"),(r"([A-Z]:[\\/]+Users[\\/]+)[^\\/\s\"']+",r"\1…"))]
def clean(t):
    t=str(t or "")
    for p,r in SECRET: t=p.sub(r,t)
    return t
def bare(t): return re.sub(r"(?m)^\s*MEDIA:.*$\n?","",str(t or "")).strip()   # Hermes adds a line for chat apps when a file was made; here the picture itself is shown
def fname(p): return clean(re.split(r"[\\/]",str(p).strip().strip('"'))[-1])[:80]
FILES=("write_file","patch","read_file","open_file","vision_analyze")
def say(tool,i,n):
    if tool.startswith("mcp__"): a=(tool+"____").split("__"); return T["t_mcp"][i].format((links.app(a[1]) or ("",a[1]))[1])
    return T["t_"+tool][i].format(n) if "t_"+tool in T else T["t_other"][i].format(tool)
def api(path,data=None,timeout=30,method=None):
    if own and hasattr(own,"api") and (r:=own.api(path,data,method,setup.load())) is not None: return r
    q=U.Request(API+path,json.dumps(data).encode() if data is not None else None,{"Authorization":"Bearer "+gateway.key(),"Content-Type":"application/json"},method=method)
    return U.urlopen(q,timeout=timeout)
def today():
    """The date where the user lives. Web pages and tools often show another time zone, and then today's news looks old or like tomorrow's."""
    t=time.localtime(); z=time.strftime("%z",t); return f" Today is {('Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday')[t.tm_wday]}, {time.strftime('%Y-%m-%d',t)}, for the user (time zone UTC{z[:3]}:{z[3:]}). \"Today\" and \"tomorrow\" mean these days, not the date in UTC."
def view(): return dict(S,cap=setup.load().get("compact") or setup.CAPS[1],caps=setup.CAPS,agent={k:AGENT[k] for k in("name","job")},waiting=[dict(c=c,text=getattr(w,"show","") or clean(w)) for c,w in waiting],stuck=S["state"]=="working" and time.time()-S["last"]>STUCK,time=time.time())
def push(kind,d):
    m=f"event: {kind}\ndata: {json.dumps(d,ensure_ascii=False)}\n\n".encode()
    for q in subs[:]:
        try: q.put_nowait(m)
        except queue.Full: subs.remove(q)
def state(**k):
    new=k.get("state")=="ask"!=S["state"]
    with L: S.update(k); push("state",view())
    if new: ring.send("ask",S["task"])
def add(kind,text,save=True,c="",**k):
    with L:
        c=c or S["chat"]; its=chats.items(c); it=dict(id=max((i["id"] for i in its),default=0)+1,c=c,t=time.time(),kind=kind,text=clean(text),**k); its.append(it); push("item",it)
        if save: chats.keep(it)
        return it
def edit(it,save=False,**k):
    with L:
        it.update(k); push("item",it)
        if save: chats.keep(it)
class Msg(str): files=()   # the user's words, with the files that came with them
def listed(): push("chats",chats.view())
def measure(c):
    """Show new token numbers, and a line in the conversation when Hermes compacted it."""
    with L:
        changed,new=chats.meter(c)
        for s in new:
            if S["chat"]==c: add("sum",tr("sum_done",chats_k(s.get("before")),chats_k(s.get("after"))) if s.get("before") else tr("sum_plain"),sum=s["id"])
    if changed: listed()
def chats_k(n): return f"{n/1000:.1f}k" if n and n>=1000 else str(n or 0)

CREWLOG=chats.METER/"crew.jsonl"   # written by the kit-meter plugin
CU=dict(capture="look",list_apps="apps",list_windows="apps",focus_app="focus",drag="drag",scroll="scroll",type="type",key="type",set_value="set",wait="wait")
def tell(tool,a,i):
    """One step in plain words. i: 0 while it runs, 1 afterwards."""
    a=a if isinstance(a,dict) else {}
    if tool=="computer_use":
        n=clean(a.get("text") or a.get("keys") or a.get("key") or a.get("value") or a.get("app") or a.get("app_name") or "")[:80]; return tr("cu_"+CU.get(str(a.get("action")),"click"))+(": "+n if n else "")
    n=str(a.get("path") or a.get("image_url") or a.get("command") or a.get("query") or a.get("pattern") or a.get("url") or next(iter(a.get("urls") or []),"") or (a.get("name") if tool=="skill_view" else "") or ""); return say(tool,i,fname(n) if tool in FILES else clean(n)[:90])
def flat(v):
    if isinstance(v,dict):
        if isinstance(v.get("output"),str) and v["output"].strip(): v={**({k:v[k] for k in("exit_code","error") if v.get(k)}),"output":v["output"]}; 
        return "\n".join(f"{k}: {x if isinstance(x,str) else json.dumps(x,ensure_ascii=False)}" for k,x in v.items() if x not in(None,"",[],{}))
    return v if isinstance(v,str) else json.dumps(v,ensure_ascii=False)
def inside(e):
    """What went into a step and what came out."""
    a=clean(flat(e.get("args") or {}))[:1200]; g=clean(flat(e.get("got") or ""))[:1500] if e["is"]=="did" else ""; return "\n\n".join(x for x in(tr("step_in")+"\n"+a if a else "",tr("step_out")+"\n"+g if g else "") if x)
KIND=dict(write_file="write",patch="write",terminal="term",process="term",web_search="web",web_extract="web",read_file="read",search_files="read",open_file="read",vision_analyze="read",computer_use="mouse")
AREA=dict(widget="widget",member="crew",flow="flow",board="board",card="board",lead="ai",difficulty="ai",ai="ai",account="ai",skill="skill",schedule="time",conversation="chat")
def acts(e):
    """The parts of one step, one after the other, so that the page can show how it is done: steps of a chart, changes at the desk, what a search found."""
    a=e.get("args") if isinstance(e.get("args"),dict) else {}; g=e.get("got"); o=[]; t=lambda v,n=90:clean(" ".join(str(v if v is not None else "").split()))[:n]
    if e["tool"]=="plan_work": return [dict(i="step",v=t(x.get("title")),w=t(x.get("who"),40),g=t(x.get("goal"),110),a=[n for n in x.get("after") or [] if isinstance(n,int)] if isinstance(x.get("after"),list) else []) for x in a.get("steps") or [] if isinstance(x,dict)][:12]
    if e["tool"]=="desk_do":
        for c in a.get("changes") if isinstance(a.get("changes"),list) else [a.get("changes")]:
            if isinstance(c,str):
                try: c=json.loads(c)
                except ValueError: c=dict(do=c)
            if not isinstance(c,dict): continue
            if isinstance(c.get("with"),dict): c={**c,**c["with"]}
            d=str(c.get("do") or ""); v=next((c[k] for k in("title","new_name","new_title","name","number","difficulty","text","language","kind") if isinstance(c.get(k),(str,int)) and not isinstance(c.get(k),bool) and c[k]!=""),""); m=" ".join(str(x).split("|")[-1] for x in(c.get("ai"),c.get("thinking")) if x)
            o.append(dict(i="add" if d.endswith(("_add","_keep")) else "del" if d.endswith(("_remove","_delete","_clear","_drop")) else "edit",g=AREA.get(d.split("_")[0],"set"),v=t(v)+(": " if v and m else "")+t(m)))
        return o[:20]
    if e["tool"]=="web_search" and e["is"]=="did":
        def dig(x):
            if isinstance(x,dict):
                if x.get("title") and x.get("url"): o.append(dict(i="hit",v=t(x["title"]),w=t(re.sub(r"^https?://(www\.)?","",str(x["url"])).split("/")[0],50)))
                else: [dig(y) for y in x.values()]
            elif isinstance(x,list): [dig(y) for y in x]
        if isinstance(g,str):
            try: g=json.loads(g)
            except ValueError: g=None
        dig(g); return o[:6]
    try: return [dict(i=str(x.get("i") or "edit"),v=t(x.get("v"),140)) for x in own.scene(e["tool"],a)][:20] if own and hasattr(own,"scene") else []
    except Exception as x: print("own scene:",type(x).__name__,file=sys.stderr); return []
def screen(e):
    s=screen_(e); s=dict(s,parts=p) if (p:=acts(e)) else s; a=(e.get("args") or {}).get("about") if e["tool"]=="desk_look" and isinstance(e.get("args"),dict) else None
    return dict(s,menu=True) if isinstance(a,(list,str)) and "everything" in a else s
def screen_(e):
    """What this step looks like on the worker's little screen."""
    a=e.get("args") if isinstance(e.get("args"),dict) else {}; g=e.get("got") if e["is"]=="did" else ""; k=KIND.get(e["tool"],"tool")
    h=tell(e["tool"],a,0) if k in("mouse","tool") else fname(a.get("path") or a.get("image_url") or a.get("pattern") or "") if k in("write","read") else clean(a.get("command") or a.get("query") or a.get("url") or next(iter(a.get("urls") or []),"") or "")[:160]
    b=(a.get("content") or a.get("new_string") or a.get("patch") or "") if k=="write" else flat(g)
    if e["tool"] in("delegate_task","board_add"): b="\n".join(str(x.get("goal") or x.get("title") or "") for x in (a.get("tasks") or [a]) if isinstance(x,dict))
    if k=="mouse":
        pics=S.setdefault("_shots",{}); new=e.get("shot") or ""; pics[e["sid"]]=new or pics.get(e["sid"],"")
        return dict(k=k,h=h,b="",shot=pics[e["sid"]],new=bool(new),at=e.get("at"),hit=str(a.get("action") or "") in("click","double_click","right_click","middle_click"))
    return dict(k=k,h=h,b=clean(b)[:900])
def named(goal):
    """The lead starts a goal with the name of the crew member who gets it."""
    for a in board.crew():
        m=re.match(r"\W{0,3}"+re.escape(a["name"])+r"\W{0,2}[:：,，]\s*",goal,re.I)
        if m: return a,goal[m.end():]
    return None,goal
def made(e):
    """The finished picture of this step, as a file in the work folder. The kit-files plugin puts it there."""
    g=e.get("got"); p=str(g.get("image") or "") if e["is"]=="did" and e["tool"]=="image_generate" and isinstance(g,dict) and g.get("success") else ""
    return "" if not p or p.startswith("http") else "pictures/"+re.split(r"[\\/]",p)[-1]
SHOW=("docx","xlsx","pptx","odt","ods","odp","rtf","pdf","csv","html","htm","epub","mp4","mov","webm","mkv","mp3","wav","m4a","ogg","flac","zip")   # opened with the user's own program; nothing here can run by itself
start_file=lambda f:os.startfile(f)
def born(text,since,have=()):
    """Files a command made or changed: new in the work folder and named in the answer."""
    o=[]; have={h.split("/")[-1] for h in have}
    for r,ds,fs in os.walk(media.W):
        n=len(Path(r).relative_to(media.W).parts); ds[:]=[d for d in ds if n<2 and d[0] not in "._" and d not in("Attachments","node_modules")]
        for f in fs:
            try:
                if len(f)>4 and f in text and f not in have and (Path(r)/f).stat().st_mtime>=since-1: o.append((Path(r)/f).relative_to(media.W).as_posix())
            except OSError: pass
    return o[:8]
routes={}   # which model the next teammates get
def step(e):
    """One line of the log: a step of a card, of a teammate or of the lead."""
    if e["tool"] in("tool_call","delegate_task","open_tools"): return
    if e["tool"]=="computer_use": drive.saw(e)
    if e["sid"].startswith(("pick_","chk_","run_")) or board.detail(e): return
    m=mates.get(e["sid"]); S["last"]=time.time()
    if m:
        st=m["it"].setdefault("steps",[]); x=next((x for x in reversed(st) if x["id"]==e["id"] and x["tool"]==e["tool"] and x["busy"]),None)
        if not x: x=dict(id=e["id"],tool=e["tool"],t=time.time(),busy=True); st.append(x); del st[:-40]; [y.pop("screen",None) for y in st[:-1]]
        sc=screen(e); x.update(screen=sc,**({"shot":sc["shot"]} if sc.get("new") else {}),text=tell(e["tool"],e.get("args"),e["is"]=="did"),detail=inside(e),busy=e["is"]=="do",bad=e.get("ok") is False); edit(m["it"],**({"now":x["text"]} if x["busy"] else {}),**({"file":n} if (n:=made(e)) else {})); return
    its=[i for i in chats.items(S["chat"]) if i["kind"]=="do" and i.get("tool")==e["tool"] and i["t"]>=S["start"] and not i.get("full")] if S["chat"] else []
    it=next((i for i in its if i.get("call")==e["id"]),its[0] if its else None)
    if it: edit(it,e["is"]=="did",text=tell(e["tool"],e.get("args"),e["is"]=="did" or not it.get("busy")) if not it.get("bad") else it["text"],detail=inside(e),screen=screen(e),**({"full":True} if e["is"]=="did" else {}),**({"file":n} if (n:=made(e)) else {}))
def crew():
    """Read what the plugin wrote since the last look: steps, and teammates starting, working and handing in."""
    with L:
        c=S["chat"]; its=[]
        try:
            with CREWLOG.open("rb") as f: f.seek(S.get("_crew",0)); its=f.read().splitlines(True)
        except OSError: pass
        for l in its:
            if not l.endswith(b"\n"): break   # still being written
            S["_crew"]=S.get("_crew",0)+len(l)
            try: e=json.loads(l)
            except ValueError: continue
            if e["is"] in("do","did"): purse.saw(e); step(e); continue
            if e["is"]=="route": routes[e["goal"]]=dict(model=e["model"] or ai.lead().split("|",1)[-1],level=e["level"],effort=e.get("effort","")); continue
            S["last"]=time.time(); m=mates.get(e["sid"])
            if e["is"]=="start":
                a,goal=named(e["goal"]); chats.kid(c,e["sid"]); mates[e["sid"]]=dict(it=add("mate",goal[:300],save=False,n=len(mates)+1,busy=True,now=tr("n_start"),steps=[],**routes.pop(e["goal"],{}),**(dict(who=a["id"],name=a["name"]) if a else {})))
            elif m and e["is"]=="end" and m["it"]["busy"]: edit(m["it"],True,busy=False,bad=not e["ok"],now=tr("mate_ok") if e["ok"] else tr("mate_bad"))
            elif m and e["is"]=="stop": edit(m["it"],True,busy=False,bad=not e["ok"],now=tr("mate_ok") if e["ok"] else tr("mate_bad"),detail=clean(e["said"])[:4000])
            else: continue
            left=sum(x["it"]["busy"] for x in mates.values())
            if S["state"] in("working","ask"): state(now=tr("n_crew",left) if left else tr("n_think"))
        if S["state"] not in("working","ask","stopping") and not board.busy() and S.get("_crew"):   # nobody works: nothing of it stays behind
            try: CREWLOG.unlink(missing_ok=True); S["_crew"]=0
            except OSError: pass
FREE=set()   # what the user allowed until the app closes, per conversation; kept here and not in the engine, so that every action still passes the desk
def consent(run,pid,gen,choice): api(f"/v1/runs/{run}/approval",{"choice":choice,**({"request_id":pid} if pid else {}),**({"execution_generation":gen} if gen is not None else {})}).read()
def follow(run):
    talk=None; buf=""; tools={}
    def hush():
        nonlocal talk,buf
        if talk: edit(talk,True,text=bare(clean(buf)),live=False)
        talk=None; buf=""
    with api(f"/v1/runs/{run}/events",timeout=900) as f:
        for line in f:
            if not line.startswith(b"data:"): continue
            try: e=json.loads(line[5:])
            except ValueError: continue
            k=e.get("event",""); S["last"]=time.time()
            with L: raw.append((S["chat"],clean(json.dumps(e,ensure_ascii=False))[:1500])); del raw[:-600]
            if k=="message.delta":
                buf+=e.get("delta","")
                if not bare(buf): continue
                if not talk: talk=add("say",bare(buf),save=False,live=True); state(now=tr("n_say"))
                else: edit(talk,text=bare(clean(buf)))
            elif k=="message.interim" and not e.get("already_streamed"): hush(); x=bare(e.get("text")); x and add("say",x)
            elif e.get("tool")=="open_tools": pass   # housekeeping, not work
            elif k=="tool.started":
                hush(); p=e.get("preview") or ""; n=fname(p) if e["tool"] in FILES else clean(p)[:90]; a,b=say(e["tool"],0,n),say(e["tool"],1,n)
                it=add("do",a[:1].upper()+a[1:],save=False,busy=True,detail=clean(p)[:600] if e["tool"]=="terminal" else "",tool=e["tool"],call=e.get("tool_call_id") or "",file=n if e["tool"] in("write_file","patch") else "")
                tools[e.get("tool_call_id")]=(it,b); state(steps=S["steps"]+1,now=a)
            elif k=="tool.completed":
                it,b=tools.pop(e.get("tool_call_id"),(None,"")); bad=e.get("error"); pv=clean(e.get("preview"))[:600]
                if it: edit(it,True,busy=False,bad=bool(bad),text=(tr("denied") if S.get("_no") else tr("bad")) if bad else it["text"] if it.get("full") else b,detail=it.get("detail","") if it.get("full") else (it.get("detail","")+("\n\n"+tr("result")+"\n"+pv if pv else "")).strip(),file="" if bad else it.get("file",""))
                S["_no"]=False; state(now=tr("n_think"))
            elif k=="approval.request":
                hush(); cmd,why=str(e.get("command") or ""),str(e.get("description") or "").strip(); scr=cmd.startswith("computer_use:"); own_=None
                pid,gen=e.get("request_id") or e.get("prompt_id"),e.get("execution_generation")
                try:
                    for c in json.load(api(f"/v1/runs/{run}")).get("pending_controls") or []: pid,gen=c.get("prompt_id") or c.get("request_id") or pid,c.get("execution_generation",gen)
                except Exception: pass
                if cmd.startswith("MCP tool "):   # a service of the user wants to change something
                    m=re.match(r"MCP tool '(.*?)' on .*?server '(.*?)'(?:.*?\n\nArguments:\n(.*))?",cmd,re.S); cmd,why=(tr("li_ask",(links.app(m[2]) or ("",m[2]))[1],m[1].replace("_"," ").replace("-"," "))+("\n\n"+m[3] if m[3] else ""),"") if m else (cmd,why)
                if scr:
                    crew(); on=drive.live(); own_=drive.gate() if on else None; S["_kind"]=(S["chat"],(cmd[13:].split() or [""])[0])
                    if S["state"]=="stopping": continue
                    if own_ is None and (on and drive.live() or S["_kind"] in FREE): consent(run,pid,gen,"once"); continue
                it=add("ask",tr("ask"),detail=own_[0] if own_ else clean(cmd[13:].strip() if scr else cmd),why=own_[1] if own_ else tr("w_screen") if scr else T.get("w_"+why.lower(),clean(why)))
                S["_ask"]=(it,pid,gen); state(state="ask",ask=dict(what=it["detail"],why=it["why"],more=scr and not own_),now=tr("n_ask"))
            elif k=="approval.responded": state(state="working",ask=None,now=tr("n_go"))
            elif k in("run.completed","run.failed","run.cancelled","run.interrupted"):
                out=bare(e.get("output")); said=bare(buf); hush(); return finish(k[4:],out if out and out!=said and not said.endswith(out) else "",e)
    finish(json.load(api(f"/v1/runs/{run}")).get("status","failed"),"",{})
def finish(how,out,e):
    crew()
    for m in mates.values():
        if m["it"].get("busy"): edit(m["it"],True,busy=False,bad=True,now=tr("mate_bad"))
    k=len(mates); mates.clear()
    if out: add("say",out)
    if S["chat"]:
        its=[i for i in chats.items(S["chat"]) if i["t"]>=S["start"]]
        pl=plan.get(S.get("_plan")); since=(pl["start"] or pl["t"]) if pl else S["start"]   # the last part of a plan offers the files of all its steps
        for n in born(out+"\n".join(i["text"] for i in its if i["kind"]=="say"),since,[i["file"] for i in its if i.get("file")]): x=say("write_file",1,n); add("do",x[:1].upper()+x[1:],file=n)
    sec=int(time.time()-S["start"])
    txt={"completed":tr("e_done",sec//60,sec%60),"cancelled":tr("e_cancel")}.get(how,tr("e_fail"))
    if how=="completed": txt+="\n"+(tr("e_team",AGENT["name"],k) if k else tr("e_solo",AGENT["name"],S["steps"]))
    p=plan.get(S.get("_plan")) if how=="completed" else None
    if p: txt=tr("p_last")   # it is done when the last check says so
    p=plan.fresh(S["chat"],S["start"]) if how=="completed" else None
    if p: txt=tr("p_ready" if p["state"]=="draft" else "p_began")
    on=drive.more(how)
    if on: txt=tr("dr_on")
    add("end",txt,ok=on or how!="failed" and how!="interrupted",detail=clean(e.get("error") or "")); sid=e.get("session_id")
    try: sid=json.load(api(f"/v1/runs/{S['run']}")).get("session_id") or sid
    except Exception: pass
    ai.refresh(45); measure(S["chat"]); chats.ended(S["chat"],sid); listed(); state(state={"completed":"done","cancelled":"stopped"}.get(how,"failed"),ask=None,now=txt.split("\n")[0],run="")
    if (S.get("_timed") or ("",))[0]: times.closed(how)
    elif need.N.get(S["chat"]) or p and p["state"]=="draft": ring.send("ask",S["task"])   # it waits for the user
    elif not on and not p and how!="cancelled" and (S.get("_plan") or sec>ring.LONG): ring.send("done" if how=="completed" else "bad",S["task"],out or txt)
    if S.get("_plan"): plan.closed(S.pop("_plan"),how=="completed")
    if on: drive.again()
def worker():
    while True:
        wake.wait(1); wake.clear()
        with L: job=waiting.pop(0) if waiting and not S["paused"] and not S.get("_cfg") and S["state"] not in("working","ask","stopping") else None
        if not job: continue
        c,job=job
        with L:
            if c not in chats.idx: continue
            show=getattr(job,"show",""); S["_plan"]=getattr(job,"plan",""); times.begun(job,c); state(state="working",task=show or clean(job),now=tr("n_start"),steps=0,start=time.time(),last=time.time(),run="",chat=c); chats.idx[c]["t"]=time.time(); it=add("task",show or job,**({"files":[media.show(media.files[i]) for i in job.files if i in media.files]} if getattr(job,"files",()) else {}))
        listed(); crew(); mates.clear()
        try:
            if getattr(job,"files",()):
                state(now=tr("fl_prep")); S["_prep"]=True; note=media.told(job.files,lambda:S["state"]=="stopping"); S["_prep"]=False
                if note is None: finish("cancelled","",{}); continue
                edit(it,True,files=[media.show(media.files[i]) for i in job.files if i in media.files]); job=str(job)+note; state(now=tr("n_start"))
            run=json.load(api("/v1/runs",{"input":job,"session_id":chats.idx[c]["sids"][-1],"instructions":AGENT["instructions"]+today()+board.lead()+better.tell()+move.tell()+own_tell()}))["run_id"]; state(run=run); follow(run)
        except Exception as x:
            S["_prep"]=False; print("task error:",clean(repr(x)),flush=True)
            if S["run"]:
                try: api(f"/v1/runs/{S['run']}/stop",{})
                except Exception: pass
            finish("failed","",{"error":tr("e_link")})
def tick():
    was=False
    while True:
        time.sleep(1); now=view()["stuck"]
        if S["state"] in("working","ask"): measure(S["chat"])
        try: crew()
        except Exception as x: print("steps:",clean(repr(x)),flush=True)
        if subs: ai.refresh()
        if now!=was: push("state",view()); was=now

def restart():
    """Load a changed AI choice: the gateway reads its config only at start."""
    global child
    gateway.kill(child); child=gateway.start()
    for _ in range(90):
        if up(): able.sync(); return True   # the first start puts the engine's own skills in place
        if child.poll() is not None: return False
        time.sleep(1)
    return False
def try_ai(which,keep=False):
    """Connect and send one short message. keep: only add this AI, the lead stays with its own."""
    old=setup.load(); stay=bool(old.get("done") and old.get("provider")); S["_cfg"]=True; res=dict(state="bad",why="test_fail",detail="")
    try: try_it(which,keep and stay,res)
    finally:
        try:
            if res["why"]=="bad_key": setup.undo_key(which)   # a key that was refused is not kept
            if stay and (keep or res["state"]!="ok"): setup.config(old["provider"],old["model"]); restart()
        except Exception as x: print("test error:",clean(repr(x)),flush=True)
        S["_cfg"]=False; setup.before.pop(which,None); ai.now["t"]=ai.have["t"]=0; test.update(res); threading.Thread(target=ai.warm,daemon=True).start()
def try_it(which,keep,test):
    try:
        prov=setup.target(which); setup.config(prov,setup.load().get("model") if setup.load().get("which")==which else ""); ok=restart()
        if ok:
            ps=json.load(api("/api/model/options",timeout=90))["providers"]; ms=next((p.get("models") or [] for p in ps if p.get("slug")==prov),[]); ms=[m if isinstance(m,str) else m.get("id") for m in ms]
            if not ms: test.update(state="bad",why="bad_key",detail=""); return
            model=ai.best(prov,ms)["normal"] or next((m for m in ms if not re.search(r"embed|rerank|image|video|audio|speech|tts|whisper|ocr|flux|diffusion|moderation|guard",m,re.I)),ms[0]); setup.config(prov,model); ok=restart()
        if not ok: test.update(state="bad",why="test_fail"); return
        if one_try(prov,model,which,keep,test)=="no_money" and prov=="openrouter":   # an account without credit can still use the free models
            free="openrouter/free"; setup.config(prov,free)
            if restart() and not one_try(prov,free,which,keep,test): setup.save(levels={**{k:prov+"|"+free for k in ai.KIND},**{k:v for k,v in (setup.load().get("levels") or {}).items() if not v.startswith(prov+"|")}})
    except Exception as x: print("test error:",clean(repr(x)),flush=True); test.update(state="bad",why=setup.why(repr(x)))
def one_try(prov,model,which,keep,test):
    """One short message. Gives the problem, or nothing when it worked."""
    try:
        run=json.load(api("/v1/runs",{"provider":prov,"model":model,"input":"Reply with exactly: OK","instructions":"Reply with exactly OK. Do not use tools."}))["run_id"]; end=time.time()+120
        while time.time()<end:
            j=json.load(api(f"/v1/runs/{run}"))
            if j["status"] in("completed","failed","cancelled","interrupted"): break
            time.sleep(1)
        try: api("/api/sessions/"+run,method="DELETE").read()   # the test is not a conversation
        except Exception: pass
        (chats.METER/(run+".json")).unlink(missing_ok=True); out=str(j.get("output") or ""); err=str(j.get("error") or "")
        if j["status"]=="completed" and re.search(r"\bOK\b",out[:40]): keep or setup.save(which=which,provider=prov,model=model); test.update(state="ok",why="",detail=""); return ""
        else: test.update(state="bad",why=setup.why(err+" "+out) if j["status"]!="running" else "no_net",detail=clean(err or out)[:400])
    except Exception as x: print("test error:",clean(repr(x)),flush=True); test.update(state="bad",why=setup.why(repr(x)))
    return test["why"]
def guide(p,d):
    if S["state"] in("working","ask","stopping") or board.busy(): return tr("x_busy")
    if p=="/setup/lang":
        if d.get("lang") not in setup.langs(): return tr("x_ref")
        setup.save(lang=d["lang"]); reload_words(); state(now=""); return ""
    if p=="/setup/login":
        if d.get("kind")!="chatgpt": return tr("x_ref")
        setup.begin(d["kind"]); return ""
    if p=="/setup/cancel": setup.cancel(); return ""
    if p=="/setup/key":
        if d.get("which") not in setup.KEYS: return tr("x_ref")
        return "" if setup.put_key(d["which"],str(d.get("key") or "")) else tr("bad_format")
    if p=="/setup/own":
        i,e=setup.own(d); return tr(e) if e and e!="own_model" else dict(id=i,ask=e=="own_model")
    if p=="/setup/test":
        w=d.get("which")
        if w not in("chatgpt",*setup.KEYS): return tr("x_ref")
        if test["state"]!="run": test.update(state="run",why="",detail=""); threading.Thread(target=try_ai,args=(w,d.get("keep") is True),daemon=True).start()
        return ""
    if p=="/setup/screen":
        k=setup.load()
        if not k.get("which") or setup.screen["state"]=="run" or S.get("_cfg"): return tr("x_busy")
        def use(ok):
            if ok or d.get("on") is not True:
                S["_cfg"]=True
                try: setup.save(screen=bool(ok)); setup.config(k["provider"],k["model"]); reload_words(); return restart()
                finally: S["_cfg"]=False
            return False
        if d.get("on") is True: setup.get_screen(use)
        else: use(False); setup.screen["state"]=""
        return ""
    if p=="/setup/card":
        if d.get("card") not in setup.CARDS or not setup.load().get("which"): return tr("x_ref")
        setup.save(card=d["card"],name=re.sub(r"\s+"," ",str(d.get("name") or "")).strip()[:20],done=True); reload_words(); state(now=""); return ""
    return tr("x_ref")
def forget(c):
    """Delete a conversation here and in Hermes. Files the helper made stay. If Hermes cannot delete it, keep it and say so."""
    with L:
        if c not in chats.idx: return tr("x_chat")
        if S["chat"]==c and S["state"] in("working","ask","stopping"): return tr("x_chat_busy")
        waiting[:]=[w for w in waiting if w[0]!=c]
    e=plan.forget(c)
    if e: return e
    for sid in chats.idx[c]["sids"]:
        try: api("/api/sessions/"+sid,method="DELETE").read()
        except urllib.error.HTTPError as x:
            if x.code!=404: print("delete refused:",x.code,flush=True); return tr("x_del")
        except Exception: return tr("x_del")
    with L:
        chats.drop(c); better.forget(c); raw[:]=[x for x in raw if x[0]!=c]
        if S["chat"]==c: S.update(chat="",task="",state="idle",now="")
    if S["state"] not in("working","ask","stopping") and not board.busy(): chats.scrub()
    listed(); state(); return ""
def act(p,d):
    if p.startswith("/setup/"): return guide(p,d)
    if p.startswith("/update/"): return tr("x_ref") if d.get("phone") else update.act(p,d)
    if not setup.load().get("done"): return tr("x_ref")
    if p=="/guide/seen": setup.save(tour=True); return ""
    if p=="/guide/folder":
        W.mkdir(parents=True,exist_ok=True); os.environ.get("KIT_NO_BROWSER") or os.startfile(W); return ""
    if p=="/guide/switch":   # Hermes reads its abilities only at start
        i,k=d.get("id"),setup.load(); more=d.get("on") is True
        if i=="image_gen" and more and not able.painter(): return tr("sk_paint")
        if i=="screen":
            if S["state"] in("working","ask","stopping") or board.busy(): return tr("x_busy")
            return guide("/setup/screen",dict(on=d.get("on") is True))
        if i not in(*setup.SWITCH,"image_gen"): return tr("x_ref")
        with L:
            if S["state"] in("working","ask","stopping") or S.get("_cfg") or board.busy(): return tr("x_busy")
            S["_cfg"]=True
        try:
            if i=="image_gen": setup.save(on=["image_gen"] if more else [])
            setup.save(off=[x for x in setup.SWITCH if (x in (k.get("off") or []) if x!=i else d.get("on") is not True)]); setup.config(k["provider"],k["model"]); reload_words(); ok=restart()
        finally: S["_cfg"]=False
        return "" if ok else tr("x_conn")
    if times.on() and (p in("/drive/start","/post/ask","/post/question") or p in("/plan/new","/board/add") and d.get("by")=="lead"): return dict(error="Not in a planned job, because maybe nobody is there. Do it yourself in this answer, or prepare it and say what the user still has to do.")
    if p=="/own/act": return own.act(d) if own and hasattr(own,"act") else tr("x_ref")   # a button on one of the user's own screens
    if p.startswith("/phone/"): return phone.act(p,d)
    if p.startswith("/board/"): return board.act(p,d)
    if p.startswith("/ai/"): return ai.act(p,d)
    if p.startswith("/skill/"): return able.act(p,d)
    if p.startswith("/better/"): return better.act(p,d)
    if p.startswith("/move/"): return move.act(p,d)
    if p.startswith("/own/p/"): r=own.post(p[7:],d) if own and hasattr(own,"post") else None; return tr("x_ref") if r is None else r   # a page of the user's own
    if p.startswith("/post/"): return post.act(p,d)
    if p.startswith("/widget/"): return widget.act(p,d)
    if p.startswith("/hands/"): return hands.act(p,d)
    if p.startswith("/need/"): return need.act(p,d)
    if p.startswith("/times/"): return times.act(p,d)
    if p.startswith("/ring/"): return ring.act(p,d)
    if p.startswith("/links/"): return links.act(p,d)
    if p=="/mind": return mind.act(p,d)
    if p=="/film/make": return film.act(p,d)
    if p.startswith("/drive/"): return drive.act(p,d)
    if p.startswith("/plan/"): return plan.act(p,d)
    if p=="/file/show":
        f=(media.W/str(d.get("name") or "")).resolve()
        if media.W not in f.parents or not f.is_file() or f.suffix.lower()[1:] not in SHOW: return tr("x_file")
        start_file(f); return ""
    if p=="/file/open": return media.opened(str(d.get("path") or ""))
    if p=="/file/drop": media.drop(d.get("id")); return ""
    if p=="/file/ears": media.get_ears(); return media.ears()
    text=str(d.get("text") or "").strip()[:8000]; fs=[i for i in d.get("files") or [] if i in media.files][:20]
    if p in("/task","/steer"): hands.way["phone"]=bool(d.get("phone"))
    if p=="/task":
        if not text and fs: text=tr("fl_ask")
        if not text: return tr("x_text")
        text=Msg(text); text.files=fs
        c=str(d.get("chat") or "")
        with L:
            if c and c not in chats.idx: return tr("x_chat")
            c=c or chats.new(clean(chats.title(text))); waiting.append((c,text))
        listed(); wake.set(); state(); return {"chat":c}
    if p=="/chat/rename":
        c,n=d.get("chat"),re.sub(r"\s+"," ",str(d.get("title") or "")).strip()[:60]
        if c not in chats.idx or not n: return tr("x_chat" if n else "x_name")
        with L: chats.idx[c]["title"]=clean(n); chats.save()
        listed(); return ""
    if p=="/chat/delete": return forget(d.get("chat"))
    if p=="/compact":   # when to compact; Hermes reads it only at start
        k=setup.load()
        if d.get("cap") not in setup.CAPS: return tr("x_ref")
        with L:
            if S["state"] in("working","ask","stopping") or S.get("_cfg") or board.busy(): return tr("x_busy")
            S["_cfg"]=True
        try: setup.save(compact=d["cap"]); setup.config(k["provider"],k["model"]); ok=restart()
        finally: S["_cfg"]=False
        state(); return "" if ok else tr("x_conn")
    if p=="/unqueue":
        with L:
            i=d.get("i",-1); w=waiting.pop(i)[1] if isinstance(i,int) and 0<=i<len(waiting) else ""
        if getattr(w,"plan",""): plan.closed(w.plan,False)
        state(); return ""
    if p=="/pause": state(paused=not S["paused"]); wake.set(); return ""
    if p=="/answer" and hands.answered(d.get("yes") is True): return ""
    run=S["run"]
    if p=="/stop" and S.get("_prep"): state(state="stopping",now=tr("n_stop")); return ""
    if not run: return tr("x_idle")
    if p=="/steer":
        if not text and fs: text=tr("fl_ask")
        if not text: return tr("x_steer")
        if any(media.files[i]["state"]=="work" for i in fs): return tr("fl_wait")
        if d.get("chat")!=S["chat"]: return tr("x_past")
        api(f"/v1/runs/{run}/steer",{"input":text+media.told(fs)}).read(); add("me",text,**({"files":[media.show(media.files[i]) for i in fs]} if fs else {})); return ""
    if p=="/stop": api(f"/v1/runs/{run}/stop",{}).read(); state(state="stopping",ask=None,now=tr("n_stop")); return ""
    if p=="/answer":
        it,pid,gen=S.get("_ask") or (None,None,None)
        if S["state"]!="ask" or not it: return tr("x_done")
        yes=d.get("yes") is True; S["_no"]=not yes
        if yes and d.get("all") is True and (S.get("ask") or {}).get("more") and S.get("_kind"): FREE.add(S["_kind"])
        drive.answered(yes); consent(run,pid,gen,"once" if yes else "deny"); edit(it,True,answer=tr("ans_yes") if yes else tr("ans_no")); state(state="working",ask=None,now=tr("n_go")); return ""
    return tr("x_ref")

class H(BaseHTTPRequestHandler):
    protocol_version="HTTP/1.1"
    def log_message(self,*a): pass
    def out(self,c,b,t="application/json; charset=utf-8"):
        b=b if isinstance(b,bytes) else json.dumps(b,ensure_ascii=False).encode()
        if self.phone and t.startswith("text/html"): b=b.replace(b"<html",b"<html data-phone",1).replace(b"<title>",b'<meta name="apple-mobile-web-app-capable" content="yes"><meta name="mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-title" content="Backroom"><meta name="apple-mobile-web-app-status-bar-style" content="black"><meta name="theme-color" content="#0a181d"><link rel="apple-touch-icon" href="/art/home.png"><link rel="icon" href="/art/home.png"><title>',1)
        self.send_response(c); self.send_header("Content-Type",t); self.send_header("Content-Length",str(len(b))); self.send_header("Cache-Control","no-store"); self.send_header("X-Content-Type-Options","nosniff"); self.end_headers(); self.wfile.write(b)
    phone=False   # phone.py makes the same desk with this on
    def ok(self): return self.headers.get("Host") in(f"127.0.0.1:{PORT}",f"localhost:{PORT}")   # keeps other websites from using this desk through the browser
    def give(self,f,save=False):
        """A whole file for the phone: pictures, sound, video and PDF open there, the rest is saved. A phone asks for a video in pieces."""
        from urllib.parse import quote
        x=f.suffix.lower()[1:]; t=dict(png="image/png",jpg="image/jpeg",jpeg="image/jpeg",webp="image/webp",gif="image/gif",mp4="video/mp4",mov="video/quicktime",webm="video/webm",mp3="audio/mpeg",m4a="audio/mp4",wav="audio/wav",pdf="application/pdf",txt="text/plain; charset=utf-8",md="text/plain; charset=utf-8",csv="text/plain; charset=utf-8").get(x); n=f.stat().st_size; a,z=0,n-1
        m=re.fullmatch(r"bytes=(\d*)-(\d*)",self.headers.get("Range") or "")
        if m and (m[1] or m[2]): a,z=(int(m[1]),min(int(m[2] or z),z)) if m[1] else (max(0,n-int(m[2])),z)
        if a>z and n: self.send_response(416); self.send_header("Content-Range",f"bytes */{n}"); self.send_header("Content-Length","0"); self.end_headers(); return
        self.send_response(206 if m else 200); self.send_header("Content-Type",t or "application/octet-stream"); self.send_header("Content-Length",str(z-a+1)); self.send_header("Accept-Ranges","bytes"); self.send_header("X-Content-Type-Options","nosniff"); self.send_header("Content-Disposition",("inline" if t and not save else "attachment")+"; filename*=UTF-8''"+quote(f.name))
        if m: self.send_header("Content-Range",f"bytes {a}-{z}/{n}")
        self.end_headers()
        try:
            with f.open("rb") as s:
                s.seek(a); left=z-a+1
                while left>0 and (b:=s.read(min(left,1<<18))): self.wfile.write(b); left-=len(b)
        except OSError: pass
    def do_GET(self):
        if not self.ok(): return self.out(403,{"error":tr("x_local")})
        p=self.path.split("?")[0]
        if p in("/","/setup"): return self.out(200,(R/("panel.html" if p=="/" and setup.load().get("done") else "setup.html")).read_bytes(),"text/html; charset=utf-8")
        if p=="/board": return self.out(200,(R/("board.html" if setup.load().get("done") else "setup.html")).read_bytes(),"text/html; charset=utf-8")
        if p=="/ai": return self.out(200,(R/("ai.html" if setup.load().get("done") else "setup.html")).read_bytes(),"text/html; charset=utf-8")
        if p=="/guide": return self.out(200,(R/("guide.html" if setup.load().get("done") else "setup.html")).read_bytes(),"text/html; charset=utf-8")
        if p=="/can/state": return self.out(200,dict(list=hands.menu()))
        if p=="/guide/state":
            k=setup.load(); return self.out(200,dict(boot=BOOT,words=setup.guide(AGENT["name"]),move=not self.phone and move.asks(),own=own_links(self.phone),lang=T["_code"],lost=tr("lost"),skills=tr("sk_t"),fail=tr("x_conn"),path=clean(str(W)),busy=bool(S.get("_cfg") or setup.screen["state"]=="run"),on=dict({x:x not in (k.get("off") or []) for x in setup.SWITCH},screen=bool(k.get("screen"))),new=not k.get("tour") and not os.environ.get("KIT_NO_TOUR")))
        if p=="/skills": return self.out(200,(R/("skills.html" if setup.load().get("done") else "setup.html")).read_bytes(),"text/html; charset=utf-8")
        if p=="/better": return self.out(200,(R/("better.html" if setup.load().get("done") else "setup.html")).read_bytes(),"text/html; charset=utf-8")
        if p=="/better/state": return self.out(200,better.view())
        if p in("/move","/move/state"):   # memories of other assistants: only at the computer itself
            if self.phone: return self.out(403,{"error":tr("x_ref")})
            return self.out(200,move.view()) if p[5:] else self.out(200,(R/("move.html" if setup.load().get("done") else "setup.html")).read_bytes(),"text/html; charset=utf-8")
        if p.startswith("/own/p/"):   # pages of the user's own; they say themselves what a phone may see
            x=own.get(p[7:],bool(self.phone)) if own and hasattr(own,"get") else None
            if isinstance(x,Path): return self.give(x,"save=1" in self.path)
            return self.out(x[0],x[1],*x[2:3] if x[2] else ()) if x else self.out(404,{"error":tr("x_file")})
        if p=="/skill/state": return self.out(200,able.view())
        if p=="/ai/state": ai.refresh(60); purse.refresh(600); return self.out(200,dict(ai.small() if self.phone else ai.view(),purse=purse.view(bool(self.phone))))
        if p=="/board/state": return self.out(200,board.view())
        if p=="/board/ais":
            try: return self.out(200,ai.models("?new" in self.path))
            except Exception: return self.out(502,{"error":tr("x_conn")})
        if p in("/app.css","/app.js","/flow.js","/stage.css","/stage.js","/three.js","/show.js","/show.css","/can.js"): return self.out(200,(R/p[1:]).read_bytes(),"text/css; charset=utf-8" if p[-3:]=="css" else "text/javascript; charset=utf-8")
        if p=="/words": return self.out(200,T)
        if p=="/phone/state": return self.out(200,phone.view())
        if p.startswith("/art/"):
            f=R/"art"/p[5:]
            if not re.fullmatch(r"[a-z0-9]+\.(webp|png)",p[5:]) or not f.is_file(): return self.out(404,{"error":tr("x_file")})
            return self.out(200,f.read_bytes(),"image/"+p.rpartition(".")[2])
        if p=="/file/ears": return self.out(200,media.ears())
        if p=="/own":
            try: x=own.view() if own else []
            except Exception: return self.out(502,{"error":tr("x_conn")})
            return self.out(200,x)
        if p.startswith("/own/pic/"):
            x=own.pic(p[9:]) if own else None
            return self.out(200,*x) if x else self.out(404,{"error":tr("x_file")})
        if p.startswith("/own/file/"):
            f=own.file(p[10:]) if own and hasattr(own,"file") else None
            return self.give(f) if f else self.out(404,{"error":tr("x_file")})
        if p.startswith("/pic/"):   # small preview of an attached file
            f=media.PICS/p[5:]
            if not re.fullmatch(r"f[0-9a-f]{12}\.jpg",p[5:]) or not f.is_file(): return self.out(404,{"error":tr("x_file")})
            return self.out(200,f.read_bytes(),"image/jpeg")
        if p=="/posts": return self.out(200,(R/("posts.html" if setup.load().get("done") else "setup.html")).read_bytes(),"text/html; charset=utf-8")
        if p=="/times": return self.out(200,(R/("times.html" if setup.load().get("done") else "setup.html")).read_bytes(),"text/html; charset=utf-8")
        if p=="/links/state": return self.out(403,{"error":tr("li_here")}) if self.phone else self.out(200,links.view())
        if p=="/links": return self.out(200,(R/("links.html" if setup.load().get("done") and not self.phone else "panel.html" if self.phone else "setup.html")).read_bytes(),"text/html; charset=utf-8")
        if p=="/times/state": return self.out(200,dict(times.brief(),ring=ring.view(),qr="" if self.phone else phone.to("/times#phone"),now=time.time()))
        if p=="/widget/state": return self.out(200,dict(widget.view(),sets=widget.sets()))
        if p in("/widgets.js","/need.js"): return self.out(200,(R/p[1:]).read_bytes(),"text/javascript; charset=utf-8")
        if p=="/post/list": return self.out(200,post.view())
        if p=="/replays": return self.out(200,(R/("drives.html" if setup.load().get("done") else "setup.html")).read_bytes(),"text/html; charset=utf-8")
        if p=="/drive/list": return self.out(200,drive.view())
        if p=="/drive/bar": return self.out(200,drive.bar().encode(),"text/plain; charset=utf-8")
        if p.startswith("/drive/pic/"):
            a=p.split("/"); f=drive.pic(a[3],a[-1]); return self.out(200,f.read_bytes(),"image/jpeg" if f.suffix==".jpg" else "image/png") if f else self.out(404,{"error":tr("x_file")})
        if p.startswith("/post/file/"):
            a=p.split("/"); f=post.file(a[3],a[-1]); return self.give(f,"save=1" in self.path) if f else self.out(404,{"error":tr("po_gone")})
        if p.startswith("/post/pic/"): a=p.split("/"); b=post.picture(a[3],a[-1]); return self.out(200,b,"image/jpeg") if b else self.out(404,{"error":tr("x_file")})
        if p.startswith("/shot/"):   # a picture of a window the AI looked at
            f=chats.METER/"shots"/p[6:]
            if not re.fullmatch(r"[\w-]+~\d+\.(jpg|png)",p[6:]) or not f.is_file(): return self.out(404,{"error":tr("x_file")})
            return self.out(200,f.read_bytes(),"image/jpeg" if p.endswith("jpg") else "image/png")
        if p=="/setup/state":
            k=setup.load()
            return self.out(200,dict(langs=setup.langs(),own=own_links(self.phone),hint=setup.hint(),engine=bool(gateway.python()),kit={x:k.get(x) for x in("lang","which","card","name","done")},login={x:setup.login[x] for x in("state","kind","url","code")},test=test,screen=dict(setup.screen,on=bool(k.get("screen"))),keys={i:[v[0],v[3],*setup.TIPS.get(i,("","card")),*setup.COST.get(i,("",""))] for i,v in setup.KEYS.items()},others=setup.OTHERS,cards=setup.cards()))
        if p=="/raw":
            with L: return self.out(200,"\n".join(x for _,x in raw[-300:]).encode(),"text/plain; charset=utf-8")
        if p.startswith("/summary/"):
            t=chats.summary(*(p[9:].split("/")+[""])[:2]); return self.out(200,clean(t).encode(),"text/plain; charset=utf-8") if t is not None else self.out(404,{"error":tr("x_chat")})
        if p.startswith("/file/"):
            from urllib.parse import unquote
            f=(W/unquote(p[6:])).resolve()
            if W not in f.parents or not f.is_file(): return self.out(404,{"error":tr("x_file")})
            if self.phone: return self.give(f)
            t=dict(png="png",jpg="jpeg",jpeg="jpeg",webp="webp",gif="gif").get(f.suffix.lower()[1:])
            if t and f.stat().st_size<60_000_000: return self.out(200,f.read_bytes(),"image/"+t)
            return self.out(200,f.read_bytes()[:2_000_000],"text/plain; charset=utf-8")
        if p!="/stream": return self.out(404,{"error":tr("x_ref")})
        q=queue.Queue(2000)
        with L:
            v=chats.view(); c=self.path.partition("?c=")[2]
            if c not in chats.idx and c!="new": c=v[0]["id"] if v else "new"
            first=f"event: all\ndata: {json.dumps(dict(boot=BOOT,state={k:x for k,x in view().items() if k[0]!='_'},board=board.view(),left=ai.brief(),better=better.brief(),times=times.brief()["n"],needs=need.view(),chats=v,chat='' if c=='new' else c,items=[] if c=='new' else chats.items(c)[-600:]),ensure_ascii=False)}\n\n".encode(); subs.append(q)
        self.send_response(200); self.send_header("Content-Type","text/event-stream; charset=utf-8"); self.send_header("Cache-Control","no-store"); self.send_header("Connection","close"); self.end_headers(); self.close_connection=True
        try:
            self.wfile.write(first); self.wfile.flush()
            while True:
                try: m=q.get(timeout=15)
                except queue.Empty: m=b": keep\n\n"
                if self.phone and not self.ok(): break   # this phone was removed
                self.wfile.write(m); self.wfile.flush()
        except OSError: pass
        finally:
            with L:
                if q in subs: subs.remove(q)
    def do_POST(self):
        if not self.ok() or self.headers.get("X-Kit")!="1": return self.out(403,{"error":tr("x_local")})
        if self.path=="/quit": self.out(200,{}); threading.Thread(target=self.server.shutdown,daemon=True).start(); return
        if self.path.startswith("/move/file?name=") or self.path.startswith("/own/p/") and "?" in self.path:   # the file itself is the body
            from urllib.parse import parse_qs, urlsplit
            self.close_connection=True; u=urlsplit(self.path); q={k:v[0] for k,v in parse_qs(u.query).items()}; size=int(self.headers.get("Content-Length") or 0)
            try: e=tr("x_ref") if self.phone or not setup.load().get("done") else move.file(q.get("name",""),size,self.rfile.read) if u.path=="/move/file" else tr("x_ref") if not own or not hasattr(own,"take") or (e:=own.take(u.path[7:],q,size,self.rfile.read)) is None else e
            except Exception as x: better.fault(u.path,x); e=tr("x_conn")
            if e:   # read the rest, or the browser only sees a broken line
                self.connection.settimeout(5)
                try:
                    while self.rfile.read(1<<20): pass
                except OSError: pass
            return self.out(400 if e else 200,{"error":e})
        if self.path.startswith("/attach?name="):   # the file itself is the body, however big
            from urllib.parse import unquote
            self.close_connection=True
            try: e=media.take(unquote(self.path[13:]),int(self.headers.get("Content-Length") or 0),self.rfile.read) if setup.load().get("done") else "x_ref"
            except Exception as x: print("attach error:",clean(repr(x)),flush=True); e="x_conn"
            if isinstance(e,str):   # read the rest, or the browser only sees a broken line
                self.connection.settimeout(5)
                try:
                    while self.rfile.read(1<<20): pass
                except OSError: pass
            return self.out(*((200,{"error":"",**e}) if isinstance(e,dict) else (400,{"error":tr(e)})))
        try: d=json.loads(self.rfile.read(min(int(self.headers.get("Content-Length") or 0),100_000)) or b"{}"); d["phone"]=self.phone; e=act(self.path,d)
        except urllib.error.HTTPError as x: e=tr("x_past") if x.code==409 else tr("x_ref")
        except Exception as x: print("action error:",clean(repr(x)),flush=True); better.fault(self.path.split("?")[0],x); e=tr("x_conn")
        self.out(*((200,{"error":"",**e}) if isinstance(e,dict) else (400 if e else 200,{"error":e})))
_v=view
def view(): return {k:v for k,v in _v().items() if k[0]!="_"}

def with_parent(srv,pid):
    """Stop together with the app window that started this panel, even if that window was killed."""
    import ctypes as C
    k=C.WinDLL("kernel32"); k.OpenProcess.restype=C.c_void_p; h=k.OpenProcess(0x100000,False,pid)
    if h: k.WaitForSingleObject(C.c_void_p(h),0xFFFFFFFF); srv.shutdown()
def up():
    try: return json.load(U.urlopen(API+"/health",timeout=3))["status"]=="ok"
    except Exception: return False
serving=False   # the page can be opened; the engine is ready a moment earlier
def main():
    global child,serving
    W.mkdir(parents=True,exist_ok=True); able.ours(); vault.load(sys.modules[__name__]); purse.load(sys.modules[__name__]); reload_words(); chats.load(tr("old_chat")); board.load(sys.modules[__name__]); better.load(sys.modules[__name__]); move.load(sys.modules[__name__]); own_start(); post.load(sys.modules[__name__]); drive.load(sys.modules[__name__]); widget.load(sys.modules[__name__]); hands.load(sys.modules[__name__]); need.load(sys.modules[__name__]); ring.load(sys.modules[__name__]); mind.load(sys.modules[__name__]); links.load(sys.modules[__name__]); film.P=sys.modules[__name__]; update.load(sys.modules[__name__]); times.load(sys.modules[__name__]); able.P=ai.P=media.P=phone.P=sys.modules[__name__]; CREWLOG.unlink(missing_ok=True)
    if setup.load().get("done") and gateway.python():
        chats.scrub(); setup.config(setup.load()["provider"],setup.load()["model"])   # settings of this kit version
        print("Starting Hermes...",flush=True)
        if not restart(): print("Hermes did not start. See",gateway.LOGS/"gateway.txt",flush=True)
    for f in(worker,tick,board.loop,ai.warm): threading.Thread(target=f,daemon=True).start()
    srv=ThreadingHTTPServer(("127.0.0.1",PORT),H); phone.start(); serving=True; url=f"http://127.0.0.1:{PORT}"; print(url,flush=True)
    if not os.environ.get("KIT_NO_TOUR"): threading.Thread(target=lambda:[(better.newer(),time.sleep(3600)) for _ in iter(int,1)],daemon=True).start()
    if os.environ.get("KIT_PARENT"): threading.Thread(target=with_parent,args=(srv,int(os.environ["KIT_PARENT"])),daemon=True).start()
    if "--open" in sys.argv: import webbrowser; webbrowser.open(url)
    try: srv.serve_forever()
    except KeyboardInterrupt: pass
    finally: setup.cancel(); gateway.kill(child)
if __name__=="__main__": main()
