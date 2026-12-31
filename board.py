"""The task board: cards that named crew members work on. Cards run in the same Hermes engine as the chats, so a risky step can still ask the user."""
import json, re, secrets, threading, time, urllib.error
import chats, gateway, setup
F=gateway.HOME/"board.json"; L=threading.RLock(); P=None   # P: the desk (panel.py)
B=dict(agents=[],cards=[],paused=False,slots=2); live={}; SLOTS=(1,2,3); MAX=80
RULES=""" You are {name}, a member of the user's crew. What you are good at: {job}
You work on one card from the task board. Do exactly that card and nothing else. Nobody can answer questions while you work, so make sensible choices and say which ones you made. Other crew members use the same work folder: do not change files that are not part of your card. If a step is refused, do not try another way around it. Say that something is done only when a tool result shows it. Every call costs the user something: read all you need in one go, write a file whole in one go, and do not read again what you have just read. End with the result in a few short sentences and the names of the files you made."""
LEAD=""" The user also has a task board, where named crew members work on cards by themselves after you have answered. Use board_add only when the user asks for the board, or wants several separate jobs done that do not belong together and need no common result. Give every card a clear title and all the facts it needs, because the member sees only the card. Leave "who" empty unless the user named someone; the best fit is then chosen from what each member is good at. Use "after" only when a card needs the result of an earlier one. After adding cards, say in one or two sentences what you put on the board and end your turn; do not do that work yourself. Use board_move when the user wants a waiting card done sooner or later, or by someone else. Use board_look when the user asks how it is going. The crew: """
one=lambda t,n:re.sub(r"\s+"," ",str(t or "")).strip()[:n]
def person(a):
    """Name and job; the ready-made members follow the chosen language until the user edits them."""
    w=P.T.get("c_"+a.get("card","")) or ["",""]; return dict(id=a["id"],name=a.get("name") or w[0],job=a.get("job") or w[1],ai=a.get("ai") or "",effort=a.get("effort") or "",art=a.get("card") or "",memory=a.get("memory") or [])
def crew(): return [person(a) for a in B["agents"]]
def lead(): return P.plan.LEAD+P.links.tell()+LEAD+"; ".join(f"{a['name']} ({a['job']})" for a in crew())+"."
def card(i): return next((c for c in B["cards"] if c["id"]==i),None)
def waits(c): return [d["title"] for i in c["after"] if (d:=card(i)) and d["state"]!="done"]
def busy(): return bool(live)
def view():
    with L: return dict(agents=[dict(a,busy=any(c["who"]==a["id"] and c["state"] in("run","ask","check") for c in B["cards"])) for a in crew()],plans=P.plan.view(),cards=[dict({k:v for k,v in c.items() if k!="sids"},waits=waits(c),picking=live.get(c["id"],{}).get("pick",False)) for c in B["cards"]],paused=B["paused"],slots=B["slots"],time=time.time())
def save():
    P and P.ai.write()
    t=F.with_suffix(".tmp"); t.write_text(json.dumps(B,ensure_ascii=False,indent=1),encoding="utf-8"); t.replace(F)
def show(keep=True):
    with L:
        if keep: save()
        P.push("board",view())
def load(desk):
    global P
    P=desk; F.parent.mkdir(parents=True,exist_ok=True)
    try: B.update(json.loads(F.read_text(encoding="utf-8")))
    except (OSError,ValueError): pass
    if not B["agents"]: B["agents"]=[dict(id="a"+secrets.token_hex(3),card=k) for k in("research","writer","files")]
    for c in B["cards"]:
        if c["state"]=="ask" and (c.get("ask") or {}).get("gate"): continue   # a question to the user is still open after a restart
        if c["state"] in("run","ask","check"): c.update(state="bad",checked="none" if c["state"]=="check" else "",ask=None,now=P.tr("b_closed"),end=time.time())   # not repeated by itself: some steps may already be done
    P.plan.load()
    save()

def used(c):
    """Tokens of this card, following Hermes when it continued the work under a new session id."""
    n=c.get("extra",0); i=0
    while i<len(c["sids"]):
        try: m=json.loads((chats.METER/(c["sids"][i]+".json")).read_text(encoding="utf-8"))
        except (OSError,ValueError): i+=1; continue
        n+=m["total"]
        if m.get("next") and m["next"] not in c["sids"]: c["sids"].append(m["next"])
        i+=1
    return n
def erase(sids):
    """Remove the engine's own notes of these sessions. False: it could not be done now."""
    for s in sids:
        try: P.api("/api/sessions/"+s,method="DELETE").read()
        except urllib.error.HTTPError as x:
            if x.code!=404: return False
        except Exception: return False
        for e in(".json",".now"): (chats.METER/(s+e)).unlink(missing_ok=True)
    return True
LEVELS=("easy","normal","hard")
def ai_for(a,c):
    """Which AI works on this card: the member's own, the lead's, or the one for the card's difficulty."""
    return "" if a["ai"]=="lead" else a["ai"] or P.ai.levels().get(c.get("level") or "normal","")
def unsure(c):
    """Still to be decided: the member, or how demanding the card is."""
    a=next((a for a in crew() if a["id"]==c["who"]),None); return not a or not c.get("level")
def choose(c):
    """Ask the AI who fits best and how demanding the card is. If that fails, the first member takes it at the normal level."""
    who=[a for a in crew() if a["id"]==c["who"]] or crew(); best,why,level=who[0],"",""; light=P.ai.levels().get("easy",""); sid="pick_"+secrets.token_hex(6)
    if len(who)>1 or not c.get("level"):
        try:
            q="Who should do this task?\n\nTask: "+c["body"][:3000]+"\n\nCrew:\n"+"\n".join(f"{n}. {a['name']}: {a['job']}" for n,a in enumerate(who,1))
            run=json.load(P.api("/v1/runs",dict(input=q,session_id=sid,**(dict(zip(("provider","model"),light.split("|",1))) if light else {}),instructions="You assign tasks. Do not do the task and do not use tools. Answer with one line only, three parts with vertical bars between them: the number of the best crew member | how demanding the task is: easy (look up a fact, sort, short plain texts), normal (most research, writing and file work) or hard (long reasoning, tricky code, costly mistakes) | the reason for the member in at most 12 words, in the language of the task. Choose the lowest level that will do the task well.")))["run_id"]; end=time.time()+90; j={}
            while time.time()<end:
                j=json.load(P.api(f"/v1/runs/{run}"))
                if j["status"] in("completed","failed","cancelled","interrupted"): break
                time.sleep(.6)
            else: P.api(f"/v1/runs/{run}/stop",{}).read()
            m=re.search(r"\b(\d{1,2})\b\s*(?:[|｜]\s*(easy|normal|hard)\b)?\s*(?:[|｜]\s*(.*))?",str(j.get("output") or ""),re.I)
            if m: level=(m[2] or "").lower()
            if m and 1<=int(m[1])<=len(who): best,why=who[int(m[1])-1],one(P.clean(m[3]),120)
        except Exception as x: print("choosing failed:",P.clean(repr(x)),flush=True)
        try: spent=json.loads((chats.METER/(sid+".json")).read_text(encoding="utf-8"))["total"]
        except (OSError,ValueError): spent=0
        erase([sid]); chats.SCRUB.touch()
        with L: c["extra"]=c.get("extra",0)+spent; c["total"]=used(c)
    with L:
        live.pop(c["id"],None)
        c["level"]=c.get("level") or level or "normal"
        if card(c["id"]) and not c["who"]: c.update(who=best["id"] if any(a["id"]==best["id"] for a in B["agents"]) else "",why=why)
    show()
def note(c,text,bad=False,tool=""):
    x=dict(t=time.time(),text=text,bad=bad); more=(live.get(c["id"]) or {}).get("more") or []; d=next((d for d in more if tool and d[0]==tool),None)
    if tool: x["tool"]=tool
    if d: more.remove(d); x["detail"]=d[1]
    c["log"]=(c.get("log") or [])+[x]; del c["log"][:-60]
def detail(e):
    """What went into a step of a card and what came out. True: it was a card."""
    c=next((c for c in B["cards"] if e["sid"] in c["sids"]),None)
    if not c: return e["sid"].startswith("card_")
    with L: c["screen"]=P.screen(e); show(False)
    if e["is"]=="did":
        with L:
            x=next((x for x in c.get("log") or [] if x.get("tool")==e["tool"] and not x.get("detail")),None)
            if (n:=P.made(e)) and n not in c["files"]: c["files"].append(n)
            if x: x["detail"]=P.inside(e); show()
            elif c["id"] in live: live[c["id"]].setdefault("more",[]).append((e["tool"],P.inside(e)))
    return True
def memory(a):
    """What this member knows from earlier jobs. Everybody has only their own."""
    return """ You have a memory of your own. When you learn something that will help in later jobs, such as how the user likes things or a mistake not to repeat, save it with remember in one short sentence. Never save facts that matter only for this card, passwords or private data of other people."""+(" What you remember from earlier jobs: "+" | ".join(m["text"] for m in a["memory"]) if a["memory"] else "")
def learn(d):
    """A note for one member: from the member itself, or typed by the user."""
    t=P.clean(one(d.get("text"),240)); sid=str(d.get("sid") or "")
    with L:
        c=next((c for c in B["cards"] if sid and sid in c["sids"]),None) if d.get("by")=="member" else None; a=next((a for a in B["agents"] if a["id"]==(c["who"] if c else d.get("id"))),None) if c or d.get("by")!="member" else None
        if not a or not t: return P.tr("x_text") if a else "Only a crew member at work on a card can save a note."
        m=a.setdefault("memory",[])
        if not any(x["text"].lower()==t.lower() for x in m): m.append(dict(id=secrets.token_hex(4),t=time.time(),text=t)); del m[:-30]
        if c: note(c,P.tr("m_saved",t))
        show(); return ""
def work(c,a):
    """Run one card from start to end."""
    me=live[c["id"]]; out,how,err="","failed",""; tools={}; T=P.tr
    try:
        for d in(card(i) for i in c["after"]):
            if d and d.get("result") and (not c.get("again") or d.get("part")==c["id"]): c["_in"]=c.get("_in","")+f"\n\nResult of the earlier card \"{d['title']}\":\n{d['result'][:3000]}"+("\nFiles: "+", ".join(d["files"]) if d.get("files") else "")
        ask=P.plan.brief(c)+(c.pop("again",None) or c["body"])+(f"\n\nBefore this step the user was asked: {c['gate']}\nThe user's answer, which decides: {c['reply'] or '(no answer: choose what is sensible and say what you chose)'}" if c.get("gate") and "reply" in c else "")+c.pop("_in","")
        b=dict(input=ask,session_id=c["sids"][-1],instructions=RULES.format(name=a["name"],job=a["job"]).strip()+memory(a)+P.setup.FILES+P.setup.SKILLS+P.setup.paints()+P.setup.without()+P.today()+P.T["_reply"]+(" [tool domains: "+", ".join(c["tools"])+"]" if c.get("tools") is not None else ""))
        use=ai_for(a,c); c["model"]=(use or P.ai.lead()).split("|",1)[-1]
        c["effort"]=P.ai.effort(c.get("level"),use,a["effort"])
        if use: b["provider"],b["model"]=use.split("|",1)
        if c["effort"]: b["model_options"]=dict(reasoning=dict(enabled=True,effort=c["effort"]) if c["effort"]!="none" else dict(enabled=False))
        run=me["run"]=json.load(P.api("/v1/runs",b))["run_id"]
        if me.get("stop"): P.api(f"/v1/runs/{run}/stop",{}).read()
        with P.api(f"/v1/runs/{run}/events",timeout=900) as f:
            for line in f:
                if not line.startswith(b"data:"): continue
                try: e=json.loads(line[5:])
                except ValueError: continue
                k=e.get("event","")
                if e.get("tool")=="open_tools": continue   # housekeeping, not work
                if k=="tool.started":
                    p=e.get("preview") or ""; n=P.fname(p) if e["tool"] in P.FILES else P.clean(p)[:90]; tools[e.get("tool_call_id")]=(e["tool"],n)
                    with L: c.update(steps=c["steps"]+1,now=P.say(e["tool"],0,n)); show(False)
                elif k=="tool.completed":
                    t,n=tools.pop(e.get("tool_call_id"),("","")); bad=bool(e.get("error"))
                    with L:
                        x=P.say(t,1,n); note(c,(T("denied") if me.pop("no",0) else T("bad")+": "+P.say(t,0,n)) if bad else x[:1].upper()+x[1:],bad,t)
                        if not bad and t in("write_file","patch") and n and n not in c["files"]: c["files"].append(n)
                        c.update(now=T("n_think"),total=used(c)); show()
                elif k=="approval.request":
                    cmd,why=str(e.get("command") or ""),str(e.get("description") or "").strip(); pid,gen=e.get("request_id") or e.get("prompt_id"),e.get("execution_generation")
                    try:
                        for q in json.load(P.api(f"/v1/runs/{run}")).get("pending_controls") or []: pid,gen=q.get("prompt_id") or q.get("request_id") or pid,q.get("execution_generation",gen)
                    except Exception: pass
                    me["ask"]=(pid,gen)
                    with L: c.update(state="ask",ask=dict(what=P.clean(cmd)[:2000],why=P.T.get("w_"+why.lower(),P.clean(why))),now=T("n_ask")); show()
                elif k=="approval.responded":
                    with L: c.update(state="run",ask=None,now=T("n_go")); show()
                elif k in("run.completed","run.failed","run.cancelled","run.interrupted"): out,how,err=P.bare(e.get("output")),k[4:],str(e.get("error") or ""); break
            else: j=json.load(P.api(f"/v1/runs/{run}")); out,how,err=P.bare(j.get("output")),j.get("status","failed"),str(j.get("error") or "")
        sid=json.load(P.api(f"/v1/runs/{run}")).get("session_id")
        if sid and sid not in c["sids"]: c["sids"].append(sid)
    except Exception as x:
        print("card error:",P.clean(repr(x)),flush=True); err=err or T("e_link")
        if me.get("run"):
            try: P.api(f"/v1/runs/{me['run']}/stop",{}).read()
            except Exception: pass
    with L:
        st={"completed":"done","cancelled":"stop"}.get(how,"stop" if me.get("stop") else "bad")
        if out: c["result"]=P.clean(out)[:8000]; c["files"]+=P.born(out,c["start"],c["files"])
        c.update(state=st,ask=None,end=time.time(),total=used(c),now={"done":"","stop":T("e_cancel")}.get(st,T("e_fail")+(" "+P.clean(err)[:300] if err else "")))
        if st=="done" and P.proof.aim(c): c.update(state="check",now=T("p_checking")); me.pop("run",None); show()
        else: live.pop(c["id"],None); show()
    if c["state"]=="check": P.proof.check(c,me)
    if c.get("plan"): P.plan.moved(c["plan"])
def step():
    """Start what can start: choose people first, then fill the free places. One card at a time per member."""
    with L:
        if B["paused"] or P.S.get("_cfg") or not setup.load().get("done") or not P.child or P.child.poll() is not None: return
        todo=[c for c in B["cards"] if c["state"]=="todo" and c["id"] not in live and P.plan.may(c)]
        c=next((c for c in todo if unsure(c)),None)
        if c and not any(x.get("pick") for x in live.values()): live[c["id"]]=dict(pick=True); show(False); threading.Thread(target=choose,args=(c,),daemon=True).start()
        kept=0   # places kept for cards higher up that are still getting a member
        for c in todo:
            if not P.plan.may(c): continue
            on=[card(i) for i,x in live.items() if not x.get("pick")]
            if len(on)+kept>=B["slots"]: return
            a=next((a for a in crew() if a["id"]==c["who"]),None)
            if c["who"] and not a: c["who"]=""; continue
            if unsure(c) and not waits(c): kept+=1
            if c.get("gate") and "reply" not in c and not waits(c):   # the user says first what is wanted; nobody works and nothing is used meanwhile
                c.update(state="ask",ask=dict(what=c["gate"],why="",gate=True),now=c["gate"]); note(c,c["gate"]); show(); P.ring.send("ask",c["title"]); continue
            if unsure(c) or waits(c) or any(x and x["who"]==a["id"] for x in on): continue
            live[c["id"]]={}; c.update(state="run",start=time.time(),end=0,steps=0,now=P.tr("n_start")); show(); threading.Thread(target=work,args=(c,a),daemon=True).start()
def loop():
    while True:
        try: step()
        except Exception as x: print("board:",P.clean(repr(x)),flush=True)
        time.sleep(.5)

def find(who):
    """A member by id or name; empty when nobody matches, so one is chosen."""
    w=one(who,60).lower(); return next((a["id"] for a in crew() if w and w in(a["id"],a["name"].lower())),"")
def make(t,made,lead_):
    """One new card. made: the cards of the same list, for the numbers in "after"."""
    body=str(t.get("details") or "").strip()[:8000]; title=one(t.get("title"),90) or chats.title(body,60); af=t.get("after") if isinstance(t.get("after"),list) else [t["after"]] if t.get("after") else []
    af=[made[i-1]["id"] for i in dict.fromkeys(i for i in af if isinstance(i,int)) if 0<i<=len(made)] if lead_ else [i for i in af if card(i)]
    i=secrets.token_hex(5); return dict(id=i,title=P.clean(title),task=body,check=str(t.get("goal") or t.get("check") or "").strip()[:1500],fix=[],tries=0,checked="",seen="",back="",max=P.plan.TRIES,gate=str(t.get("ask_user") or "").strip()[:600],writes=[],body=(title+"\n\n"+body if t.get("title") and body else body or title),who=find(t.get("who")),why="",level=t["difficulty"] if t.get("difficulty") in LEVELS else "",after=af,by="lead" if lead_ else "you",state="todo",t=time.time(),start=0,end=0,steps=0,now="",ask=None,log=[],files=[],result="",total=0,sids=["card_"+i],tools=[x for x in t["tools"] if x in("web","commands","pictures")] if isinstance(t.get("tools"),list) else None)
def add(d):
    ts=d.get("tasks") if isinstance(d.get("tasks"),list) else [dict(details=d.get("text"),goal=d.get("goal"),who=d.get("who"),after=d.get("after"))]; lead_=d.get("by")=="lead"; made=[]
    ts=[t for t in ts[:10] if isinstance(t,dict)]
    if not ts or not all(str(t.get("title") or t.get("details") or "").strip() for t in ts): return P.tr("x_text")
    with L:
        if len(B["cards"])+len(ts)>MAX: return P.tr("x_b_full")
        for t in ts:
            made.append(make(t,made,lead_))
        B["cards"]+=made; show()
    return dict(cards=[dict(n=n,title=c["title"],who=next((a["name"] for a in crew() if a["id"]==c["who"]),"will be chosen")) for n,c in enumerate(made,1)])
def ais(fresh=False):
    """AIs that a member can use: only companies the user has already connected."""
    k=setup.load(); f=gateway.HOME/".env"; env=f.read_text(encoding="utf-8") if f.exists() else ""; mine={v[1] for v in setup.KEYS.values() if v[2]+"=" in env}|{k.get("provider")}|({"openai-codex"} if k.get("chatgpt") else set())
    return [dict(id=p["slug"],name=p.get("name") or p["slug"],models=[m if isinstance(m,str) else m.get("id") for m in p.get("models") or []][:300]) for p in json.load(P.api("/api/model/options"+("?refresh=1" if fresh else ""),timeout=90))["providers"] if p.get("slug") in mine and p.get("models")]+[{k:g[k] for k in("id","name","models")} for g in setup.GUESTS()]
def held(c): return (P.plan.get(c.get("plan")) or {}).get("state") not in(None,"done")
def remove(cs):
    for c in cs:
        if not erase(c["sids"]): return P.tr("x_del")
        with L: B["cards"].remove(c); B["plans"]=[p for p in B.get("plans",[]) if p["id"]!=c.get("plan") or P.plan.cards(p)]; chats.SCRUB.touch(); show()
    if not busy() and P.S["state"] not in("working","ask","stopping"): chats.scrub()
    return ""
def act(p,d):
    if p=="/board/add": return add(d)
    if p=="/board/pause":
        with L: B["paused"]=not B["paused"]; show()
        return ""
    if p=="/board/slots":
        if d.get("n") not in SLOTS: return P.tr("x_ref")
        with L: B["slots"]=d["n"]; show()
        return ""
    if p=="/board/clear": return remove([c for c in B["cards"] if c["state"]=="done" and not held(c)])
    if p=="/board/agent":
        n,j,ai=one(d.get("name"),24),one(d.get("job"),300),one(d.get("ai"),200)
        if not n or not j: return P.tr("x_b_agent")
        if ai and ai!="lead" and not re.fullmatch(r"[^|\s]+\|\S+",ai): return P.tr("x_ref")
        with L:
            a=next((a for a in B["agents"] if a["id"]==d.get("id")),None)
            if any(x["name"].lower()==n.lower() and (not a or x["id"]!=a["id"]) for x in crew()): return P.tr("x_b_name")
            if not a:
                if len(B["agents"])>=12: return P.tr("x_b_full")
                a=dict(id="a"+secrets.token_hex(3)); B["agents"].append(a)
            old=person(a); a.update(ai=ai,**({} if (n,j)==(old["name"],old["job"]) else dict(name=n,job=j))); show()
        return ""
    if p=="/board/memory": return learn(d)
    if p=="/board/memory/delete":
        with L:
            a=next((a for a in B["agents"] if a["id"]==d.get("id")),None)
            if not a: return P.tr("x_b_gone")
            a["memory"]=[m for m in a.get("memory") or [] if m["id"]!=d.get("note")]; show()
        return ""
    if p=="/board/agent/delete":
        with L:
            if any(c["who"]==d.get("id") and c["state"] in("run","ask","check") for c in B["cards"]): return P.tr("x_b_busy")
            if len(B["agents"])<2: return P.tr("x_b_last")
            B["agents"]=[a for a in B["agents"] if a["id"]!=d.get("id")]
            for c in B["cards"]:
                if c["who"]==d.get("id") and c["state"]!="done": c.update(who="",why="")
            show()
        return ""
    if p=="/board/move" and d.get("title"):   # from the lead, by title
        w=one(d["title"],90).lower(); todo=[c for c in B["cards"] if c["state"]=="todo"]; c=next((c for c in todo if c["title"].lower()==w),None) or next((c for c in todo if w in c["title"].lower()),None)
        if not c: return P.tr("x_b_gone")
        if d.get("who"):
            if not find(d["who"]): return P.tr("x_b_gone")
            with L: c.update(who=find(d["who"]),why="")
        d=dict(id=c["id"],before=next((x["id"] for x in todo if x is not c),None) if d.get("place")=="first" else None if d.get("place")=="last" else c["id"])
    c=card(d.get("id")); me=live.get(d.get("id"))
    if not c: return P.tr("x_b_gone")
    if p=="/board/answer":
        if c["state"]=="ask" and (c.get("ask") or {}).get("gate"):
            t=str(d.get("text") or "").strip()[:4000]
            if not P.plan.may(c): return P.tr("x_ref")
            with L: c.update(state="todo",ask=None,now="",reply=t); note(c,P.tr("you_said")+P.clean(t or "-")); show()
            return ""
        if c["state"]!="ask" or not me or not me.get("ask"): return P.tr("x_done")
        yes=d.get("yes") is True; pid,gen=me["ask"]; me["no"]=not yes; b={"choice":"once" if yes else "deny"}
        if pid: b["request_id"]=pid
        if gen is not None: b["execution_generation"]=gen
        P.api(f"/v1/runs/{me['run']}/approval",b).read()
        with L: note(c,P.tr("ans_yes") if yes else P.tr("ans_no")); c.update(state="run",ask=None,now=P.tr("n_go")); show()
        return ""
    if p=="/board/stop":
        if not me or me.get("pick"): return P.tr("x_idle")
        me["stop"]=True
        with L: c.update(now=P.tr("n_stop")); show()
        if me.get("run"): P.api(f"/v1/runs/{me['run']}/stop",{}).read()
        return ""
    if p=="/board/move":   # the order of the waiting cards is the order in which they start
        with L:
            to=card(d.get("before")) if d.get("before") else None
            if c["state"]!="todo" or (d.get("before") and (not to or to["state"]!="todo")): return P.tr("x_b_busy")
            if to is not c:
                B["cards"].remove(c); last=max((n for n,x in enumerate(B["cards"]) if x["state"]=="todo"),default=len(B["cards"])-1); B["cards"].insert(B["cards"].index(to) if to else last+1,c)
            show()
        return ""
    if me and not (me.get("pick") and p=="/board/who"): return P.tr("x_b_busy")
    if p=="/board/who":
        with L: c.update(who=find(d.get("who")),why=""); show()
        return ""
    if p=="/board/accept": return P.proof.accept(c)
    if p=="/board/recheck": return P.proof.again(c)
    if p=="/board/again":
        g=str(d.get("goal") or "").strip()[:1500]; t=str(d.get("text") or "").strip()[:4000]
        if c["state"]=="todo" or held(c) and P.plan.get(c["plan"])["state"] not in P.plan.ON: return P.tr("x_ref")
        with L:
            if t and c.get("level") in LEVELS[:2]: c["level"]=LEVELS[LEVELS.index(c["level"])+1]   # not good enough: a stronger model tries
            if t: note(c,P.tr("you_said")+P.clean(t)); c["said"]=P.clean(one(t,300))
            if g and g!=c.get("check"): c["check"]=g; note(c,P.tr("p_goal",P.clean(g)))
            c.update(tries=0,checked="",saved="",report="",round=0,end=0); again=t or "This card was not finished. Look at what is already there, then finish it."
            if c.get("back") and t and c["result"]: P.proof.redo(c,"The user looked at the review and wants this: "+again); c["round"]=0   # in a loop the reviewed work is done again, not only the review
            else: c.update(state="todo",now="",again=again)
            show()
        if c.get("plan"): P.plan.moved(c["plan"])
        return ""
    if p=="/board/delete": return P.tr("x_b_busy") if held(c) else remove([c])
    return P.tr("x_ref")
