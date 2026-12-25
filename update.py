"""One press and the newest version is there. The file comes from the project's own releases. It is taken only when it carries the maker's signature (Ed25519; the key that signs never leaves the maker's computer), has the right checksum and is really newer.
Nothing is fetched before the user says yes. Conversations, files, accounts and settings stay where they are."""
import base64, hashlib, json, os, re, shutil, subprocess, threading, time, urllib.request
from pathlib import Path
import better, gateway
P=None; DIR=gateway.HOME.parent/"update"; EXE="BackroomCrew-Setup.exe"; KEY=os.environ.get("KIT_UPDATE_KEY","FWj5BoBO2l+3wyWJO09DbcEZshwZMH7PJF5b+16PSMo="); BASE=os.environ.get("KIT_UPDATE_URL",f"https://github.com/{better.REPO}/releases/latest/download"); MAX=200_000_000
now=better.UP; L=threading.Lock()
num=lambda s:[int(n) for n in re.findall(r"\d+",str(s))[:3]]
class No(Exception): pass
def get(u,most,to=None):
    with urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"backroom-crew"}),timeout=30) as r:
        if not to:
            b=r.read(most+1)
            if len(b)>most: raise No("size")
            return b
        n=0; h=hashlib.sha256()
        with to.open("wb") as f:
            while b:=r.read(1<<18):
                n+=len(b); h.update(b); f.write(b); now["done"]=min(99,round(n*100/most))
                if n>most: raise No("size")
        return n,h.hexdigest()
def paper():
    """What the maker says about the newest version, or No when the signature is not right."""
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    d=json.loads(get(BASE+"/update.json",20_000)); t=str(d.get("text") or "")
    try: Ed25519PublicKey.from_public_bytes(base64.b64decode(KEY)).verify(base64.b64decode(str(d.get("sig") or "")),t.encode())
    except (InvalidSignature,ValueError): raise No("signature")
    d=json.loads(t)
    if d.get("file")!=EXE or not re.fullmatch(r"\d+\.\d+\.\d+",str(d.get("version"))) or not re.fullmatch(r"[0-9a-f]{64}",str(d.get("sha256"))) or not 0<int(d.get("size") or 0)<MAX: raise No("content")
    return d
def idle(): return P.S["state"] not in("working","ask","stopping") and not P.board.busy() and not P.S.get("_cfg") and not P.waiting
def say(**k): now.update(k); P.push("better",better.brief())
def fetch():
    try:
        d=paper()
        if num(d["version"])<=num(better.VERSION): better.D["new"]=""; return say(state="none")
        say(state="load",version=d["version"],done=0); DIR.mkdir(parents=True,exist_ok=True); part=DIR/"new.part"; f=DIR/f"BackroomCrew-{d['version']}.exe"; tidy(f); n,h=get(f"{BASE}/{EXE}",int(d["size"]),part)
        if n!=d["size"] or h!=d["sha256"]: part.unlink(missing_ok=True); raise No("checksum")
        part.replace(f); say(state="wait",done=100); t=time.time()+7200
        while not idle():   # the work that is going on is finished first
            if time.time()>t or now["state"]!="wait": return say(state="")
            time.sleep(2)
        P.state(paused=True); say(state="go"); time.sleep(1); start(f)
    except Exception as x: print("update:",type(x).__name__,x if isinstance(x,No) else "",flush=True); P.state(paused=False) if now["state"]=="go" else None; say(state="bad",why="sign" if isinstance(x,No) else "net")
def tidy(keep):
    for x in DIR.glob("BackroomCrew-*.exe"):
        try: x==keep or x.unlink()
        except OSError: pass   # the window that is open now runs from it
def start(f):
    old=gateway.R/"BackroomCrew.exe"
    if old.is_file(): shutil.copyfile(old,DIR/"previous.exe")   # the way back, should the new one not start
    env={k:v for k,v in os.environ.items() if k not in("KIT_LANG","KIT_PARENT","PYTHONUTF8")}; subprocess.Popen([str(f),"--update"],cwd=str(DIR),env=env,close_fds=True,creationflags=0x00000200|0x01000000 if os.name=="nt" else 0)   # it must outlive this desk
def load(desk):
    """After a new version that did not start, the desk before it says so once."""
    global P
    P=desk; f=DIR/"failed.txt"
    if f.exists(): f.unlink(missing_ok=True); now.update(state="bad",why="back")
def go():
    if os.environ.get("KIT_PARENT") is None and not os.environ.get("KIT_UPDATE_URL"): return P.tr("up_self")
    with L:
        if now["state"] in("look","load","wait","go"): return ""
        say(state="look",why="",done=0); threading.Thread(target=fetch,daemon=True).start(); return ""
def act(p,d):
    if p=="/update/go": return go()
    if p=="/update/stop":
        if now["state"] in("wait","bad"): say(state="",why="")
        return ""
    return P.tr("x_ref")
