"""A message on the phone when something is ready or waits for the user, through the free service ntfy.sh. Off until the user switches it on. Without the user's wish for more it says only that something is ready, never what: these messages travel over the internet."""
import json, os, re, secrets, threading, time, urllib.request
import gateway
P=None; F=gateway.HOME/"ring.json"; D=dict(on=False,topic="",more=False); HOST=os.environ.get("KIT_NTFY") or "https://ntfy.sh"; LONG=60; last={}
def load(desk):
    global P
    P=desk
    try: D.update({k:v for k,v in json.loads(F.read_text(encoding="utf-8")).items() if k in D})
    except (OSError,ValueError): pass
def save(): F.parent.mkdir(parents=True,exist_ok=True); t=F.with_suffix(".tmp"); t.write_text(json.dumps(D),encoding="utf-8"); t.replace(F)
def view(): return dict(on=D["on"],more=D["more"],topic=D["topic"],host=re.sub(r"^https?://","",HOST),web=f"{HOST}/{D['topic']}" if D["topic"] else "")
def post(kind,title,text):
    b=dict(topic=D["topic"],title=P.tr("app"),message=P.tr("ri_"+kind),priority=4 if kind in("ask","remind") else 3)
    if D["more"] and title: b.update(title=f"{b['title']}: {title}"[:120],message=(b["message"]+("\n"+text if text else ""))[:900])
    q=urllib.request.Request(HOST,json.dumps(b).encode(),{"Content-Type":"application/json","User-Agent":"backroom-crew"}); urllib.request.urlopen(q,timeout=15).read()
def send(kind,title="",text=""):
    if not D["on"] or not D["topic"] or time.time()-last.get(kind,0)<4: return
    last[kind]=time.time()
    def go():
        try: post(kind,P.clean(title),P.clean(text))
        except Exception as x: print("phone message:",type(x).__name__,flush=True)
    threading.Thread(target=go,daemon=True).start()
def act(p,d):
    a=p[6:]
    if a=="use":
        D["on"]=d.get("on") is True
        if D["on"] and not D["topic"]: D["topic"]="crew"+secrets.token_hex(9)   # whoever knows this name could read along, so nobody can guess it
        save(); return ""
    if a=="more": D["more"]=d.get("on") is True; save(); return ""
    if a=="fresh": D["topic"]="crew"+secrets.token_hex(9); save(); return ""
    if a=="test" and D["topic"]:
        try: post("hello","",""); return ""
        except Exception: return P.tr("ri_fail")
    return P.tr("x_ref")
