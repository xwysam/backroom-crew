"""A new version: found, checked, taken only after a yes. With a release server of its own and a key of its own; nothing is installed here (the file that would be started is a stand-in)."""
import base64, hashlib, json, os, shutil, sys, tempfile, threading, time, urllib.request as U
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, NoEncryption, PrivateFormat, PublicFormat
R=Path(__file__).resolve().parent.parent; O=R/"tests"/"out"; O.mkdir(exist_ok=True); T=Path(tempfile.mkdtemp(prefix="crew-update-")); bad=[]; asked=[]
def check(n,ok): print("ok  " if ok else "FAIL",n,flush=True); ok or bad.append(n)
class Shop(BaseHTTPRequestHandler):
    def log_message(s,*a): pass
    def do_GET(s):
        asked.append(s.path); f=T/"shop"/s.path.strip("/")
        if not f.is_file(): return s.send_error(404)
        b=f.read_bytes(); s.send_response(200); s.send_header("Content-Length",str(len(b))); s.end_headers(); s.wfile.write(b)
web=ThreadingHTTPServer(("127.0.0.1",0),Shop); threading.Thread(target=web.serve_forever,daemon=True).start()
k=Ed25519PrivateKey.generate(); (T/"key").write_text(base64.b64encode(k.private_bytes(Encoding.Raw,PrivateFormat.Raw,NoEncryption())).decode()); (T/"shop").mkdir()
os.environ.update(KIT_NO_TOUR="1",KIT_NO_BROWSER="1",KIT_HOME=str(T/"kit"/"home"),KIT_WORK=str(T/"work"),KIT_PORT="8921",KIT_API_PORT="8761",KIT_UPDATE_URL=f"http://127.0.0.1:{web.server_port}",KIT_UPDATE_KEY=base64.b64encode(k.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw)).decode()); sys.path[:0]=[str(R),str(R/"installer")]
import release
FILE=b"MZ"+os.urandom(900_000)
def put(v="9.1.0",data=FILE,after=None):
    (T/"shop"/"BackroomCrew-Setup.exe").write_bytes(data); release.write(T/"shop",v,T/"key")
    if after: after()
import better, gateway, hands, panel, setup, update
lg=os.environ.get("SHOT_LANG","en"); ran=[]; update.start=lambda f:ran.append((f.name,f.read_bytes()==FILE)); better.newer=lambda:None; gateway.python=lambda:None; panel.restart=lambda *a:True; setup.config=lambda *a:None; panel.worker=lambda:None
setup.save(lang=lg,done=True,which="openrouter",provider="custom",model="stand-in",card="general",name=""); P=panel; threading.Thread(target=panel.main,daemon=True).start()
def until(f,s=15):
    t=time.time()+s
    while time.time()<t and not f(): time.sleep(.05)
    return f()
def press(): e=update.go(); until(lambda:update.now["state"] not in("look","load")); return e
def post(p,**h): return json.loads(U.urlopen(U.Request("http://127.0.0.1:8921"+p,data=b"{}",headers={"X-Kit":"1",**h}),timeout=9).read())
def up():
    try: return bool(U.urlopen("http://127.0.0.1:8921/words",timeout=2).read())
    except OSError: return False
until(up,20)
# not taken
put(); (T/"shop"/"BackroomCrew-Setup.exe").write_bytes(FILE[:-1]+bytes([FILE[-1]^1])); press(); check("a changed file is refused",update.now["state"]=="bad" and update.now["why"]=="sign" and not ran and not list(update.DIR.glob("*")))
put(); d=json.loads((T/"shop"/"update.json").read_text()); d["text"]=d["text"].replace("9.1.0","9.9.0"); (T/"shop"/"update.json").write_text(json.dumps(d)); n=len(asked); press(); check("a changed paper is refused before anything is fetched",update.now["why"]=="sign" and asked[n:]==["/update.json"] and not ran)
o=(T/"key").read_text(); (T/"key").write_text(base64.b64encode(os.urandom(32)).decode()); put(); (T/"key").write_text(o); press(); check("somebody else's key is refused",update.now["why"]=="sign" and not ran)
put("0.0.1"); better.D["new"]="9.1.0"; press(); check("an older version is not taken",update.now["state"]=="none" and not ran and better.D["new"]=="")
put(better.VERSION); press(); check("the same version is not taken again",update.now["state"]=="none" and not ran)
put(data=FILE+b"x"); release_paper=(T/"shop"/"update.json").read_bytes(); (T/"shop"/"BackroomCrew-Setup.exe").write_bytes(FILE+b"x"*500_000); press(); check("a file that is too long is cut off",update.now["why"]=="sign" and not ran)
(T/"shop"/"update.json").unlink(); press(); check("no connection is said as it is",update.now["state"]=="bad" and update.now["why"]=="net")
# the page
from playwright.sync_api import sync_playwright
put(); update.say(state="",why=""); better.D["new"]="9.1.0"; L=json.loads((R/"lang"/(os.environ.get("SHOT_LANG","en")+".json")).read_text("utf-8"))
with sync_playwright() as p:
    b=p.chromium.launch(); g=b.new_page(viewport=dict(width=1280,height=800)); errs=[]; g.on("pageerror",lambda e:errs.append(str(e))); g.goto("http://127.0.0.1:8921/"); g.wait_for_selector("#newer")
    check("the home page says that a version is there","9.1.0" in g.inner_text("#newer") and L["up_do"] in g.inner_text("#newer")); g.screenshot(path=str(O/"update-home.png"))
    g.click("#newer button:not(.go)"); g.reload(); g.wait_for_function("document.querySelector('#side #better').textContent!=''"); g.wait_for_timeout(400); check("later means later",g.locator("#newer").count()==0)
    better.D["new"]="9.2.0"; P.push("better",better.brief()); g.wait_for_selector("#newer"); check("the next version shows again","9.2.0" in g.inner_text("#newer")); better.D["new"]="9.1.0"
    m=b.new_page(viewport=dict(width=390,height=800)); m.goto("http://127.0.0.1:8921/"); m.wait_for_selector("#side",state="attached"); m.wait_for_timeout(400); check("nothing sticks out on a small window",m.evaluate("document.documentElement.scrollWidth<=innerWidth")); m.close()
    P.S["state"]="working"; g.click("#newer .go"); g.wait_for_function("t=>document.querySelector('#newer').textContent.includes(t)",arg=L["up_wait"],timeout=8000); check("it waits for the work in progress",update.now["state"]=="wait" and not ran)
    g.goto("http://127.0.0.1:8921/better"); g.wait_for_selector("#ver button"); check("the page about getting better shows the same",L["up_wait"] in g.inner_text("#ver") and g.locator("#ver button").is_disabled()); g.screenshot(path=str(O/"update-better.png"),full_page=True)
    P.S["state"]="idle"; until(lambda:ran); check("then the checked file is started, once",ran==[("BackroomCrew-9.1.0.exe",True)] and P.S["paused"]); check("the pages ran without a script error",not errs); b.close()
# the lead
P.S["paused"]=False; update.now.update(state=""); better.D["new"]=""; P.S["state"]="working"; r=hands.do(dict(changes=[dict(do="update")])); check("the lead cannot update to nothing","newest" in str(r.get("not_done")))
better.D["new"]="9.1.0"; words=[]; hands.ask=lambda t:words.append(t) or False; r=hands.do(dict(changes=[dict(do="update")])); check("the lead asks first, and a no is a no","9.1.0" in words[0] and r.get("not_done") and not hands.later)
hands.ask=lambda t:True; r=hands.do(dict(changes=[dict(do="update")])); check("after a yes it comes after the answer",r.get("after_your_answer")==["update"] and len(hands.later)==1)
s=hands.look(dict(about="settings")); check("the lead can see that there is a new version","9.1.0" in json.dumps(s,default=str))
P.S["state"]="idle"
try: r=post("/update/go",**{"X-Kit":""})
except Exception as x: r=dict(error=str(x))
check("another web page cannot start it",bool(r.get("error"))); f=update.go; os.environ.pop("KIT_UPDATE_URL"); check("a desk run from its source is sent to the download page",update.go()==P.tr("up_self"))
print("FAILED: "+", ".join(bad) if bad else "all ok",flush=True); web.shutdown(); shutil.rmtree(T,ignore_errors=True); os._exit(bool(bad))
