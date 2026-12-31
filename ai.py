"""The connected AIs: how much is left, how much was used here, who uses which, and adding or removing one."""
import json, re, subprocess, threading, time
import board, chats, gateway, setup
P=None; PLAN="https://chatgpt.com/codex/settings/usage"
def names(): return {"chatgpt":"ChatGPT",**{k:v[0] for k,v in list(setup.KEYS.items())},**{g["id"]:g["name"] for g in setup.GUESTS()}}
def page(i): return PLAN if i=="chatgpt" else setup.KEYS[i][3] if i in setup.KEYS else (setup.guest(i) or {}).get("page","")
def left(i): return g.get("left") if (g:=setup.guest(i)) else now["left"].get(i)
now=dict(t=0,left={},busy=False); L=threading.Lock()
def which(prov): return next((k for k in names() if setup.target(k)==prov),"")
def mine():
    """Connected companies, the lead's first."""
    k=setup.load(); f=gateway.HOME/".env"; env=f.read_text(encoding="utf-8") if f.exists() else ""; a=[i for i,v in setup.KEYS.items() if re.search(rf"^{v[2]}=\S",env,re.M)]
    if k.get("which")=="chatgpt" or k.get("chatgpt"): a.insert(0,"chatgpt")
    return sorted(a+[g["id"] for g in setup.GUESTS()],key=lambda i:i!=k.get("which"))
def look(provs):
    r=subprocess.run([gateway.python(),"-X","utf8",str(gateway.R/"limits.py"),*provs],env=gateway.env(),stdin=subprocess.DEVNULL,capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=60,creationflags=gateway.HIDE); return json.loads(r.stdout.strip().splitlines()[-1])
def refresh(age=600):
    """Ask the companies again when the last answer is older than this many seconds."""
    with L:
        if now["busy"] or time.time()-now["t"]<age or not setup.load().get("done"): return
        now["busy"]=True
    def job():
        try:
            ids=[i for i in mine() if not setup.guest(i)]; got=look([setup.target(i) for i in ids]) if ids else {}; now.update(left={i:dict(got[p],t=time.time()) if got.get(p) else None for i in ids for p in[setup.target(i)]})
        except Exception as x: print("limits:",type(x).__name__,flush=True)
        now.update(t=time.time(),busy=False); P.push("left",brief())
    threading.Thread(target=job,daemon=True).start()
have=dict(t=0,list=[],about={})
def models(fresh=False):
    """What the connected accounts offer right now; asked again after ten minutes."""
    if fresh or not have["list"] or time.time()-have["t"]>600:
        l=board.ais(fresh)
        try: r=subprocess.run([gateway.python(),"-X","utf8",str(gateway.R/"limits.py"),"about"],input=json.dumps({x["id"]:x["models"] for x in l if not setup.guest(x["id"])}),env=gateway.env(),capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=60,creationflags=gateway.HIDE); have["about"]=json.loads(r.stdout.strip().splitlines()[-1])
        except Exception as x: print("model facts:",type(x).__name__,flush=True)
        for g in setup.GUESTS(): have["about"].update({g["id"]+"|"+m:dict(steps=g.get("steps"),sees=g.get("sees"),price=(g.get("price") or {}).get(m),date="") for m in g["models"]})
        for x in l: x["steps"]={m:steps(x["id"]+"|"+m) for m in x["models"]}
        have.update(list=l,t=time.time()); write()
    return have["list"]
# Light, middle and strong: first by the family names the companies use, then by price. DEAR (dollars per million tokens, mostly input) is never chosen by itself.
KIND=dict(easy=(r"luna|nano|haiku|lite",r"mini(?!max)|flash|turbo|instant"),normal=(r"terra|sonnet|plus",r"flash|chat|turbo"),hard=(r"\bsol\b|opus|-max\b",r"\bpro\b|reasoner"))
EFFORT=dict(easy="low",normal="medium",hard="high"); DEAR=10
def best(p,ms,me=""):
    """{level: model} out of one company's list. me: the lead's model, whose maker is kept when a shop sells many makers' models."""
    if "/" in me: ms=[m for m in ms if m.split("/")[0]==me.split("/")[0]]
    fact=lambda m:have["about"].get(p+"|"+m) or {}; cost=lambda m:fact(m).get("price"); v=lambda m:[int(x) for x in re.findall(r"(?<!\d)\d{1,2}(?!\d)",m)[:2]]
    ok=[m for m in ms if not re.search(r"\d+k\b|preview|free|image|audio|embed|vision|live|tts|non-reasoning|multi-agent|speed|\d{3}b\b",m,re.I) and (cost(m) or 0)<=DEAR]
    new=max((fact(m).get("date","")[:4] for m in ok),default=""); ok=[m for m in ok if not new or fact(m).get("date","9")[:4]>=str(int(new)-1)] if new else ok
    age=lambda m:(fact(m).get("date") or "0",v(m),-len(m)); out={}
    for k,ps in KIND.items(): out[k]=next((max(f,key=age) for x in ps if (f:=[m for m in ok if re.search(x,m,re.I)])),"")
    priced=sorted((m for m in ok if cost(m)),key=lambda m:(cost(m),))
    if priced:
        same=lambda c:max((m for m in priced if cost(m)==c),key=age)
        if not out["hard"]: out["hard"]=same(cost(priced[-1]))
        if not out["easy"]: out["easy"]=same(cost(priced[0]))
        if not out["normal"]: out["normal"]=same(cost(priced[len(priced)//2]))
    low,mid,top=(cost(out[k]) if out[k] else None for k in KIND)
    if low and mid and low>mid: out["easy"]=out["normal"]
    if top and mid and top<mid: out["hard"]=out["normal"]
    return out
def levels():
    """The AI for easy, normal and hard work: the user's choice, or a fitting model of the lead's own account."""
    k=setup.load(); own=k.get("levels") or {}; p=k.get("provider") or ""; b=best(p,next((x["models"] for x in have["list"] if x["id"]==p),[]),k.get("model") or ""); return {n:x for n in KIND if (x:=own.get(n) or (p+"|"+b[n] if b.get(n) else ""))}
STEPS=("none","minimal","low","medium","high","xhigh","max")
def steps(use): return (have["about"].get(use) or {}).get("steps")
def fit(use,want):
    """The wanted thinking level, or the nearest weaker one this model has. Nothing for a model that cannot think."""
    s=steps(use)
    if s is None or want in s: return want
    on=[x for x in s if x!="none"]; low=[x for x in on if STEPS.index(x)<STEPS.index(want)]; return "" if not s else low[-1] if low else on[0] if on else "none"
def effort(level,use="",own=""):
    """How long to think: the member's own choice, or the one for this difficulty."""
    return fit(use or lead(),own or (setup.load().get("effort") or {}).get(level) or EFFORT[level if level in EFFORT else "normal"])
def lead(): k=setup.load(); return f"{k.get('provider')}|{k.get('model')}"
def write():
    """For the plugin, so that teammates in a chat follow the same choices."""
    eyes(); no=lambda u:"" if setup.guest(u.split("|")[0]) else u; f=chats.METER/"crew-ai.json"; f.parent.mkdir(parents=True,exist_ok=True); f.write_text(json.dumps({n:{k:[u,effort(k,u,e)] for k in KIND for u in [no("" if ai=="lead" else ai or levels().get(k,""))]} for n,ai,e in [("","",""),*((a["name"],a["ai"],a["effort"]) for a in board.crew())]},ensure_ascii=False),encoding="utf-8")
def eyes():
    """Somebody who can see, for models that cannot: only when an AI in use is known to be blind and another connected one is not."""
    sees=lambda u:(have["about"].get(u) or {}).get("sees"); use={lead(),*levels().values(),*(a["ai"] for a in board.crew() if a["ai"] and a["ai"]!="lead")}; pick=""
    if not have["list"]: return
    if any(sees(u) is False for u in use):
        for x in sorted((x for x in have["list"] if not x["id"].startswith("kimi-coding") and not setup.guest(x["id"])),key=lambda x:x["id"]!=setup.load().get("provider")):
            ok=[m for m in x["models"] if sees(x["id"]+"|"+m)]; m=best(x["id"],ok) if ok else {}; m=m.get("normal") or m.get("easy") or m.get("hard")
            if m: pick=x["id"]+"|"+m; break
    setup.eyes(pick)
def warm():
    try: models(True); board.show(False)
    except Exception as x: print("models:",type(x).__name__,flush=True)
def brief():
    """For the button on the main page: the lead's AI and its tightest limit."""
    i=setup.load().get("which") or ""; d=left(i) or {}; w=max(d.get("windows") or [],key=lambda w:w["used"],default=None)
    return dict(id=i,name=names().get(i,""),ai=lead(),effort=setup.load().get('lead_effort') or '',window=w,**{k:d[k] for k in("left","cur") if k in d})
def spent():
    """Tokens used through this desk, per company: today and the last 7 days."""
    try: d=json.loads((chats.METER/"spent.json").read_text(encoding="utf-8"))
    except (OSError,ValueError): d={}
    days=[time.strftime("%Y-%m-%d",time.localtime(time.time()-86400*n)) for n in range(7)]; return lambda p:[sum(d.get(x,{}).get(p,0) for x in days[:n]) for n in(1,7)]
def by_model(p):
    """Tokens of the last 7 days for each model of one company: [name, today, week], the busiest first."""
    try: d=json.loads((chats.METER/"spent.json").read_text(encoding="utf-8"))
    except (OSError,ValueError): d={}
    days=[time.strftime("%Y-%m-%d",time.localtime(time.time()-86400*n)) for n in range(7)]; ks={k for x in days for k in d.get(x,{}) if k.startswith(p+"|")}
    return sorted(([k.split("|",1)[1],*(sum(d.get(x,{}).get(k,0) for x in days[:n]) for n in(1,7))] for k in ks),key=lambda r:-r[2])
def small():
    """The same page on a phone: only to look at. No addresses, no names of accounts, nothing that changes a login."""
    v=view(); w=lambda x:dict({k:x[k] for k in("plan","windows","left","cur") if k in x}); o=[]
    for a in v["ais"]:
        x=a["left"]; o.append(dict(id=a["id"],name=a["name"],today=a["today"],week=a["week"],models=a["models"],who=a["who"],left=dict(w(x),seats=[dict(w(s),label=s.get("label","")) for s in x.get("seats") or []]) if x else None))
    return dict(time=v["time"],busy=v["busy"],ais=o)
def seats(): return (now["left"].get("chatgpt") or {}).get("seats") or []
def number(s): m=re.fullmatch(r"account-(\d+)",s.get("label") or ""); return int(m[1]) if m else 1   # the same number as on the page
def used_now(): return next((s["id"] for s in seats() if s["windows"] and all(w["used"]<100 for w in s["windows"])),(seats() or [dict(id="")])[0]["id"])
def seat(d):
    """One ChatGPT account more, less, or in front. The engine keeps the sign-ins and goes on to the next one when one is used up."""
    do,i=d.get("do"),str(d.get("seat") or ""); lg=setup.login
    if "chatgpt" not in mine(): return P.tr("x_ref")
    if do=="stop": setup.cancel(); return ""
    if do=="add":
        if lg["state"]=="wait": return P.tr("x_busy")
        n=max([len(seats()) or 1,*(int(m[1]) for s in seats() if (m:=re.fullmatch(r"account-(\d+)",s["label"])))])+1; setup.begin("seat",f"account-{n}"); return ""
    if i not in [s["id"] for s in seats()] or do not in("first","drop") or do=="drop" and len(seats())<2: return P.tr("x_ref")
    if P.S["state"] in("working","ask","stopping") or board.busy(): return P.tr("x_busy")
    r=subprocess.run(gateway.hermes("auth",*(("remove","openai-codex",i) if do=="drop" else ("priority","openai-codex",i,"0"))),env=gateway.env(),stdin=subprocess.DEVNULL,capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=60,creationflags=gateway.HIDE)
    if r.returncode: return P.tr("x_conn")
    a=seats(); b=[s for s in a if s["id"]!=i]; now["left"]["chatgpt"]["seats"]=b if do=="drop" else [next(s for s in a if s["id"]==i),*b]
    if do=="first":   # conversations that are open keep the old account until the engine starts anew
        P.S["_cfg"]=True
        try: P.restart()
        finally: P.S["_cfg"]=False
    refresh(0); return ""
def view():
    if setup.login.get("kind")=="seat" and setup.login["state"]=="ok": setup.login.update(state="",kind=""); refresh(0)
    k=setup.load(); s=spent(); crew=board.crew(); ids=mine(); lead=setup.card()["name"]
    return dict(time=time.time(),busy=now["busy"],login=dict(state=setup.login["state"],url=setup.login["url"]) if setup.login.get("kind")=="seat" else None,lead=dict(name=lead,effort=k.get("lead_effort") or "",ai=f"{k.get('provider')}|{k.get('model')}"),crew=crew,levels=levels(),own=k.get("levels") or {},effort=k.get("effort") or {},effort0={n:fit(levels().get(n) or f"{k.get('provider')}|{k.get('model')}",e) or "none" for n,e in EFFORT.items()},ais=[dict(id=i,name=names()[i],prov=(p:=setup.target(i)),left=left(i),today=s(p)[0],week=s(p)[1],models=by_model(p),page=page(i),who=[lead]*(k.get("which")==i)+[a["name"] for a in crew if a["ai"].split("|")[0]==p or not a["ai"] and k.get("which")==i],key=i in setup.KEYS) for i in ids],more=[dict(id=i,name=n) for i,n in names().items() if i not in ids and not i.startswith("own_")]+[dict(id="own",name=P.tr("own_t"))])
def act(p,d):
    if p=="/ai/refresh": import purse; refresh(20); purse.refresh(20); return ""
    if p=="/ai/seat": return seat(d)
    if p=="/ai/member":   # counts from the member's next job
        v=str(d.get("ai") or "")
        with board.L:
            a=next((a for a in board.B["agents"] if a["id"]==d.get("id")),None)
            if not a or v and v!="lead" and (not re.fullmatch(r"[^|\s]+\|\S+",v) or which(v.split("|")[0]) not in mine()): return P.tr("x_ref")
            if "effort" in d:
                if d["effort"] not in("",*STEPS): return P.tr("x_ref")
                a["effort"]=d["effort"]
            if "ai" in d: a["ai"]=v
            board.show()
        return ""
    if p=="/ai/level":
        v=str(d.get("ai") or "")
        if d.get("id") in KIND and "effort" in d:
            if d["effort"] not in("",*STEPS): return P.tr("x_ref")
            setup.save(effort={**(setup.load().get("effort") or {}),d["id"]:d["effort"]}); write(); return ""
        if d.get("id") not in KIND or v and (not re.fullmatch(r"[^|\s]+\|\S+",v) or which(v.split("|")[0]) not in mine()): return P.tr("x_ref")
        setup.save(levels={**(setup.load().get("levels") or {}),d["id"]:v}); write(); board.show(False); return ""
    if P.S["state"] in("working","ask","stopping") or board.busy() or P.S.get("_cfg"): return P.tr("x_busy")
    k=setup.load(); i=d.get("id")
    if p=="/ai/lead":
        e=d.get("effort")
        if e is not None and e not in("",*STEPS): return P.tr("x_ref")
        prov,_,m=str(d.get("ai") or lead()).partition("|"); w=which(prov)
        if w not in mine() or not re.fullmatch(r"\S{1,120}",m): return P.tr("x_ref")
        P.S["_cfg"]=True
        try:
            if e is not None: setup.save(lead_effort=e)
            if setup.guest(prov) and not setup.guest(k.get("provider")): setup.save(base=[k.get("provider"),k.get("model")])
            if setup.guest(prov): ok=True
            else: setup.config(prov,m); ok=P.restart()
            if not ok: setup.save(lead_effort=k.get("lead_effort") or ""); setup.config(k["provider"],k["model"]); P.restart(); return P.tr("x_conn")
            setup.save(which=w,provider=prov,model=m,**(dict(chatgpt=True) if k.get("which")=="chatgpt" else {})); write(); P.push("left",brief()); return ""
        finally: P.S["_cfg"]=False
    if p=="/ai/remove":
        if i not in setup.KEYS or i not in mine(): return P.tr("x_ref")
        if k.get("which")==i: return P.tr("ai_lead_has")
        prov=setup.KEYS[i][1]+"|"; setup.drop_key(i); now["left"].pop(i,None)
        with board.L:
            for a in board.B["agents"]:
                if str(a.get("ai") or "").startswith(prov): a["ai"]=""
            o=setup.load().get("levels") or {}; setup.save(levels={n:v for n,v in o.items() if not v.startswith(prov)}); have.update(t=0); board.show()
        P.S["_cfg"]=True
        try: setup.config(k["provider"],k["model"]); P.restart()
        finally: P.S["_cfg"]=False
        return ""
    return P.tr("x_ref")
