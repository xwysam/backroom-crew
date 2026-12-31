"""Services that only give a key. The user pastes it once on the accounts page; it is stored encrypted, sent only to the addresses they saw there, and no AI ever reads it.
The lead uses such a service with call_service: several calls that build on each other, one yes for all of them."""
import base64, ipaddress, json, mimetypes, os, re, secrets, socket, threading, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path
import gateway, hands, media, times
P=None; F=gateway.HOME/"keys.json"; L=threading.RLock(); K=[]; want={}; W=gateway.WORK; TEST=os.environ.get("KIT_VAULT_TEST","")   # TEST: an address on this computer, for the tests
NAME=re.compile(r"(?!-)[a-z0-9-]{1,63}(\.[a-z0-9-]{1,63})+"); REF=re.compile(r"\{(\d{1,2})((?:\.[\w-]+)+)\}"); PUT=re.compile(r"\{file:([^{}]+)\}")
class No(Exception): pass
def load(desk):
    global P
    P=desk
    try: K[:]=[k for k in json.loads(F.read_text(encoding="utf-8")) if k.get("key") and k.get("hosts")]
    except (OSError,ValueError,AttributeError): pass
def save(): F.parent.mkdir(parents=True,exist_ok=True); t=F.with_suffix(".tmp"); t.write_text(json.dumps(K,ensure_ascii=False,indent=1),encoding="utf-8"); t.replace(F)
def rev(): return sum(k.get("n",1) for k in K)
def view(): return dict(keys=[dict(id=k["id"],name=k["name"],hosts=k["hosts"]) for k in K],want=list(want.values())[-1:])
def names(): return [k["name"] for k in K]
def spec(x):
    """What the lead wants a key for, checked; the user sees the name and the addresses before they paste anything. A text says what is wrong."""
    hs=x.get("hosts"); hs=[hs] if isinstance(hs,str) else hs if isinstance(hs,list) else []; hs=[str(h).strip().lower().removeprefix("https://").split("/")[0] for h in hs][:5]; n=P.clean(hands.txt(x.get("name"),40)); hd=str(x.get("header") or "Authorization"); b=str(x.get("before") if x.get("before") is not None else "Bearer " if hd.lower()=="authorization" else "")
    u=str(x.get("url") or "")
    if not n: return "name: the service"
    if not hs or not all(NAME.fullmatch(h) for h in hs): return "hosts: the addresses of the interface, such as api.example.com, from the maker's own documentation"
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9-]{1,40}",hd) or hd.lower() in("host","cookie","content-length","content-type","connection"): return "header: the name of the header that carries the key"
    if not re.fullmatch(r"[A-Za-z]{0,12} ?",b): return "before: the word in front of the key, such as Bearer, or empty"
    if not u.startswith("https://"): return "url: the page where the user creates the key"
    return dict(id=secrets.token_hex(4),name=n,hosts=list(dict.fromkeys(hs)),header=hd,before=b,url=u)
def ask(x): s=spec(x); return s if isinstance(s,str) else want.update({s["id"]:s}) or s
def act(p,d):
    if d.get("phone"): return P.tr("li_here")
    if p=="/links/key":
        s=want.get(d.get("id")); v=str(d.get("key") or "").strip()
        if not s: return P.tr("x_done")
        if not re.fullmatch(r"[\x21-\x7e]{8,600}",v): return P.tr("li_fill")
        import links
        with L:
            old=next((k for k in K if k["name"].lower()==s["name"].lower()),None); K[:]=[k for k in K if k is not old]+[dict(s,key=links.lock(v),n=(old or {}).get("n",0)+1)]; save(); want.pop(s["id"],None)
        return ""
    if p=="/links/keydrop":
        with L: K[:]=[k for k in K if k["id"]!=d.get("id")]; save()
        return ""
    if p=="/links/keyno": want.pop(d.get("id"),None); return ""
    return P.tr("x_ref")

# using a service
class Stay(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*a): return None   # the key must not follow to another address
def public(u):
    """Only addresses out on the web, never one inside this home or this computer."""
    s=urllib.parse.urlsplit(u)
    if TEST and u.startswith(TEST): return s.netloc
    if s.scheme!="https" or not s.hostname or s.username or s.port not in(None,443): raise No("Only https addresses: "+u[:80])
    try: ips={i[4][0] for i in socket.getaddrinfo(s.hostname,443)}
    except OSError: raise No("This address does not exist: "+s.hostname)
    if not ips or not all(ipaddress.ip_address(i.split("%")[0]).is_global for i in ips): raise No("This address is not on the public web.")
    return s.hostname.lower()
def stopped(run):
    if P.S.get("run")!=run or P.S["state"] not in("working","ask"): raise No("The user stopped this.")
def fetch(u,k=None,method="GET",body=None,kind="",most=30_000_000,t=300):
    """One call. The key goes along only to the addresses of its own service."""
    for _ in range(4):
        h=public(u); hd={"User-Agent":"BackroomCrew","Accept":"*/*"}
        if kind: hd["Content-Type"]=kind
        if k and h in k["hosts"]: import links; hd[k["header"]]=k["before"]+links.lock(k["key"],True)
        try:
            with urllib.request.build_opener(Stay).open(urllib.request.Request(u,body,hd,method=method),timeout=t) as r:
                b=r.read(most+1)
                if len(b)>most: raise No("The answer is too big.")
                return r.status,r.headers.get("Content-Type") or "",b
        except urllib.error.HTTPError as e:
            if e.code in(301,302,303,307,308) and e.headers.get("Location") and method=="GET": u=urllib.parse.urljoin(u,e.headers["Location"]); continue
            return e.code,e.headers.get("Content-Type") or "",e.read(4000)
        except OSError as e: raise No("The service did not answer: "+type(e).__name__)
    raise No("Too many redirects.")
def clip(u,kinds=("picture","video","sound")):
    """A finished picture, clip or sound from a web address, as a file in the work folder. The same address is fetched once."""
    d=W/"from-services"; d.mkdir(parents=True,exist_ok=True); import hashlib; n=hashlib.sha256(u.encode()).hexdigest()[:12]; have=next(d.glob(n+".*"),None)
    if have: return have
    c,t,b=fetch(u,most=400_000_000)
    if c!=200: raise No(f"This address gave nothing (error {c}). Links of finished films often work only for a short time: ask the service for a fresh one.")
    x=Path(urllib.parse.urlsplit(u).path).suffix.lower(); x=x if media.kind("a"+x) in kinds else mimetypes.guess_extension(t.split(";")[0].strip()) or ""
    if media.kind("a"+x) not in kinds: raise No("There is no picture, video or sound at this address.")
    f=d/(n+x); f.write_bytes(b); return f
def mine(x):
    f=Path(str(x)); f=(f if f.is_absolute() else W/f).resolve()
    if W.resolve() not in f.parents or not f.is_file() or media.kind(f.name) not in("picture","video","sound") or f.stat().st_size>90_000_000: raise No("Only pictures, videos and sounds from the work folder can be sent: "+f.name)
    return f
def dig(o,path):
    for q in path.strip(".").split("."):
        try: o=o[int(q)] if isinstance(o,list) else o[q]
        except (KeyError,IndexError,ValueError,TypeError): raise No(f"The earlier answer has no field {path.strip('.')}.")
    return o
def fill(v,got):
    """{1.status_url} is a field of the answer to call 1; {file:cat.png} is a file of the work folder."""
    if isinstance(v,dict): return {k:fill(x,got) for k,x in v.items()}
    if isinstance(v,list): return [fill(x,got) for x in v]
    if not isinstance(v,str): return v
    def ref(m):
        n=int(m[1])
        if n not in got: raise No(f"There is no answer to call {n} yet.")
        return dig(got[n],m[2])
    if m:=REF.fullmatch(v): return ref(m)
    v=REF.sub(lambda m:str(ref(m)),v)
    def data(m): f=mine(m[1]); return f"data:{mimetypes.guess_type(f.name)[0] or 'application/octet-stream'};base64,"+base64.b64encode(f.read_bytes()).decode()
    return PUT.sub(data,v)
def call(d):
    paid=[]
    try: return calls(d,paid)
    except No as e: return dict(error=str(e))
    finally:
        if paid: import purse; purse.used("k:"+paid[0]["id"],paid[0]["name"],d.get("why"))
def calls(d,paid):
    if P.S["state"]!="working": return dict(error="Only while a task of the user is being worked on.")
    k=hands.pick(K,d.get("service"),lambda x:x["name"]); cs=d.get("calls"); cs=[c for c in cs if isinstance(c,dict)][:40] if isinstance(cs,list) else []
    if not k: return dict(error="This service is not connected with a key. Connected: "+(", ".join(names()) or "none")+". Connect one with need_user, kind key; first look with find_service whether it has a login instead.")
    if not cs: return dict(error="calls: a list, each with url and what it needs")
    run=P.S.get("run"); out=[]; got={}; key=links_key(k); clean=lambda t:P.clean(t.replace(key,"***"))
    for n,c in enumerate(cs,1):
        m=str(c.get("method") or ("POST" if c.get("json") is not None or c.get("upload") else "GET")).upper()
        if m not in("GET","POST","PUT","PATCH","DELETE"): return dict(error=f"Call {n}: method")
        c["_m"]=m
    if any(c["_m"]!="GET" for c in cs):   # reading is free; everything else may cost or change something
        why,cost=hands.txt(d.get("why"),300),hands.txt(d.get("cost"),120)
        if not why or not cost: return dict(error="why and cost are needed: what is made, and what it costs in all, from the price list of the service.")
        if times.on(): return dict(error="Nothing that costs or changes something in a planned job.")
        if not hands.ask(P.tr("ke_ask",k["name"],why,cost)): return dict(error="The user said no. Do not do it another way.")
    try:
        for n,c in enumerate(cs,1):
            stopped(run); u=fill(str(c.get("url") or ""),got); w=c.get("wait") if isinstance(c.get("wait"),dict) else None; end=time.time()+1500; body=None; kind=""; h=public(u)
            if c["_m"]!="GET" and h not in k["hosts"] and not c.get("upload"): raise No("The key of this service belongs to: "+", ".join(k["hosts"]))
            if c.get("json") is not None: body,kind=json.dumps(fill(c["json"],got)).encode(),"application/json"
            if isinstance(c.get("upload"),dict) and c["upload"].get("file"):
                f=mine(c["upload"]["file"]); ty=mimetypes.guess_type(f.name)[0] or "application/octet-stream"
                if c["upload"].get("field"):
                    q=secrets.token_hex(12); more="".join(f'--{q}\r\nContent-Disposition: form-data; name="{re.sub(chr(34)+"|[\r\n]","",str(a))}"\r\n\r\n{b}\r\n' for a,b in (c["upload"].get("more") or {}).items()); body=(more+f'--{q}\r\nContent-Disposition: form-data; name="{re.sub(chr(34)+"|[\r\n]","",str(c["upload"]["field"]))}"; filename="{re.sub(chr(34),"",f.name)}"\r\nContent-Type: {ty}\r\n\r\n').encode()+f.read_bytes()+f"\r\n--{q}--\r\n".encode(); kind="multipart/form-data; boundary="+q
                else: body,kind=f.read_bytes(),ty
            if c.get("save"): f=clip(u) if h not in k["hosts"] else None
            if c.get("save") and f: out.append(dict(call=n,file=str(f))); continue
            while True:
                if c["_m"]!="GET": paid[:]=[k]
                code,ty,b=fetch(u,k,c["_m"],body,kind,most=400_000_000 if c.get("save") else 30_000_000)
                try: a=json.loads(b)
                except ValueError: a=None
                if not w or code>=400 or a is None or str(dig(a,str(w.get("field") or "status"))).lower() in [str(x).lower() for x in w.get("until") or []]: break
                if time.time()>end: raise No(f"Call {n} is still not ready after 25 minutes. Ask again later with its status address; it need not be paid again.")
                P.state(now=P.tr("ke_wait",k["name"]))
                for _ in range(max(2,min(60,int(w.get("every") or 5)))*4 if not TEST else 1): stopped(run); time.sleep(.25)
            if code>=400: out.append(dict(call=n,error=code,answer=clean(b.decode("utf-8","replace"))[:1500])); return dict(done=out,stopped_at=n,note="The calls after this one were not made. What was already accepted may have cost something: do not send it again before you know what happened to it.")
            if a is not None: got[n]=a; out.append(dict(call=n,answer=clean(json.dumps(a,ensure_ascii=False))[:6000]))
            elif c.get("save") or media.kind("a"+(mimetypes.guess_extension(ty.split(";")[0].strip()) or "")) in("picture","video","sound"):
                g=W/"from-services"; g.mkdir(parents=True,exist_ok=True); f=g/(secrets.token_hex(5)+(mimetypes.guess_extension(ty.split(";")[0].strip()) or ".bin")); 
                if media.kind(f.name) not in("picture","video","sound"): raise No(f"Call {n}: no picture, video or sound came back.")
                f.write_bytes(b); out.append(dict(call=n,file=str(f)))
            else: out.append(dict(call=n,answer=clean(b.decode("utf-8","replace"))[:6000]))
    except No as e: return dict(done=out,error=str(e))
    return dict(done=out)
def links_key(k): import links; return links.lock(k["key"],True)
