"""What the crew can do: the engine's own abilities and skills, each with a switch, and skills written by other people."""
import json, os, re, subprocess, threading
from pathlib import Path
import gateway, setup
P=None; HUB=".hub"; USER=Path.home()
# skills that are on from the start: useful for most people, nothing else to install or sign up for
GOOD=("make-video","film-director","ai-services","set-everything-up","microsoft-office","pdf","claude-design","popular-web-designs","baoyu-infographic","humanizer","document-to-action-items","meeting-action-items","grounded-citations","youtube-content","maps")
HIDE_=("hermes-agent","computer-use","claude-code","codex")   # about the engine itself, or in the way of what this desk does
PAINT={"chatgpt":"openai-codex","openai":"openai","openrouter":"openrouter","grok":"xai"}   # who can make pictures: our name -> the engine's picture service
def painter():
    """The connected company that makes pictures, the lead's first."""
    import ai
    return next((PAINT[i] for i in ai.mine() if i in PAINT),"")
def on(x): return x in (setup.load().get("on") or [])
def field(h,k):
    m=re.search(rf"^{k}:[ \t]*(.*)$((?:\n(?:[ \t]+.*|[ \t]*- .*|))*)",h,re.M)
    if not m: return ""
    v=m[1].strip(); more=" ".join(x.strip() for x in m[2].splitlines() if x.strip()); v=more if v in("",">",">-",">+","|","|-","|+") else v
    return v.strip().strip("\"'")
def read(f):
    t=f.read_text(encoding="utf-8",errors="replace")[:6000]; m=re.match(r"\ufeff?---[ \t]*\r?\n(.*?)\n---",t.replace("\r\n","\n"),re.S); h=m[1] if m else ""; return dict(name=(field(h,"name") or f.parent.name)[:64],about=field(h,"description")[:600],plat=field(h,"platforms"))
def ours():
    """The crew's own skills go where the engine looks for them, always in the state of this version."""
    for f in sorted((Path(__file__).resolve().parent/"skills").glob("*/SKILL.md")):
        t=gateway.HOME/"skills"/"crew"/f.parent.name/"SKILL.md"; b=f.read_bytes()
        if not t.exists() or t.read_bytes()!=b: t.parent.mkdir(parents=True,exist_ok=True); t.write_bytes(b)
def hub():
    try: return json.loads((gateway.HOME/"skills"/HUB/"lock.json").read_text(encoding="utf-8")).get("installed") or {}
    except (OSError,ValueError): return {}
def shelf():
    """Every skill in the engine's folder that works on this kind of computer."""
    r=gateway.HOME/"skills"; h=hub(); out={}
    for f in sorted(r.rglob("SKILL.md")) if r.exists() else []:
        if any(x.startswith(".") for x in f.relative_to(r).parts): continue
        try: d=read(f)
        except OSError: continue
        if d["plat"] and "windows" not in d["plat"].lower(): continue
        n=d["name"]; key=f.parent.name; k="own" if f.relative_to(r).parts[0]=="mine" else "hub" if key in h else "in"; out[n]=dict(name=n,key=key,about=d["about"],kind=k,source=(h.get(key) or {}).get("identifier") or "",good=n in GOOD)
    return out
def use(n,kind): c=setup.load().get("skills") or {}; return c.get(n,kind!="in" or n in GOOD) and n not in HIDE_
def hidden(): return sorted(n for n,x in shelf().items() if not use(n,x["kind"]))
def sync():
    """Tell the engine which skills are off. It reads this part of its settings each time, no restart needed."""
    f=gateway.HOME/"config.yaml"
    try: c=json.loads(f.read_text(encoding="utf-8"))
    except (OSError,ValueError): return
    if (c.get("skills") or {}).get("disabled")==(d:=hidden()): return
    c["skills"]={"disabled":d}; t=f.with_suffix(".tmp"); t.write_text(json.dumps(c,indent=1),encoding="utf-8"); t.replace(f)
def box(*a,t=150):
    """The engine's own tools for skills, in its own Python."""
    r=subprocess.run([gateway.python(),"-X","utf8",str(gateway.R/"skillbox.py"),*a],env=gateway.env(),stdin=subprocess.DEVNULL,capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=t,creationflags=gateway.HIDE)
    try: d=json.loads(r.stdout.strip().splitlines()[-1])
    except (IndexError,ValueError): d=dict(error="none")
    if isinstance(d,dict) and d.get("error"): print("skills:",a[0],P.clean(r.stderr.strip()[-300:]),flush=True)
    return d
job=dict(n=0,kind="",state="",q="",got=None,why=""); L=threading.Lock()
def go(kind,q):
    with L:
        if job["state"]=="run": return P.tr("x_busy")
        job.update(n=job["n"]+1,kind=kind,state="run",q=q,got=None,why="")
    def run():
        try: got=dict(search=lambda:box("search",q),look=lambda:box("look",q),add=lambda:add(q))[kind](); why=got.get("error","") if isinstance(got,dict) else ""
        except Exception as x: print("skills:",type(x).__name__,flush=True); got,why=None,"net"
        job.update(got=got,why=why,state="bad" if why or got is None else "ok")
    threading.Thread(target=run,daemon=True).start(); return ""
def add(q):
    d=box("bring" if near(q) else "add",q); n=next((x["name"] for x in shelf().values() if x["key"]==d.get("name") and x["kind"]!="in"),"")
    if not d.get("ok") or not n: return dict(error=d.get("error") or "refused")
    setup.save(skills={**(setup.load().get("skills") or {}),n:True}); sync(); return dict(name=n)
SPOTS=(".claude/skills",".codex/skills",".agents/skills")   # where other assistants on this computer keep theirs: the same format
def around():
    """Skills of other assistants on this computer that the crew does not have yet."""
    have=shelf(); out=[]
    for s in SPOTS:
        r=USER/s
        for f in sorted(r.glob("*/SKILL.md"))[:200] if r.is_dir() else []:
            try: d=read(f)
            except OSError: continue
            if d["name"] not in have and not any(x["name"]==d["name"] for x in out): out.append(dict(id=str(f.parent),name=d["name"],about=d["about"],source="~/"+s))
    return out
def near(q): return any(x["id"]==q for x in around())
def view():
    import ai
    k=setup.load(); names=ai.names(); who=next((names[i] for i in ai.mine() if PAINT.get(i)==painter()),""); w=P.T.get("sk") or {}; s=[dict(x,on=use(n,x["kind"]),title=(w.get(n) or [n])[0],about=(w.get(n) or ["",x["about"]])[1]) for n,x in sorted(shelf().items(),key=lambda y:(GOOD.index(y[0]) if y[0] in GOOD else 99,y[0])) if n not in HIDE_]
    return dict(able=dict({x:x not in (k.get("off") or []) for x in setup.SWITCH},screen=bool(k.get("screen")),image_gen=bool(who) and on("image_gen"),post=P.post.on(),webai=P.post.on("ai")),painter=who,busy=bool(P.S.get("_cfg") or setup.screen["state"]=="run"),skills=s,near=around(),job=job)
def act(p,d):
    if p=="/skill/use":   # counts from the next message
        n=str(d.get("name") or ""); s=shelf()
        if n not in s or n in HIDE_: return P.tr("x_ref")
        setup.save(skills={**(setup.load().get("skills") or {}),n:d.get("on") is True}); sync(); return ""
    q=str(d.get("q") or "").strip()
    if p in("/skill/search","/skill/look","/skill/add"):
        if not 2<=len(q)<=300 or q.startswith("-") or ".." in q or re.search(r"[\x00-\x1f]",q): return P.tr("sk_what")
        if p!="/skill/search" and not near(q) and not re.fullmatch(r"https://[^\s]+|[\w.@-]+(/[\w.@ -]+)*",q): return P.tr("sk_what")
        return go(p[7:],q)
    if p=="/skill/remove":
        n=str(d.get("name") or ""); x=shelf().get(n)
        if not x or x["kind"]=="in": return P.tr("x_ref")
        if P.S["state"] in("working","ask","stopping") or P.board.busy(): return P.tr("x_busy")
        r=box("drop" if x["kind"]=="own" else "remove",x["key"])
        if not r.get("ok"): return P.tr("sk_no")
        s=dict(setup.load().get("skills") or {}); s.pop(n,None); setup.save(skills=s); sync(); return ""
    return P.tr("x_ref")
