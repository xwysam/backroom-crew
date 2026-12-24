"""Read-only observer. One small file per session in <home>/kit-meter; the desk reads and deletes them."""
import hashlib, json, re, threading, time
from hermes_constants import get_hermes_home
L = threading.RLock(); pending = {}

def _file(sid): return get_hermes_home() / "kit-meter" / (re.sub(r"[^\w-]", "_", str(sid))[:120] + ".json")
def _load(sid):
    try: return json.loads(_file(sid).read_text(encoding="utf-8"))
    except (OSError, ValueError): return dict(context=0, total=0, cached=0, next="", sums=[])
def _save(sid, d):
    f = _file(sid); f.parent.mkdir(parents=True, exist_ok=True); t = f.with_suffix(".tmp"); t.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8"); t.replace(f)
def _n(u, *keys): return next((int(u[k]) for k in keys if isinstance(u.get(k), (int, float))), 0)

def _summary(message):
    try: from agent.compaction_display import compaction_summary
    except ImportError:   # Hermes before 1.1
        from session_rules.turns import is_compaction_summary_message
        from agent.context_compressor import ContextCompressor
        if not is_compaction_summary_message(message): return ""
        c = message.get("content"); c = c if isinstance(c, str) else "\n".join(p.get("text", "") for p in c or [] if isinstance(p, dict))
        return ContextCompressor._strip_summary_prefix(c).strip()
    return (compaction_summary(message) or {}).get("summary") or ""

def before_call(session_id="", conversation_history=None, **_):
    text = next((s for m in reversed(conversation_history or []) if isinstance(m, dict) and (s := _summary(m))), "")
    if not session_id or not text: return
    key = hashlib.sha256(text.encode()).hexdigest()[:12]
    with L:
        d = _load(session_id); p = pending.pop(session_id, None)
        if any(s["id"] == key for s in d["sums"]) or (p is None and d.get("seen") == key): return
        d["seen"] = key; d["sums"].append(dict(id=key, t=time.time(), text=text, before=(p or {}).get("context") or d["context"], after=0)); _save(session_id, d)
def after_call(session_id="", usage=None, **_):
    if not session_id or not isinstance(usage, dict): return
    with L:
        d = _load(session_id); inp, out = _n(usage, "prompt_tokens", "input_tokens"), _n(usage, "output_tokens", "completion_tokens")
        if d["sums"] and not d["sums"][-1]["after"]: d["sums"][-1]["after"] = inp   # real numbers, from the calls before and after
        d.update(context=inp + out, total=d["total"] + inp + out, cached=d["cached"] + _n(usage, "cache_read_tokens")); _save(session_id, d)
def after_helper_call(session_id="", usage=None, **_):   # for example the call that writes the summary
    if not session_id or not isinstance(usage, dict): return
    with L: d = _load(session_id); d["total"] += _n(usage, "prompt_tokens", "input_tokens") + _n(usage, "output_tokens", "completion_tokens"); _save(session_id, d)
def compacted(session_id="", old_session_id="", kind="", **_):
    if kind not in ("summarize", "provider_native", None, ""): return
    with L:
        pending[session_id] = dict(context=_load(old_session_id or session_id)["context"])
        if old_session_id and old_session_id != session_id: d = _load(old_session_id); d["next"] = session_id; _save(old_session_id, d)

waits = False
def doing(session_id="", tool_name="", args=None, **_):   # what each teammate is doing now
    try:
        a = args if isinstance(args, dict) else {}; f = _file(session_id).with_suffix(".now"); f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(dict(tool=tool_name, what=str(a.get("path") or a.get("query") or a.get("pattern") or a.get("url") or "")[:200]), ensure_ascii=False), encoding="utf-8")
    except Exception: pass   # never hold up a tool
    if tool_name == "delegate_task" and not waits: return {"action": "block", "message": "Teammates are not available in this version. Do the work yourself."}

kids = set()
def crew(**d):   # one line per event; the desk reads them
    f = _file("x").with_name("crew.jsonl"); f.parent.mkdir(parents=True, exist_ok=True)
    with L, f.open("a", encoding="utf-8") as o: o.write(json.dumps(d, ensure_ascii=False) + "\n")
def mate_start(child_session_id="", child_goal="", **_): kids.add(child_session_id); crew(**{"is": "start"}, sid=str(child_session_id), goal=str(child_goal or ""))
def mate_end(session_id="", completed=True, interrupted=False, **_):
    if session_id in kids: kids.discard(session_id); crew(**{"is": "end"}, sid=session_id, ok=bool(completed) and not interrupted)
def mate_stop(child_session_id="", child_summary="", child_status="", **_): crew(**{"is": "stop"}, sid=str(child_session_id), ok=child_status == "completed", said=str(child_summary or ""))

def wait_for_teammates():
    """Hermes normally lets teammates finish in the background after the lead has answered. The desk shows one task from start to end, so the lead waits."""
    global waits
    from contextvars import ContextVar
    from importlib import import_module as load
    for config, tool in (("agent.subagents.config", "tools.delegate_task_tool"), ("tools.delegate_tool_config", "tools.delegate_tool")):   # newer and older Hermes
        try:
            c, t = load(config), load(tool); c._GATEWAY_DELEGATION_INLINE, t.session_joins_delegation   # both must exist
            c._GATEWAY_DELEGATION_INLINE = ContextVar("kit_delegation_inline", default=True)   # what the lead is told about delegate_task
            t.session_joins_delegation = lambda agent: True   # what really happens
            waits = True; return
        except (ImportError, AttributeError): pass
    print("kit-meter: this Hermes version cannot make the lead wait, so teammates are off", flush=True)

def register(ctx):
    wait_for_teammates(); ctx.register_hook("pre_tool_call", doing)
    for name, f in (("subagent_start", mate_start), ("on_session_end", mate_end), ("subagent_stop", mate_stop), ("pre_api_request", before_call), ("post_api_request", after_call), ("post_auxiliary_call", after_helper_call), ("post_compaction", compacted)): ctx.register_hook(name, f)
