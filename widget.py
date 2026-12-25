"""Small things of the user's own on the desk and on the phone: clock, notes, to-dos, days to go, limits, board, quick tasks, links. Kept on this computer only; no AI reads them and none costs anything."""
import datetime, json, re, secrets, threading, urllib.parse
import gateway
P=None; F=gateway.HOME/"widgets.json"; L=threading.RLock(); D=dict(items=[],mine=[],rev=0); old=[]   # old: arrangements to go back to
KINDS=("clock","note","todo","days","quota","board","ask","link"); AT=("top","left","right","bottom"); MOST=40
def load(desk):
    global P
    P=desk
    try: d=json.loads(F.read_text(encoding="utf-8")); D.update(items=tidy(d.get("items")),mine=[dict(id=str(m["id"]),name=str(m["name"])[:40],items=tidy(m["items"])) for m in d.get("mine",[])][:12],rev=int(d.get("rev") or 0))
    except (OSError,ValueError,KeyError,TypeError,AttributeError): pass
def save(): F.parent.mkdir(parents=True,exist_ok=True); t=F.with_suffix(".tmp"); t.write_text(json.dumps(D,ensure_ascii=False,indent=1),encoding="utf-8"); t.replace(F)
def line(v,n=80): return " ".join(str(v or "").replace("\x00","").split())[:n]
def web(u):
    """Only real web addresses; example.com becomes https://example.com."""
    u=line(u,500).replace(" ",""); u=u if re.match(r"(?i)https?://",u) else "https://"+u if re.match(r"[\w-]+(\.[\w-]+)+([/:?#]|$)",u) else ""
    try: return u if urllib.parse.urlsplit(u).hostname else ""
    except ValueError: return ""
def one(w):
    """What is kept of one widget, or None."""
    if not isinstance(w,dict) or w.get("k") not in KINDS: return None
    k=w["k"]; o=dict(id=w["id"] if re.fullmatch(r"[0-9a-f]{8}",str(w.get("id"))) else secrets.token_hex(4),k=k,at=w.get("at") if w.get("at") in AT else "right",on=w.get("on") if w.get("on") in("desk","phone") else "",c=w["c"] if type(w.get("c")) is int and 0<=w["c"]<6 else 0,big=w.get("big") is True,t=line(w.get("t"),60)); rows=w.get("rows") if isinstance(w.get("rows"),list) else []
    if k in("note","ask"): o["x"]=str(w.get("x") or "").replace("\r\n","\n").replace("\x00","")[:4000]
    if k=="todo": o["rows"]=[dict(t=line(r.get("t"),200),d=r.get("d") is True) for r in rows if isinstance(r,dict) and line(r.get("t"))][:60]
    if k=="link": o["rows"]=[dict(t=line(r.get("t"),60) or urllib.parse.urlsplit(u).hostname,u=u) for r in rows if isinstance(r,dict) and (u:=web(r.get("u")))][:24]
    if k=="clock": o["z"]=w["z"] if re.fullmatch(r"[A-Za-z_]+(/[A-Za-z_+-]+){1,2}",str(w.get("z") or "")) else ""
    if k=="days":
        try: o["day"]=datetime.date.fromisoformat(str(w.get("day"))[:10]).isoformat()
        except ValueError: o["day"]=(datetime.date.today()+datetime.timedelta(30)).isoformat()
    return o
def tidy(ws):
    out=[]; ids=set()
    for w in ws if isinstance(ws,list) else []:
        o=one(w)
        if o and len(out)<MOST: o["id"]=secrets.token_hex(4) if o["id"] in ids else o["id"]; ids.add(o["id"]); out.append(o)
    return out
def sets():
    """Ready-made arrangements; everything in them can be changed afterwards."""
    T=lambda k:P.T[k]; W=lambda k,at,c=0,**o:dict(k=k,at=at,c=c,**o); day=lambda n:(datetime.date.today()+datetime.timedelta(n)).isoformat(); todo=lambda t,k:W("todo","right",t=T(t),rows=[dict(t=x) for x in T(k).split("|")]); say=lambda k,c:W("ask","top",c,t=T(k),x=T(k+"_x"))
    all_=dict(simple=[W("clock","right",big=True),W("quota","right",4)],
      make=[say("wx_idea",1),say("wx_title",1),W("link","top",4,t=T("wx_post"),rows=[dict(t="YouTube",u="https://studio.youtube.com"),dict(t="TikTok",u="https://www.tiktok.com/upload")]),todo("wx_today","wx_make"),W("days","right",3,t=T("wx_next"),day=day(7))],
      shop=[todo("wx_today","wx_shop"),W("note","right",1,t=T("wx_mind")),say("wx_reply",2),say("wx_news",2),W("board","top",4)],
      study=[W("days","right",3,t=T("wx_exam"),day=day(30),big=True),todo("wx_today","wx_study"),say("wx_quiz",1),say("wx_plain",1)],
      home=[W("clock","top"),W("note","right",1,t=T("wx_buy"),x=T("wx_buy_x")),todo("wx_home_t","wx_home"),W("days","right",3,t=T("wx_birth"),day=day(45)),say("wx_eat",2)])
    return [dict(name=T("wp_"+k),items=tidy(x)) for k,x in all_.items()]
def now(): return json.loads(json.dumps(D["items"]))
def arrange(items):   # from the lead
    with L: D["items"]=tidy(items); return done()
def back():
    with L: return bool(old) and arrange(old.pop())
def view(): return dict(items=D["items"],mine=D["mine"],rev=D["rev"])
def done(): D["rev"]+=1; save(); P.push("widgets",view()); return dict(view())
def act(p,d):
    with L:
        if p=="/widget/save":   # the whole arrangement; the phone and the computer must not undo each other
            if d.get("rev")!=D["rev"]: P.push("widgets",view()); return P.tr("wg_old")
            if not isinstance(d.get("items"),list): return P.tr("x_ref")
            old.append(now()); del old[:-20]; return arrange(d["items"])
        if p=="/widget/keep":
            n=line(d.get("name"),40)
            if not n or not D["items"]: return P.tr("wg_need")
            D["mine"]=[m for m in D["mine"] if m["name"]!=n][:11]; D["mine"].insert(0,dict(id=secrets.token_hex(4),name=n,items=json.loads(json.dumps(D["items"])))); return done()
        if p=="/widget/forget": D["mine"]=[m for m in D["mine"] if m["id"]!=d.get("id")]; return done()
        w=next((w for w in D["items"] if w["id"]==d.get("id")),None)
        if p=="/widget/tick" and w and w["k"]=="todo":   # small changes while using it, from any device
            r=next((r for r in w["rows"] if r["t"]==d.get("t")),None)
            if r: r["d"]=d.get("on") is True
            return done()
        if p=="/widget/more" and w and w["k"]=="todo" and line(d.get("t")):
            if len(w["rows"])<60: w["rows"].append(dict(t=line(d["t"],200),d=False))
            return done()
        if p=="/widget/note" and w and w["k"]=="note": w["x"]=one(dict(w,x=d.get("x")))["x"]; return done()
    return P.tr("x_ref")
