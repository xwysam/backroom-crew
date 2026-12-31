"""Read-only observer. One small file per session in <home>/kit-meter; the desk reads and deletes them."""
import base64, hashlib, io, json, os, re, threading, time, urllib.error, urllib.request
from hermes_constants import get_hermes_home
from . import slim as light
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
def spend(provider, n, model=""):   # tokens per company, per model and day, for the page with the AIs
    f = _file("x").with_name("spent.json")
    try: d = json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError): d = {}
    day = d.setdefault(time.strftime("%Y-%m-%d"), {}); p = str(provider or "?")
    for k in [p] + ([p + "|" + str(model)] if model else []): day[k] = day.get(k, 0) + n
    for k in sorted(d)[:-31]: del d[k]
    f.parent.mkdir(parents=True, exist_ok=True); t = f.with_suffix(".tmp"); t.write_text(json.dumps(d), encoding="utf-8"); t.replace(f)
def after_call(session_id="", usage=None, provider="", model="", **_):
    if not session_id or not isinstance(usage, dict): return
    with L:
        try: spend(provider, _n(usage, "prompt_tokens", "input_tokens") + _n(usage, "output_tokens", "completion_tokens"), model)
        except Exception: pass   # a counter must never disturb the work
        d = _load(session_id); inp, out = _n(usage, "prompt_tokens", "input_tokens"), _n(usage, "output_tokens", "completion_tokens")
        if d["sums"] and not d["sums"][-1]["after"]: d["sums"][-1]["after"] = inp   # real numbers, from the calls before and after
        d.update(context=inp + out, total=d["total"] + inp + out, cached=d["cached"] + _n(usage, "cache_read_tokens")); _save(session_id, d)
def after_helper_call(session_id="", usage=None, **_):   # for example the call that writes the summary
    if not session_id or not isinstance(usage, dict): return
    with L: d = _load(session_id); d["total"] += _n(usage, "prompt_tokens", "input_tokens") + _n(usage, "output_tokens", "completion_tokens"); _save(session_id, d)
def compacted(session_id="", old_session_id="", kind="", **_):
    if old_session_id in cards: cards.add(session_id)
    if kind not in ("summarize", "provider_native", None, ""): return
    with L:
        pending[session_id] = dict(context=_load(old_session_id or session_id)["context"])
        if old_session_id and old_session_id != session_id: d = _load(old_session_id); d["next"] = session_id; _save(old_session_id, d)

waits = False; cards = set(); look = {}   # look: per session the size of the last picture and where its elements are
def spot(sid, a):   # where on the last picture this action happens, as two fractions
    d = look.get(sid) or {}; c = a.get("coordinate") or a.get("to_coordinate") or (d.get("at") or {}).get(str(a.get("element"))); w = d.get("size")
    if not w or not isinstance(c, (list, tuple)) or len(c) < 2 or not all(isinstance(x, (int, float)) for x in c[:2]): return None
    x, y = c[0] / w[0], c[1] / w[1]; return [round(x, 4), round(y, 4)] if 0 <= x <= 1 and 0 <= y <= 1 else None
def names(sid, r):
    """What the elements of the last look are called, and where they are: the desk asks the user before a click on Send or Delete."""
    t = str((r or {}).get("summary") or (r or {}).get("text_summary") or words(r)) if isinstance(r, dict) else str(r or ""); d = {}
    for i, q, w, *box in re.findall(r"""#(\d+) \S+ (?:'((?:[^'\\]|\\.)*)'|"([^"]*)").*?(?:@ \((-?[\d.]+), (-?[\d.]+), ([\d.]+), ([\d.]+)\)|$)""", t, re.M): d[i] = q or w
    if d: called[sid] = d
def label(sid, a):
    d = called.get(sid) or {}; e = a.get("element")
    if e is not None: return d.get(str(e), "")
    c, k = a.get("coordinate"), look.get(sid) or {}
    if not isinstance(c, (list, tuple)) or len(c) < 2: return ""
    near = [((x - c[0]) ** 2 + (y - c[1]) ** 2, i) for i, (x, y) in (k.get("at") or {}).items() if abs(x - c[0]) <= (k.get("half") or {}).get(i, (0, 0))[0] and abs(y - c[1]) <= (k.get("half") or {}).get(i, (0, 0))[1]]
    return d.get(min(near)[1], "") if near else ""
called = {}
def shot(sid, r):
    """Keep a small copy of the picture the AI got back, so that the desk can show it. It stays on this computer."""
    if not isinstance(r, dict): return ""
    m = r.get("meta") if isinstance(r.get("meta"), dict) else r; parts = [p for p in r.get("content") or [] if isinstance(p, dict)] if isinstance(r.get("content"), list) else []; raw = b""
    url = next((str((p.get("image_url") or {}).get("url") or "") for p in parts if p.get("type") == "image_url"), "")
    if url.startswith("data:image/"): raw = base64.b64decode(url.split(",", 1)[1])
    elif m.get("screenshot_path"):
        with open(m["screenshot_path"], "rb") as f: raw = f.read()
    if not raw: return ""
    k = m.get("bounds_scale") or 1; text = str(r.get("summary") or r.get("text_summary") or "")
    w, h = max(1, (m.get("width") or 1) * k), max(1, (m.get("height") or 1) * k); box = [(i, *map(float, v)) for i, *v in re.findall(r"#(\d+) .*?@ \((-?[\d.]+), (-?[\d.]+), ([\d.]+), ([\d.]+)\)", text)]; ox = oy = 0
    if box and (max(x + c for _, x, _, c, _ in box) > w * 1.02 or max(y + d for _, _, y, _, d in box) > h * 1.02): ox, oy = min(b[1] for b in box), min(b[2] for b in box)   # places on the whole screen: make them places in this window
    look[sid] = dict(size=[w, h], half={i: [c / 2, d / 2] for i, x, y, c, d in box}, at={i: [x - ox + c / 2, y - oy + d / 2] for i, x, y, c, d in box})
    try:
        from PIL import Image
        i = Image.open(io.BytesIO(raw)).convert("RGB"); i.thumbnail((1280, 1280)); o = io.BytesIO(); i.save(o, "JPEG", quality=80); raw = o.getvalue()
    except Exception: pass
    if not raw.startswith((b"\xff\xd8", b"\x89PNG")): return ""
    d = _file("x").with_name("shots"); d.mkdir(parents=True, exist_ok=True); n = re.sub(r"[^\w-]", "_", sid)[:120] + "~" + str(time.time_ns()) + (".jpg" if raw[:1] == b"\xff" else ".png"); (d / n).write_bytes(raw)
    for f in sorted(d.glob("*~*"), key=lambda f: f.name.rsplit("~", 1)[1])[:-120]: f.unlink(missing_ok=True)
    return n
KEYS = re.compile(r"pass(word|wort|code|phrase)|\bsecrets?\b|api[ _-]?keys?\b|\btokens?\b|credential|\.env\b|private[ _-]?key|recovery (key|code|phrase)|seed phrase|\bid_(rsa|ed25519)\b|\.(pem|kdbx|ppk|pfx)\b|keepass|bitwarden|密码|密碼|密钥|密鑰|金鑰|口令|助记词|助記詞|パスワード|비밀번호|contraseñ|mots? de passe|\bsenhas?\b|\bsk-\w|\bgh[pos]_\w|\bAIza\w", re.I)
def words(r):
    """Every piece of text in a tool result, without the picture itself."""
    if isinstance(r, str):
        try: d = json.loads(r)
        except ValueError: d = None
        return words(d) if isinstance(d, (dict, list)) else "" if r.startswith("data:") else r + "\n"
    if isinstance(r, dict): return "".join((f"window_title: {v}\n" if k == "window_title" else words(v)) for k, v in r.items())
    return "".join(map(words, r)) if isinstance(r, (list, tuple)) else ""
def private(r):
    """Does this picture show a window that seems to hold passwords or keys? Told by the window's title and the names of its tabs."""
    names = [x for g in re.findall(r"""window=(?:'(.*)'|"(.*)")|^window_title: (.*)|TabItem '(.*)'""", words(r), re.M) for x in g if x]
    return any(KEYS.search(n) or any(re.search("[a-z]", w) and re.search("[A-Z]", w) and re.search("[0-9]", w) for w in re.findall(r"[A-Za-z0-9_-]{28,}", n)) for n in names)
SOCIAL = re.compile(r"facebook|instagram|reddit|twitter|/ X\b|\bthreads\b|linkedin|tiktok|pinterest|tumblr|bluesky|mastodon|youtube studio|微博|小红书|抖音|哔哩哔哩|bilibili|知乎|\bgemini\b|meta ai|\bmuse\b", re.I)
DOC = re.compile(r"\.(docx?|xlsx?|pptx?|txt|md|csv|pdf|png|jpe?g|mp4|py|html?)\b", re.I); BROWSER = re.compile(r"chrome|edge|firefox|brave|opera|vivaldi|safari|chromium", re.I)   # a document about Facebook is not Facebook
seat = {}   # per session the title of the window the AI looked at last
def window(r): return next((x for g in re.findall(r"""window=(?:'(.*)'|"(.*)")|^window_title: (.*)""", words(r), re.M) for x in g if x), "")
def stays(sid, a):
    """Clicking and typing on a social website needs the user's yes, which the desk keeps."""
    w = seat.get(sid, "")
    if a.get("action") in ("capture", "wait", "scroll", "list_apps", "list_windows", "focus_app") or not SOCIAL.search(w) or DOC.search(w) and not BROWSER.search(w): return ""
    r = desk("/post/may", dict(window=w, text=a.get("text") or a.get("value") or "")); return "" if r.get("go") else str(r.get("why") or "The desk did not answer. Do not click here.")
HIDDEN = "Not shown to you: this window, or one of its tabs, seems to hold passwords or keys. The picture was thrown away. Do not try to look at this window in another way. Tell the user which program it is, and ask them to close that window or tab first, or to use a different program."
def hide(tool_name="", result=None, **_):
    """The picture goes no further: not to the AI, not into the log."""
    if tool_name != "computer_use" or not private(result): return None
    for f in re.findall(r"[A-Za-z]:[^\"'<>|*?\n]+?computer_use_\w+\.\w+", words(result)):
        try: os.remove(f)
        except OSError: pass
    return json.dumps(dict(error=HIDDEN))
def short(v, n):   # enough to read; pictures and long blobs are left out
    if isinstance(v, dict): return {str(k)[:60]: short(x, n) for k, x in list(v.items())[:20]}
    if isinstance(v, list): return [short(x, n) for x in v[:12]]
    return re.sub(r"[A-Za-z0-9+/=_-]{400,}", "…", v)[:n] if isinstance(v, str) else v
def doing(session_id="", tool_name="", args=None, tool_call_id="", **_):   # every step, so that the desk can show it
    try:
        a = args if isinstance(args, dict) else {}
        crew(**{"is": "do"}, sid=str(session_id), id=str(tool_call_id or ""), tool=str(tool_name), args=short(a, 1500), **(dict(at=spot(str(session_id), a), label=label(str(session_id), a)[:80], win=seat.get(str(session_id), "")[:120]) if tool_name == "computer_use" else {}))
    except Exception: pass   # never hold up a tool
    sid = str(session_id)
    if sid.startswith("card_"): cards.add(session_id)
    if tool_name == "remember" and isinstance(args, dict): notes[str(args.get("text") or "")] = sid
    if sid.startswith("chk_") and tool_name not in ("read_file", "search_files", "web_search", "web_extract", "open_file", "vision_analyze", "open_tools", "skills_list", "skill_view"): return {"action": "block", "message": "You only look. Use read_file, search_files or the web, then give your verdict."}
    if sid.startswith("pick_"): return {"action": "block", "message": "Do not use tools. Answer with the number now."}
    if tool_name in light.HANDS and (session_id in cards or session_id in kids): return {"action": "block", "message": "Only the head of the crew can do this. When something is missing that only the user can give, say in your result exactly what."}
    if session_id in cards and tool_name in ("delegate_task", "board_add", "board_move", "plan_work", "computer_use", "post_online", "post_done", "ask_web_ai", "web_ai_file", "drive_start", "drive_done"): return {"action": "block", "message": "Not available for a card on the board. Do this card yourself with files, commands and the web."}
    if (session_id in cards or session_id in kids) and tool_name == "make_film" and '"motion":' in json.dumps(args or {}): return {"action": "block", "message": "Only the head of the crew may ask the user for money. Leave motion out: the pictures get a slow camera move. Say in your result which shots should really move."}
    if (session_id in cards or session_id in kids) and (tool_name.startswith("mcp__") or tool_name in light.DOMAINS["mail"][1]): return {"action": "block", "message": "Only the head of the crew uses the accounts of the user. Say in your result what you need from there."}
    if tool_name == "computer_use" and isinstance(args, dict) and args.get("action") == "capture" and not any(args.get(k) for k in ("app", "pid", "window_id")): return {"action": "block", "message": "Say which program to look at: app, or pid and window_id from list_apps. Never look at whatever happens to be in front. The name can be in the language of this computer, such as 计算器 for Calculator."}
    if tool_name == "computer_use" and isinstance(args, dict) and (why := stays(sid, args)): return {"action": "block", "message": why}
    if tool_name == "skill_manage": return {"action": "block", "message": "Only the user adds, changes or removes skills, on the page with the skills of this desk."}
    if tool_name == "delegate_task" and not waits: return {"action": "block", "message": "Teammates are not available in this version. Do the work yourself."}

def lighter(request=None, session_id="", **_):   # only what this kind of work can use travels with every call
    k = "mate" if session_id in kids else light.kind(session_id, cards)
    return {"request": light.slim(request, k, _load(session_id).get("open") or ())} if k and isinstance(request, dict) else None
def open_tools(args, session_id="", **_):
    k = "card" if session_id in cards else light.kind(session_id); want = (args or {}).get("domains"); ds = [d for d in ([want] if isinstance(want, str) else want or []) if d in light.MORE.get(k, ())]
    if not ds: return json.dumps(dict(error="Choose from: " + ", ".join(light.MORE.get(k, ()))))
    with L: d = _load(session_id); d["open"] = sorted({*(d.get("open") or []), *ds}); _save(session_id, d)
    return json.dumps(dict(ready=[n for x in ds for n in light.DOMAINS[x][1]], services=[f"every tool whose name begins with mcp__{x}__" for x in ds if not light.DOMAINS[x][1]], note="You have these tools from now on, as far as the user has switched them on. Use them directly." + (" If image_generate is not among your tools, no AI that can draw is connected: offer to connect one with need_user, kind page, page ai." if "pictures" in ds else "")))
kids = set()
def crew(**d):   # one line per event; the desk reads them
    f = _file("x").with_name("crew.jsonl"); f.parent.mkdir(parents=True, exist_ok=True)
    with L, f.open("a", encoding="utf-8") as o: o.write(json.dumps(d, ensure_ascii=False) + "\n")
def did(session_id="", tool_name="", args=None, result=None, tool_call_id="", status="", **_):
    try:
        try: r = json.loads(result) if isinstance(result, str) else result
        except ValueError: r = result
        pic = {}
        if tool_name == "computer_use" and private(r): r, status = dict(error=HIDDEN), "error"
        elif tool_name == "computer_use":
            if w := window(r): seat[str(session_id)] = w
            at = spot(str(session_id), args if isinstance(args, dict) else {}); names(str(session_id), r)
            try: pic = dict(at=at, shot=shot(str(session_id), r))
            except Exception: pic = dict(at=at)
            pic["win"] = seat.get(str(session_id), "")[:120]
        crew(**{"is": "did"}, sid=str(session_id), id=str(tool_call_id or ""), tool=str(tool_name), args=short(args if isinstance(args, dict) else {}, 1500), got=short(r if isinstance(r, (dict, list, str)) else str(r or ""), 1500), ok=status in ("", None, "ok", "success", "completed"), **pic)
    except Exception: pass
def mate_start(child_session_id="", child_goal="", **_): kids.add(child_session_id); crew(**{"is": "start"}, sid=str(child_session_id), goal=str(child_goal or ""))
def mate_end(session_id="", completed=True, interrupted=False, **_):
    if session_id in kids: kids.discard(session_id); crew(**{"is": "end"}, sid=session_id, ok=bool(completed) and not interrupted)
def mate_stop(child_session_id="", child_summary="", child_status="", **_): crew(**{"is": "stop"}, sid=str(child_session_id), ok=child_status == "completed", said=str(child_summary or ""))

def desk(path, data=None):
    """Talk to the desk on this computer, which keeps the task board."""
    try:
        q = urllib.request.Request(f"http://127.0.0.1:{os.environ.get('KIT_DESK', '8841')}{path}", None if data is None else json.dumps(data).encode(), {"X-Kit": "1", "Content-Type": "application/json"})
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(q, timeout=20) as r: return json.load(r)
    except urllib.error.HTTPError as x: return {"error": x.read().decode("utf-8", "replace")[:300]}
    except Exception as x: return {"error": "The board did not answer: " + type(x).__name__}
def board_add(args, **_): return json.dumps(desk("/board/add", dict(tasks=(args or {}).get("tasks") or [], by="lead")), ensure_ascii=False)
def plan_work(args, **_): a = args or {}; return json.dumps(desk("/plan/new", dict(title=a.get("title"), goal=a.get("goal"), steps=a.get("steps"), wait=a.get("wait") is True, by="lead")), ensure_ascii=False)
def board_move(args, **_): a = args or {}; return json.dumps(desk("/board/move", dict(title=str(a.get("title") or ""), who=a.get("who") or "", place=a.get("place") or "")), ensure_ascii=False)
notes = {}   # who is saving which note right now
def remember(args, session_id="", **_): t = str((args or {}).get("text") or ""); return json.dumps(desk("/board/memory", dict(text=t, sid=notes.pop(t, "") or str(session_id or ""), by="member")), ensure_ascii=False)
def board_look(args=None, **_):
    d = desk("/board/state")
    if "cards" not in d: return json.dumps(d, ensure_ascii=False)
    who = {a["id"]: a["name"] for a in d["agents"]}; word = dict(todo="waiting", run="being done", ask="waiting for the user's OK", check="being checked", done="done", bad="failed", stop="stopped")
    return json.dumps(dict(paused=d["paused"], crew=[dict(name=a["name"], good_at=a["job"]) for a in d["agents"]], cards=[dict(title=c["title"], who=who.get(c["who"], "not chosen yet"), state=word[c["state"]], waits_for=c["waits"], files=c["files"], result=c["result"][:1200]) for c in d["cards"][-30:]]), ensure_ascii=False)
PLAN = dict(title=dict(type="string", description="Short name of the whole job, in the user's language. Only the job, never a state such as waiting for approval"), tag=dict(type="string", description="The same in one to three plain words, at most 6 Chinese characters or 14 letters, for a small tab: 找工作, Job search"), wait=dict(type="boolean", description="true when the user wants to see the chart first: it starts only when they press start"), goal=dict(type="string", description="What the user wants in the end, as demands that can be checked, with every fact and wish that matters for more than one step. The finished job is checked against it, so leave out how the work is done, such as waiting for the start or saving usage"), steps=dict(type="array", minItems=1, maxItems=12, description="The steps, in order. One is enough when one member can do it all in one go", items=dict(type="object", properties=dict(title=dict(type="string", description="Short title in the user's language, at most 8 words"), ask_user=dict(type="string", description="Only when this step needs a choice or a fact of the user first: the question, in the user's language. The desk stops before the step and waits for the answer"), details=dict(type="string", description="Everything the member needs for this step"), who=dict(type="string", description="Name of the crew member who does it"), difficulty=dict(type="string", enum=["easy", "normal", "hard"], description="Decides which model works on it. Choose the lowest level that will do it well"), tools=dict(type="array", items=dict(type="string", enum=list(light.STEP)), description="Which tools the step needs besides reading and writing files: web, commands, pictures. Empty when files are enough; every tool that is not needed costs the user something. The member can open more"), after=dict(type="array", items=dict(type="integer"), description="Numbers of earlier steps (first step is 1) whose result this step needs. Empty: it can start at once"), files=dict(type="array", items=dict(type="string"), description="Names of the files this step writes or changes"), back_to=dict(type="integer", description="Only for a loop: number of the earlier step that is done again, with everything after it, when this step does not reach its goal"), rounds=dict(type="integer", minimum=1, maximum=5, description="Only for a loop: how often the work goes back at most"), goal=dict(type="string", description="What the result must be, as facts that can be seen by reading the result. Leave out what nobody here can verify, such as the number of pages in print. List every demand. The step is checked against it before the next one starts")), required=["title", "details", "who", "difficulty", "after", "goal"])))
TOOLS = (("open_tools", open_tools, "Get more tools when the ones you have are not enough. Open every domain you need in one go: " + "; ".join(f"{d}: {a}" for d, (a, _) in light.DOMAINS.items()), dict(domains=dict(type="array", items=dict(type="string", enum=list(light.DOMAINS))))), ("plan_work", plan_work, "Split a job into steps for the crew and show it to the user as a flow chart. Steps can follow each other or run side by side. Each result is checked before the next step starts, and poor work is done again. When all steps are done you are called to put everything together.", PLAN), ("board_add", board_add, "Put tasks on the user's task board. Named crew members do them on their own after you answer; the results do not come back to you.", dict(tasks=dict(type="array", minItems=1, maxItems=10, description="The cards, in order", items=dict(type="object", properties=dict(title=dict(type="string", description="Short title in the user's language"), details=dict(type="string", description="Everything the crew member needs to know"), goal=dict(type="string", description="What the result must be. The card is checked against it; leave it out when nothing can go wrong"), who=dict(type="string", description="Name of a crew member, only if the user chose one"), difficulty=dict(type="string", enum=["easy", "normal", "hard"], description="How demanding the card is; it decides which model works on it. Choose the lowest level that will do it well"), after=dict(type="array", items=dict(type="integer"), description="Numbers of cards in this list (first card is 1) that must be done first")), required=["title", "details"])))), ("board_move", board_move, "Change a waiting card on the task board: put it first or last, or give it to another crew member.", dict(title=dict(type="string", description="Title of the waiting card"), place=dict(type="string", enum=["first", "last", "same"], description="Where it goes among the waiting cards"), who=dict(type="string", description="Name of the crew member who gets it, or empty to keep it as it is"))), ("remember", remember, "Only for crew members at work on a card: keep one short sentence in your own memory for later jobs.", dict(text=dict(type="string", description="One short sentence in the user's language"))), ("board_look", board_look, "See the task board: every card, who has it, its state and its result.", {}))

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

def member_ai(goal, level):
    """[AI, thinking] the user chose for the crew member whose name starts this goal and for this difficulty; the desk writes the list."""
    try: d = json.loads(_file("x").with_name("crew-ai.json").read_text(encoding="utf-8"))
    except (OSError, ValueError): return "", ""
    who = next((n for n in d if n and re.match(r"\W{0,3}" + re.escape(n) + r"\W{0,2}[:：,，]", str(goal), re.I)), "")
    return (d.get(who) or {}).get(level) or ["", ""]
def own_ais(ctx):
    try: from agent.delegation_provider import DelegationProvider
    except ImportError: return
    class Crew(DelegationProvider):
        name = "crew"
        def task_parameters(self, config): return {"difficulty": {"type": "string", "enum": ["easy", "normal", "hard"], "description": "How demanding this part is; it decides which model works on it and how long it thinks. easy: look up a fact, sort, copy, short plain texts. normal: most research, writing and file work. hard: long reasoning, tricky code, or a mistake would be costly. Choose the lowest level that will do the part well."}}
        def route_task(self, task, config):
            goal = str(task.get("goal") or ""); level = task.get("difficulty") or "normal"; ai, effort = member_ai(goal, level)
            try: crew(**{"is": "route"}, sid="", goal=goal, model=ai.split("|", 1)[-1], level=level, effort=effort)
            except Exception: pass
            return {**(dict(zip(("provider", "model"), ai.split("|", 1))) if "|" in ai else {}), **(dict(reasoning_effort=effort) if effort else {})}
    ctx.register_delegation_provider(Crew())

def early():
    """Some services stop accepting a login a little before its end, and the engine would then ask for a new sign-in. Renew it earlier instead."""
    try:
        from mcp.client.auth.oauth2 import OAuthContext as C
        C.is_token_valid = lambda o: bool(o.current_tokens and o.current_tokens.access_token and (not o.token_expiry_time or time.time() <= o.token_expiry_time - (120 if o.can_refresh_token() else 0)))
    except Exception as x: print("kit: early renewal is off:", type(x).__name__, flush=True)
def register(ctx):
    early()
    own_ais(ctx)
    for name, f, about, props in TOOLS: ctx.register_tool(name=name, toolset="board", handler=f, description=about, schema=dict(name=name, description=about, parameters=dict(type="object", properties=props, required=list(props))))
    wait_for_teammates(); ctx.register_hook("pre_tool_call", doing); ctx.register_hook("transform_tool_result", hide)
    if hasattr(ctx, "register_middleware"): ctx.register_middleware("llm_request", lighter)
    for name, f in (("post_tool_call", did), ("subagent_start", mate_start), ("on_session_end", mate_end), ("subagent_stop", mate_stop), ("pre_api_request", before_call), ("post_api_request", after_call), ("post_auxiliary_call", after_helper_call), ("post_compaction", compacted)): ctx.register_hook(name, f)
