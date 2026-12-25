"""Start this kit's own Hermes gateway (API server only, this computer only)."""
import os, secrets, shutil, subprocess
from pathlib import Path
R=Path(__file__).resolve().parent; HOME=Path(os.environ.get("KIT_HOME") or R/"home"); WORK=Path(os.environ.get("KIT_WORK") or R/"workspace"); LOGS=HOME/"kit-logs"; PORT=int(os.environ.get("KIT_API_PORT","8682")); HIDE=0x08000000 if os.name=="nt" else 0
def python():
    """The Python inside the installed Hermes, or None when Hermes is not installed."""
    if os.environ.get("HERMES_PY"): return os.environ["HERMES_PY"]
    for base in(R/"engine",Path(os.environ.get("LOCALAPPDATA","")) / "hermes"):   # the kit's own copy first
        found=sorted(base.glob("installs/*/environments/*/venv/Scripts/python.exe"),key=lambda p:p.stat().st_mtime)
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
BROWSERS=("chrome.exe","msedge.exe","firefox.exe","brave.exe","opera.exe","vivaldi.exe","iexplore.exe","arc.exe")
def tree(pid):
    """pid and everything it started, but never a web browser: a sign-in page may have opened the person's own browser."""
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
        if os.name=="nt": subprocess.run(["taskkill","/F",*(a for x in tree(p.pid) for a in("/PID",str(x)))],capture_output=True,creationflags=HIDE)
        else: p.terminate()
        p.wait(15)
