"""The desk on the user's own phone: a second door, closed until the user opens it, on the home network (or Tailscale). A phone gets in with a code that works once and is shown on this computer only."""
import hashlib, hmac, json, os, re, secrets, socket, subprocess, threading, time
from http.server import ThreadingHTTPServer
import gateway, qr
P=None; F=gateway.HOME/"phones.json"; PORT=int(os.environ.get("KIT_PORT","8841"))+1; LK=threading.RLock(); srv=None; code=dict(text="",till=0,tries=0); fails=[]
# what a phone may do: talk, answer, stop, and move cards. Logins, keys, settings, abilities and other phones stay on the computer; how much the AIs have left may be looked at (ai.small)
DO=re.compile(r"/(task|steer|stop|pause|unqueue|answer|attach\?name=.*|own/act|widget/\w+|need/(do|skip)|times/\w+|ring/\w+|own/p/[\w/-]+|chat/(rename|delete)|board/.+|plan/.+|better/.+|file/drop|ai/(lead|member|refresh)|guide/seen|post/(answer|sent|drop)|drive/hold)$")
NO=re.compile(r"/(setup|skills?|skill/state|setup/state|phone.*|raw)$")
def load():
    try: d=json.loads(F.read_text(encoding="utf-8")); return dict(on=d.get("on") is True,phones=[x for x in d.get("phones",[]) if isinstance(x,dict)])
    except (OSError,ValueError): return dict(on=False,phones=[])
def save(d): t=F.with_suffix(".tmp"); t.write_text(json.dumps(d,ensure_ascii=False,indent=1),encoding="utf-8"); t.replace(F)
def h(t): return hashlib.sha256(t.encode()).hexdigest()
def owner(t):
    k=h(t); return next((x for x in load()["phones"] if hmac.compare_digest(x.get("key",""),k)),None) if re.fullmatch(r"[\w-]{40,60}",t or "") else None
def known(cookie):
    m=re.search(r"(?:^|;\s*)desk=([\w-]{40,60})(?:;|$)",cookie or "")
    return owner(m[1]) if m else None
def cookie(k): return f"desk={k}; HttpOnly; SameSite=Strict; Path=/; Max-Age=31536000"
def places():
    """Addresses a phone can use: the home network, and Tailscale from anywhere."""
    out={}
    for kind,to in(("home","192.0.2.1"),("away","100.100.100.100")):   # nothing is sent; Windows only says which way it would go
        s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
        try:
            s.connect((to,9)); a=s.getsockname()[0]; ts=a.startswith("100.") and 64<=int(a.split(".")[1])<128
            if ts==(kind=="away") and not a.startswith(("127.","169.254.")): out[kind]=a
        except OSError: pass
        finally: s.close()
    return out
def to(path):
    """A code that opens one page of the desk on a phone that is connected already; "" when there is none."""
    a=places().get("home"); d=load(); return qr.svg(f"http://{a}:{PORT}{path}") if a and srv is not None and d["on"] and d["phones"] else ""
def fresh():
    with LK:
        if time.time()>code["till"]-120: code.update(text="".join(secrets.choice("23456789ABCDEFGHJKMNPQRSTVWXYZ") for _ in range(10)),till=time.time()+600,tries=0)
        return code["text"]
def view():
    d=load(); v=dict(on=d["on"] and srv is not None,phones=[dict(id=x["id"],name=x["name"],t=x.get("t",0)) for x in d["phones"]],codes=[])
    if v["on"]: c=fresh(); v["codes"]=[dict(kind=k,url=f"http://{a}:{PORT}",svg=qr.svg(f"http://{a}:{PORT}/pair#{c}")) for k,a in places().items()]
    return v
def pair(text,agent):
    """The code is right once: a new phone, and its long secret for the cookie."""
    with LK:
        now=time.time(); fails[:]=[t for t in fails if now-t<600]
        if len(fails)>=20 or not code["text"] or now>code["till"] or not hmac.compare_digest(str(text).upper().encode(),code["text"].encode()):
            fails.append(now); code["tries"]+=1
            if code["tries"]>=8: code.update(text="",till=0)
            return None
        code.update(text="",till=0); k=secrets.token_urlsafe(36); d=load(); a=agent or ""; n="iPhone" if "iPhone" in a else "iPad" if "iPad" in a else "Android" if "Android" in a else P.tr("tel_other")
        d["phones"]=[*d["phones"],dict(id=secrets.token_hex(4),name=n,key=h(k),t=now)][-10:]; save(d); return k
def start():
    global srv
    with LK:
        if srv or not load()["on"]: return True
        class Door(P.H):
            phone=True; key=""
            def place(self): return bool(re.fullmatch(r"(\d+\.\d+\.\d+\.\d+|[\w-]+(\.[\w-]+)*\.ts\.net):"+str(PORT),self.headers.get("Host") or ""))
            def ok(self): return self.place() and (self.key or known(self.headers.get("Cookie"))) and True or False
            def end_headers(self):
                self.send_header("Referrer-Policy","no-referrer")
                if self.key: self.send_header("Set-Cookie",cookie(self.key)); self.key=""
                super().end_headers()
            def do_GET(self):
                p,_,q=self.path.partition("?")
                if p=="/app":   # opened from the icon on the home screen
                    if q.startswith("k=") and self.place() and owner(q[2:]): self.key=q[2:]; self.path="/"; return super().do_GET()
                    p="/"; self.headers.replace_header("Cookie","") if self.headers.get("Cookie") else None
                if p in("/art/icon.png","/art/home.png"): return self.out(200,(P.R/p[1:]).read_bytes(),"image/png")
                if p=="/pair" or p=="/" and not self.ok(): return self.out(200,(P.R/"pair.html").read_bytes().replace(b"/*WORDS*/",json.dumps({k:P.tr(k) for k in("app","tel_in","tel_bad","tel_scan","_code")},ensure_ascii=False).replace("<","\\u003c").encode()),"text/html; charset=utf-8")
                if p=="/art/lead.webp" and not self.ok(): return self.out(200,(P.R/"art"/"lead.webp").read_bytes(),"image/webp")
                if NO.fullmatch(p) and self.ok(): return self.out(403,{"error":P.tr("tel_no")})
                return super().do_GET()
            def do_POST(self):
                if self.path=="/pair" and self.headers.get("X-Kit")=="1":
                    try: k=pair(json.loads(self.rfile.read(min(int(self.headers.get("Content-Length") or 0),200))).get("code"),self.headers.get("User-Agent"))
                    except (ValueError,AttributeError): k=None
                    if not k: return self.out(403,{"error":P.tr("tel_bad")})
                    P.push("phone",{}); b=json.dumps(dict(error="",go="/app?k="+k)).encode(); self.send_response(200); self.send_header("Set-Cookie",cookie(k)); self.send_header("Content-Type","application/json"); self.send_header("Content-Length",str(len(b))); self.end_headers(); self.wfile.write(b); return
                if self.ok() and not DO.fullmatch(self.path): return self.out(403,{"error":P.tr("tel_no")})
                return super().do_POST()
        try: srv=ThreadingHTTPServer((os.environ.get("KIT_PHONE_HOST","0.0.0.0"),PORT),Door); srv.daemon_threads=True
        except OSError as e: print("phone door:",e,flush=True); return False
        threading.Thread(target=srv.serve_forever,daemon=True).start(); return True
def stop():
    global srv
    with LK: s,srv=srv,None
    if s: s.shutdown(); s.server_close()
def let_in():
    """One rule in the Windows firewall, for this port and private networks only. Windows asks the user first."""
    r=f"Remove-NetFirewallRule -Name BackroomCrewPhone -ErrorAction SilentlyContinue; New-NetFirewallRule -Name BackroomCrewPhone -DisplayName 'Backroom Crew phone' -Direction Inbound -Action Allow -Protocol TCP -LocalPort {PORT} -Profile Private,Domain -RemoteAddress LocalSubnet,100.64.0.0/10"
    x=subprocess.run(["powershell.exe","-NoProfile","-Command",f"$p=Start-Process powershell.exe -Verb RunAs -WindowStyle Hidden -Wait -PassThru -ArgumentList '-NoProfile','-Command',\"{r}\"; exit $p.ExitCode"],capture_output=True,creationflags=gateway.HIDE,timeout=180); return x.returncode==0
def act(p,d):
    if p=="/phone/on":
        x=load(); x["on"]=d.get("on") is True; save(x)
        if x["on"]: return view() if start() else P.tr("tel_busy")
        stop(); return view()
    if p=="/phone/remove": x=load(); x["phones"]=[y for y in x["phones"] if y["id"]!=d.get("id")]; save(x); return view()
    if p=="/phone/allow":
        try: ok=let_in()
        except (OSError,subprocess.SubprocessError): ok=False
        return view() if ok else P.tr("tel_denied")
    return P.tr("x_ref")
