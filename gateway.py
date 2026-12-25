"""Start this kit's own Hermes gateway (API server only, this computer only)."""
import http.server, os, secrets, shutil, signal, socketserver, subprocess, sys, time
from pathlib import Path
R=Path(__file__).resolve().parent; HOME=Path(os.environ.get("KIT_HOME") or R/"home"); WORK=Path(os.environ.get("KIT_WORK") or R/"workspace"); LOGS=HOME/"kit-logs"; PORT=int(os.environ.get("KIT_API_PORT","8682")); 
WIN=os.name=="nt"; MAC=sys.platform=="darwin"; HIDE=0x08000000 if WIN else 0; LOW=0x4000 if WIN else 0   # LOW: below normal priority
ENGINES=(R/"engine",Path(os.environ.get("LOCALAPPDATA",""))/"hermes" if WIN else Path.home()/".hermes")   # the kit's own copy first
if not WIN: WORK=WORK.resolve()   # a folder reached through a link still counts as the same folder
if MAC and "SSL_CERT_FILE" not in os.environ and Path("/etc/ssl/cert.pem").exists(): os.environ["SSL_CERT_FILE"]="/etc/ssl/cert.pem"   # the engine's Python does not know where a Mac keeps its certificates
class ThreadingHTTPServer(http.server.ThreadingHTTPServer):
    """Does not ask the network for this computer's name first: on some Macs that takes long, and nobody can connect meanwhile."""
    def server_bind(self): socketserver.TCPServer.server_bind(self); self.server_name,self.server_port=self.server_address[:2]
def python():
    """The Python inside the installed Hermes, or None when Hermes is not installed."""
    if os.environ.get("HERMES_PY"): return os.environ["HERMES_PY"]
    for base in ENGINES:
        found=sorted(base.glob("installs/*/environments/*/venv/"+("Scripts/python.exe" if WIN else "bin/python")),key=lambda p:p.stat().st_mtime)
        if found: return str(found[-1])
    return None
def key():
    f=HOME/"panel-key.txt"
    if not f.exists(): HOME.mkdir(parents=True,exist_ok=True); f.write_text(secrets.token_hex(32))
    return f.read_text().strip()
def env():   # MAX_STARTS 0: this desk restarts Hermes only when the user changes something, so its brake against restart loops would just make them wait
    return dict(os.environ,HERMES_HOME=str(HOME),PYTHONUTF8="1",API_SERVER_ENABLED="true",API_SERVER_KEY=key(),API_SERVER_PORT=str(PORT),API_SERVER_HOST="127.0.0.1",HERMES_GATEWAY_MAX_STARTS="0",KIT_FILES=str(WORK),KIT_DESK=os.environ.get("KIT_PORT","8841"))
def hermes(*a): return [python(),"-X","utf8","-m","hermes_cli.main",*a]
def start():
    WORK.mkdir(parents=True,exist_ok=True); LOGS.mkdir(parents=True,exist_ok=True); log=open(LOGS/"gateway.txt","a",encoding="utf-8")
    return subprocess.Popen(hermes("gateway","run"),cwd=WORK,env=env(),stdout=log,stderr=log,stdin=subprocess.DEVNULL,creationflags=HIDE)
def show(f):
    """Open a file or folder with the user's own program."""
    if WIN: os.startfile(f)
    else: subprocess.Popen(["open" if MAC else "xdg-open",str(f)],stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
BROWSERS=("chrome.exe","msedge.exe","firefox.exe","brave.exe","opera.exe","vivaldi.exe","iexplore.exe","arc.exe","google chrome","safari","firefox","microsoft edge","brave browser","opera","vivaldi","arc","chromium")
def tree(pid):
    """pid and everything it started, but never a web browser: a sign-in page may have opened the person's own browser."""
    if not WIN:
        kids={}; out=[pid]
        for l in subprocess.run(["ps","-axo","pid=,ppid=,comm="],capture_output=True,text=True,errors="replace").stdout.splitlines():
            a=l.split(None,2)
            if len(a)==3: kids.setdefault(int(a[1]),[]).append((int(a[0]),a[2].rsplit("/",1)[-1].strip().lower()))
        for x in out: out.extend(c for c,n in kids.get(x,[]) if n not in BROWSERS and c not in out)
        return out
    import ctypes as C
    from ctypes import wintypes as X
    class E(C.Structure): _fields_=[("size",X.DWORD),("u",X.DWORD),("pid",X.DWORD),("heap",C.c_size_t),("mod",X.DWORD),("th",X.DWORD),("ppid",X.DWORD),("pri",X.LONG),("fl",X.DWORD),("exe",X.WCHAR*260)]
    k=C.WinDLL("kernel32"); k.CreateToolhelp32Snapshot.restype=X.HANDLE; k.CreateToolhelp32Snapshot.argtypes=[X.DWORD,X.DWORD]; k.Process32FirstW.argtypes=k.Process32NextW.argtypes=[X.HANDLE,C.POINTER(E)]; k.CloseHandle.argtypes=[X.HANDLE]
    h=k.CreateToolhelp32Snapshot(2,0); e=E(); e.size=C.sizeof(E); kids={}; more=k.Process32FirstW(h,C.byref(e))
    while more: kids.setdefault(e.ppid,[]).append((e.pid,e.exe.lower())); more=k.Process32NextW(h,C.byref(e))
    k.CloseHandle(h); out=[pid]
    for x in out: out.extend(c for c,n in kids.get(x,[]) if n not in BROWSERS and c not in out)
    return out
def kill(p):
    if p and p.poll() is None:
        if WIN: subprocess.run(["taskkill","/F",*(a for x in tree(p.pid) for a in("/PID",str(x)))],capture_output=True,creationflags=HIDE)
        else:
            all_=tree(p.pid)
            for s in(signal.SIGTERM,signal.SIGKILL):
                for x in all_:
                    try: os.kill(x,s)
                    except OSError: pass
                try: p.wait(6); time.sleep(.5)
                except subprocess.TimeoutExpired: pass
        p.wait(15)
