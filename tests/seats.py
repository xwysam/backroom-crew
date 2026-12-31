"""Several ChatGPT accounts: seen one by one, added, put first, taken out. A stand-in for the engine's sign-in; no account, no network."""
import json, os, shutil, sys, tempfile, threading, time
from pathlib import Path
R=Path(__file__).resolve().parent.parent; O=R/"tests"/"out"; O.mkdir(exist_ok=True); T=Path(tempfile.mkdtemp(prefix="crew-seats-")); bad=[]
os.environ.update(KIT_NO_TOUR="1",KIT_NO_BROWSER="1",KIT_HOME=str(T/"home"),KIT_WORK=str(T/"work"),KIT_PORT="8883",KIT_API_PORT="8723"); sys.path.insert(0,str(R)); (T/"work").mkdir()
def check(n,ok): print("ok  " if ok else "FAIL",n,flush=True); ok or bad.append(n)
import setup, panel, gateway, ai
F=T/"fake.py"; LOG=T/"log.txt"; F.write_text("import sys,time,os\nopen(r'%s','a').write(' '.join(sys.argv[1:])+chr(10))\nif 'add' in sys.argv:\n print('Open https://example.org/login?x=1',flush=True); time.sleep(4.5); sys.exit(os.path.exists(r'%s'))\n"%(LOG,T/"refuse"))
log=lambda:LOG.read_text() if LOG.exists() else ""; gateway.python=lambda:None; gateway.hermes=lambda *a:[sys.executable,str(F),*a]; panel.restart=lambda *a:True
def seat(i,label,who,u,w): return dict(id=i,label=label,who=who,mail=i+"***@example.org",plan="Plus",windows=[dict(name="Session",used=u,reset=time.time()+3600),dict(name="Weekly",used=w,reset=time.time()+90000)])
have=[seat("aa","openai-codex-oauth-1","one",10,30)]
def look(p): return {"openai-codex":dict(plan="Plus",windows=have[0]["windows"],seats=[*have])} if "openai-codex" in p else {}
ai.look=look; setup.save(lang="en",done=True,which="chatgpt",provider="openai-codex",model="gpt-x",card="general",name="",chatgpt=True); threading.Thread(target=panel.main,daemon=True).start(); U="http://127.0.0.1:8883/"
from playwright.sync_api import sync_playwright
try:
    while not panel.serving: time.sleep(.1)
    with sync_playwright() as p:
        b=p.chromium.launch(); g=b.new_page(viewport=dict(width=1100,height=900)); errs=[]; g.on("pageerror",lambda e:errs.append(str(e)))
        def ready(f,t=9):
            e=time.time()+t
            while time.time()<e:
                if f(): return True
                g.wait_for_timeout(150)
            return False
        ai.refresh(0); time.sleep(.5); g.goto(U+"ai"); card=g.locator(".ai").first; check("one account looks as before",ready(lambda:"90%" in card.inner_text() and g.locator(".seat").count()==0)); add=g.get_by_text("Add another account",exact=True)
        add.first.click(); g.wait_for_timeout(200); check("a plain word about the risk comes first","may not be allowed" in g.inner_text("#d") and "add" not in log()); g.screenshot(path=O/"seats-ask.png"); have.append(seat("bb","account-2","two",0,5)); g.locator("#dy").click(); check("the sign-in page is offered",ready(lambda:g.locator(".seat a.b").count()==1 and g.locator(".seat a.b").get_attribute("href")=="https://example.org/login?x=1")); check("with a name of its own","auth add openai-codex --type oauth --label account-2" in log())
        check("then both are there",ready(lambda:g.locator(".seat h4").count()==2,12) and "Account 2" in card.inner_text() and "100%" in card.inner_text()); g.screenshot(path=O/"seats.png")
        have.append(seat("cc","account-3","two",0,5)); add.first.click(); g.locator("#dy").click(); check("a third one, no limit",ready(lambda:g.locator(".seat h4").count()==3,12) and "--label account-3" in log()); check("the same account twice is told","same account" in card.inner_text())
        g.locator(".seat",has_text="Account 3").get_by_text("Take out",exact=True).click(); g.wait_for_timeout(200); check("taking out asks first","remove" not in log() and "Account 3" in g.inner_text("#d")); have.pop(); g.locator("#dy").click(); check("and takes out",ready(lambda:g.locator(".seat h4").count()==2) and "auth remove openai-codex cc" in log())
        have.reverse(); g.get_by_text("Use this one first",exact=True).click(); check("another one can come first",ready(lambda:"Account 2" in g.locator(".seat h4").first.inner_text()) and "auth priority openai-codex bb 0" in log())
        (T/"refuse").write_text("x"); add.first.click(); g.locator("#dy").click(); check("a failed sign-in is told",ready(lambda:"did not work" in card.inner_text(),12) and g.locator(".seat h4").count()==2)
        add.first.click(); g.locator("#dy").click(); ready(lambda:g.get_by_text("Do not add",exact=True).count()==1); g.get_by_text("Do not add",exact=True).click(); check("it can be stopped",ready(lambda:setup.login["proc"] is None and g.get_by_text("Do not add",exact=True).count()==0))
        r=[panel.act("/ai/seat",x) for x in(dict(do="drop",seat="zz"),dict(do="x",seat="aa"),dict(do="first",seat="--help"))]; check("nonsense is refused",all(r)); panel.S["state"]="working"; check("not while the crew works",bool(panel.act("/ai/seat",dict(do="drop",seat="aa")))); panel.S["state"]="idle"
        g.set_viewport_size(dict(width=390,height=800)); g.wait_for_timeout(300); check("fits a narrow window",g.evaluate("document.documentElement.scrollWidth<=innerWidth")); g.screenshot(path=O/"seats-small.png"); check("no page errors",not errs); print(errs or ""); b.close()
    import hands; panel.S["state"]="done"; have[:]=[seat("bb","account-2","two",40,5),seat("aa","openai-codex-oauth-1","one",0,0)]; ai.refresh(0); time.sleep(.6); l=hands.see("ai")["chatgpt_accounts"]; check("the lead sees the accounts by their numbers",[(x["number"],x["in_use"]) for x in l]==[(2,True),(1,False)] and "example" not in json.dumps(l))
    hands.later.clear(); hands.one("account_use",dict(number=1),[]); check("it can choose one",len(hands.later)==1); _,go=hands.later.pop(); go(); check("and it comes first",ai.seats()[0]["id"]=="aa" and "auth priority openai-codex aa 0" in log())
    import phone; check("a phone cannot change accounts",not phone.DO.fullmatch("/ai/seat"))
finally: setup.cancel(); shutil.rmtree(T,ignore_errors=True)
print("failed: "+", ".join(bad) if bad else "all ok",flush=True); os._exit(bool(bad))
