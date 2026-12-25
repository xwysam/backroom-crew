"""Less luggage. Every call to an AI carries the instructions and the manual of every tool again. Here each kind of work gets only what it can use: nothing that the desk forbids it anyway, and no advice about things it cannot do. When a text is not found, because Hermes changed its words, it simply stays."""
import re
DOMAINS = {   # tools that belong together; the manual of a domain travels only with work that needs it
    "web": ("search the web and read pages", ("web_search", "web_extract")),
    "commands": ("run programs and scripts on this computer", ("terminal",)),
    "background": ("watch and stop programs that keep running", ("process_manage", "process")),
    "pictures": ("look closely at pictures, make new ones", ("vision_analyze", "image_generate")),
    "team": ("let helpers do parts of a job inside this answer", ("delegate_task",)),
    "board": ("put cards on the user's task board, move them, see how they are going", ("board_add", "board_move", "board_look")),
    "screen": ("see and use other programs with mouse and keyboard", ("computer_use",))}
STEP = ("web", "commands", "pictures")   # what a step of a plan can be given
START = {"chat": ("web", "commands", "pictures"), "card": STEP, "chk": (), "mate": STEP + ("background",)}   # there from the beginning
MORE = {"chat": tuple(DOMAINS), "card": STEP + ("background",), "chk": ("web", "pictures"), "mate": STEP + ("background",)}      # what may be opened
OFF = {"chat": {"skill_manage", "remember"}, "card": {"skill_manage", "plan_work"}, "mate": {"skill_manage", "plan_work", "remember", "open_tools"}, "chk": {"skill_manage", "plan_work", "remember", "write_file", "patch", "skill_view", "skills_list", "todo_list"}}   # the same that doing() refuses
HOME = {n: d for d, (_, ns) in DOMAINS.items() for n in ns}
TAG = re.compile(r"\s*\[tool domains: ([a-z, ]*)\]")   # the desk says with a card what it needs
def tag(ds): return "" if ds is None else " [tool domains: " + ", ".join(d for d in STEP if d in ds) + "]"
def wants(r):
    for f in (r.get("instructions"), r.get("system"), *(m.get("content") for m in r.get("messages") or [] if isinstance(m, dict) and m.get("role") in ("system", "developer"))):
        for x in [f] if isinstance(f, str) else [p.get("text") for p in f or [] if isinstance(p, dict)]:
            m = TAG.search(x or "")
            if m: return [d for d in m[1].split(", ") if d in DOMAINS]
def index(m):
    """Many skills: first only their names by kind. skills_list tells what they are for, skill_view gives the whole text."""
    if len(m[0]) < 3000: return m[0]
    out = []; many = re.compile(r"^(\s*)- ([^:\n]+):")
    for l in m[1].splitlines():
        x = many.match(l)
        if not x: out.append(l.rstrip() + ("" if l.strip() else "")); continue
        if out and re.match(r"\s*(\S[^:]*:|loose:) ?", out[-1]) and x[1] != "  ": out[-1] += (" " if out[-1].endswith(":") else ", ") + x[2]
        elif out and out[-1].startswith("  others: "): out[-1] += ", " + x[2]
        else: out.append("  others: " + x[2])
    return "<available_skills>" + "\n".join(out) + "</available_skills>\nOnly names are shown. skills_list(category) tells what the skills of one kind are for."
def cut(a, b): return re.compile(re.escape(a) + r".*?" + re.escape(b) + r"\s*", re.S)
ALL = [(cut("For help with Hermes Agent itself", "invent workarounds."), ""),
       (re.compile(r"When you work out a non-trivial workflow, record it with skill_manage[^\n]*\n+"), ""),
       (re.compile(r"Active Hermes profile:[^\n]*\n+"), ""),
       (cut("Before replying, scan the skills below.", "update it before finishing."), "Written instructions for certain kinds of work. When one clearly fits the job, read it once with skill_view(name) before you start. Otherwise go on without.\n\n"),
       (re.compile(r"Only proceed without loading a skill[^\n]*\n+"), "")]
ALONE = [(cut("## Mid-turn user steering", "already handled)."), ""), (cut("You're responding through an API server.", "instead of a MEDIA: tag."), "Answer in plain text without markdown.\n\n")]   # nobody can interrupt these, and no page shows their pictures
EYES = [(cut("# Finishing the job", "inventing a result."), ""), (cut("## Skills", "</available_skills>"), ""), (re.compile(r"Python toolchain:[^\n]*\n+"), ""), (re.compile(r"Scratch directory:[^\n]*\n"), ""), (re.compile(r"Note: on Windows, the machine hostname[^\n]*\n+"), ""), (re.compile(r"Shell: on this Windows host[^\n]*\n+"), "")]
def kind(sid, cards=()):
    if sid in cards: return "card"
    k = str(sid).split("_")[0]; return k if k in ("chat", "card", "chk", "pick") else ""
def lean(text, k):
    for find, put in ALL + (ALONE if k != "chat" else []) + (EYES if k in ("chk", "pick") else []): text = find.sub(lambda m: put, text, count=1)
    return TAG.sub("", re.sub(r"<available_skills>(.*?)</available_skills>", index, text, count=1, flags=re.S))
def name(t): return str((t.get("function") or t).get("name") or "") if isinstance(t, dict) else ""
def parts(c, k): return lean(c, k) if isinstance(c, str) else [dict(x, text=lean(x["text"], k)) if isinstance(x, dict) and isinstance(x.get("text"), str) else x for x in c] if isinstance(c, list) else c
def fits(n, k, have): return n not in OFF.get(k, ()) and (n not in HOME or HOME[n] in have)
def slim(r, k, opened=()):
    """The request, lighter. Knows the three shapes: messages, instructions (ChatGPT) and system (Claude)."""
    first = wants(r); have = {d for d in (*(START.get(k, ()) if first is None else first), *opened) if d in MORE.get(k, ())}; r = dict(r)
    for f in ("instructions", "system"):
        if r.get(f): r[f] = parts(r[f], k)
    if isinstance(r.get("messages"), list): r["messages"] = [dict(m, content=parts(m.get("content"), k)) if isinstance(m, dict) and m.get("role") in ("system", "developer") else m for m in r["messages"]]
    if isinstance(r.get("tools"), list):
        r["tools"] = [t for t in r["tools"] if not name(t) or k != "pick" and fits(name(t), k, have)]
        if not r["tools"]:
            for f in ("tools", "tool_choice", "parallel_tool_calls"): r.pop(f, None)
    return r
