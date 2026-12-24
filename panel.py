"""Backroom Crew desk: shows live, in plain words, what the Hermes engine is doing. Open on this computer only: http://127.0.0.1:8841"""
import json, os, queue, re, sys, threading, time, urllib.error, urllib.request as U
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import chats, gateway, setup
R=Path(__file__).resolve().parent; W=gateway.WORK; PORT=int(os.environ.get("KIT_PORT","8841")); API=f"http://127.0.0.1:{gateway.PORT}"
STUCK=int(os.environ.get("KIT_STUCK","180")); AGENT={}; T={}; child=None; mates={}; test=dict(state="",why="",detail="")
def reload_words(): T.clear(); T.update(setup.words()); AGENT.clear(); AGENT.update(setup.card())
def tr(k,*a):
    v=T.get(k,k); return v.format(*a) if a else v
L=threading.RLock(); subs=[]; raw=[]; waiting=[]; S=dict(state="idle",paused=False,task="",now="",steps=0,start=0,last=0,run="",ask=None,chat=""); wake=threading.Event()

SECRET=[(re.compile(p,re.I),r) for p,r in ((r"\b(sk|pk|ghp|gho|hf|xox[abp]|AKIA|AIza)[-_A-Za-z0-9]{12,}","***"),(r"(bearer\s+)\S{8,}",r"\1***"),
  (r"((?:api[_-]?key|token|secret|password|passwd|密码|密钥)\W{0,4})[^\s\"',;]{4,}",r"\1***"),(r"\b[0-9a-f]{40,}\b","***"),(r"[\w.+-]+@[\w-]+\.[\w.]+","***@***"),(r"([A-Z]:[\\/]+Users[\\/]+)[^\\/\s\"']+",r"\1…"))]
def clean(t):
    t=str(t or "")
    for p,r in SECRET: t=p.sub(r,t)
    return t
def fname(p): return clean(re.split(r"[\\/]",str(p).strip().strip('"'))[-1])[:80]
FILES=("write_file","patch","read_file")
def say(tool,i,n): return T.get("t_"+tool,T["t_other"])[i].format(n)
def api(path,data=None,timeout=30,method=None):
    q=U.Request(API+path,json.dumps(data).encode() if data is not None else None,{"Authorization":"Bearer "+gateway.key(),"Content-Type":"application/json"},method=method)
    return U.urlopen(q,timeout=timeout)
def view(): return dict(S,cap=setup.load().get("compact") or setup.CAPS[1],caps=setup.CAPS,agent={k:AGENT[k] for k in("name","job")},waiting=[dict(c=c,text=clean(w)) for c,w in waiting],stuck=S["state"]=="working" and time.time()-S["last"]>STUCK,time=time.time())
def push(kind,d):
    m=f"event: {kind}\ndata: {json.dumps(d,ensure_ascii=False)}\n\n".encode()
    for q in subs[:]:
        try: q.put_nowait(m)
        except queue.Full: subs.remove(q)
def state(**k):
    with L: S.update(k); push("state",view())
def add(kind,text,save=True,**k):
    with L:
        its=chats.items(S["chat"]); it=dict(id=max((i["id"] for i in its),default=0)+1,c=S["chat"],t=time.time(),kind=kind,text=clean(text),**k); its.append(it); push("item",it)
        if save: chats.keep(it)
        return it
def edit(it,save=False,**k):
    with L:
        it.update(k); push("item",it)
        if save: chats.keep(it)
def listed(): push("chats",chats.view())
def measure(c):
    """Show new token numbers, and a line in the conversation when Hermes compacted it."""
    with L:
        changed,new=chats.meter(c)
        for s in new:
            if S["chat"]==c: add("sum",tr("sum_done",chats_k(s.get("before")),chats_k(s.get("after"))) if s.get("before") else tr("sum_plain"),sum=s["id"])
    if changed: listed()
def chats_k(n): return f"{n/1000:.1f}k" if n and n>=1000 else str(n or 0)

CREWLOG=chats.METER/"crew.jsonl"   # written by the kit-meter plugin
def crew():
    """Show teammates starting, working and handing in."""
    with L:
        c=S["chat"]; its=CREWLOG.read_text(encoding="utf-8").splitlines() if CREWLOG.exists() else []
        for l in its[S.get("_crew",0):]:
            try: e=json.loads(l)
            except ValueError: break   # still being written
            S["_crew"]=S.get("_crew",0)+1; S["last"]=time.time(); m=mates.get(e["sid"])
            if e["is"]=="start": chats.kid(c,e["sid"]); mates[e["sid"]]=dict(it=add("mate",e["goal"][:300],save=False,n=len(mates)+1,busy=True,now=tr("n_start")),seen=None)
            elif m and e["is"]=="end" and m["it"]["busy"]: edit(m["it"],True,busy=False,bad=not e["ok"],now=tr("mate_ok") if e["ok"] else tr("mate_bad"))
            elif m and e["is"]=="stop": edit(m["it"],True,busy=False,bad=not e["ok"],now=tr("mate_ok") if e["ok"] else tr("mate_bad"),detail=clean(e["said"])[:4000])
            else: continue
            left=sum(x["it"]["busy"] for x in mates.values())
            if S["state"] in("working","ask"): state(now=tr("n_crew",left) if left else tr("n_think"))
        for sid,m in mates.items():
            d=chats.now(sid) if m["it"]["busy"] else None
            if d and d!=m["seen"]: m["seen"]=d; S["last"]=time.time(); edit(m["it"],now=say(d["tool"],0,fname(d["what"]) if d["tool"] in FILES else clean(d["what"])[:90]))
def follow(run):
    talk=None; buf=""; tools={}
    def hush():
        nonlocal talk,buf
        if talk: edit(talk,True,text=clean(buf).strip(),live=False)
        talk=None; buf=""
    with api(f"/v1/runs/{run}/events",timeout=900) as f:
        for line in f:
            if not line.startswith(b"data:"): continue
            try: e=json.loads(line[5:])
            except ValueError: continue
            k=e.get("event",""); S["last"]=time.time()
            with L: raw.append((S["chat"],clean(json.dumps(e,ensure_ascii=False))[:1500])); del raw[:-600]
            if k=="message.delta":
                buf+=e.get("delta","")
                if not buf.strip(): continue
                if not talk: talk=add("say",buf,save=False,live=True); state(now=tr("n_say"))
                else: edit(talk,text=clean(buf).strip())
            elif k=="message.interim" and not e.get("already_streamed"): hush(); add("say",e.get("text",""))
            elif k=="tool.started":
                hush(); p=e.get("preview") or ""; n=fname(p) if e["tool"] in FILES else clean(p)[:90]; a,b=say(e["tool"],0,n),say(e["tool"],1,n)
                it=add("do",a[:1].upper()+a[1:],save=False,busy=True,detail=clean(p)[:600] if e["tool"]=="terminal" else "",file=n if e["tool"] in("write_file","patch") else "")
                tools[e.get("tool_call_id")]=(it,b); state(steps=S["steps"]+1,now=a)
            elif k=="tool.completed":
                it,b=tools.pop(e.get("tool_call_id"),(None,"")); bad=e.get("error"); pv=clean(e.get("preview"))[:600]
                if it: edit(it,True,busy=False,bad=bool(bad),text=(tr("denied") if S.get("_no") else tr("bad")) if bad else b,detail=(it.get("detail","")+("\n\n"+tr("result")+"\n"+pv if pv else "")).strip(),file="" if bad else it.get("file",""))
                S["_no"]=False; state(now=tr("n_think"))
            elif k=="approval.request":
                hush(); cmd,why=str(e.get("command") or ""),str(e.get("description") or "").strip(); scr=cmd.startswith("computer_use:")
                it=add("ask",tr("ask"),detail=clean(cmd[13:].strip() if scr else cmd),why=tr("w_screen") if scr else T.get("w_"+why.lower(),clean(why)))
                pid,gen=e.get("request_id") or e.get("prompt_id"),e.get("execution_generation")
                try:
                    for c in json.load(api(f"/v1/runs/{run}")).get("pending_controls") or []: pid,gen=c.get("prompt_id") or c.get("request_id") or pid,c.get("execution_generation",gen)
                except Exception: pass
                S["_ask"]=(it,pid,gen); state(state="ask",ask=dict(what=it["detail"],why=it["why"],more=scr),now=tr("n_ask"))
            elif k=="approval.responded": state(state="working",ask=None,now=tr("n_go"))
            elif k in("run.completed","run.failed","run.cancelled","run.interrupted"):
                out=(e.get("output") or "").strip(); said=buf.strip(); hush(); return finish(k[4:],out if out and out!=said and not said.endswith(out) else "",e)
    finish(json.load(api(f"/v1/runs/{run}")).get("status","failed"),"",{})
def finish(how,out,e):
    crew()
    for m in mates.values():
        if m["it"].get("busy"): edit(m["it"],True,busy=False,bad=True,now=tr("mate_bad"))
    mates.clear()
    if out: add("say",out)
    sec=int(time.time()-S["start"])
    txt={"completed":tr("e_done",sec//60,sec%60),"cancelled":tr("e_cancel")}.get(how,tr("e_fail"))
    add("end",txt,ok=how!="failed" and how!="interrupted",detail=clean(e.get("error") or "")); sid=e.get("session_id")
    try: sid=json.load(api(f"/v1/runs/{S['run']}")).get("session_id") or sid
    except Exception: pass
    measure(S["chat"]); chats.ended(S["chat"],sid); listed(); state(state={"completed":"done","cancelled":"stopped"}.get(how,"failed"),ask=None,now=txt,run="")
def worker():
    while True:
        wake.wait(1); wake.clear()
        with L: job=waiting.pop(0) if waiting and not S["paused"] and not S.get("_cfg") and S["state"] not in("working","ask","stopping") else None
        if not job: continue
        c,job=job
        with L:
            if c not in chats.idx: continue
            state(state="working",task=clean(job),now=tr("n_start"),steps=0,start=time.time(),last=time.time(),run="",chat=c); chats.idx[c]["t"]=time.time(); add("task",job)
        listed(); mates.clear(); CREWLOG.unlink(missing_ok=True); S["_crew"]=0
        try:
            run=json.load(api("/v1/runs",{"input":job,"session_id":chats.idx[c]["sids"][-1],"instructions":AGENT["instructions"]}))["run_id"]; state(run=run); follow(run)
        except Exception as x:
            print("task error:",clean(repr(x)),flush=True)
            if S["run"]:
                try: api(f"/v1/runs/{S['run']}/stop",{})
                except Exception: pass
            finish("failed","",{"error":tr("e_link")})
def tick():
    was=False
    while True:
        time.sleep(1); now=view()["stuck"]
        if S["state"] in("working","ask"): measure(S["chat"])
        if S["state"] in("working","ask","stopping"): crew()
        if now!=was: push("state",view()); was=now

def restart():
    """Load a changed AI choice: the gateway reads its config only at start."""
    global child
    gateway.kill(child); child=gateway.start()
    for _ in range(90):
        if up(): return True
        if child.poll() is not None: return False
        time.sleep(1)
    return False
def try_ai(which):
    test.update(state="run",why="",detail="")
    try:
        prov=setup.target(which); setup.config(prov,setup.load().get("model") if setup.load().get("which")==which else ""); ok=restart()
        if ok:
            ps=json.load(api("/api/model/options",timeout=90))["providers"]; ms=next((p.get("models") or [] for p in ps if p.get("slug")==prov),[]); ms=[m if isinstance(m,str) else m.get("id") for m in ms]
            if not ms: test.update(state="bad",why="bad_key",detail=""); return
            model=next((m for w in("sonnet","terra","flash","chat") for m in ms if w in m),ms[0]); setup.config(prov,model); ok=restart()
        if not ok: test.update(state="bad",why="test_fail"); return
        run=json.load(api("/v1/runs",{"input":"Reply with exactly: OK","instructions":"Reply with exactly OK. Do not use tools."}))["run_id"]; end=time.time()+120
        while time.time()<end:
            j=json.load(api(f"/v1/runs/{run}"))
            if j["status"] in("completed","failed","cancelled","interrupted"): break
            time.sleep(1)
        try: api("/api/sessions/"+run,method="DELETE").read()   # the test is not a conversation
        except Exception: pass
        (chats.METER/(run+".json")).unlink(missing_ok=True); out=str(j.get("output") or ""); err=str(j.get("error") or "")
        if j["status"]=="completed" and re.search(r"\bOK\b",out[:40]): setup.save(which=which,provider=prov,model=model); test.update(state="ok")
        else: test.update(state="bad",why=setup.why(err+" "+out) if j["status"]!="running" else "no_net",detail=clean(err or out)[:400])
    except Exception as x: print("test error:",clean(repr(x)),flush=True); test.update(state="bad",why=setup.why(repr(x)))
def guide(p,d):
    if S["state"] in("working","ask","stopping"): return tr("x_busy")
    if p=="/setup/lang":
        if d.get("lang") not in setup.langs(): return tr("x_ref")
        setup.save(lang=d["lang"]); reload_words(); state(now=""); return ""
    if p=="/setup/login":
        if d.get("kind")!="chatgpt": return tr("x_ref")
        setup.begin(d["kind"]); return ""
    if p=="/setup/cancel": setup.cancel(); return ""
    if p=="/setup/key":
        if d.get("which") not in setup.KEYS: return tr("x_ref")
        return "" if setup.put_key(d["which"],str(d.get("key") or "")) else tr("bad_format")
    if p=="/setup/test":
        w=d.get("which")
        if w not in("chatgpt",*setup.KEYS): return tr("x_ref")
        if test["state"]!="run": test.update(state="run"); threading.Thread(target=try_ai,args=(w,),daemon=True).start()
        return ""
    if p=="/setup/screen":
        k=setup.load()
        if not k.get("which") or setup.screen["state"]=="run" or S.get("_cfg"): return tr("x_busy")
        def use(ok):
            if ok or d.get("on") is not True:
                S["_cfg"]=True
                try: setup.save(screen=bool(ok)); setup.config(k["provider"],k["model"]); reload_words(); return restart()
                finally: S["_cfg"]=False
            return False
        if d.get("on") is True: setup.get_screen(use)
        else: use(False); setup.screen["state"]=""
        return ""
    if p=="/setup/card":
        if d.get("card") not in setup.CARDS or not setup.load().get("which"): return tr("x_ref")
        setup.save(card=d["card"],name=re.sub(r"\s+"," ",str(d.get("name") or "")).strip()[:20],done=True); reload_words(); state(now=""); return ""
    return tr("x_ref")
def forget(c):
    """Delete a conversation here and in Hermes. Files the helper made stay. If Hermes cannot delete it, keep it and say so."""
    with L:
        if c not in chats.idx: return tr("x_chat")
        if S["chat"]==c and S["state"] in("working","ask","stopping"): return tr("x_chat_busy")
        waiting[:]=[w for w in waiting if w[0]!=c]
    for sid in chats.idx[c]["sids"]:
        try: api("/api/sessions/"+sid,method="DELETE").read()
        except urllib.error.HTTPError as x:
            if x.code!=404: print("delete refused:",x.code,flush=True); return tr("x_del")
        except Exception: return tr("x_del")
    with L:
        chats.drop(c); raw[:]=[x for x in raw if x[0]!=c]
        if S["chat"]==c: S.update(chat="",task="",state="idle",now="")
    if S["state"] not in("working","ask","stopping"): chats.scrub()
    listed(); state(); return ""
def act(p,d):
    if p.startswith("/setup/"): return guide(p,d)
    if not setup.load().get("done"): return tr("x_ref")
    text=str(d.get("text") or "").strip()[:8000]
    if p=="/task":
        if not text: return tr("x_text")
        c=str(d.get("chat") or "")
        with L:
            if c and c not in chats.idx: return tr("x_chat")
            c=c or chats.new(clean(chats.title(text))); waiting.append((c,text))
        listed(); wake.set(); state(); return {"chat":c}
    if p=="/chat/rename":
        c,n=d.get("chat"),re.sub(r"\s+"," ",str(d.get("title") or "")).strip()[:60]
        if c not in chats.idx or not n: return tr("x_chat" if n else "x_name")
        with L: chats.idx[c]["title"]=clean(n); chats.save()
        listed(); return ""
    if p=="/chat/delete": return forget(d.get("chat"))
    if p=="/compact":   # when to compact; Hermes reads it only at start
        k=setup.load()
        if d.get("cap") not in setup.CAPS: return tr("x_ref")
        with L:
            if S["state"] in("working","ask","stopping") or S.get("_cfg"): return tr("x_busy")
            S["_cfg"]=True
        try: setup.save(compact=d["cap"]); setup.config(k["provider"],k["model"]); ok=restart()
        finally: S["_cfg"]=False
        state(); return "" if ok else tr("x_conn")
    if p=="/unqueue":
        with L:
            i=d.get("i",-1)
            if isinstance(i,int) and 0<=i<len(waiting): waiting.pop(i)
        state(); return ""
    if p=="/pause": state(paused=not S["paused"]); wake.set(); return ""
    run=S["run"]
    if not run: return tr("x_idle")
    if p=="/steer":
        if not text: return tr("x_steer")
        if d.get("chat")!=S["chat"]: return tr("x_past")
        api(f"/v1/runs/{run}/steer",{"input":text}).read(); add("me",text); return ""
    if p=="/stop": api(f"/v1/runs/{run}/stop",{}).read(); state(state="stopping",ask=None,now=tr("n_stop")); return ""
    if p=="/answer":
        it,pid,gen=S.get("_ask") or (None,None,None)
        if S["state"]!="ask" or not it: return tr("x_done")
        yes=d.get("yes") is True; S["_no"]=not yes; b={"choice":("session" if d.get("all") is True and (S.get("ask") or {}).get("more") else "once") if yes else "deny"}
        if pid: b["request_id"]=pid
        if gen is not None: b["execution_generation"]=gen
        api(f"/v1/runs/{run}/approval",b).read(); edit(it,True,answer=tr("ans_yes") if yes else tr("ans_no")); state(state="working",ask=None,now=tr("n_go")); return ""
    return tr("x_ref")

class H(BaseHTTPRequestHandler):
    protocol_version="HTTP/1.1"
    def log_message(self,*a): pass
    def out(self,c,b,t="application/json; charset=utf-8"):
        b=b if isinstance(b,bytes) else json.dumps(b,ensure_ascii=False).encode(); self.send_response(c); self.send_header("Content-Type",t); self.send_header("Content-Length",str(len(b))); self.send_header("Cache-Control","no-store"); self.send_header("X-Content-Type-Options","nosniff"); self.end_headers(); self.wfile.write(b)
    def ok(self): return self.headers.get("Host") in(f"127.0.0.1:{PORT}",f"localhost:{PORT}")   # keeps other websites from using this desk through the browser
    def do_GET(self):
        if not self.ok(): return self.out(403,{"error":tr("x_local")})
        p=self.path.split("?")[0]
        if p in("/","/setup"): return self.out(200,(R/("panel.html" if p=="/" and setup.load().get("done") else "setup.html")).read_bytes(),"text/html; charset=utf-8")
        if p=="/words": return self.out(200,T)
        if p=="/setup/state":
            k=setup.load()
            return self.out(200,dict(langs=setup.langs(),hint=setup.hint(),engine=bool(gateway.python()),kit={x:k.get(x) for x in("lang","which","card","name","done")},login={x:setup.login[x] for x in("state","kind","url","code")},test=test,screen=dict(setup.screen,on=bool(k.get("screen"))),keys={i:[v[0],v[3]] for i,v in setup.KEYS.items()},cards=setup.cards()))
        if p=="/raw":
            with L: return self.out(200,"\n".join(x for _,x in raw[-300:]).encode(),"text/plain; charset=utf-8")
        if p.startswith("/summary/"):
            t=chats.summary(*(p[9:].split("/")+[""])[:2]); return self.out(200,clean(t).encode(),"text/plain; charset=utf-8") if t is not None else self.out(404,{"error":tr("x_chat")})
        if p.startswith("/file/"):
            from urllib.parse import unquote
            f=(W/unquote(p[6:])).resolve()
            if W not in f.parents or not f.is_file(): return self.out(404,{"error":tr("x_file")})
            return self.out(200,f.read_bytes()[:2_000_000],"text/plain; charset=utf-8")
        if p!="/stream": return self.out(404,{"error":tr("x_ref")})
        q=queue.Queue(2000)
        with L:
            v=chats.view(); c=self.path.partition("?c=")[2]
            if c not in chats.idx and c!="new": c=v[0]["id"] if v else "new"
            first=f"event: all\ndata: {json.dumps(dict(state={k:x for k,x in view().items() if k[0]!='_'},chats=v,chat='' if c=='new' else c,items=[] if c=='new' else chats.items(c)[-600:]),ensure_ascii=False)}\n\n".encode(); subs.append(q)
        self.send_response(200); self.send_header("Content-Type","text/event-stream; charset=utf-8"); self.send_header("Cache-Control","no-store"); self.send_header("Connection","close"); self.end_headers(); self.close_connection=True
        try:
            self.wfile.write(first); self.wfile.flush()
            while True:
                try: m=q.get(timeout=15)
                except queue.Empty: m=b": keep\n\n"
                self.wfile.write(m); self.wfile.flush()
        except OSError: pass
        finally:
            with L:
                if q in subs: subs.remove(q)
    def do_POST(self):
        if not self.ok() or self.headers.get("X-Kit")!="1": return self.out(403,{"error":tr("x_local")})
        if self.path=="/quit": self.out(200,{}); threading.Thread(target=self.server.shutdown,daemon=True).start(); return
        try: d=json.loads(self.rfile.read(min(int(self.headers.get("Content-Length") or 0),100_000)) or b"{}"); e=act(self.path,d)
        except urllib.error.HTTPError as x: e=tr("x_past") if x.code==409 else tr("x_ref")
        except Exception as x: print("action error:",clean(repr(x)),flush=True); e=tr("x_conn")
        self.out(*((200,dict(e,error="")) if isinstance(e,dict) else (400 if e else 200,{"error":e})))
_v=view
def view(): return {k:v for k,v in _v().items() if k[0]!="_"}

def with_parent(srv,pid):
    """Stop together with the app window that started this panel, even if that window was killed."""
    import ctypes as C
    k=C.WinDLL("kernel32"); k.OpenProcess.restype=C.c_void_p; h=k.OpenProcess(0x100000,False,pid)
    if h: k.WaitForSingleObject(C.c_void_p(h),0xFFFFFFFF); srv.shutdown()
def up():
    try: return json.load(U.urlopen(API+"/health",timeout=3))["status"]=="ok"
    except Exception: return False
def main():
    global child
    W.mkdir(parents=True,exist_ok=True); reload_words(); chats.load(tr("old_chat"))
    if setup.load().get("done") and gateway.python():
        chats.scrub(); setup.config(setup.load()["provider"],setup.load()["model"])   # settings of this kit version
        print("Starting Hermes...",flush=True)
        if not restart(): print("Hermes did not start. See",gateway.LOGS/"gateway.txt",flush=True)
    for f in(worker,tick): threading.Thread(target=f,daemon=True).start()
    srv=ThreadingHTTPServer(("127.0.0.1",PORT),H); url=f"http://127.0.0.1:{PORT}"; print(url,flush=True)
    if os.environ.get("KIT_PARENT"): threading.Thread(target=with_parent,args=(srv,int(os.environ["KIT_PARENT"])),daemon=True).start()
    if "--open" in sys.argv: import webbrowser; webbrowser.open(url)
    try: srv.serve_forever()
    except KeyboardInterrupt: pass
    finally: setup.cancel(); gateway.kill(child)
if __name__=="__main__": main()
