"""What only the user can give: an account, a login, a yes to a download, a file, a choice. The lead says before the work what is missing; the user gets one button for each, and when the last one is settled the lead goes on by itself."""
import json, os, re, secrets, threading, time, urllib.parse, webbrowser
import ai, able, chats, gateway, hands, links, plan, ring, setup, vault, widget
P=None; F=gateway.HOME/"needs.json"; L=threading.RLock(); N={}   # conversation: what is still open there
KINDS=("link","download","ability","page","service","file","choice","text","yes","key"); PAGES=dict(ai="/ai",phone="phone",skills="/skills",settings="/setup",phone_messages="/times#phone",accounts="/links",keys="/links#keys")
SECRET=re.compile(r"(?i)pass\s?-?(word|code|phrase)|passwort|kennwort|mot de passe|contrase|\bsenha|密码|密碼|验证码|驗證碼|パスワード|認証コード|비밀번호|인증번호|\bpin\b|\botp\b|2fa|api.?key|secret|\btoken\b|cvv|card number|卡号|卡號")
def load(desk):
    global P
    P=desk
    try: N.update({c:n for c,n in json.loads(F.read_text(encoding="utf-8")).items() if c in chats.idx and isinstance(n.get("items"),list)})
    except (OSError,ValueError,AttributeError): pass
    threading.Thread(target=watch,daemon=True).start()
def view(): return {c:dict(id=n["id"],note=n["note"],items=[{k:v for k,v in i.items() if k!="was"} for i in n["items"]]) for c,n in N.items() if c in chats.idx}
def show(): F.parent.mkdir(parents=True,exist_ok=True); t=F.with_suffix(".tmp"); t.write_text(json.dumps(N,ensure_ascii=False,indent=1),encoding="utf-8"); t.replace(F); P.push("needs",view())
def count(page):
    """What grows when the user has done what the page is for; None when that cannot be seen from here."""
    return len(ai.mine()) if page=="ai" else len(P.phone.load()["phones"]) if page=="phone" else sum(x["kind"]!="in" for x in able.shelf().values()) if page=="skills" else int(ring.D["on"]) if page=="phone_messages" else links.count() if page=="accounts" else vault.rev() if page=="keys" else None
def item(x):
    """One need as the page shows it; a text says what is wrong; None: it is there already."""
    k=x.get("kind"); T=lambda f,n: P.clean(hands.txt(x.get(f),n)); o=dict(id=secrets.token_hex(4),kind=k,title=T("title",90),why=T("why",220),button=T("button",40),state="")
    if k not in KINDS: return "kind: "+", ".join(KINDS)
    if not o["title"]: return "title is missing"
    if k in("link","download"):
        o["url"]=widget.web(x.get("url")); o["host"]=(urllib.parse.urlsplit(o["url"]).hostname or "").removeprefix("www.")
        if not o["url"]: return "url: the exact web address"
        if k=="download": o["size"]=T("size",30)
        else: o["pc"]=x.get("on_computer") is True
    if k=="ability":
        a=x.get("ability"); s=able.view()["able"]
        if a not in hands.ABLE: return "ability: "+", ".join(hands.ABLE)
        if s.get(hands.ABLE[a]): return None
        if a=="pictures" and not able.painter(): return "None of the connected AIs can make pictures. Use kind page with page ai, so that the user can connect one, or offer something else."
        o["ability"]=a
    if k=="page":
        if x.get("page") not in PAGES or x.get("page")=="keys": return "page: "+", ".join(PAGES)
        o.update(page=x["page"],was=count(x["page"]))
        if x["page"]=="ai" and x.get("company"):
            if x["company"] not in("chatgpt","own",*setup.KEYS): return "company: chatgpt, own, "+", ".join(setup.KEYS)
            o["add"]=x["company"]
    if k=="key":   # pasted on the accounts page, never here
        s=vault.ask(dict(x,url=x.get("url")))
        if isinstance(s,str): return s
        o.update(kind="page",page="keys",was=vault.rev())
    if k=="service":
        a=links.app(x.get("service")); s=links.seen.get(x.get("service"))
        if not a: return "service: take it from find_service"
        if a[0] in links.D["on"] or a[0] in links.mine(): return None
        try: s and links.probe(s)
        except links.NoPress: return "This service has no login that works from here. Use kind key instead: look up in its own documentation where the key is made, the address of its interface and the header."
        except Exception: return "This service does not answer or cannot be connected from here. Take another one."
        o.update(service=a[0],name=a[1],host=links.host(a[2]))
    if k=="choice":
        o["options"]=[P.clean(hands.txt(v,80)) for v in x.get("options") or [] if hands.txt(v)][:6] if isinstance(x.get("options"),list) else []
        if len(o["options"])<2: return "options: 2 to 6 answers"
    if k in("text","choice") and SECRET.search(o["title"]+" "+o["why"]): return "Never ask for passwords, codes, keys or card numbers. The user types them on the website itself: use kind link with its login page."
    return o
def ask(d):
    c=P.S["chat"]; xs=d.get("needs")
    if P.S["state"]!="working" or c not in chats.idx: return dict(error="Only while a task of the user is being worked on.")
    xs=[x for x in xs if isinstance(x,dict)][:6] if isinstance(xs,list) else []
    if not xs: return dict(error="needs: a list of what is missing.")
    its=[]; out=dict(there_already=[],wrong=[])
    for x in xs:
        o=item(x)
        if isinstance(o,dict): its.append(o)
        elif o: out["wrong"].append(dict(title=hands.txt(x.get("title"),90),why=o))
        else: out["there_already"].append(hands.txt(x.get("title"),90))
    out={k:v for k,v in out.items() if v}
    if "wrong" in out: return dict(out,shown=False,note="Nothing was shown. Correct this and call need_user again with everything.")
    if not its: return dict(out,shown=False,note="Nothing is missing. Go on.")
    with L: N[c]=dict(id=secrets.token_hex(4),note=P.clean(hands.txt(d.get("note"),200)),items=its); show()
    return dict(out,shown=True,note="The user has a button for each of these now. End your turn now. If the user asked something, such as which one is better or what it costs, answer that first, completely, with what you found; then one short sentence: what you will do as soon as they are done. Do not repeat the list and do not explain where to click. The desk calls you again by itself.")
def settle(c):
    """Everything is answered: switch on what was agreed to, then the lead goes on."""
    n=N.pop(c); show(); its=n["items"]; line=[]; files=[]; yes=[i for i in its if i["state"]=="done"]; no=[i for i in its if i["state"]=="no"]
    for i in its:
        a="the user does not want this" if i["state"]=="no" else dict(link="done, the user says",download="the user agrees to this download from "+i.get("host",""),ability="switched on",page="done",service="connected; open its tools with open_tools and work with them, also for its models and prices, instead of the web. If desk_look accounts says that its balance is unknown and it costs money, find out where it tells it and set balance_from",file="the files are attached",yes="the user says yes").get(i["kind"]) or "the user's answer: "+i.get("answer","")
        line.append(f"- {i['title']}: {a}"); files+=i.pop("files",[])
    def go():
        for i in yes:
            if i["kind"]!="ability" or i.get("on"): continue
            e=P.act("/guide/switch",dict(id=hands.ABLE[i["ability"]],on=True))
            if e and e==P.tr("x_busy"): return e
            t=time.time()+900
            while (setup.screen["state"]=="run" or P.S.get("_cfg")) and time.time()<t: time.sleep(.3)
            i["on"]=True
            if e or not able.view()["able"].get(hands.ABLE[i["ability"]]): line[its.index(i)]=f"- {i['title']}: it could not be switched on. {e or ''}"
        if c not in chats.idx: return ""
        j=plan.Job("This message comes from the desk, not from the user. What you asked the user for with need_user:\n"+"\n".join(line)+"\nGo on now with what the user wanted. Where they said no, find another way or say plainly what is not possible without it; do not ask for the same again.")
        j.show="\n".join(P.tr(k,", ".join(i["title"]+(": "+i["answer"] if i.get("answer") else "") for i in x)) for k,x in(("nd_went",yes),("nd_not",no)) if x); j.files=files
        with P.L: P.waiting.append((c,j))
        P.listed(); P.wake.set(); P.state(); return ""
    if any(i["kind"]=="ability" for i in yes):
        with hands.LK: hands.later.append((P.tr("nd_on"),go))
    else: go()
def act(p,d):
    if p=="/need/ask": return P.tr("x_ref") if d.get("phone") else ask(d)
    with L:
        c=d.get("chat"); n=N.get(c)
        if not n or c not in chats.idx: return P.tr("x_done")
        if p=="/need/skip":
            for i in n["items"]: i["state"]=i["state"] if i["state"]=="done" else "no"
            settle(c); return ""
        i=next((i for i in n["items"] if i["id"]==d.get("id")),None); how=d.get("how"); k=i and i["kind"]
        if p!="/need/do" or not i or i["state"] in("done","no"): return P.tr("x_done")
        if how=="no": i["state"]="no"
        elif how=="open":
            if k=="link":
                if d.get("here") is not True and not os.environ.get("KIT_NO_BROWSER"): webbrowser.open(i["url"])   # here: the page opens it on the device in the user's hand
            elif k=="page": P.push("go",dict(to="/setup?add="+i["add"] if i.get("add") else PAGES[i["page"]],phone=False))
            elif k=="service":
                e=links.again_open(i["service"]) or links.act("/links/join",dict(id=i["service"],phone=d.get("phone")))
                if e and e is not True: return e
            else: return P.tr("x_ref")
            i["state"]="open"
        elif how=="done":
            if k=="service": return P.tr("x_ref")   # seen from here, nobody has to say it
            if k in("text","choice"):
                t=P.clean(str(d.get("text") or "").strip()[:2000])
                if not t or k=="choice" and t not in i["options"]: return P.tr("x_text")
                i["answer"]=t
            if k=="file":
                f=[x for x in d.get("files") or [] if x in P.media.files][:20]
                if not f: return P.tr("x_file")
                i["files"]=f
            i["state"]="done"
        else: return P.tr("x_ref")
        if all(x["state"] in("done","no") for x in n["items"]): settle(c)
        else: show()
        return ""
def watch():
    """Some things can be seen from here, such as a newly connected AI: then the user need not say that it is done."""
    while True:
        time.sleep(2)
        try:
            with L:
                for c,n in list(N.items()):
                    if c not in chats.idx: N.pop(c); show(); continue
                    hit=[i for i in n["items"] if i["kind"]=="page" and i["state"]=="open" and i.get("was") is not None and count(i["page"])>i["was"]]
                    for i in n["items"]:
                        if i["kind"]=="service" and i["state"]=="open":
                            if i["service"] in links.D["on"] and links.now["state"]!="run": hit.append(i)
                            elif links.now["id"]!=i["service"] or links.now["state"]=="bad": i.update(state="",why=P.tr("li_bad")); show()
                    for i in hit: i["state"]="done"
                    if hit: settle(c) if all(i["state"] in("done","no") for i in n["items"]) else show()
        except Exception as x: print("needs:",type(x).__name__,flush=True)
