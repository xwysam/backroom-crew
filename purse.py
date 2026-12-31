"""What is left with every connected service, and a line for every time one was used. Asking costs nothing: no AI is needed, only the service's own answer."""
import json, re, secrets, subprocess, threading, time
import creditask, gateway, hands, links, vault
F=gateway.HOME/"purse.json"; D=dict(s={},log=[]); L=threading.RLock(); P=None; now=dict(t=0,busy=False,more=None); KEEP=400; LATE=(6,45,240)   # some services book a minute or two later
READ=re.compile(r"^(get|list|search|find|read|check|show|estimate|recommend|wait|describe|resolve|inspect|open|view|fetch|look|browse|cancel|verify)(_|-|$)")
KNOWN={"fal.ai":("https://rest.fal.ai/billing/user_balance","","USD"),"fal.run":("https://rest.fal.ai/billing/user_balance","","USD"),"openrouter.ai":("https://openrouter.ai/api/v1/credits","","USD"),"api.elevenlabs.io":("https://api.elevenlabs.io/v1/user/subscription","",""),"api.stability.ai":("https://api.stability.ai/v1/user/balance","credits","")}
def load(desk):
    global P
    P=desk
    try: D.update({k:v for k,v in json.loads(F.read_text(encoding="utf-8")).items() if k in D and type(v) is type(D[k])})
    except (OSError,ValueError): pass
def save(): del D["log"][:-KEEP]; F.parent.mkdir(parents=True,exist_ok=True); t=F.with_suffix(".tmp"); t.write_text(json.dumps(D,ensure_ascii=False,indent=1),encoding="utf-8"); t.replace(F)
def row(i,name=""): r=D["s"].setdefault(i,dict(name=name or i,left=None,cur="",t=0,how={},reads=None)); r["name"]=name or r["name"]; return r
def there():
    """id -> name of everything connected right now."""
    o={i:links.app(i)[1] for i in links.D["on"] if links.app(i)}; o.update({"k:"+k["id"]:k["name"] for k in vault.K}); return o
def by_key(k):
    r=row("k:"+k["id"],k["name"]); how=r["how"]; hs=k["hosts"]; u,field,cur=(how.get("url"),how.get("field",""),how.get("cur","")) if how.get("url") else next((v for h,v in KNOWN.items() if any(x==h or x.endswith("."+h) for x in hs)),(None,"",""))
    if not u: return None
    code,_,b=vault.fetch(u,dict(k,hosts=[*hs,"rest.fal.ai"]) if "rest.fal.ai" in u else k,"GET",None,"",300_000,20)
    if code>=400: return None
    o=json.loads(b); x=creditask.number(o)
    if x is not None and not field: return dict(left=x,cur=cur)
    if "openrouter.ai/api/v1/credits" in u and not field: d=o["data"]; return dict(left=d["total_credits"]-d["total_usage"],cur="USD")
    if "elevenlabs" in u and not field: return dict(left=o["character_limit"]-o["character_count"],cur="")
    f=creditask.find(o,field); return f and dict(left=f["left"],cur=cur or f["cur"])
def by_login(ids):
    r=subprocess.run([gateway.python(),"-X","utf8",str(gateway.R/"creditask.py")],input=json.dumps({i:row(i)["how"] for i in ids}),env=gateway.env(),capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=100,creationflags=gateway.HIDE)
    return json.loads(r.stdout.strip().splitlines()[-1])
def by_own():
    try: return P.own.left() if P.own and hasattr(P.own,"left") else []
    except Exception as x: print("own left:",type(x).__name__,flush=True); return []
def got(i,name,x):
    """A new number. What it fell by belongs to the last use; without one, something outside this app used it."""
    with L:
        r=row(i,name); was=r["left"]; new=round(float(x["left"]),4); same=r["cur"]==(x.get("cur") or r["cur"]); r.update(left=new,cur=x.get("cur") or r["cur"],t=time.time())
        if was is None or not same or abs(new-was)<.0005: save(); return
        d=round(was-new,4); l=next((e for e in reversed(D["log"]) if e["s"]==i and (e["k"]=="use" and time.time()-e["t"]<3600 or e["k"]=="out" and time.time()-e["t"]<1800)),None) if d>0 else None
        if l: l.update(cost=round((l["cost"] or 0)+d,4),left=new,cur=r["cur"])
        else: D["log"].append(dict(id=secrets.token_hex(4),s=i,name=r["name"],t=time.time(),k="out" if d>0 else "in",what="",n=1,cost=abs(d),cur=r["cur"],left=new))
        save()
def ask_all(only=None):
    on=there(); ids=[i for i in on if only is None or i in only]; mcp=[i for i in ids if i in links.D["on"]]
    for x in by_own():
        if x.get("left") is not None and (only is None or x["id"] in only): got(x["id"],x.get("name") or on.get(x["id"],x["id"]),x); row(x["id"])["own"]=True; mcp=[i for i in mcp if i!=x["id"] or row(i)["reads"] is None]
    if mcp and gateway.python():
        for i,x in by_login(mcp).items():
            with L: r=row(i,on[i]); r["reads"]=x.get("reads"); r["t"]=time.time()
            if x.get("left") is not None and not r.get("own"): got(i,on[i],x)
    for k in list(vault.K):
        if "k:"+k["id"] in ids:
            try: x=by_key(k)
            except Exception as e: print("balance:",type(e).__name__,flush=True); x=None
            with L: row("k:"+k["id"],k["name"])["t"]=time.time()
            if x: got("k:"+k["id"],k["name"],x)
    with L:
        for i in [i for i,r in D["s"].items() if i not in on and not r.get("own")]: del D["s"][i]
        save()
def refresh(age=900,only=None):
    """Ask again when the last answer is older than this many seconds."""
    with L:
        if only is None and time.time()-now["t"]<age: return
        if now["busy"]: now["more"]=(set(now["more"] or ())|set(only)) if only else now["more"]; return
        now["busy"]=True
    def job(only=only):
        try: ask_all(only)
        except Exception as x: print("balances:",type(x).__name__,flush=True)
        with L: more=now["more"]; now.update(busy=False,more=None,**({} if only else dict(t=time.time())))
        if more: refresh(0,more)
    threading.Thread(target=job,daemon=True).start()
def used(i,name,what):
    """One use: written down at once, what it cost follows when the service has booked it."""
    with L:
        l=D["log"][-1] if D["log"] else None; what=" ".join(str(what or "").split())[:140]
        if l and l["s"]==i and l["k"]=="use" and l["what"]==what and time.time()-l["t"]<120: l.update(n=l["n"]+1,t=time.time())
        else: D["log"].append(dict(id=secrets.token_hex(4),s=i,name=name,t=time.time(),k="use",what=what,n=1,cost=None,cur=row(i,name)["cur"],left=row(i)["left"]))
        save()
    for s in LATE: t=threading.Timer(s,refresh,(0,{i})); t.daemon=True; t.start()
def saw(e):
    """A step of the lead or of a member. Looking something up is no use."""
    m=re.match(r"mcp__(.+?)__(.+)",e.get("tool") or "")
    if e.get("is")!="did" or not m or not e.get("ok"): return
    i=next((i for i in links.D["on"] if re.sub(r"[^A-Za-z0-9_]","_",i)==re.sub(r"[^A-Za-z0-9_]","_",m[1])),None); tool=m[2]
    if not i or (tool in row(i)["reads"] if row(i)["reads"] is not None else READ.match(tool)) or READ.match(tool): return
    a=e.get("args") if isinstance(e.get("args"),dict) else {}; model=next((str(a[k]) for k in("endpoint_id","model_id","model","app_id") if isinstance(a.get(k),str)),""); used(i,links.app(i)[1],tool.replace("_"," ")+(": "+model if model else ""))
def teach(d):
    """The lead found out where a service says how much is left. Tried at once, kept only when a number comes back."""
    on=there(); i=hands.pick(list(on),d.get("name"),lambda i:on[i]); tool,url,field=(hands.txt(d.get(k),300) for k in("tool","url","field")); cur=hands.txt(d.get("currency"),3).upper()
    if not i: return "name: one of "+(", ".join(on.values()) or "nothing is connected")
    if i.startswith("k:")!=bool(url) or bool(url)==bool(tool): return "A service with a login needs tool, one with a key needs url."
    old=dict(row(i,on[i])["how"]); r=row(i); r["how"]=dict(url=url,field=field,cur=cur) if url else dict(tool=tool,field=field)
    try:
        if url:
            k=next(k for k in vault.K if "k:"+k["id"]==i)
            if vault.public(url) not in k["hosts"]: raise vault.No("The address must belong to: "+", ".join(k["hosts"]))
            x=by_key(k)
        else: x=by_login([i]).get(i)
    except Exception as e: x=None; err=str(e) if isinstance(e,vault.No) else type(e).__name__
    else: err=""
    if not x or x.get("left") is None: r["how"]=old; return "No number came back there. "+(err or "Look at the whole answer of the service first and name the field, such as data.credits_left.")
    if cur: x["cur"]=cur
    r["own"]=False; got(i,on[i],x); return ""
def brief():
    on=there(); return dict(left={r["name"]:(f"{r['left']:g} {r['cur'] or 'credits'}" if r["left"] is not None else "unknown: find out how this service tells it and set it with balance_from") for i,r in {**{i:row(i,n) for i,n in on.items()},**D["s"]}.items()},last_used=[dict(when=time.strftime("%m-%d %H:%M",time.localtime(e["t"])),service=e["name"],what=e["what"] or dict(out="used outside this app").get(e["k"],"added"),cost=e["cost"],left=e["left"]) for e in D["log"][-8:]])
def view(phone=False):
    on=there(); a=[dict(id=i,name=r["name"],left=r["left"],cur=r["cur"],t=r["t"]) for i,r in {**{i:row(i,n) for i,n in on.items()},**D["s"]}.items()]
    return dict(all=sorted(a,key=lambda x:(x["left"] is None,x["name"])),log=D["log"][:-61:-1],busy=now["busy"])
