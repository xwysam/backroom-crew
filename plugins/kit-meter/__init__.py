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

def register(ctx):
    for name, f in (("pre_api_request", before_call), ("post_api_request", after_call), ("post_auxiliary_call", after_helper_call), ("post_compaction", compacted)): ctx.register_hook(name, f)
