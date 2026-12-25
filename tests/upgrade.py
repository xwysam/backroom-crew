"""One finished program file replaces another, the way it happens at a user's: python tests/upgrade.py old.exe new.exe broken.exe. Own folder, port and key; no shortcuts; the engine is the one this computer has. Windows open and close by themselves."""
import base64, json, os, shutil, subprocess, sys, tempfile, threading, time, urllib.error, urllib.request as U
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, NoEncryption, PrivateFormat, PublicFormat
R=Path(__file__).resolve().parent.parent; sys.path.insert(0,str(R/"installer")); import release
old,new,broken=[Path(x).resolve() for x in sys.argv[1:4]]; T=Path(tempfile.mkdtemp(prefix="crew-upgrade-")); D=T/"desk"; D.mkdir(); (T/"shop").mkdir(); bad=[]
def check(n,ok): print("ok  " if ok else "FAIL",n,flush=True); ok or bad.append(n)
class Shop(BaseHTTPRequestHandler):
    def log_message(s,*a): pass
    def do_GET(s): b=(T/"shop"/s.path.strip("/")).read_bytes(); s.send_response(200); s.send_header("Content-Length",str(len(b))); s.end_headers(); s.wfile.write(b)
web=ThreadingHTTPServer(("127.0.0.1",0),Shop); threading.Thread(target=web.serve_forever,daemon=True).start()
k=Ed25519PrivateKey.generate(); (T/"key").write_text(base64.b64encode(k.private_bytes(Encoding.Raw,PrivateFormat.Raw,NoEncryption())).decode())
E=dict(os.environ,BC_DIR=str(D),KIT_WORK=str(T/"work"),KIT_PORT="8871",KIT_API_PORT="8711",KIT_NO_TOUR="1",KIT_UPDATE_URL=f"http://127.0.0.1:{web.server_port}",KIT_UPDATE_KEY=base64.b64encode(k.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw)).decode())
def state():
    try: return json.loads(U.urlopen("http://127.0.0.1:8871/better/state",timeout=2).read())
    except(OSError,ValueError): return {}
def until(f,s):
    t=time.time()+s
    while time.time()<t:
        if f(): return True
        time.sleep(.4)
    return False
def press(exe,v): shutil.copyfile(exe,T/"shop"/"BackroomCrew-Setup.exe"); release.write(T/"shop",v,T/"key"); return post()
def post():
    try: return json.loads(U.urlopen(U.Request("http://127.0.0.1:8871/update/go",data=b"{}",headers={"X-Kit":"1"}),timeout=9).read())
    except urllib.error.HTTPError as x: d=json.loads(x.read()); print("    ",d); return d
try:
    (D/"panel.py").write_text(""); subprocess.Popen([str(old),"--update"],env=E); check("the old version runs",until(lambda:state().get("version"),40)); a=state().get("version")
    (D/"home").mkdir(exist_ok=True); (D/"home"/"mine.txt").write_text("keep"); r=press(new,"9.0.0"); check("one press is taken",not r.get("error"))
    if bad: raise SystemExit(1)
    t=time.time()
    check("the new version runs by itself",until(lambda:state().get("version") not in(None,a),30)); print("    ",a,"->",state().get("version"),round(time.time()-t),"s"); check("what the user has stays",(D/"home"/"mine.txt").read_text()=="keep"); check("the program in the folder is the new one",(D/"BackroomCrew.exe").read_bytes()==new.read_bytes())
    press(broken,"9.9.9"); t=time.time(); check("a version that does not start gives way to the one before",until(lambda:(state().get("up") or {}).get("why")=="back",35)); print("    ",state().get("version"),round(time.time()-t),"s"); check("and the program in the folder is that one",(D/"BackroomCrew.exe").read_bytes()==new.read_bytes())
finally:
    subprocess.run([str(old),"--quit"],env=E,timeout=20); check("it quits when asked",until(lambda:not state(),30)); time.sleep(3); f=D/"install-log.txt"; bad and f.exists() and print(f.read_text("utf8","replace")[-1500:]); shutil.rmtree(T,ignore_errors=True); web.shutdown()
print("FAILED: "+", ".join(bad) if bad else "all ok"); sys.exit(bool(bad))
