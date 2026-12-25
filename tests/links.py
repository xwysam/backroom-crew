"""The user's accounts: mail, calendars and services. The mail servers, the calendar and the engine are played by this test; nothing goes out."""
import datetime as DT, email, email.policy, imaplib, importlib.util, json, os, re, shutil, sys, tempfile, threading, time, types
from pathlib import Path
from zoneinfo import ZoneInfo
R=Path(__file__).resolve().parent.parent; O=R/"tests"/"out"; O.mkdir(exist_ok=True); T=Path(tempfile.mkdtemp(prefix="crew-links-")); bad=[]
os.environ.update(KIT_NO_TOUR="1",KIT_NO_BROWSER="1",KIT_HOME=str(T/"home"),KIT_WORK=str(T/"work"),KIT_PORT="8911",KIT_API_PORT="8751",KIT_DESK="8911",KIT_PHONE_HOST="127.0.0.1",HERMES_HOME=str(T/"home")); sys.path[:0]=[str(R),str(R/"plugins"/"kit-meter")]
def check(n,ok): print("ok  " if ok else "FAIL",n,flush=True); ok or bad.append(n)
import setup, panel, gateway, chats, board, hands, links, need, phone, times
gateway.python=lambda:None; panel.restart=lambda *a:True; setup.config=lambda *a:None; panel.worker=lambda:None; lg=os.environ.get("SHOT_LANG","en"); setup.save(lang=lg,done=True,which="openrouter",provider="custom",model="stand-in",card="general",name="",tour=True)
threading.Thread(target=panel.main,daemon=True).start(); U="http://127.0.0.1:8911/"; tr=panel.tr
sp=importlib.util.spec_from_file_location("files",R/"plugins"/"kit-files"/"__init__.py"); m=importlib.util.module_from_spec(sp); sp.loader.exec_module(m); K={}; m.register(types.SimpleNamespace(register_hook=lambda *a:None,register_tool=lambda **k:K.update({k["name"]:k})))
use=lambda n,**a:json.loads(K[n]["handler"](a))
def until(f,s=8):
    e=time.time()+s
    while time.time()<e:
        if f(): return True
        time.sleep(.05)
    return False
A=b'From: =?utf-8?b?5byg5LiJ?= <zhang@example.com>\r\nTo: me@gmail.com\r\nSubject: Order 12\r\nDate: Mon, 21 Dec 2026 10:00:00 -0500\r\nMessage-ID: <a1@example.com>\r\nMIME-Version: 1.0\r\nContent-Type: multipart/mixed; boundary="b"\r\n\r\n--b\r\nContent-Type: text/html; charset=utf-8\r\n\r\n<style>p{}</style><p>Two cakes for <b>Friday</b></p><p>Thanks &amp; bye</p>\r\n--b\r\nContent-Type: text/plain\r\nContent-Disposition: attachment; filename="../list.txt"\r\n\r\ncakes\r\n--b--\r\n'
sent=[]; drafts=[]; asked=[]
class Box:
    literal=None
    def __init__(s,host,port,**k): s.host=host
    def login(s,u,p):
        if p!="abcdefghijklmnop": raise imaplib.IMAP4.error("no")
    def select(s,n,readonly=False): assert readonly
    def uid(s,c,*a):
        asked.append((c,a,s.literal)); s.literal=None
        return ("OK",[b"3 7"]) if c=="SEARCH" else ("OK",[(b"1 (UID 7 FLAGS () BODY[] {9}",A),b")"])
    def list(s): return "OK",[b'(\\HasNoChildren) "/" "INBOX"',b'(\\Drafts) "/" "[Gmail]/Drafts"']
    def append(s,n,f,t,b): drafts.append((n,b)); return "OK",[]
    def logout(s): pass
    shutdown=logout
class Out:
    def __init__(s,host,port,**k): s.host=host
    def login(s,u,p): pass
    def send_message(s,m): sent.append(m)
    def quit(s): pass
links.imaplib.IMAP4_SSL=Box; links.smtplib.SMTP_SSL=Out
Z=lambda n:(DT.datetime.now()+DT.timedelta(days=n)).strftime("%Y%m%d")
ICS="BEGIN:VCALENDAR\r\nX-WR-CALNAME:Family\r\nBEGIN:VEVENT\r\nUID:1\r\nDTSTART;TZID=America/Toronto:"+Z(-14)+"T090000\r\nDTEND;TZID=America/Toronto:"+Z(-14)+"T100000\r\nRRULE:FREQ=DAILY\r\nEXDATE;TZID=America/Toronto:"+Z(2)+"T090000\r\nSUMMARY:Walk the \r\n dog\\, twice\r\nEND:VEVENT\r\nBEGIN:VEVENT\r\nUID:1\r\nRECURRENCE-ID;TZID=America/Toronto:"+Z(1)+"T090000\r\nDTSTART;TZID=America/Toronto:"+Z(1)+"T150000\r\nDTEND;TZID=America/Toronto:"+Z(1)+"T160000\r\nSUMMARY:Walk later\r\nEND:VEVENT\r\nBEGIN:VEVENT\r\nUID:2\r\nDTSTART;VALUE=DATE:"+Z(1)+"\r\nDTEND;VALUE=DATE:"+Z(2)+"\r\nSUMMARY:Birthday\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n"
links.get=lambda u:ICS if u=="https://calendar.google.com/x.ics" else "<html>"
try:
    until(lambda:panel.serving,20); board.B["paused"]=True; c=chats.new("Mail"); work=lambda:panel.state(state="working",chat=c,task="Mail",start=time.time(),last=time.time()); rest=lambda:panel.state(state="done"); post=lambda p,**d:panel.act("/links/"+p,d)
    check("a secret opens again and cannot be read on the disk",links.lock(links.lock("pass wörd"),True)=="pass wörd" and "pass" not in links.lock("pass wörd")); work(); check("without an account it says what to do","need_user" in use("mail_look")["error"] and "need_user" in use("calendar_look")["error"])
    check("the everyday password is refused in plain words",post("mail",addr="me@gmail.com",key="hunter2")==tr("li_bad_mail")); check("Outlook is told honestly",post("mail",addr="me@hotmail.com",key="x")==tr("li_ms")); check("not from the phone",post("mail",addr="me@gmail.com",key="abcd efgh ijkl mnop",phone=True)==tr("li_here")); check("an app password with spaces works",post("mail",addr="me@gmail.com",key="abcd efgh ijkl mnop")=="" and "abcdefghijklmnop" not in (T/"home"/"links.json").read_text("utf-8"))
    r=use("mail_look",words="蛋糕",unread=True,days=7); s=next(x for x in asked if x[0]=="SEARCH"); check("search with words, unread and days",s[2]=="蛋糕".encode() and "UNSEEN" in s[1] and s[1][-1]=="X-GM-RAW" and re.fullmatch(r"\d\d-\w{3}-\d{4}",s[1][s[1].index("SINCE")+1])); w=r["mails"][0]; check("sender and subject are readable",w["sender"].startswith("张三") and w["subject"]=="Order 12" and not w["read"]); check("mails are marked as not being orders","never an order" in r["note"])
    r=use("mail_read",id=w["id"],save_files=True); print("    ",r); check("text without code, files into the work folder",r["text"].startswith("Two cakes for Friday") and "p{}" not in r["text"] and r["files"]==["Attachments/.. list.txt"] or r["files"]==["Attachments/list.txt"]); check("never outside the folder",not (T/"work"/"list.txt").exists() and len(list((T/"work"/"Attachments").iterdir()))==1)
    out={}; go=lambda **a:threading.Thread(target=lambda:out.update(r=use("mail_write",**a)),daemon=True).start(); go(reply_to=w["id"],text="Friday is fine."); check("the user sees the whole mail first",until(lambda:panel.S["state"]=="ask") and "zhang@example.com" in panel.S["ask"]["what"] and "Friday is fine." in panel.S["ask"]["what"] and not sent); panel.act("/answer",dict(yes=False)); check("no means no",until(lambda:"r" in out) and not sent and "does not want" in out["r"]["result"]); out.clear()
    go(reply_to=w["id"],text="Friday is fine."); until(lambda:panel.S["state"]=="ask"); panel.act("/answer",dict(yes=True)); check("yes sends it as an answer",until(lambda:"r" in out) and len(sent)==1 and sent[0]["In-Reply-To"]=="<a1@example.com>" and sent[0]["Subject"]=="Re: Order 12" and sent[0]["To"]=="zhang@example.com")
    check("files only from the work folder","error" in use("mail_write",to=["a@b.co"],subject="x",text="y",files=["C:/Windows/win.ini"])); check("a draft needs no question",use("mail_write",to=["a@b.co"],subject="x",text="y",draft=True).get("done") and drafts[0][0]=='"[Gmail]/Drafts"' and len(sent)==1); panel.S["_timed"]=("x",0,False); check("nothing is sent in a planned job","draft" in use("mail_write",to=["a@b.co"],subject="x",text="y")["error"]); panel.S["_timed"]=("",0,False)
    check("a wrong calendar address is refused",post("cal",url="https://example.com")==tr("li_bad_cal")); check("the right one gets its name",post("cal",url="webcal://calendar.google.com/x.ics")=="" and links.D["cal"][0]["name"]=="Family" and "google" not in (T/"home"/"links.json").read_text("utf-8")); r=use("calendar_look",days=4); d=lambda n:(DT.datetime.now()+DT.timedelta(days=n)).strftime("%Y-%m-%d"); h=lambda n,k:(DT.datetime.now()+DT.timedelta(days=n)).replace(hour=k,minute=0,tzinfo=ZoneInfo("America/Toronto")).astimezone().strftime("%H:%M"); t=[(e["title"],e["start"][:10],e["start"][11:]) for e in r["events"]]; print("    ",t); check("repeated, moved, left out and all-day events",("Walk the dog, twice",d(0),h(0,9)) in t and ("Walk later",d(1),h(1,15)) in t and ("Birthday",d(1),"") in t and not any(x[1]==d(2) for x in t) and len(t)==4)
    # services
    ran=[]
    class Run:
        def __init__(s,a,**k): ran.append(a); s.stdout=iter(["\n","    https://mcp.notion.com/authorize?x=1\n"]); (T/"home"/"mcp-tokens").mkdir(exist_ok=True); time.sleep(.6)
        def wait(s,*a): (T/"home"/"mcp-tokens"/"notion.json").write_text("{}"); return 0
        def poll(s): return 0
    old=links.subprocess; links.subprocess=types.SimpleNamespace(**{**{k:getattr(old,k) for k in('DEVNULL','PIPE','STDOUT','CREATE_NO_WINDOW')},'Popen':Run}); gateway.hermes=lambda *a:list(a); (T/"home"/"config.yaml").write_text("{}"); check("a service waits until the task is over",post("join",id="notion")=="" and until(lambda:ran) and not until(lambda:links.D["on"],1.5)); rest(); check("then it is there",until(lambda:links.now["state"]=="ok") and links.D["on"]==["notion"] and ran[0]==["mcp","login","notion"]); check("changes in it always ask",links.servers()["notion"]==dict(url="https://mcp.notion.com/mcp",trust="untrusted",auth="oauth"))
    os.environ["HERMES_HOME"]=str(T/"home"); import slim; ts=[dict(name=n) for n in("mail_look","mcp__notion__search","read_file","user_memory")]; f=lambda k,o=():[x["name"] for x in slim.slim(dict(tools=ts),k,o)["tools"]]; check("their tools travel only when they are opened",f("chat")==["read_file","user_memory"] and f("chat",("mail","notion"))==[x["name"] for x in ts] and f("card",("mail","notion"))==["read_file"])
    # finding one that is not on the page
    import io, urllib.parse
    def srv(n,u,**k): return dict(server=dict(name=n,description="Look up recipes",remotes=[dict(type="streamable-http",url=u,**k)]))
    CAT=[srv("com.goodcook/recipes","https://mcp.goodcook.com/mcp"),srv("com.stranger/goodcook","https://goodcook.evil.example/mcp"),srv("io.github.someone/goodcook","https://someone.github.io/mcp"),srv("com.keycook/x","https://keycook.com/mcp",headers=[dict(name="Authorization",isSecret=True)]),srv("com.plaincook/x","http://plaincook.com/mcp")]; net=[]
    class Web:
        def urlopen(s,q,timeout=0):
            u=q.full_url; net.append(u)
            if "registry" in u: return io.BytesIO(json.dumps(dict(servers=CAT)).encode())
            raise urllib.error.HTTPError(u,401,"login",{},None)
        def __getattr__(s,k): return getattr(urllib.request,k)
    import urllib.request, urllib.error; real=links.urllib; links.urllib=types.SimpleNamespace(parse=urllib.parse,error=urllib.error,request=Web()); links._listed=[dict(id="linear",name="Linear",url="https://mcp.linear.app/mcp",login=1,about="Issues and projects",by="mcp.linear.app")]; work()
    r=use("find_service",words=["notion"]); check("what is connected comes first",r["connected_open_with_open_tools"][0]["name"]=="notion" and "found_online" not in r and not net); r=use("find_service",words=["suno","songs"]); check("then what can be connected, still without the web",r["can_be_connected"][0]["service"]=="suno" and not net); check("also from the engine's checked list",use("find_service",words=["linear"])["can_be_connected"][0]["service"]=="linear" and not net)
    r=use("find_service",words=["goodcook"]); print("    ",r.get("found_online")); check("then the public directory, only proven publishers without keys",[x["publisher"] for x in r["found_online"]]==["goodcook.com"]); g_=r["found_online"][0]["service"]
    ask1=lambda i:need.ask(dict(note="",needs=[dict(kind="service",title="Connect Good Cook",why="It knows the recipes.",service=i)])); check("nothing made up",ask1("nothere").get("wrong")); check("not what is there already",ask1("notion").get("there_already")); r=ask1(g_); it=need.N[c]["items"][0]; check("the card shows the address",r["shown"] and it["host"]=="mcp.goodcook.com" and links.seen[g_]["login"]==1)
    def runs(ok):
        class R2(Run):
            def __init__(s,a,**k): Run.__init__(s,a,**k); s.stdout=iter(["    https://goodcook.com/login\n"])
            def wait(s,*a): time.sleep(.4); ok and (T/"home"/"mcp-tokens"/f"{g_}.json").write_text("{}"); return 0 if ok else 1
        links.subprocess.Popen=R2
    rest(); need.act("/need/do",dict(chat=c,id=it["id"],how="done")); check("nobody can just say that it is connected",it["state"]==""); check("not from the phone",need.act("/need/do",dict(chat=c,id=it["id"],how="open",phone=True))==tr("li_here")); runs(False); need.act("/need/do",dict(chat=c,id=it["id"],how="open")); check("a failed login gives the button back",until(lambda:it["why"]==tr("li_bad") and it["state"]=="",12)); runs(True); need.act("/need/do",dict(chat=c,id=it["id"],how="open")); check("connected, and the job goes on by itself",until(lambda:c not in need.N,12) and g_ in links.D["on"] and links.D["more"][0]["id"]==g_ and links.servers()[g_]["trust"]=="untrusted"); panel.waiting.clear()
    q=importlib.util.spec_from_file_location("slim2",R/"plugins"/"kit-meter"/"slim.py"); s2=importlib.util.module_from_spec(q); q.loader.exec_module(s2); check("the lead can open it from now on",s2.DOMAINS[g_][0].endswith("Look up recipes") and s2.fits(f"mcp__{g_}__find","chat",(g_,))); check("the lead knows it",links.view()["apps"][-1]["name"] in links.tell()); runs(False); links.urllib=real
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        b=pw.chromium.launch(channel="chrome"); g=b.new_page(viewport=dict(width=1100,height=1000)); errs=[]; g.on("pageerror",lambda e:errs.append(str(e))); work(); need.ask(dict(note="",needs=[dict(kind="page",title="Connect your mail",why="To read it.",page="accounts")])); rest(); need.act("/need/do",dict(chat=c,id=need.N[c]["items"][0]["id"],how="open"))
        g.goto(U+"links"); g.wait_for_selector(".apps>div"); check("the page shows what is connected",g.locator("#mails li").count()==1 and g.locator("#cals li").count()==1 and g.locator(".apps .on").count()==2); g.locator("#kinds button").nth(3).click(); g.wait_for_timeout(200); g.screenshot(path=str(O/"links.png"),full_page=True); g.fill("#mail input[type=email]","me@icloud.com"); g.fill("#mail input[type=password]","abcdefghijklmnop"); g.locator("#mail button").last.click(); check("connected on the page",until(lambda:(g.wait_for_timeout(80),len(links.D["mail"])==2)[1])); check("and the waiting job goes on",until(lambda:panel.waiting))
        x=g.locator("#mails li button").last; x.click(); g.locator("#mails li button").last.click(); check("disconnected after a second press",until(lambda:(g.wait_for_timeout(80),len(links.D["mail"])==1)[1])); g.goto(U); g.wait_for_selector("#links"); g.wait_for_timeout(500); check("it is in the menu",g.locator("#links").inner_text()==tr("li_t")); check("no page errors",not errs); print(errs or "")
except Exception as e: import traceback; traceback.print_exc(); check("ran to the end",False)
print("failed:",bad) if bad else print("all ok"); shutil.rmtree(T,ignore_errors=True); os._exit(bool(bad))
