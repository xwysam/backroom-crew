"""Conversations: one small file each in home/chats, plus an index. The AI's own memory of a conversation is a Hermes session with the same id."""
import json, re, secrets, sqlite3, threading, time
import gateway
D=gateway.HOME/"chats"; IDX=D/"index.json"; OLD=gateway.HOME/"kit-logs"/"history.jsonl"; L=threading.RLock(); idx={}; mem={}
METER=gateway.HOME/"kit-meter"; SCRUB=D/"scrub.flag"
def save():
    with L: t=IDX.with_suffix(".tmp"); t.write_text(json.dumps(idx,ensure_ascii=False,indent=1),encoding="utf-8"); t.replace(IDX)
def title(text,n=26):
    s=re.split(r"[。！？!?\n]|\.\s",text.strip())[0].strip() or text.strip(); s=re.sub(r"\s+"," ",s); return s if len(s)<=n else s[:n].rstrip()+"…"
def new(name):
    with L: c="chat_"+secrets.token_hex(8); idx[c]=dict(title=name,t=time.time(),sids=[c],sums=[],context=0,total=0); mem[c]=[]; save(); return c
def items(c):
    """Every line is an item; a later line with the same id replaces the earlier one."""
    with L:
        if c not in mem:
            seen={}; f=D/f"{c}.jsonl"
            for l in f.read_text(encoding="utf-8").splitlines() if f.exists() else []:
                try: i=json.loads(l); seen[i["id"]]=i
                except (ValueError,KeyError): pass
            for i in seen.values(): i.update(old=True,c=c); i.pop("busy",None); i.pop("live",None)
            mem[c]=list(seen.values())
        return mem[c]
def keep(i):
    with (D/f"{i['c']}.jsonl").open("a",encoding="utf-8") as f: f.write(json.dumps(i,ensure_ascii=False)+"\n")
def ended(c,sid):
    """After a task: write the file once without the in-between lines."""
    with L:
        if c not in idx: return
        its=[i for i in items(c) if not i.get("live")]; (D/f"{c}.jsonl").write_text("".join(json.dumps(i,ensure_ascii=False)+"\n" for i in its),encoding="utf-8")
        d=idx[c]; d["t"]=time.time()
        if sid and sid not in d["sids"]: d["sids"].append(sid)
        save()
def meter(c):
    """Read what the kit-meter plugin wrote. Returns (changed, new summaries). Hermes may continue a compacted conversation under a new session id."""
    with L:
        if c not in idx: return False,[]
        d=idx[c]; total=0; new=[]; i=0; now=d.get("context",0)
        while i<len(d["sids"]):
            try: m=json.loads((METER/(d["sids"][i]+".json")).read_text(encoding="utf-8"))
            except (OSError,ValueError): i+=1; continue
            total+=m["total"]; now=m["context"] or now; new+=[s for s in m["sums"] if s["after"] and s["id"] not in d["sums"]]
            if m.get("next") and m["next"] not in d["sids"]: d["sids"].append(m["next"])
            i+=1
        for k in d.get("kids",[]):   # teammates
            try: total+=json.loads((METER/(k+".json")).read_text(encoding="utf-8"))["total"]
            except (OSError,ValueError): pass
        for s in new: (D/f"{c}.{s['id']}.md").write_text(s["text"],encoding="utf-8"); d["sums"].append(s["id"])
        changed=bool(new) or (now,total)!=(d.get("context"),d.get("total")); d.update(context=now,total=total)
        if changed: save()
        return changed,new
def summary(c,s):
    with L: return (D/f"{c}.{s}.md").read_text(encoding="utf-8") if c in idx and s in idx[c]["sums"] else None
def drop(c):
    with L:
        d=idx.pop(c); seen=False
        for s in d["sids"]+d.get("kids",[]):
            for x in(".json",".now"): (METER/(s+x)).unlink(missing_ok=True)
            for f in (METER/"shots").glob(s+"~*"): f.unlink(missing_ok=True); seen=True
        if seen:   # Hermes keeps its own copies of these pictures
            for f in (gateway.HOME/"cache"/"images").glob("computer_use_*"): f.unlink(missing_ok=True)
        for f in D.glob(c+".*"): f.unlink(missing_ok=True)
        mem.pop(c,None); SCRUB.touch(); save()
def scrub():
    """Deleted text stays in the free space of Hermes's database until the file is rewritten. Only call this while no task runs."""
    f=gateway.HOME/"state.db"
    if not SCRUB.exists(): return True
    try:
        if f.exists():
            b=sqlite3.connect(f,timeout=20,isolation_level=None)
            try:
                for (n,) in b.execute("select name from sqlite_master where type='table' and sql like '%using fts5%'").fetchall():
                    try: b.execute(f'insert into "{n}"("{n}") values(\'optimize\')')
                    except sqlite3.Error: pass
                try: b.execute("delete from state_meta where key like 'gateway.admission.result.v1.%'")   # Hermes keeps finished answers here
                except sqlite3.Error: pass
                b.execute("vacuum"); b.execute("pragma wal_checkpoint(truncate)").fetchall()
            finally: b.close()
        SCRUB.unlink(); return True
    except sqlite3.Error as x: print("scrub later:",x,flush=True); return False
def kid(c,sid):
    with L:
        if c in idx and sid and sid not in idx[c].setdefault("kids",[]): idx[c]["kids"].append(sid); save()
def view():
    with L: return [dict(id=c,title=d["title"],t=d["t"],context=d.get("context",0),total=d.get("total",0),sums=len(d["sums"])) for c,d in sorted(idx.items(),key=lambda x:-x[1]["t"])]
def load(old_name):
    D.mkdir(parents=True,exist_ok=True)
    try: idx.update(json.loads(IDX.read_text(encoding="utf-8")))
    except (OSError,ValueError):
        for f in D.glob("chat_*.jsonl"): idx[f.stem]=dict(title=next((title(i["text"]) for i in items(f.stem) if i["kind"]=="task"),old_name),t=f.stat().st_mtime,sids=[f.stem],sums=[],context=0,total=0)
    if OLD.exists(): c=new(old_name); OLD.replace(D/f"{c}.jsonl"); mem.pop(c)
    save()
