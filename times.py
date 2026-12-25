"""Jobs and reminders at a certain time. The user says it in one sentence and the lead enters it; the page /times shows them all. A reminder costs nothing. A job goes to the lead like a message, with a limit on what it may use, and it never pays, posts or sends anything.
This works only while the program runs. What was missed is said, not made up for in secret."""
import calendar, datetime as DT, json, re, secrets, threading, time
import chats, gateway, plan, ring
P=None; F=gateway.HOME/"times.json"; L=threading.RLock(); D=[]; STEP=2
EVERY=("once","day","workday","week","month"); DAYS=("mon","tue","wed","thu","fri","sat","sun"); LATE=900; MOST=40; USE=(50_000,300_000,2_000_000)   # tokens for one run: least, normal, most
def load(desk):
    global P
    P=desk
    try: D[:]=[j for j in json.loads(F.read_text(encoding="utf-8")) if isinstance(j,dict) and j.get("id") and j.get("every") in EVERY]
    except (OSError,ValueError): pass
    threading.Thread(target=loop,daemon=True).start()
def save(): F.parent.mkdir(parents=True,exist_ok=True); t=F.with_suffix(".tmp"); t.write_text(json.dumps(D,ensure_ascii=False,indent=1),encoding="utf-8"); t.replace(F); P.push("times",brief())
def get(i): return next((j for j in D if j["id"]==i),None)
def due(j,after):
    """The next time after a moment, by the clock on the wall, so that summer time does not move anything."""
    h,m=map(int,j["at"].split(":")); a=DT.datetime.fromtimestamp(after)
    for n in range(800):
        d=a.date()+DT.timedelta(days=n); e=j["every"]
        if e=="once" and d.isoformat()!=j["day"] or e=="workday" and d.weekday()>4 or e=="week" and d.weekday() not in j["day"] or e=="month" and d.day!=min(j["day"],calendar.monthrange(d.year,d.month)[1]): continue
        t=DT.datetime(d.year,d.month,d.day,h,m).timestamp()
        if t>after: return t
    return 0
def fit(d,j):
    """The fields of a tool call on top of j. A text says what is wrong."""
    j=dict(j); T=lambda k,n: P.clean(" ".join(str(d.get(k) or "").split())[:n])
    if "title" in d: j["title"]=T("title",60)
    if "text" in d: j["text"]=P.clean(str(d["text"] or "").strip()[:4000])
    if "kind" in d: j["kind"]=d["kind"]
    if "every" in d: j["every"]=d["every"]
    if "on" in d: j["on"]=d["on"] is True or str(d["on"]).lower() in("true","1","on","yes")
    if j["kind"] not in("remind","work"): return "kind: remind or work"
    if j["every"] not in EVERY: return "every: "+", ".join(EVERY)
    if "at" in d:
        m=re.fullmatch(r"(\d{1,2}):(\d\d)",str(d["at"])); 
        if not m or int(m[1])>23 or int(m[2])>59: return "at: HH:MM, 24 hours"
        j["at"]=f"{int(m[1]):02}:{m[2]}"
    if not j["at"]: return "at is missing"
    if "day" in d or "every" in d:
        v=d.get("day",j.get("day"))
        if j["every"]=="once":
            try: v=DT.date.fromisoformat(str(v)).isoformat()
            except ValueError: return "day: YYYY-MM-DD"
        elif j["every"]=="week":
            v=sorted({DAYS.index(x) if x in DAYS else x for x in (str(y).lower()[:3] if isinstance(y,str) else y for y in (v if isinstance(v,list) else [v]))},key=str)
            if not v or any(not isinstance(x,int) or not 0<=x<7 for x in v): return "day: a list of "+", ".join(DAYS)
        elif j["every"]=="month":
            if not str(v).isdigit() or not 0<int(v)<32: return "day: 1 to 31"
            v=int(v)
        else: v=""
        j["day"]=v
    if "most_tokens" in d:
        try: j["most"]=max(USE[0],min(USE[2],int(d["most_tokens"])))
        except (TypeError,ValueError): return "most_tokens: a number"
    if not j["title"] or not j["text"]: return "title and text are needed"
    n=due(j,time.time())
    if j["on"] and not n: return "This time is already over."
    j["next"]=n if j["on"] else 0; return j
def put(d,i=""):
    """New, or changed when i is given. A text says what is wrong."""
    with L:
        old=get(i)
        if i and not old: return "There is no such entry."
        if not old and len(D)>=MOST: return "There are 40 entries already."
        j=fit(d,old or dict(id=secrets.token_hex(4),title="",text="",kind="work",every="once",day="",at="",on=True,chat="",most=USE[1],last=0,was=""))
        if isinstance(j,str): return j
        if old: D[D.index(old)]=j
        else: D.append(j)
        save(); return j
def drop(i):
    with L: D[:]=[j for j in D if j["id"]!=i]; save()
def when(t): return time.strftime("%Y-%m-%d %H:%M",time.localtime(t)) if t else ""
def row(j): return dict(id=j["id"],title=j["title"],kind=j["kind"],text=j["text"][:300],every=j["every"],day=[DAYS[x] for x in j["day"]] if j["every"]=="week" else j["day"],at=j["at"],on=j["on"],next=when(j["next"]),last=when(j["last"]),last_result=j["was"])
def brief(): return dict(n=sum(j["on"] for j in D),jobs=[{k:j[k] for k in("id","title","text","kind","every","day","at","on","next","last","was","chat")} for j in sorted(D,key=lambda j:(not j["on"],j["next"] or 9e12))])
def room(j):
    if j["chat"] not in chats.idx: j["chat"]=chats.new(j["title"])
    chats.idx[j["chat"]]["t"]=time.time(); return j["chat"]
def run(j):
    """Its time has come."""
    c=room(j); j["last"]=time.time()
    if j["kind"]=="remind":
        j["was"]="done"; P.add("say","⏰ "+j["text"],c=c); P.push("note",dict(title=j["title"],text=j["text"][:300],chat=c)); ring.send("remind",j["title"],j["text"]); P.listed(); return
    s="chat_"+secrets.token_hex(8)   # every run begins afresh, so it does not cost more from day to day
    with chats.L: chats.idx[c]["sids"].append(s); chats.save()
    was=next((i["text"] for i in reversed(chats.items(c)) if i["kind"]=="say"),"")[:900]
    q=plan.Job(f"This is a job that the user planned for this time, {when(time.time())}. Maybe nobody is at the computer. Do it now, by yourself in this answer, and give the finished result; do not ask back when a sensible choice is possible. You cannot pay, post, send or use mouse and keyboard in such a job: prepare it and say what the user still has to press. Keep it as short as the job allows.\n\nThe job: {j['text']}"+(f"\n\nWhat you answered last time, so that you can say what is new:\n{was}" if was else ""))
    q.show="⏰ "+j["title"]; q.timed=j["id"]; j["was"]="wait"
    with P.L: P.waiting.append((c,q))
    P.listed(); P.wake.set(); P.state()
def closed(how):
    """The answer to a planned job is there."""
    i,base,cut=P.S.pop("_timed",("",0,False)); j=get(i)
    if not j: return
    with L: j["was"]="much" if cut else dict(completed="done",cancelled="stopped").get(how,"failed"); save()
    its=chats.items(j["chat"]) if j["chat"] in chats.idx else []; t=next((x["text"] for x in reversed(its) if x["kind"]=="say"),"")
    if cut: P.add("say",P.tr("ti_much"),c=j["chat"])
    P.push("note",dict(title=j["title"],text=t[:300],chat=j["chat"])); ring.send("done" if how=="completed" else "bad",j["title"],t)
def begun(job,c): i=getattr(job,"timed",""); P.S["_timed"]=(i,(chats.idx.get(c) or {}).get("total",0),False) if i else ("",0,False)
def on(): return bool((P.S.get("_timed") or ("",))[0]) and P.S["state"] in("working","ask")
def loop():
    while True:
        time.sleep(STEP)
        try:
            now=time.time(); miss=[]
            with L:
                for j in D:
                    if not j["on"] or not j["next"] or j["next"]>now: continue
                    late=now-j["next"]>LATE; j["next"]=due(j,now)
                    if not j["next"]: j["on"]=False
                    if late: j["was"]="missed"; miss.append(j)
                    else: run(j)
                    save()
            if miss: P.push("note",dict(title=P.tr("ti_missed"),text=", ".join(j["title"] for j in miss),page="/times")); ring.send("missed",P.tr("ti_missed"),", ".join(j["title"] for j in miss))
            if on():
                i,base,cut=P.S["_timed"]; j=get(i); c=P.S["chat"]
                if j and not cut and (chats.idx.get(c) or {}).get("total",0)-base>j["most"]: P.S["_timed"]=(i,base,True); P.act("/stop",{})
        except Exception as x: print("times:",P.clean(repr(x)),flush=True); P.better.fault("/times/loop",x)
def act(p,d):
    a=p[7:]; j=get(d.get("id"))
    if not j: return P.tr("x_done")
    if a=="use":
        r=put(dict(on=d.get("on") is True),j["id"]); return P.tr("ti_over") if isinstance(r,str) else ""
    if a=="now":
        with L: run(j); save()
        return ""
    if a=="drop": drop(j["id"]); return ""
    return P.tr("x_ref")
