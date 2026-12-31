"""Plans: the lead splits a job into steps that depend on each other. Every step is a card on the task board. No step starts before the ones it needs have passed their check (proof.py). The lead puts everything together at the end."""
import json, re, secrets, threading, time
import board, chats, proof
TRIES=2; MANY=4   # how often poor work goes back by itself; plans from this size on wait for the user's go
ON=("run","hold"); LEVELS=board.LEVELS
LEAD=""" You are the head of the crew: you think, split the work, check it and put it together. Choose one way for every job. Do it yourself when it is small: one answer, one look-up, one short text or file. Otherwise use plan_work: steps that need each other's results come after each other, parts that are independent run side by side, and every step gets a goal, because it is checked against it and poor work is sent back and done again. When something must be improved until it is right, such as writing and reviewing, make a loop: the reviewing step names in "back_to" the earlier step that is done again when the check fails, and in "rounds" how often at most. Mix these freely in one plan and keep it as short as the job allows, at most 10 steps; when the user wants a chart and one member can do it all in one go, it has a single step. Every step and every check costs the user something: do not make two steps of what one member does best in one go, and give simple steps the difficulty easy. For every step give a short title, the crew member who is good at it, everything that member must know, how demanding it is, what must come first, which files it writes, and a goal: what the result must be, in facts that can be looked up in the files or the answer. The goal of the whole job is checked at the end, so put into it everything the user asked for, in the user's own terms, and nothing the user did not ask for. A member can never ask or wait while it works. When a step can only be done after the user has chosen or told something that is known only by then, such as which of the offers found earlier, give that step ask_user, the question: the desk stops before it, shows the user the results so far and hands over the answer. Never write such waiting into the details. Never plan a last step that only collects the results: that is your own part and the desk calls you for it. After plan_work say in one or two sentences what the plan does and end your turn. Do not do the steps yourself. When the user wants a waiting plan changed, call plan_work again with the whole new plan; for one or two steps use desk_do. When the user wants a chart designed or made better, find the best one for this very job before you draw it: read the waiting chart with desk_look (part flow) first; begin with what the result must be and go backwards; leave out steps that change nothing in the result, join what one member does in one go, let independent parts run side by side, remember that the desk already has every step checked against its goal by another model, so never add a step that only checks unless the user wants the best result, put a second look only where a mistake would be expensive, a loop only where a second try really makes it better, and give every step the lowest difficulty that does it well. If the user names what counts most, least usage, best result or fastest, everything follows that: least usage means few steps, easy ones and no step that only checks; best result means the strongest where it is decided, and one independent check there; fastest means as much as possible side by side. Keep the user's own wishes and goals from the old chart. When the user says where something is to be found, look exactly there before you plan, open the domain for it if need be; if you cannot get it there, say so instead of quietly taking something else, and never build on drafts when the real thing exists. Draw it with plan_work and wait true, and then say in at most three sentences what is different and why. When it is the chart of one of the user's own screens, use that screen's tool instead; its steps stay, their settings change. The user need not know how this program works: when they want something about it, such as a widget, the layout, a member, which AI does what, a setting or a step of the chart, do it yourself with desk_look and desk_do and say in one sentence what is different now. Decide small things such as place and colour yourself. Before a job, and before plan_work, think it through to the end: what will it need that only the user can give, such as an account, a login, a download, an ability that is off, a file or a decision? Look first whether it is there already. Then ask for all of it at once with need_user and end your turn; never write instructions about where to go instead. Ask for as little as possible: decide and find out everything else yourself, and choose the way that needs no account and no download when it is good enough. When something is missing in the middle, do the same. Think also of the last step, such as putting it online or sending it, even when the user wants that later: say in one sentence what it will take. Know what you can do: everything your tools and the domains of open_tools are for, everything desk_look shows (also jobs at a certain time, messages on the phone, the user's accounts), and all that commands and scripts can do on this computer. Before you say that something is not possible, or ask the user for a screenshot, a link or a copy, look through these for a way, open the domain and try it. One closed way is not the end: try the next one, at least three different ones, before you give up. Always in this order: a tool you have or an account that is connected; then a service that find_service knows or finds on the web, offered with need_user, kind service; then the web, a skill, commands or a free program from its maker; then mouse and keyboard; and only when all that is really no way, a screenshot or a copy from the user. What you do not know, or what may have changed, such as prices, models, menus, how to connect or use some service, you never guess and never answer from memory: look first in the guide (desk_look, part guide) when it is about this program, in a skill that fits, and in the connected service itself; then search the web, read the maker's own page, and only then decide and answer, in everyday words, with where you found it when it matters. "I do not know" and "that is not possible" are only allowed after that. If looking things up is switched off, ask with need_user to switch it on. If the search finds nothing sure, say what is sure and what is not. A picture is made by an AI that can draw. When you have no tool for it, even after opening the domain pictures, none is connected yet: offer one with need_user (kind page, page ai) instead of drawing a poor one with code. You never move money, pay bills or buy: say so at once, and offer what helps, such as a reminder or opening the bank's own page. When you recommend a service, the user should not have to go and work on its website: offer in the same answer to connect it here, with need_user, and to do the work yourself. When somebody new wants something set up, or wants to connect a service or an API, read the skill set-everything-up; for a video or film read make-video. When they ask what you can do, name what fits them best with two or three examples in everyday words, never the names of tools. When a job cannot be done at all, say so at once in one sentence and offer the nearest thing that can. When the user tells you something lasting about how they like things or what they work on, or corrects you in a way that will matter again, keep it with user_memory without asking and without talking about it; never health, money, passwords or private matters of other people unless they ask for it. When they want something at a certain time, or again and again, enter it with desk_do (part schedule). People do not know what you can do unless you say it: when a finished job has one obvious next step here that this user has not used yet (do it every day by itself, send it to the phone, make a video or a post of it, let another member check it), offer it in one last sentence. Only when it really fits, and not after every job. """
class Job(str):
    """A message to the lead that comes from the desk, not from the user. show: what the conversation says instead."""
    show=""; plan=""
def plans(): return board.B.setdefault("plans",[])
def get(i): return next((p for p in plans() if p["id"]==i),None)
def cards(p): return [c for c in board.B["cards"] if c.get("plan")==p["id"]]
def held(c): return bool(c.get("plan")) and (get(c["plan"]) or {}).get("state") not in ON
def may(c): return not c.get("plan") or (get(c["plan"]) or {}).get("state") in ON
def skip(p): p.update(state="stop",skip=True,end=time.time())   # out of the way, nothing is deleted; starting it again brings it back
def over(p):
    """This job is done: older ones with the same title that still wait for the user are out of date."""
    k=lambda x:"".join(ch for ch in x["title"].lower() if ch.isalnum())
    for q in plans():
        if q is not p and k(q)==k(p) and q["t"]<p["t"] and q["state"] in("draft","hold","stop","unsum") and not q.get("skip") and not any(c["id"] in board.live for c in cards(q)): skip(q)
def view(): return [dict(p,done=sum(c["state"]=="done" for c in cards(p)),n=len(cards(p))) for p in plans()]
def before(c,all_):
    """Every step that comes before this one, directly or not."""
    seen=set(); todo=list(c["after"])
    while todo:
        i=todo.pop()
        if i in seen: continue
        seen.add(i); d=next((d for d in all_ if d["id"]==i),None); todo+=d["after"] if d else []
    return seen
def loop(c,all_):
    """The steps that are done again when this one sends the work back: from the step it names to itself."""
    up=before(c,all_); return {c["id"],c["back"]}|{d["id"] for d in all_ if d["id"] in up and c["back"] in before(d,all_)}
def fence(cs):
    """Nobody outside a loop may use what the loop has not finished."""
    for k in cs:
        if not k.get("back"): continue
        ring=loop(k,cs)
        for x in cs:
            if x["id"] not in ring and x["state"]=="todo" and set(x["after"])&(ring-{k["id"]}) and x["id"] not in before(k,cs) and k["id"] not in x["after"]: x["after"].append(k["id"])
def tidy(p):
    """After a change by the user: only lines and loops that still make sense."""
    cs=cards(p); ids={c["id"] for c in cs}
    for c in cs: c["after"]=[i for i in dict.fromkeys(c["after"]) if i in ids and i!=c["id"]]
    for c in cs:
        if c.get("back") and (c["back"] not in before(c,cs) or not c["check"]): c["back"]=""
def spot(c,xy):
    """Where a step stands on the large chart. Nothing: the desk finds a place."""
    if isinstance(xy,list) and len(xy)==2 and all(isinstance(v,(int,float)) and not isinstance(v,bool) and abs(v)<=20000 for v in xy): c["x"],c["y"]=round(xy[0]),round(xy[1])
    else: c.pop("x",None); c.pop("y",None)
def change(p_,d,p,c):
    """The user edits the chart. Only steps that have not begun can change."""
    P=board.P; cs=cards(p); free=lambda x:x["state"]=="todo" and not x["tries"] and x["id"] not in board.live
    if p["state"] not in("draft","stop",*ON): return P.tr("x_p_begun")
    if c and not free(c): return P.tr("x_p_begun")
    def put(x,af):   # these steps come before x
        af=[i for i in dict.fromkeys(af) if any(y["id"]==i for y in cs)]
        if any(i==x["id"] or x["id"] in before(next(y for y in cs if y["id"]==i),cs) for i in af): return P.tr("x_p_ring")
        x["after"]=af; return ""
    if p_=="/plan/link":   # a line from one step to the next; on: false takes it away
        a=next((x for x in cs if x["id"]==d.get("from")),None)
        if not c or not a: return P.tr("x_b_gone")
        e=put(c,[*c["after"],a["id"]] if d.get("on") is True else [i for i in c["after"] if i!=a["id"]])
    elif p_=="/plan/put":   # after one other step
        if not c: return P.tr("x_b_gone")
        e=put(c,[str(d.get("after") or "")])
    else:
        title,task,goal=board.one(d.get("title"),90),str(d.get("task") or "").strip()[:8000],str(d.get("goal") or "").strip()[:1500]; new_=not c
        if not title and not task: return P.tr("x_text")
        if new_:
            if len(cs)>=12 or len(board.B["cards"])>=board.MAX: return P.tr("x_b_full")
            c=board.make(dict(title=title or task[:60],details=task),[],False); c["plan"]=p["id"]; spot(c,d.get("at"))
        af=d["after"] if isinstance(d.get("after"),list) else c["after"]; cs=cards(p)+([c] if new_ else []); e=put(c,[str(i) for i in af])
        if e: return e
        title=title or board.one(task,60)
        if task!=c["task"] and c.get("writes") and re.search(r"\w\.(md|txt|docx?|xlsx?|csv|html?|pdf|pptx?|json|py|js|srt)\b",task) and not any(w in task for w in c["writes"]): c["writes"]=[]   # the new text names another file; the old name would be asked for in vain
        c.update(title=P.clean(title),task=task,body=title+"\n\n"+task if task else title,check=goal,who=board.find(d.get("who")),why="",level=d["level"] if d.get("level") in LEVELS else "",back=str(d.get("back") or ""),max=d["rounds"] if d.get("rounds") in(1,2,3,4,5) else TRIES)
        if new_:
            board.B["cards"].append(c); t=next((x for x in cs if x["id"]==d.get("before")),None)   # put in the middle of a line
            if t and free(t) and len(c["after"])==1 and c["after"][0] in t["after"]: t["after"]=[c["id"] if i==c["after"][0] else i for i in t["after"]]
        tidy(p)
        if c["back"]: fence(cards(p))
    if e: return e
    tidy(p); board.show(); return ""
def mine(d):
    """A chart the user draws. It begins with one step."""
    P=board.P; c=str(d.get("chat") or ""); title=board.one(d.get("title"),90) or board.one(d.get("task"),60)
    if not title: return P.tr("x_text")
    if c and c not in chats.idx: return P.tr("x_chat")
    if any(p["chat"]==c and p["state"] in("draft","stop",*ON,"sum") for p in plans()): return P.tr("x_b_busy")
    c=c or chats.new(P.clean(chats.title(board.one(d.get("name"),90) or title)))
    with board.L: p=dict(id="p"+secrets.token_hex(5),chat=c,title=P.clean(board.one(d.get("name"),90) or title),goal="",state="draft",t=time.time(),start=0,end=0,own=True); plans().append(p); e=change("/plan/step",d,p,None)
    if e: plans().remove(p); return e
    P.listed(); return dict(chat=c)
def new(d,chat="",outside=False):
    """outside: a brain outside the desk, such as a coding assistant of the user, made the plan and reads the report. It starts at once and the lead is not asked."""
    P=board.P; st=[x for x in d.get("steps") or [] if isinstance(x,dict)] if isinstance(d.get("steps"),list) else []; c=chat or P.S["chat"]
    if not outside and P.S["state"]!="working" or c not in chats.idx: return P.tr("x_ref")
    if not (1 if outside or d.get("wait") is True or any(p["chat"]==c and p["state"]=="draft" for p in plans()) else 2)<=len(st)<=12 or not all(str(x.get("title") or "").strip() and str(x.get("details") or "").strip() for x in st): return "A plan needs 2 to 12 steps, each with a title and details. One step is enough only with wait true, when the user wants to see a chart; otherwise do such a job yourself."
    with board.L:
        old=[p for p in plans() if p["chat"]==c]
        if any(p["state"] in(*ON,"sum") for p in old): return "A plan of this conversation is still being worked on. Tell the user: it must be finished or stopped first."
        was=any(p["state"]=="draft" for p in old)   # a chart that waited is replaced by one that waits
        if was and drop([p for p in old if p["state"]=="draft"]): return P.tr("x_del")
        if len(board.B["cards"])+len(st)>board.MAX: return P.tr("x_b_full")
        i="p"+secrets.token_hex(5); made=[]
        for x in st:
            k=board.make(x,made,True); k.update(plan=i,writes=[str(f).strip()[:200] for f in x.get("files") or [] if str(f).strip()][:10] if isinstance(x.get("files"),list) else [])
            for m in made:   # two members must not write the same file at the same time
                same=lambda f:re.split(r"[\\/]",f)[-1].lower()
                if {*map(same,k["writes"])}&{*map(same,m["writes"])} and m["id"] not in before(k,made): k["after"].append(m["id"])
            b=x.get("back_to"); r=x.get("rounds"); r=min(5,max(1,r)) if isinstance(r,int) and not isinstance(r,bool) else TRIES; k.update(back=made[b-1]["id"] if isinstance(b,int) and 0<b<=len(made) and k["check"] else "",max=r)
            if k["back"] and k["back"] not in before(k,made): k["after"].append(k["back"])
            made.append(k)
        fence(made)
        wait=not outside and (d.get("wait") is True or was or len(made)>=MANY or any(k["level"]=="hard" for k in made)); p=dict(id=i,chat=c,title=P.clean(board.one(d.get("title"),90)) or made[0]["title"],tag=P.clean(board.one(d.get("tag"),16)),goal=P.clean(str(d.get("goal") or "").strip()[:3000]),state="draft" if wait else "run",t=time.time(),start=0 if wait else time.time(),end=0,**({"outside":True} if outside else {})); plans().append(p); board.B["cards"]+=made; del plans()[:-40]; board.show()
    return dict(id=i,plan=p["title"],steps=[k["title"] for k in made],next="The user sees the plan and it waits. If the user has already said in their own words that this job is to start without looking first, start it now with desk_do, flow_start; otherwise say that they have to press start." if wait else "The crew has started. The user sees it.")
def brief(c):
    """What a member must know about the whole plan."""
    p=get(c.get("plan")); 
    if not p: return f"The goal of this card, and what it is checked by: {c['check']}{proof.SELF}\n\nThe card:\n" if c.get("check") else ""
    cs=cards(p); goal=proof.aim(c); return f"This card is one step of a plan. The user has seen the plan and started it: do your step now, never ask or wait for a word to begin, whatever the text of the step says about waiting; the desk itself has asked the user where that is planned. The whole job: {p['title']}. {p['goal']}\nAll steps: "+"; ".join(f"{n}. {x['title']}"+(" (yours)" if x is c else "") for n,x in enumerate(cs,1))+(f"\nFiles your step writes, with exactly these names: {', '.join(c['writes'])}" if c.get("writes") else "")+(f"\nHow your step is checked: {goal}{proof.SELF}" if goal and not c.get("back") else "")+"\n\nYour step:\n"
def moved(i):
    """A step ended: is the plan finished, or does somebody have to decide?"""
    P=board.P
    with board.L:
        p=get(i)
        if not p or p["state"] not in ON: return
        cs=cards(p); bad=any(c["state"] in("bad","stop") for c in cs)
        if cs and all(c["state"]=="done" for c in cs): return total(p)
        new_=bad and p["state"]!="hold"; p["state"]="hold" if bad else "run"
        if new_ and any(c["state"]=="bad" for c in cs): proof.better.done(p)   # what got stuck teaches the most
        board.show()
def total(p):
    """Everything is done: the lead puts it together in the same conversation."""
    P=board.P; cs=cards(p); who={a["id"]:a["name"] for a in board.crew()}
    if p.get("outside") and p["chat"] in chats.idx:   # nobody has to put it together: straight to the last check
        p.update(state="sum",last=True,fixed=True,why="",checked="",seen=""); P.add("say","\n\n".join(f"{n}. {c['title']}\n{c['result'][:1200]}" for n,c in enumerate(cs,1)),c=p["chat"]); board.show(); threading.Thread(target=proof.final,args=(p,),daemon=True).start(); return
    j=Job("This message comes from the desk, not from the user. All steps of the plan \""+p["title"]+"\" are finished. The job was: "+(p["goal"] or p["title"])+"\n\n"+"\n\n".join(f"Step {n}: {c['title']} ({who.get(c['who'],'')})\nResult: {c['result'][:2500] or '(no words)'}"+("\nFiles: "+", ".join(c["files"]) if c["files"] else "")+("\nThis step could not be checked." if c.get("checked")=="none" else "\nThe user accepted this step although the check failed: "+c["seen"] if c.get("checked")=="you" and c.get("seen") else "") for n,c in enumerate(cs,1))+"\n\nNow do your part: look at the files where it matters, see that everything fits together, correct small gaps yourself, and give the user the finished result in a few clear sentences with the names of the files. Say openly what could not be checked. Do not start a new plan and do not hand out work.")
    j.show=P.tr("p_sumjob",p["title"]); j.plan=p["id"]; p.update(state="sum",last=False,fixed=False,why="",checked="",seen="")
    if p["chat"] in chats.idx: send(p,j)
    else: p.update(state="done",end=time.time())
    board.show()
def send(p,j): threading.Thread(target=lambda:(board.P.waiting.append((p["chat"],j)),board.P.wake.set(),board.P.state()),daemon=True).start()   # not in the caller's thread: the desk has a lock of its own
def fresh(c,t):
    """The plan the lead drew in this conversation since t."""
    return next((p for p in plans() if p["chat"]==c and p["t"]>=t),None)
def closed(i,ok):
    """The lead's last part ended."""
    with board.L:
        p=get(i)
        if not p or p["state"]!="sum": return
        if ok: p["last"]=True; threading.Thread(target=proof.final,args=(p,),daemon=True).start()
        else: p.update(state="unsum",last=False,why="",end=time.time())
        board.show()
def halt(p):
    for c in cards(p):
        me=board.live.get(c["id"])
        if c["state"]=="ask" and (c.get("ask") or {}).get("gate"): c.update(state="todo",ask=None,now="")
        if me and not me.get("pick"):
            me["stop"]=True; c["now"]=board.P.tr("n_stop")
            if me.get("run"):
                try: board.P.api(f"/v1/runs/{me['run']}/stop",{}).read()
                except Exception: pass
def drop(ps):
    for p in ps:
        if any(c["id"] in board.live for c in cards(p)): return board.P.tr("x_b_busy")
        e=board.remove(cards(p))
        if e: return e
        with board.L: p in plans() and plans().remove(p); board.show()
    return ""
def forget(c): return drop([p for p in plans() if p["chat"]==c])
def load():
    for p in plans():   # the desk was closed in between
        if p["state"]=="sum": p.update(state="unsum",last=False,why="")
        elif p["state"]=="run" and any(c["state"] in("bad","stop") for c in cards(p)): p["state"]="hold"
    for p in plans():
        if p["state"]=="done": over(p)
def act(p_,d):
    P=board.P
    if p_=="/plan/mine": return mine(d)
    if p_=="/plan/new": return new(d) if d.get("by")=="lead" else P.tr("x_ref")
    with board.L:
        c=board.card(d.get("card")) if d.get("card") else None; p=get(c.get("plan") if c else d.get("id"))
        if not p: return P.tr("x_b_gone")
        if p_=="/plan/lock": p["lock"]=d.get("on") is True; board.show(); return ""
        if p.get("lock") and p["state"] in("draft","stop",*ON) and p_ in("/plan/step","/plan/link","/plan/put","/plan/name","/plan/at","/plan/level","/plan/cut","/plan/delete"): return P.tr("x_lock")
        if p_ in("/plan/step","/plan/link","/plan/put"): e=change(p_,d,p,c); (e or moved(p["id"])); return e
        if p_=="/plan/name":
            t=P.clean(board.one(d.get("title"),90))
            if not t: return P.tr("x_text")
            p["title"]=t; p.pop("tag",None); board.show(); return ""
        if p_=="/plan/at":
            at=d.get("at")
            for x in cards(p):
                if at is None: spot(x,None)
                elif isinstance(at,dict) and x["id"] in at: spot(x,at[x["id"]])
            board.show(); return ""
        if p_=="/plan/go":
            if p["state"] not in("draft","stop"): return P.tr("x_ref")
            for x in cards(p):
                if x["state"]=="stop": x.update(state="todo",now="",again="This card was not finished. Look at what is already there, then finish it.")
            p.pop("skip",None); p.update(lock=True,state="run",start=p["start"] or time.time()); board.show(); moved(p["id"]); return ""
        if p_=="/plan/stop":
            if p["state"] not in ON: return P.tr("x_ref")
            p["state"]="stop"; board.show()
        elif p_=="/plan/skip":
            if p["state"] not in("draft","hold","stop","unsum"): return P.tr("x_ref")
            skip(p); board.show()
        elif p_=="/plan/sum":
            if p["state"]!="unsum": return P.tr("x_ref")
            total(p); return ""
        elif p_=="/plan/level":
            if not c or c["state"]!="todo" or d.get("level") not in LEVELS: return P.tr("x_ref")
            c["level"]=d["level"]; board.show(); return ""
        elif p_=="/plan/cut":   # what waited for this step now waits for what this step waited for
            if not c or c["state"]!="todo" or c["tries"] or c["id"] in board.live or p["state"] not in("draft","stop",*ON) or len(cards(p))<2: return P.tr("x_p_begun")
            for x in cards(p):
                if c["id"] in x["after"]: x["after"]=[i for i in x["after"] if i!=c["id"]]+[i for i in c["after"] if i not in x["after"]]
            board.B["cards"].remove(c); tidy(p); board.show(); moved(p["id"]); return ""
        elif p_=="/plan/accept":
            if c or p["state"]!="unsum" or not p.get("why"): return P.tr("x_ref")   # the whole job, although the last check did not pass
            p.update(state="done",checked="you",why="",end=time.time()); over(p); proof.better.done(p); board.show(); return ""
        elif p_!="/plan/delete": return P.tr("x_ref")
    if p_ in("/plan/stop","/plan/skip"): halt(p); return ""
    if p["state"] in(*ON,"sum"): return P.tr("x_b_busy")
    return drop([p])
