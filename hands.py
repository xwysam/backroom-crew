"""The lead's hands on this program. The user says what they want; the lead looks with desk_look and changes it with desk_do, so nobody has to know where anything is.
What the lead never does here: log in, enter keys, let phones in, answer a question that was put to the user. Deleting, and switching an ability on, asks the user with yes and no first."""
import json, re, threading, time
import ai, able, better, board, chats, drive, links, media, move, plan, purse, post, ring, setup, times, widget
P=None; LK=threading.RLock(); later=[]; ask_=dict(ev=None,yes=False); way=dict(phone=False)
COLORS=("teal","yellow","green","red","blue","purple"); ABLE=dict(web="web",commands="terminal",pictures="image_gen",mouse_and_keyboard="screen"); NET=dict(posting="post",web_ai="ai")   # work in the user's own browser
PAGES=dict(home="/",board="/board",ai="/ai",skills="/skills",guide="/guide",posts="/posts",improve="/better",settings="/setup",recordings="/replays",memories="/move",phone="phone",flow_chart="flow",arrange_widgets="widgets",schedule="/times",accounts="/links",lessons="/guide#a1",pages="/guide#a3"); FAR=("ai","skills","settings","memories","phone","accounts")   # not on the phone
HOW=dict(
everything="""All you can do for the user, with sentences they can say.""",
guide="""How everything here works: pages, abilities, lessons step by step (AIs, videos, flow charts, posting, phone, mail, schedule, saving usage), problems. Give desk_look the user's question; it returns the parts that fit. Answer from them. When they want it done, do it with desk_do, plan_work or the tool for it, and ask with need_user for what only they can give. open_page: lessons or pages shows the guide.""",
widgets="""widget_add: kind (clock, note, todo, days = days until a date, ask = a button that puts a ready-made request into the message box, link, quota = AI limit, board = numbers of the task board), title, place (top, left, right, bottom), color (teal, yellow, green, red, blue, purple), big (true/false), shown_on (both, desk, phone); text for note and ask; items (list of texts) for todo; links (list of "name address") for link; day (YYYY-MM-DD) for days; zone (such as Asia/Tokyo) for clock; before (id of the widget it goes in front of)
widget_change: id, and only what changes, with the same fields; also for moving. For ticking a to-do: done (its text) or open (its text)
widget_remove: id, or "all"
widget_template: name of a template; add (true keeps what is there, otherwise it is replaced)
widget_keep: name. Keeps the present arrangement as the user's own template
widget_undo: takes back the last arrangement
The phone shows all widgets below each other in the order of the list; place counts on the computer.""",
crew="""member_add: name, good_at (one or two sentences), ai, thinking
member_change: name, and what changes: new_name, good_at, ai, thinking
member_remove: name. The user is asked
member_note: name, text. The member remembers it. member_forget: name, text (a part of the note)
ai: "company|model" exactly as in the list of ais, "lead" for the same as yours, or "" for automatic. thinking: "" for automatic, or low, medium, high, xhigh""",
flow="""A new chart is made with plan_work, not here. For the chart of this conversation, only steps that have not begun. A chart with a lock cannot be changed: tell the user to open the lock on the chart first, never go around it:
flow_start: starts or goes on. Only when the user has said that it should start
flow_stop
flow_skip: puts a chart that waits for the user out of the way, nothing is deleted; flow_start brings it back
flow_rename: title
flow_step: step (number), and what changes: title, details, goal, who, difficulty (easy, normal, hard), after (numbers of the steps that come first), back_to (number, for a loop), rounds (1 to 5)
flow_add: title, details, goal, who, difficulty, after, before (number of the step it goes in front of)
flow_remove: step
flow_delete: the whole chart. The user is asked
flow_keep: keeps this chart, to be used again. flow_again: title of a kept chart; opens it as a draft in a new conversation""",
board="""New cards: board_add. Order and member of a waiting card: board_move.
card_remove: title. The user is asked
board_clear: removes all finished cards. The user is asked
board_pause: on (true/false)
board_at_once: n, how many cards are done at the same time (1 to 3)
card_stop: title. card_again: title, text (what should be different)
What waits for the user's yes on a card is theirs to answer.""",
ai="""lead_ai: ai ("company|model" from the list), thinking
difficulty_ai: difficulty (easy, normal, hard), ai, thinking. Which AI does steps of this difficulty
account_use: number. Which of the user's ChatGPT accounts is used first, by its number in the list of chatgpt_accounts. It counts after your answer; say so. When one is used up the next one goes on by itself. Never ask the user to switch themself
ai_refresh: asks the companies again how much is left
ai_remove: company (its id, the part before | in the list). Its key is deleted here. The user is asked
Connecting an AI is the user's own: need_user, kind page, page ai, company (chatgpt, gemini, openrouter, deepseek, kimi, glm, qwen, openai, anthropic, grok, own = any other address): it opens exactly the page where they log in or paste the key.""",
settings="""language: code from the list
lead_name: name
lead_kind: card, one of kinds: what you are best at
ability: name (web, commands, pictures, mouse_and_keyboard, posting = post in the user's browser, web_ai = Gemini and Muse in the user's browser), on (true/false). Switching on asks the user
hearing: installs the free program that understands speech in recordings and videos. The user is asked
open_folder: opens the work folder on the computer
long_conversations: tokens, one of the listed sizes at which a conversation is shortened
pause_new_tasks: on (true/false)
details: on (true/false). Shows or hides the technical details on the page
update: to the newest version, when desk_look says that there is one. The user is asked; it happens after your answer
open_page: page (home, board, ai, skills, guide, posts, improve, settings, recordings, memories, phone, flow_chart, arrange_widgets, schedule, accounts, lessons, pages). Opens it for the user after your answer
Logins, keys and connecting a phone are the user's own: open the page and say in one sentence what to press.""",
skills="""skill: name, on (true/false)
skill_find: words (English finds more), or the https address of a skill on GitHub. Returns ids
skill_add: id from skill_find. It is checked for safety first, and the user is asked
skill_remove: name. Only added ones. The user is asked""",
schedule="""Reminders and jobs at a certain time. They only run while the computer and this program are on; tell the user that once.
schedule_add: title, kind (remind = only shows the text at that time and costs nothing; work = you do the job then, which uses the user's AI limit each time), text (the reminder in the user's language, or the whole job with everything you will need to know, since you begin afresh each time), every (once, day, workday, week, month), at (HH:MM, 24 hours, the user's own time), day (once: YYYY-MM-DD; week: list of mon, tue, wed, thu, fri, sat, sun; month: 1 to 31), most_tokens (limit of one run, 300000 if left out)
schedule_change: id, and what changes; on (true/false)
schedule_remove: id
schedule_now: id. Does it once now, after your answer
phone_messages: on (true/false), show_text (true/false: also say what it is about). A message on the phone when something is ready or waits for the user. The first time the phone needs a small free app: ask with need_user, kind page, page phone_messages.
phone_test: sends a message to the phone to try it""",
accounts="""The user's mail, calendars and services. account_remove: name. Disconnects it here; the user is asked. To connect mail or a calendar: need_user with kind page, page accounts; a service: find_service, then need_user with kind service. To use them: open_tools, domain mail, or the name of the service.
What is left with each service and what was used shows by itself on the page ai, and here under balance.
balance_from: name, and for a service with a login tool (one of its own tools that only reads and needs nothing), for one with a key url (GET, on its own address); field (where in the answer the number is, such as data.credits_left), currency. Only when balance says unknown: first look in the service's own tools or documents where it tells what is left. It is tried at once.""",
conversations="""conversation_rename: title (leave out for this conversation), new_title
conversation_remove: title. The user is asked""",
improve="""What the desk learned from finished jobs. improve_now: looks for suggestions now, uses some of the AI limit. improve_auto: on (true/false)
suggestion_use: id. The user is asked. suggestion_drop: id. suggestion_undo: id of one in use""",
memories="""Habits and projects brought over from Claude or ChatGPT. imported_use: on (true/false)
imported_remove: id, or "all". The user is asked
Bringing something over is the user's own choice: open the page memories.""",
posts="""Posts laid ready for the user to publish by hand. post_sent: id, on (true/false). post_remove: id; the user is asked. A new one: post_online""",
recordings="""Every step of the work with mouse and keyboard, as pictures. recording_remove: id. The user is asked""")

def load(desk):
    global P
    P=desk; threading.Thread(target=after,daemon=True).start()
def flag(v): return v is True or str(v).lower() in("true","1","yes","on")
def txt(v,n=200): return " ".join(str(v if v is not None else "").split())[:n]
def pick(xs,name,key):
    """One of xs by its name: exactly, or the only one that contains it."""
    w=txt(name).lower(); hit=[x for x in xs if key(x).lower()==w] or [x for x in xs if w and w in key(x).lower()]
    return hit[0] if len(hit)==1 else None

# looking
def chart():
    ps=[p for p in plan.plans() if p["chat"]==P.S["chat"]]; return ps[-1] if ps else None
def row(w):
    o=dict(id=w["id"],kind=w["k"],title=w["t"],place=w["at"],color=COLORS[w["c"]],big=w["big"],shown_on=w["on"] or "both")
    for a,b in(("x","text"),("day","day"),("z","zone")):
        if w.get(a): o[b]=w[a]
    if w["k"]=="todo": o["items"]=[("[x] " if r["d"] else "")+r["t"] for r in w["rows"]]
    if w["k"]=="link": o["links"]=[r["t"]+" "+r["u"] for r in w["rows"]]
    return o
def menu():
    """All it can do, in the user's language: the guide's list, what is switched off, and what the user's own screens add."""
    k=setup.load(); off=set(k.get("off") or [])|(set() if k.get("screen") else {"screen"}); o=[dict(k=a,t=t,s=s,ex=list(e),off=a in off) for a,t,s,e in setup.guide(P.AGENT["name"])["can"]]
    try: mine=P.own.menu() if P.own and hasattr(P.own,"menu") else []
    except Exception: mine=[]
    return [dict(k="own",t=x["t"],s=x["s"],ex=x["ex"],off=False) for x in mine]+o
def see(about):
    if about=="everything": return dict(list=[dict(title=x["t"],what=x["s"],the_user_can_say=x["ex"],**(dict(switched_off=True) if x["off"] else {})) for x in menu()],how_to_answer="""Do not answer in two sentences here. In the user's language, give every entry of the list its own short line: its name in bold, what the user gets from it, and one sentence they can say. Put what fits this user best first. Mark what has to be switched on. Then name two things that would help this user now, judging from their earlier jobs, and ask which one to start with. Below your answer the page puts a button that opens the whole list with sentences to tap; mention that in a few words.""")
    k=setup.load()
    if about=="widgets": return dict(widgets=[row(w) for w in widget.D["items"]],templates=[x["name"] for x in widget.sets()],own_templates=[m["name"] for m in widget.D["mine"]])
    if about in("crew","ai"):
        o=dict(crew=[dict(name=a["name"],good_at=a["job"],ai=a["ai"],thinking=a["effort"],**(dict(remembers=[m["text"] for m in a["memory"]]) if about=="crew" and a.get("memory") else {})) for a in board.crew()],your_ai=ai.lead(),your_thinking=k.get("lead_effort") or "",by_difficulty=ai.levels()); b=ai.brief(); w=b.get("window")
        try: o["ais"]=[x["id"]+"|"+m for x in ai.have.get("list") or board.ais() for m in x["models"][:25]][:80]
        except Exception: o["ais"]=[]
        if len(ai.seats())>1: o["chatgpt_accounts"]=[dict(number=ai.number(x),plan=x.get("plan"),in_use=x["id"]==ai.used_now(),left={w["name"]:f"{max(0,round(100-w['used']))}%" for w in x["windows"]}) for x in ai.seats()]
        if w: o["limit"]=f"{b['name']}: {max(0,round(100-w['used']))}% left"
        return o
    if about=="flow":
        p=chart()
        if not p: return dict(chart=None)
        cs=plan.cards(p); n={c["id"]:i for i,c in enumerate(cs,1)}; who={a["id"]:a["name"] for a in board.crew()}
        return dict(chart=p["title"],state=dict(draft="waits for the user to start it",run="running",stop="stopped",done="done").get(p["state"],p["state"]),steps=[dict(step=n[c["id"]],title=c["title"],details=c["task"][:700],goal=c["check"][:400],who=who.get(c["who"],"automatic"),difficulty=c["level"] or "normal",after=[n[i] for i in c["after"] if i in n],back_to=n.get(c["back"],0),state=dict(todo="waiting",run="being done",check="being checked",ask="waits for the user",done="done",bad="failed",stop="stopped").get(c["state"],c["state"])) for c in cs])
    if about=="board": return dict(paused=board.B["paused"],at_once=board.B["slots"],cards=[dict(title=c["title"],state=c["state"]) for c in board.B["cards"] if not c.get("plan")][-40:])
    if about=="settings": s=able.view(); return dict(language=k.get("lang"),languages=setup.langs(),lead_name=setup.card()["name"],kinds={i:c["job"] for i,c in setup.cards().items()},kind=k.get("card") or "general",hearing=media.ears()["have"],abilities={**{a:bool(s["able"].get(b)) for a,b in ABLE.items()},**{a:post.on(b if b=="ai" else "on") for a,b in NET.items()}},long_conversations=k.get("compact") or setup.CAPS[1],sizes=list(setup.CAPS),pause_new_tasks=P.S["paused"],version=better.VERSION,new_version=better.D["new"] or "none known")
    if about=="schedule": return dict(now=time.strftime("%Y-%m-%d %H:%M"),schedule=[times.row(j) for j in times.D],phone_messages=ring.D["on"])
    if about=="accounts": return dict(connected=links.brief(),balance=purse.brief(),names=[n for _,n in accounts()])
    if about=="skills": return dict(skills=[dict(name=x["name"],title=x["title"],on=x["on"],**({} if x["kind"]=="in" else dict(added=True))) for x in able.view()["skills"]])
    if about=="improve": v=better.view(); return dict(automatic=v["auto"],suggestions=[dict(id=i["id"],kind=i["kind"],what=i["label"],why=i.get("why","")) for i in v["ideas"]],in_use=[dict(id=i["id"],what=i["label"]) for i in v["used"]][:15],kept_charts=[c["title"] for c in v["charts"]],right_the_first_time=v["rate"])
    if about=="memories": v=move.view(); return dict(used=v["on"],habits=[dict(id=x["id"],text=txt(x.get("text"),160)) for x in v["habits"]][:40],projects=[dict(id=x["id"],name=x["name"]) for x in v["projects"]])
    if about=="posts": return dict(posts=[dict(id=x["id"],site=x["site"],title=x["title"] or txt(x["text"],60),sent=x["sent"]) for x in post.view()["posts"]][:30])
    if about=="recordings": return dict(recordings=[dict(id=x["id"],goal=txt(x["goal"],90)) for x in drive.view()["drives"]])
    if about=="conversations": return dict(this=(chats.idx.get(P.S["chat"]) or {}).get("title"),others=[c["title"] for i,c in list(chats.idx.items())[-40:] if i!=P.S["chat"]])
def accounts(): v=links.view(); return [(a["id"],a["addr"]) for a in v["mail"]]+[(c["id"],c["name"]) for c in v["cal"]]+[(a["id"],a["name"]) for a in v["apps"] if a["on"]]
def bits(t):
    """The words of a text; Chinese, Japanese and Korean have no gaps, so there it is every two signs."""
    t=t.lower(); return set(re.findall(r"[^\W\d_\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]{3,}",t))|{x[i:i+2] for x in re.findall(r"[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]+",t) for i in range(len(x)-1)}
def manual(q):
    """The parts of the guide that fit a question, in the user's language, and the titles of all the others."""
    g=setup.guide(P.AGENT["name"]); ps=[]; add=lambda t,*x:ps.append((t," ".join(map(str,x))))
    for t,x in g["first"]: add(t,x)
    for l in g["lessons"]: add(l["t"],l["s"],*[": ".join(w) for w in l["ways"]],*[f"{n}. {x}" for n,(x,_) in enumerate(l["steps"],1)],*[": ".join(w[:2]) for w in l["flows"]])
    for _,t,x,e in g["can"]: add(t,x,*e)
    for _,t,x,e in g["pages"]: add(t,x,e)
    for t,x in g["how"]: add(t,*x)
    for t,x in g["faq"]: add(t,x)
    add(g["nav"][5],*g["no"]); w=bits(q); all_=[(bits(t),bits(x)) for t,x in ps]; much=lambda b:1/(1+sum(b in a or b in c for a,c in all_))
    rank=sorted(((sum(much(b)*(3 if b in a else 1) for b in w if b in a or b in c),-n) for n,(a,c) in enumerate(all_)),reverse=True); hit=[-n for v,n in rank[:5] if v>0 and v>=rank[0][0]*.35]
    return dict(fits=[dict(title=ps[n][0],text=ps[n][1]) for n in hit],other_parts=[t for n,(t,_) in enumerate(ps) if n not in hit])
def look(d):
    a=d.get("about"); a=[x for x in([a] if isinstance(a,str) else a if isinstance(a,list) else []) if x in HOW] or ["guide" if d.get("question") else "widgets"]
    return dict(now={x:manual(str(d.get("question") or "")) if x=="guide" else see(x) for x in dict.fromkeys(a)},what_desk_do_can={x:HOW[x] for x in dict.fromkeys(a)})

# asking the user, in the same yellow bar as every other question
def ask(what):
    with P.L:
        if P.S["state"]!="working": return False
        ev=threading.Event(); ask_.update(ev=ev,yes=False); it=P.add("ask",P.tr("ask"),detail=what,why=""); P.state(state="ask",ask=dict(what=what,why="",more=False),now=P.tr("n_ask"))
    end=time.time()+1800
    while not ev.wait(.3) and P.S["state"]=="ask" and time.time()<end: pass
    with P.L:
        ask_["ev"]=None; yes=ask_["yes"]; P.edit(it,True,answer=P.tr("ans_yes" if yes else "ans_no"))
        if P.S["state"]=="ask": P.state(state="working",ask=None,now=P.tr("n_go"))
    return yes
def answered(yes):
    """The user pressed yes or no; true when the question was one of these."""
    ev=ask_["ev"]
    if not ev: return False
    ask_["yes"]=yes; ev.set(); return True

# what has to wait until the answer is there: these restart the engine or change the page
def after():
    while True:
        time.sleep(.4)
        if not later or P.S["state"] in("working","ask","stopping") or P.S.get("_cfg") or board.busy(): continue
        with LK: name,do=later.pop(0)
        try: e=do()
        except Exception as x: print("desk_do:",P.clean(repr(x)),flush=True); P.better.fault("/hands/do",x); e=P.tr("x_conn")
        if e and e==P.tr("x_busy"):
            with LK: later.insert(0,(name,do))
        elif isinstance(e,str) and e: P.add("say",f"{name}: {e}")
def show(**d): P.push("go",dict(d,phone=way["phone"])); return ""

class No(Exception): pass
def need(v,why):
    if not v: raise No(why)
    return v
def ok(e):
    if isinstance(e,dict): e=e.get("error")
    if e: raise No(e)
def member(n): return need(pick(board.crew(),n,lambda a:a["name"]),"There is no crew member with this name.")
def fields(d,w):
    """The fields of a widget in the words of the tool, on top of what it is now."""
    w=dict(w)
    if "title" in d: w["t"]=d["title"]
    if "place" in d: w["at"]=need(d["place"] in widget.AT and d["place"],"place: top, left, right or bottom")
    if "color" in d: w["c"]=COLORS.index(need(d["color"] in COLORS and d["color"],"color: "+", ".join(COLORS)))
    if "big" in d: w["big"]=flag(d["big"])
    if "shown_on" in d: w["on"]=dict(both="",desk="desk",phone="phone").get(d["shown_on"],"")
    if "text" in d: w["x"]=d["text"]
    if "day" in d: w["day"]=need(re.fullmatch(r"\d{4}-\d\d-\d\d",str(d["day"])) and d["day"],"day: YYYY-MM-DD")
    if "zone" in d: w["z"]=d["zone"]
    if isinstance(d.get("items"),list): w["rows"]=[dict(t=re.sub(r"^\[[xX ]?\]\s*","",str(i)),d=bool(re.match(r"\[[xX]\]",str(i)))) for i in d["items"]]
    if isinstance(d.get("links"),list): w["rows"]=[dict(t=" ".join(str(i).split()[:-1]),u=str(i).split()[-1]) for i in d["links"] if str(i).split()]
    for k,on in(("done",True),("open",False)):
        if d.get(k): need(pick(w.get("rows") or [],d[k],lambda r:r["t"]),"There is no such to-do.")["d"]=on
    return w
def items(do,d):
    """Everything about widgets. Returns the new list."""
    its=json.loads(json.dumps(widget.D["items"])); find=lambda i:need(next((w for w in its if w["id"]==i),None) or pick(its,i,lambda w:w["t"] or w["k"]),"There is no widget with this id.")
    if do=="widget_remove":
        if d.get("id")=="all": return []
        w=find(d.get("id")); return [x for x in its if x is not w]
    if do=="widget_template":
        t=need(pick(widget.D["mine"]+widget.sets(),d.get("name"),lambda x:x["name"]),"There is no template with this name."); new=[dict(w,id="") for w in t["items"]]; return its+new if flag(d.get("add")) else new
    if do=="widget_add":
        need(d.get("kind") in widget.KINDS,"kind: "+", ".join(widget.KINDS)); w=fields(d,dict(id="",k=d["kind"],at="right",c=dict(note=1,ask=2,days=3,link=4).get(d["kind"],0)))
        if d["kind"]=="days": need(d.get("day"),"day is missing")
        if d["kind"]=="link": need(any(widget.web(r["u"]) for r in w.get("rows") or []),"links: name and web address")
        if d["kind"]=="ask": need(txt(d.get("text")),"text: the request that goes into the message box")
        need(len(its)<widget.MOST,"There are 40 widgets already."); its.append(w)
    else: w=find(d.get("id")); w.update(fields(d,w))
    if d.get("before"): t=find(d["before"]); need(t is not w,"before: another widget"); its=[x for x in its if x is not w]; its.insert(its.index(t),w)
    return its

def sure(do,d):
    """The words for the user when a change is one that needs their yes."""
    if do=="member_remove": return P.tr("ha_member",member(d.get("name"))["name"])
    if do=="card_remove": return P.tr("ha_card",loose(d)["title"])
    if do=="board_clear": return P.tr("ha_clear",sum(c["state"]=="done" and not board.held(c) for c in board.B["cards"]))
    if do=="conversation_remove": return P.tr("ha_chat",chats.idx[talk(d.get("title"))]["title"])
    if do=="update": return P.tr("ha_update",need(better.D["new"],"This is already the newest version."))
    if do=="flow_delete": return P.tr("ha_remove",need(chart(),"This conversation has no flow chart.")["title"])
    if do=="ai_remove": i=company(d); return P.tr("ai_drop_q",setup.KEYS[i][0])
    if do=="account_remove": return P.tr("ha_off",account(d)[1])
    if do=="skill_add": return skill_words(d)
    if do=="skill_remove": return P.tr("ha_remove",added(d)["title"])
    if do=="suggestion_use": i=one_of(better.view()["ideas"],d); return P.tr("ha_use",i["label"])
    if do=="imported_remove": return P.tr("ha_remove",P.tr("mv_kept") if d.get("id")=="all" else txt((lambda x:x.get("name") or x.get("text"))(one_of(move.view()["habits"]+move.view()["projects"],d)),120))
    if do=="post_remove": x=one_of(post.view()["posts"],d); return P.tr("ha_remove",x["site"]+": "+(x["title"] or txt(x["text"],60)))
    if do=="recording_remove": return P.tr("ha_remove",txt(one_of(drive.view()["drives"],d)["goal"],90))
    if do=="hearing": need(not media.ears()["have"],"It is installed already."); return P.tr("fl_ear",media.SIZE)
    if do=="ability" and flag(d.get("on")) and d.get("name") in NET: k="wa_on_" if d["name"]=="web_ai" else "po_on_"; return P.tr(k+"t")+"\n"+P.tr(k+"s")
    if do=="ability" and flag(d.get("on")): need(d.get("name") in ABLE,"name: "+", ".join(ABLE)); return P.tr("ha_able",P.tr("ha_"+d["name"]))
def one_of(xs,d): return need(next((x for x in xs if x["id"]==d.get("id")),None),"There is nothing with this id. desk_look shows the ids.")
def company(d): i=ai.which(txt(d.get("company")).split("|")[0]) or txt(d.get("company")); need(i in setup.KEYS and i in ai.mine(),"company: one that is connected with a key, by its id"); need(setup.load().get("which")!=i,P.tr("ai_lead_has")); return i
def account(d): return need(pick(accounts(),d.get("name"),lambda a:a[1]),"There is no account with this name.")
def added(d): xs=[x for x in able.view()["skills"] if x["kind"]!="in"]; return need(pick(xs,d.get("name"),lambda x:x["name"]) or pick(xs,d.get("name"),lambda x:x["title"]),"There is no added skill with this name. The others can only be switched off.")
def fetch(kind,q):
    """A search for skills, or the look into one, and its result."""
    ok(able.act("/skill/"+kind,dict(q=q))); n=able.job["n"]; end=time.time()+160
    while able.job["n"]==n and able.job["state"]=="run" and time.time()<end: time.sleep(.2)
    return need(able.job["n"]==n and able.job["state"]=="ok" and able.job["got"],"Nothing was found, or the network did not answer.")
def skill_words(d):
    g=fetch("look",txt(d.get("id"),300)); need(g.get("ok"),"The safety check refused this skill. Do not add it another way. Reason: "+txt(g.get("why"),200)); return P.tr("ha_skill",g["name"],P.tr("sk_safe" if g.get("verdict")=="safe" else "sk_warn"))
def loose(d): return need(pick([c for c in board.B["cards"] if not c.get("plan")],d.get("title"),lambda c:c["title"]),"There is no such card.")
def talk(t): return need(pick([i for i in chats.idx if i!=P.S["chat"]],t,lambda i:chats.idx[i]["title"]),"There is no other conversation with this title, or there are several.")
def wait(name,p,/,**d):
    with LK: later.append((name,lambda:P.act(p,d)))
    return "after"
def step(n,cs): return need(isinstance(n,int) and 0<n<=len(cs) and cs[n-1],"There is no step with this number.")

def one(do,d,cs):
    """One change. "" is done, "after" comes after the answer. cs: the steps of the chart when the call began, so numbers stay true."""
    if do in("widget_add","widget_change","widget_remove","widget_template"): widget.arrange(items(do,d)); return ""
    if do=="widget_undo": need(widget.back(),"There is nothing to take back."); return ""
    if do=="widget_keep": ok(widget.act("/widget/keep",dict(name=d.get("name")))); return ""
    if do in("member_add","member_change"):
        a=member(d.get("name")) if do=="member_change" else dict(id="",name=d.get("name"),job="",ai="",effort=""); v=d.get("ai",a["ai"]) or ""; need(not v or v=="lead" or v in see("ai")["ais"],"This AI is not in the list of ais.")
        ok(board.act("/board/agent",dict(id=a["id"],name=d.get("new_name") or a["name"],job=d.get("good_at") or a["job"],ai=v)))
        if "thinking" in d: ok(ai.act("/ai/member",dict(id=member(d.get("new_name") or a["name"])["id"],effort=d["thinking"] or "")))
        return ""
    if do=="balance_from": ok(purse.teach(d)); return ""
    if do=="member_remove": ok(board.act("/board/agent/delete",dict(id=member(d.get("name"))["id"]))); return ""
    if do in("member_note","member_forget"):
        a=member(d.get("name"))
        if do=="member_note": ok(board.act("/board/memory",dict(id=a["id"],text=need(txt(d.get("text"),240),"text is missing")))); return ""
        ok(board.act("/board/memory/delete",dict(id=a["id"],note=need(pick(a.get("memory") or [],d.get("text"),lambda m:m["text"]),"There is no such note, or there are several.")["id"]))); return ""
    if do=="card_stop": ok(board.act("/board/stop",dict(id=loose(d)["id"]))); return ""
    if do=="card_again": ok(board.act("/board/again",dict(id=loose(d)["id"],text=txt(d.get("text"),4000)))); return ""
    if do=="card_remove": ok(board.act("/board/delete",dict(id=loose(d)["id"]))); return ""
    if do=="board_clear": ok(board.act("/board/clear",{})); return ""
    if do=="board_pause":
        if board.B["paused"]!=flag(d.get("on",True)): ok(board.act("/board/pause",{}))
        return ""
    if do=="board_at_once": ok(board.act("/board/slots",dict(n=d.get("n")))); return ""
    if do=="flow_again": ok(better.act("/better/again",dict(id=need(pick(better.view()["charts"],d.get("title"),lambda c:c["title"]),"There is no kept chart with this title.")["id"]))); return ""
    if do.startswith("flow_"):
        p=need(chart(),"This conversation has no flow chart. Make one with plan_work."); num=lambda k:[step(n,cs)["id"] for n in(d[k] if isinstance(d[k],list) else [d[k]]) if n]
        if do=="flow_start": ok(plan.act("/plan/go",dict(id=p["id"])))
        elif do=="flow_stop": ok(plan.act("/plan/stop",dict(id=p["id"])))
        elif do=="flow_skip": ok(plan.act("/plan/skip",dict(id=p["id"])))
        elif do=="flow_rename": ok(plan.act("/plan/name",dict(id=p["id"],title=d.get("title"))))
        elif do=="flow_delete": ok(plan.act("/plan/delete",dict(id=p["id"])))
        elif do=="flow_keep": ok(better.act("/better/keep",dict(plan=p["id"])))
        elif do=="flow_remove": ok(plan.act("/plan/cut",dict(id=p["id"],card=step(d.get("step"),cs)["id"])))
        elif do in("flow_step","flow_add"):
            c=step(d.get("step"),cs) if do=="flow_step" else dict(id="",title="",task="",check="",who="",level="",after=[],back="",max=3)
            if d.get("who"): member(d["who"])
            ok(plan.act("/plan/step",dict(id=p["id"],card=c["id"],title=d.get("title",c["title"]),task=d.get("details",c["task"]),goal=d.get("goal",c["check"]),who=member(d["who"])["id"] if d.get("who") else c["who"] if "who" not in d else "",level=d.get("difficulty",c["level"]),after=num("after") if "after" in d else c["after"],back=(num("back_to") or [""])[0] if "back_to" in d else c["back"],rounds=d.get("rounds",c["max"]),before=(num("before") or [""])[0] if d.get("before") else "")))
        else: raise No("Unknown change. desk_look tells what is possible.")
        return ""
    if do=="schedule_add": r=times.put(d); need(isinstance(r,dict),r); return ""
    if do=="schedule_change": r=times.put({k:v for k,v in d.items() if k!="id"},str(d.get("id"))); need(isinstance(r,dict),r); return ""
    if do in("schedule_remove","schedule_now"):
        j=need(times.get(d.get("id")),"There is no such entry.")
        if do=="schedule_remove": times.drop(j["id"]); return ""
        with LK: later.append(("",lambda:times.act("/times/now",dict(id=j["id"]))))
        return "after"
    if do=="phone_test": need(ring.D["on"] and ring.D["topic"],"The phone is not connected for messages yet. Use need_user with kind page and page phone_messages."); ok(ring.act("/ring/test",{})); return ""
    if do=="phone_messages":
        if "show_text" in d: ok(ring.act("/ring/more",dict(on=flag(d["show_text"]))))
        if "on" in d: need(ring.D["topic"] or not flag(d["on"]),"The phone is not connected for messages yet. Use need_user with kind page and page phone_messages."); ok(ring.act("/ring/use",dict(on=flag(d["on"]))))
        return ""
    if do=="lead_ai": v=d.get("ai") or ai.lead(); need(v in see("ai")["ais"] or v==ai.lead(),"This AI is not in the list of ais."); return wait(P.tr("ai_t"),"/ai/lead",ai=v,**(dict(effort=d["thinking"] or "") if "thinking" in d else {}))
    if do=="difficulty_ai":
        need("ai" in d or "thinking" in d,"ai or thinking is missing")
        if "ai" in d: ok(ai.act("/ai/level",dict(id=d.get("difficulty"),ai=d["ai"] or "")))
        if "thinking" in d: ok(ai.act("/ai/level",dict(id=d.get("difficulty"),effort=d["thinking"] or "")))
        return ""
    if do=="account_use":
        s=need(next((x for x in ai.seats() if str(ai.number(x))==str(d.get("number")).strip()),None),"number: one of chatgpt_accounts in desk_look about ai")
        need(s["id"]!=ai.used_now() or ai.seats()[0]["id"]!=s["id"],"This account is already the one in use.")
        return wait(P.tr("ai_t"),"/ai/seat",do="first",seat=s["id"])
    if do=="ai_refresh": ok(ai.act("/ai/refresh",{})); return ""
    if do=="ai_remove": return wait(P.tr("ai_t"),"/ai/remove",id=company(d))
    if do=="account_remove": i=account(d)[0]; return wait(P.tr("li_t"),"/links/drop",id=i)
    if do=="skill_find": return dict(found=[{k:x.get(k) for k in("id","name","about")} for x in ([fetch("look",txt(d.get("words"),300))] if str(d.get("words")).startswith("https://") else fetch("search",need(txt(d.get("words"),100),"words is missing")))][:10])
    if do=="skill_add": return wait(P.tr("sk_t"),"/skill/add",q=txt(d.get("id"),300))
    if do=="skill_remove": return wait(P.tr("sk_t"),"/skill/remove",name=added(d)["name"])
    if do=="improve_auto": ok(better.act("/better/auto",dict(on=flag(d.get("on"))))); return ""
    if do=="improve_now": return wait(P.tr("be_t"),"/better/look")
    if do in("suggestion_use","suggestion_drop","suggestion_undo"): one_of(better.view()["used" if do=="suggestion_undo" else "ideas"],d); ok(better.act("/better/"+dict(use="use",drop="no",undo="undo")[do[11:]],dict(id=d["id"]))); return ""
    if do=="imported_use": ok(move.act("/move/use",dict(on=flag(d.get("on"))))); return ""
    if do=="imported_remove": ok(move.act("/move/drop",dict(id=d.get("id")))); return ""
    if do=="post_sent": one_of(post.view()["posts"],d); ok(post.act("/post/sent",dict(id=d["id"],on=flag(d.get("on",True))))); return ""
    if do=="post_remove": ok(post.act("/post/drop",dict(id=d["id"]))); return ""
    if do=="recording_remove": ok(drive.act("/drive/drop",dict(id=d["id"]))); return ""
    if do=="hearing": ok(P.act("/file/ears",{})); return ""
    if do=="open_folder": ok(P.act("/guide/folder",{})); return ""
    if do=="lead_kind": need(d.get("card") in setup.CARDS,"card: "+", ".join(setup.CARDS)); return wait(P.tr("settings"),"/setup/card",card=d["card"],name=setup.load().get("name") or "")
    if do=="language":
        l=need(d.get("language") or d.get("code") or d.get("name"),"language is missing"); l=l if l in setup.langs() else need(next((a for a,b in setup.langs().items() if b.lower()==str(l).lower()),""),"language: "+", ".join(setup.langs()))
        with LK: later.append((P.tr("settings"),lambda:P.act("/setup/lang",dict(lang=l)) or show(reload=True)))
        return "after"
    if do=="lead_name": return wait(P.tr("settings"),"/setup/card",card=setup.load().get("card") or "general",name=need(txt(d.get("name"),20),"name is missing"))
    if do=="ability" and d.get("name") in NET: return wait(P.tr("wa_able" if d["name"]=="web_ai" else "po_able"),"/post/on",what="ai" if d["name"]=="web_ai" else "",on=flag(d.get("on")))
    if do=="ability": return wait(P.tr("ha_"+need(d.get("name") in ABLE and d["name"],"name: "+", ".join((*ABLE,*NET)))),"/guide/switch",id=ABLE[d["name"]],on=flag(d.get("on")))
    if do=="long_conversations": need(d.get("tokens") in setup.CAPS,"tokens: "+", ".join(map(str,setup.CAPS))); return wait(P.tr("settings"),"/compact",cap=d["tokens"])
    if do=="pause_new_tasks": P.state(paused=flag(d.get("on",True))); P.wake.set(); return ""
    if do=="update": return wait(P.tr("up_do"),"/update/go")
    if do=="details": return show(details=flag(d.get("on",True)))
    if do=="open_page":
        g=need(d.get("page") in PAGES and d["page"],"page: "+", ".join(PAGES)); need(not(way["phone"] and g in FAR),"This page opens only on the computer itself, and the user writes from the phone. Tell them.")
        with LK: later.append(("",lambda:show(to=PAGES[g])))
        return "after"
    if do=="skill": n=need(pick(able.view()["skills"],d.get("name"),lambda x:x["name"]) or pick(able.view()["skills"],d.get("name"),lambda x:x["title"]),"There is no such skill."); ok(able.act("/skill/use",dict(name=n["name"],on=flag(d.get("on"))))); return ""
    if do=="conversation_rename": ok(P.act("/chat/rename",dict(chat=talk(d["title"]) if d.get("title") else P.S["chat"],title=d.get("new_title")))); return ""
    if do=="conversation_remove": ok(P.act("/chat/delete",dict(chat=talk(d.get("title"))))); return ""
    raise No("Unknown change. desk_look tells what is possible.")
def do(d):
    if P.S["state"]!="working": return dict(error="Only while a task of the user is being worked on.")
    cs=d.get("changes"); cs=[cs] if isinstance(cs,dict) else cs; out=dict(done=[],after_your_answer=[],not_done=[])
    if times.on() and not all("widget_" in str(c)[:40] for c in cs or []): return dict(error="In a planned job only widgets can be changed.")
    if not isinstance(cs,list) or not cs: return dict(error="changes: a list of changes. desk_look tells what is possible.")
    todo=[]; words=[]
    for c in cs[:40]:
        if isinstance(c,str):
            try: c=json.loads(c)
            except ValueError: c=dict(do=c)
        c=dict(c) if isinstance(c,dict) else {}; c.update(c.pop("with")) if isinstance(c.get("with"),dict) else None; n=str(c.pop("do","") or "")
        try: q=sure(n,c); todo.append((n,c,bool(q))); words+=[q] if q else []
        except No as x: out["not_done"].append(dict(change=n,why=str(x)))
    yes=ask("\n".join(dict.fromkeys(words))) if words else True
    if P.S["state"]!="working": return dict(error="The user stopped this task.")
    p=chart(); steps=plan.cards(p) if p else []; was=widget.now(); moved=False
    for n,c,q in todo:
        if q and not yes: out["not_done"].append(dict(change=n,why="The user said no. Do not ask again and do not do it another way.")); continue
        try: r=one(n,c,steps); out["after_your_answer" if r=="after" else "done"].append(n); out.update(r) if isinstance(r,dict) else None; moved|=n.startswith("widget_") and n not in("widget_keep","widget_undo")
        except No as x: out["not_done"].append(dict(change=n,why=str(x)))
        except(TypeError,ValueError,KeyError,AttributeError) as x: print("desk_do:",n,P.clean(repr(x)),flush=True); out["not_done"].append(dict(change=n,why="These fields do not fit. desk_look tells which ones it needs."))
    if moved: widget.old.append(was); del widget.old[:-20]
    if moved: out["widgets_now"]=[dict(id=w["id"],kind=w["k"],title=w["t"],place=w["at"]) for w in widget.D["items"]]
    if out["after_your_answer"]: out["note"]="These happen by themselves as soon as your answer is finished; some take half a minute. Say so."
    return {k:v for k,v in out.items() if v}
def act(p,d):
    if d.get("phone"): return P.tr("x_ref")
    return look(d) if p=="/hands/look" else do(d) if p=="/hands/do" else P.tr("x_ref")
