"""Bringing memory over: this computer, exports of ChatGPT and Claude, a pasted answer, choosing, taking back. Made-up people and files; no engine, no AI, no cost."""
import io, json, os, shutil, sys, tempfile, threading, time, urllib.error, urllib.request, zipfile
from pathlib import Path
R=Path(__file__).resolve().parent.parent; O=R/"tests"/"out"; O.mkdir(exist_ok=True); T=Path(tempfile.mkdtemp(prefix="crew-move-")); bad=[]; U=T/"user"
os.environ.update(KIT_NO_TOUR="1",KIT_NO_BROWSER="1",KIT_HOME=str(T/"home"),KIT_WORK=str(T/"work"),KIT_PORT="8876",KIT_API_PORT="8716",KIT_USERS_HOME=str(U)); sys.path.insert(0,str(R)); (T/"work").mkdir(parents=True); (T/"home").mkdir()
def check(n,ok): print("ok  " if ok else "FAIL",n,flush=True); ok or bad.append(n)
def w(p,t): p=U/p; p.parent.mkdir(parents=True,exist_ok=True); p.write_text(t,encoding="utf-8")
M=".claude/projects/c--shop-Bakery/memory/"
w(".claude/CLAUDE.md","# Rules\n- Always answer in short sentences\n- My key is sk-abcdefghijklmnop1234\n")
w(M+"MEMORY.md","- index"); w(M+"tone.md","---\nname: tone\ndescription: Prefers a friendly tone in notices\nmetadata:\n  type: feedback\n---\nlong reason"); w(M+"menu.md","---\nname: menu\ndescription: New menu starts in May\nmetadata:\n  type: project\n---\nThe menu has 12 items.")
w(".claude/projects/c--shop-Bakery/a.jsonl",'{"type":"x"}\n{"cwd":"C:\\\\shop\\\\Bakery","type":"user"}\n')
w(".codex/AGENTS.md","Use metric units everywhere.\n"); w(".codex/memories/memory_summary.md","v1\n\n## User Profile\n\nRuns a small bakery.\n\n## User preferences\n\n- Show numbers in a table\n\n## What's in Memory\n\n- not a habit at all\n"); w(".codex/memories/MEMORY.md","# Task Group: Till software\nscope: the till\n\n# Task Group: Web page\nscope: the page\n")
import setup, panel, gateway, move, chats, board
gateway.python=lambda:None; setup.save(lang=os.environ.get("SHOT_LANG","en"),done=True,which="openrouter",provider="openrouter",model="x",card="general",name="")
threading.Thread(target=panel.main,daemon=True).start()
def raw(p,b):
    try: return json.load(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8876"+p,b,{"X-Kit":"1"}),timeout=20))
    except urllib.error.HTTPError as x: return json.load(x)
post=lambda p,**d:raw(p,json.dumps(d).encode())
def until(f,t=10):
    e=time.time()+t
    while time.time()<e:
        if f(): return True
        time.sleep(.05)
    return False
idle=lambda:until(lambda:move.now["state"] not in("","run")); F=move.found; texts=lambda:[h["text"] for h in F["habits"]]
def pack(**f):
    b=io.BytesIO()
    with zipfile.ZipFile(b,"w") as z:
        for n,t in f.items(): z.writestr(n.replace("__","/").replace("_json",".json").replace("_md",".md"),t if isinstance(t,str) else json.dumps(t))
    return b.getvalue()
def msg(role,text,to="all",kind="text",**x): return dict(author=dict(role=role),recipient=to,content=dict(content_type=kind,parts=[text],**x))
until(lambda:panel.serving,20); board.B["paused"]=True
try:
    from playwright.sync_api import sync_playwright
    check("nothing is read before the button",not any(F.values())); post("/move/here"); idle(); h=texts()
    check("habits of Claude Code and Codex",all(x in h for x in("Always answer in short sentences","Prefers a friendly tone in notices","Use metric units everywhere.","Runs a small bakery.","Show numbers in a table"))); check("other parts are no habits",not any("not a habit" in x or "index" in x for x in h)); check("keys stay behind",not any("abcdefgh" in x or "My key" in x for x in h))
    b=next((p for p in F["projects"] if p["name"]=="Bakery"),None); check("the project has its real name and folder",bool(b) and "C:\\shop\\Bakery" in b["about"] and [f[0] for f in b["files"]]==["menu.md"]); check("notes of Codex",[f[0] for p in F["projects"] if p["src"]=="Codex" for f in p["files"]]==["Till software.md","Web page.md"])
    n=len(h); post("/move/here"); idle(); check("looking again doubles nothing",len(texts())==n and move.now["state"]=="none" and len(b["files"])==1); post("/move/empty"); check("never mind forgets it",not any(F.values()))
    tree=dict(a=dict(parent=None,message=None),c=dict(parent="a",message=msg("user","","all","user_editable_context",user_profile="I sell bread",user_instructions="Answer in Spanish")),old=dict(parent="c",message=msg("user","dropped branch")),d=dict(parent="c",message=msg("user","How much flour?")),e=dict(parent="d",message=msg("assistant","Prefers rye flour","bio")),f=dict(parent="e",message=msg("assistant","Ten kilos.")))
    gz=pack(conversations_json=[dict(title="Flour: how/much?",create_time=1760000000,mapping=tree,current_node="f"),dict(title="In a project",create_time=1760000001,mapping=dict(x=dict(parent=None,message=msg("user","Plan the stall"))),current_node="x",conversation_template_id="g-p-123")],user_json=dict(email="a@b.c"))
    check("an export of ChatGPT",not raw("/move/file?name=export.zip",gz)["error"]); idle(); h=texts(); check("its instructions and memories",all(x in h for x in("I sell bread","Answer in Spanish","Prefers rye flour"))); c=next(c for c in F["chats"] if c["title"].startswith("Flour")); check("a chat keeps the last branch",'How much flour?' in c["text"] and "Ten kilos." in c["text"] and "dropped" not in c["text"] and "rye" not in c["text"]); check("its project is recognised",[p["name"] for p in F["projects"]]==["ChatGPT project 1"]); check("our copy of the file is gone",not list((T/"home").glob("move-*")))
    cl=pack(**{"x__conversations_json":[dict(uuid="1",name="Cake order",created_at="2026-05-01T10:00:00Z",chat_messages=[dict(sender="human",text="Order a cake"),dict(sender="assistant",content=[dict(type="text",text="Done")])])],"x__projects_json":[dict(uuid="p9",name="Wedding",description="A wedding in June",prompt_template="Be formal",docs=[dict(filename="guests.txt",content="80 guests")])],"x__memories_json":[dict(conversations_memory="- Works at night",project_memories=dict(p9="The cake has three floors"))]})
    raw("/move/file?name=claude.zip",cl); idle(); p=next((p for p in F["projects"] if p["name"]=="Wedding"),{}); check("an export of Claude","Works at night" in texts() and "Be formal" in p.get("about","") and "three floors" in p["about"] and p["files"][0][:2]==("guests.txt","80 guests") and any(c["title"]=="Cake order" and c["t"]=="2026-05-01" for c in F["chats"]))
    raw("/move/file?name=memory.zip",pack(**{"mem__about_md":"# Me\n- Likes lists\n","mem__projects__Garden__plan_md":"Plant beans"})); idle(); check("the memory export of Claude","Likes lists" in texts() and any(p["name"]=="Garden" for p in F["projects"]))
    raw("/move/file?name=pasted.txt","```\n# ME\n- [2026-01-02] - Drinks tea, not coffee\n1. Hates long mails\n\n# PROJECT: Shop sign\n- Must be blue\n\n# ME\n- Lives by the sea\n```".encode()); idle(); check("a pasted answer",all(x in texts() for x in("Drinks tea, not coffee","Hates long mails","Lives by the sea")) and any(p["name"]=="Shop sign" and "Must be blue" in p["about"] for p in F["projects"]) and "pasted.txt" not in F["src"])
    e=raw("/move/file?name=x.zip",b"no zip")["error"]; idle(); check("a broken file is explained",not e and move.now["state"]=="bad" and move.now["why"]==panel.tr("mv_kind"))
    evil=io.BytesIO(); z=zipfile.ZipFile(evil,"w"); z.writestr("../../evil.md","- outside the folder"); z.writestr("projects/../../up/x.md","climbs"); z.close(); raw("/move/file?name=e.zip",evil.getvalue()); idle()
    check("nothing chosen",post("/move/keep")["error"]==panel.tr("mv_pick")); check("nothing is written before the click",not (T/"home"/"brought").exists())
    v=move.view(); check("chats of a project are not listed twice",not any(c["title"]=="In a project" for c in v["found"]["chats"])); pid={p["name"]:p["id"] for p in F["projects"]}
    check("bring over",not post("/move/keep",habits=[h["id"] for h in F["habits"]],projects=[p["id"] for p in F["projects"]],chats=[c["id"] for c in v["found"]["chats"]],names={str(pid["ChatGPT project 1"]):"Market: stall"})["error"]); P=T/"home"/"brought"
    check("folders with the given names",(P/"Market stall"/"ABOUT.md").is_file() and "Plan the stall" in "".join(f.read_text(encoding="utf-8") for f in (P/"Market stall").glob("*.md")) and (P/"Wedding"/"guests.txt").read_text()=="80 guests" and "guests.txt" in (P/"Wedding"/"ABOUT.md").read_text(encoding="utf-8")); check("old chats in a folder of their own",len(list((P/"Old chats ChatGPT").glob("*Flour*")))==1 and (P/"Old chats Claude").is_dir())
    check("nothing lands outside",all(P.resolve() in f.resolve().parents for f in T.rglob("*") if f.is_file() and f.name in("evil.md","x.md"))); s=move.tell(); check("the lead knows it","Prefers rye flour" in s and "Wedding" in s and "80 guests" not in s and P.as_posix() in s)
    for i in range(60): move.found["habits"].append(dict(id=i+1,text=f"Habit number {i} "+"x"*80,src="T"))
    post("/move/keep",habits=list(range(1,61))); s=move.tell(); check("too many habits wait in a file",len(s)<move.ALWAYS+1500 and (P/"About the user.md").is_file() and "About the user.md" in s and "Habit number 59" in (P/"About the user.md").read_text(encoding="utf-8"))
    raw("/move/file?name=more.zip",pack(conversations_json=[dict(title="Second",create_time=1760000002,mapping=dict(x=dict(parent=None,message=msg("user","Again"))),current_node="x")])); idle(); post("/move/keep",chats=[c["id"] for c in F["chats"]]); check("later chats join the earlier ones",len([f for f in (P/"Old chats ChatGPT").glob("*.md") if f.name!="ABOUT.md"])==2 and sum(p["key"]=="chats" and p["src"]=="ChatGPT" for p in move.D["projects"])==1)
    k=json.loads(move.F.read_text(encoding="utf-8")); check("it is kept after a restart",len(k["habits"])==len(move.D["habits"])>60)
    q=urllib.request.Request("http://127.0.0.1:8876/move/here",b"{}")
    try: urllib.request.urlopen(q); r=200
    except urllib.error.HTTPError as x: r=x.code
    check("other pages cannot start it",r==403); check("the phone cannot",move.act("/move/here",dict(phone=True))==panel.tr("x_ref"))
    (P/"Wedding"/"guests.txt").write_text("90 guests"); (P/"Garden"/"mine.txt").write_text("my own"); os.system(f'attrib +R "{P/"Shop sign"}"'); i=next(p["id"] for p in move.D["projects"] if p["name"]=="Shop sign"); post("/move/drop",id=i); check("one is taken back",not (P/"Shop sign").exists() and (P/"Wedding").exists())
    post("/move/drop",id="all"); check("all is taken back, changed files stay",sorted(f.relative_to(P).as_posix() for f in P.rglob("*") if f.is_file())==["Garden/mine.txt","Wedding/guests.txt"] and move.tell()=="" and not move.D["habits"])
    gateway.python=lambda:sys.executable
    with sync_playwright() as pw:
        g=pw.chromium.launch(channel="chrome").new_page(viewport=dict(width=1200,height=900)); errs=[]; g.on("pageerror",lambda e:errs.append(str(e))); HOMEP="http://127.0.0.1:8876/"; shot=lambda n:g.screenshot(path=str(O/f"move-{n}-{os.environ.get('SHOT_LANG','en')}.png")); move.D["ask"]=""; move.save()
        g.goto(HOMEP); g.wait_for_selector(".bring"); g.wait_for_timeout(1500); shot("ask"); check("the first screen asks",g.locator(".bring button").all_inner_texts()==[panel.tr("mv_y"),panel.tr("mv_n")])
        g.locator(".bring button").nth(1).click(); g.get_by_text(panel.tr("mv_later")).wait_for(); check("no means nothing is read or brought",move.D["ask"]=="no" and not any(F.values()) and not move.D["habits"]); g.reload(); g.wait_for_selector("#empty .ex"); check("it does not ask again",g.locator(".bring").count()==0 and json.loads(move.F.read_text(encoding="utf-8"))["ask"]=="no")
        move.D["ask"]=""; g.reload(); g.locator(".bring .y").click(); g.wait_for_url("**/move"); check("yes leads to the page, still nothing is read",not any(F.values()) and move.asks()); check("no switch before something came over",g.locator("#use").is_hidden())
        g.set_viewport_size(dict(width=390,height=800)); g.goto(HOMEP); g.wait_for_selector(".bring"); g.wait_for_timeout(300); shot("ask-small"); check("the question fits a narrow window",g.evaluate("document.documentElement.scrollWidth<=innerWidth") and g.locator(".bring .y").evaluate("b=>b.getBoundingClientRect().height>=44")); g.set_viewport_size(dict(width=1200,height=900))
        g.goto("http://127.0.0.1:8876/setup"); g.get_by_text(panel.tr("mv_t"),exact=True).click(); g.wait_for_url("**/move"); check("settings lead to the page",g.locator("h1").inner_text()==panel.tr("mv_t")); g.wait_for_timeout(300); g.screenshot(path=O/"move-1.png",full_page=True)
        g.click("#here"); g.wait_for_selector("#found:not([hidden])"); g.locator("#lists .r input[type=checkbox]").first.uncheck(); first=g.locator("#lists .r span").first.inner_text(); g.locator("#lists input[type=text]").first.fill("My bakery"); g.set_input_files("#file",dict(name="c.zip",mimeType="application/zip",buffer=gz)); g.wait_for_function("s.found.chats.length>0&&s.now.state!='run'"); g.wait_for_timeout(200); check("ticks and names survive a second source",not g.locator("#lists .r input[type=checkbox]").first.is_checked() and g.locator("#lists input[type=text]").first.input_value()=="My bakery"); check("chats are not ticked by themselves",not g.locator("#lists .g").last.locator("input").first.is_checked()); g.screenshot(path=O/"move-2.png",full_page=True)
        g.fill("#paste","# ME\n- Sings while baking"); g.click("#read"); g.get_by_text("Sings while baking").wait_for(); g.click("#keep"); g.wait_for_selector("#kept:not([hidden])"); check("only the ticked came over",first not in [h["text"] for h in move.D["habits"]] and any(p["name"]=="My bakery" for p in move.D["projects"]) and any(h["text"]=="Sings while baking" for h in move.D["habits"])); g.screenshot(path=O/"move-3.png",full_page=True)
        check("bringing over answers the question",not move.asks() and g.locator("#sw").get_attribute("aria-checked")=="true" and "Sings while baking" in move.tell()); g.click("#sw"); g.wait_for_selector("#sw[aria-checked=false]"); g.evaluate("scrollTo(0,0)"); g.wait_for_timeout(300); shot("off")
        check("switched off the AI hears nothing, all is kept",move.tell()=="" and "Sings while baking" in [h["text"] for h in move.D["habits"]] and json.loads(move.F.read_text(encoding="utf-8"))["on"] is False and g.locator("#u2").inner_text()==panel.tr("mv_offs")); g.locator("#sw").focus(); g.keyboard.press("Space"); g.wait_for_selector("#sw[aria-checked=true]"); check("and on again, with the keyboard","Sings while baking" in move.tell()); g.wait_for_timeout(300); shot("on")
        g.set_viewport_size(dict(width=390,height=800)); check("no sideways scrolling when narrow",g.evaluate("document.documentElement.scrollWidth<=innerWidth")); g.click("#all"); g.wait_for_timeout(200); check("removing all asks first",bool(move.D["habits"])); g.click("#all"); g.wait_for_selector("#kept",state="hidden"); check("then all is gone",not move.D["habits"] and not move.D["projects"]); check("no errors on the page",not errs); errs and print(errs)
finally:
    panel.better.D["faults"] and print(panel.better.report())
print("\n"+(f"{len(bad)} failed" if bad else "all ok"),flush=True); shutil.rmtree(T,ignore_errors=True); os._exit(bool(bad))
