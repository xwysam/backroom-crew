"""The desk on a phone: closed at first, a code that works once, what a phone may and may not do, files, and being removed. Only on this computer's own address; no engine, no account. The QR code is read with OpenCV when it is installed."""
import json, os, shutil, sys, tempfile, threading, time, urllib.error, urllib.request
from pathlib import Path
R=Path(__file__).resolve().parent.parent; O=R/"tests"/"out"; O.mkdir(exist_ok=True); T=Path(tempfile.mkdtemp(prefix="crew-phone-")); bad=[]
os.environ.update(KIT_NO_TOUR="1",KIT_NO_BROWSER="1",KIT_HOME=str(T/"home"),KIT_WORK=str(T/"work"),KIT_PORT="8867",KIT_API_PORT="8707",KIT_PHONE_HOST="127.0.0.1"); sys.path.insert(0,str(R)); (T/"home"/"own").mkdir(parents=True); (T/"work").mkdir()
def check(n,ok): print("ok  " if ok else "FAIL",n,flush=True); ok or bad.append(n)
(T/"home"/"own"/"screens.py").write_text('''
import pathlib
got=[]
def view(): return [dict(id="x",name="Oven",art="extra1",pose="ask",line="1",screen=dict(k="say",h="Hi",b=""),parts=[dict(h="Decide",cards=[dict(id="c",title="Send it?",files=[["clip.mp4","Open clip"]],acts=[["yes","Send","main"]])],link=["http://127.0.0.1:1234/a","More"])])]
def act(d): got.append(d); return dict(say="Sent") if d.get("sure") or not d.get("phone") else dict(ask="Really send?")
def file(n): return pathlib.Path(r"%s") if n=="clip.mp4" else None
'''%(T/"work"/"clip.mp4"),encoding="utf-8")
(T/"work"/"clip.mp4").write_bytes(bytes(range(256))*40); (T/"work"/"list.docx").write_bytes(b"PK\3\4word"); (T/"work"/"page.html").write_text("<script>1</script>")
import setup, panel, gateway, phone, qr
gateway.python=lambda:None; setup.save(lang="en",done=True,which="openrouter",provider="custom",model="stand-in",card="general",name=""); threading.Thread(target=panel.main,daemon=True).start(); D="http://127.0.0.1:8867/"; H="http://127.0.0.1:8868/"
def get(u,c="",h={},d=None):
    q=urllib.request.Request(u,None if d is None else json.dumps(d).encode(),{**({"Cookie":"desk="+c} if c else {}),**({"X-Kit":"1"} if d is not None else {}),**h})
    try:
        with urllib.request.urlopen(q,timeout=6) as r: return r.status,r.read(),r.headers
    except urllib.error.HTTPError as e: return e.code,e.read(),e.headers
    except OSError: return 0,b"",{}
J=lambda x:json.loads(x[1])
try:
    while not panel.serving: time.sleep(.1)
    try:
        import cv2, numpy as np
        def read(t): m=np.pad(1-np.array(qr.rows(t),np.uint8),4,constant_values=1)*255; return any(cv2.QRCodeDetector().detectAndDecode(np.kron(m,np.ones((k,k),np.uint8)))[0]==t for k in(6,8,5,10,4,12))
        check("the QR code can be read",all(read(t) for t in("http://192.168.0.1:8842/pair#ABCDEFGHJK","http://100.101.102.103:8842/pair#2345678923","A"*106,"x")))
    except ImportError: print("     OpenCV is not installed: the QR code was not read")
    check("closed at first",get(H)[0]==0 and J(get(D+"phone/state"))["on"] is False and J(get(D+"phone/state"))["codes"]==[])
    v=J(get(D+"phone/on",d=dict(on=True))); code=phone.code["text"]; check("opened by the user",v["on"] and len(code)==10 and all(code in phone.code["text"] and "<svg" in c["svg"] for c in v["codes"]))
    check("without the code there is only the welcome page",b"scan the code" in get(H)[1] and b'id="room"' not in get(H)[1] and all(get(H+p)[0]==403 for p in("stream","board/state","own","words","file/clip.mp4","phone/state","setup/state")) and get(H+"task",d=dict(text="x"))[0]==403)
    check("another name for this address is refused",get(H+"words",h={"Host":"evil.example:8868"})[0]==403)
    check("a wrong code",get(H+"pair",d=dict(code="AAAAAAAAAA"))[0]==403); r=get(H+"pair",d=dict(code=code),h={"User-Agent":"Mozilla/5.0 (iPhone)"}); c=r[2]["Set-Cookie"].split("=")[1].split(";")[0]; check("the right code lets the phone in",r[0]==200 and "HttpOnly" in r[2]["Set-Cookie"] and "SameSite=Strict" in r[2]["Set-Cookie"] and get(H+"words",c)[0]==200)
    check("the code works once",get(H+"pair",d=dict(code=code))[0]==403); check("the secret itself is not kept",c not in phone.F.read_text() and J(get(D+"phone/state"))["phones"][0]["name"]=="iPhone")
    no=[p for p in("setup/key","setup/login","setup/screen","quit","guide/switch","guide/folder","skill/add","phone/on","phone/allow","phone/remove","file/show","file/open","ai/add","compact") if get(H+p,c,d={})[0]!=403]; check("a phone cannot change logins, abilities or other phones",not no); print(no or "",end=""); check("nor look at them",all(get(H+p,c)[0]==403 for p in("setup","ai","skills","ai/state","skill/state","setup/state","phone/state","raw")))
    check("another site cannot use it",get(H+"pause",c,h={"X-Kit":"0"},d={})[0]==403 and panel.S["paused"] is False); check("it can pause and go on",get(H+"pause",c,d={})[0]==200 and panel.S["paused"] and get(H+"pause",c,d={})[0]==200)
    r=get(H+"file/clip.mp4",c,{"Range":"bytes=10-19"}); check("a video comes in pieces",r[0]==206 and r[1]==bytes(range(10,20)) and r[2]["Content-Range"]=="bytes 10-19/10240" and get(H+"own/file/clip.mp4",c,{"Range":"bytes=-4"})[1]==bytes(range(252,256)) and get(H+"file/clip.mp4",c,{"Range":"bytes=99999-"})[0]==416)
    r=get(H+"file/list.docx",c); check("a Word file is saved whole",r[1]==b"PK\3\4word" and r[2]["Content-Disposition"].startswith("attachment")); check("a web page is not run",get(H+"file/page.html",c)[2]["Content-Disposition"].startswith("attachment")); check("nothing outside the folder",get(H+"file/../home/kit.json",c)[0]==404 and get(H+"file/..%2Fhome%2Fkit.json",c)[0]==404)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b=p.chromium.launch(); g=b.new_page(viewport=dict(width=1100,height=800)); errs=[]; g.on("pageerror",lambda x:errs.append(str(x))); g.goto(D); g.wait_for_timeout(1200); g.click("#phone"); g.wait_for_timeout(500); g.screenshot(path=O/"phone-dialog.png"); check("the dialog shows codes and the phone","iPhone" in g.inner_text("#ph") and g.locator("#ph img").count()==len(phone.places()))
        x=b.new_context(viewport=dict(width=390,height=800),is_mobile=True,has_touch=True,user_agent="Mozilla/5.0 (Linux; Android 15)"); m=x.new_page(); m.on("pageerror",lambda e:errs.append("phone "+str(e))); m.goto(H); m.wait_for_timeout(300); m.screenshot(path=O/"phone-door.png"); m.goto(H+"pair#"+phone.fresh()); m.wait_for_timeout(2000); check("scanning opens the desk",m.locator("#room").count()==1 and "/app?k=" in m.url); home=m.url; check("it says how to put it on the home screen","Add to Home screen" in m.inner_text("#ph")); m.screenshot(path=O/"phone-home.png"); m.keyboard.press("Escape"); g.wait_for_timeout(300); check("the computer sees it at once","Android" in g.inner_text("#ph")); m.screenshot(path=O/"phone-desk.png")
        y=b.new_context(viewport=dict(width=390,height=800)); i=y.new_page(); i.goto(home); i.wait_for_timeout(1200); check("the icon opens it without a code, also with no cookies",i.locator("#room").count()==1 and i.locator("#h").inner_text()!="" and "k=" in i.url and i.evaluate("fetch('/words').then(r=>r.status)")==200 and i.locator('link[rel="apple-touch-icon"]').count()==1); i.reload(); i.wait_for_timeout(600); check("also after a restart",i.locator("#room").count()==1)
        i.evaluate("window.old=1"); see=lambda:(i.evaluate("document.dispatchEvent(new Event('visibilitychange'))"),i.wait_for_timeout(1500)); see(); check("a page that is still right stays",i.evaluate("window.old")==1); panel.BOOT="new"; i.fill("#t","half a sentence"); see(); check("no reload while writing",i.evaluate("window.old")==1); i.fill("#t",""); see(); i.wait_for_selector("#room"); check("after an update the open page loads itself again",i.evaluate("window.old")is None and i.locator("#h").inner_text()!="")
        seen=lambda q:m.locator(q).is_visible(); tidy=lambda:m.evaluate("(()=>{const w=innerWidth,b=[...document.querySelectorAll('#small .pc')].map(x=>x.getBoundingClientRect());return b.every(r=>r.left>=0&&r.right<=w+1)&&document.querySelector('#small').scrollWidth<=w})()")
        check("the first page is small screens only",tidy() and seen("#live") and not seen("#boss main") and not seen("#homeb") and m.locator("footer").bounding_box()["height"]<110); m.screenshot(path=O/"phone-first.png")
        m.click("#live"); m.wait_for_timeout(400); check("a touch opens the lead over the whole page",seen("#boss main") and seen("#homeb") and not seen("#small")); m.screenshot(path=O/"phone-lead.png"); m.click("#homeb"); m.wait_for_timeout(300); check("Back returns",seen("#small") and not seen("#boss main")); m.click("#live"); m.wait_for_timeout(300); m.go_back(); m.wait_for_timeout(300); check("so does the phone's own back",seen("#small") and m.locator("#room").count()==1)
        m.locator(".pc",has_text="Oven").click(); m.wait_for_timeout(400); r=m.locator("#man").bounding_box(); m.screenshot(path=O/"phone-own.png"); check("a screen opens over the whole page",r["x"]==0 and r["y"]==0 and r["width"]==390 and r["height"]>=799 and seen("#man .bk")); m.click("#man .bk"); m.wait_for_timeout(300); check("and goes back",not seen("#man"))
        check("it fits",m.evaluate("document.documentElement.scrollWidth")<=390); m.click("#menu"); m.wait_for_timeout(400); check("no buttons that do not work here",not any(m.locator("#"+i).is_visible() for i in("skills","set","phone")) and m.locator("#board").is_visible()); m.screenshot(path=O/"phone-menu.png"); m.click("#shade",force=True,position=dict(x=380,y=400)); m.wait_for_timeout(300)
        said=[]; m.on("dialog",lambda q:(said.append(q.message),q.accept() if len(said)>1 else q.dismiss())); m.locator(".pc",has_text="Oven").click(); m.wait_for_timeout(500); check("files are links here",m.locator(".ocard a.btn").get_attribute("href")=="/own/file/clip.mp4"); m.locator(".ocard a.btn").click(); m.wait_for_timeout(300); check("a video opens in front",m.locator("dialog.look video").count()==1); m.locator("dialog.look button").click(); m.get_by_text("Send",exact=True).click(); m.wait_for_timeout(500); n=len(panel.own.got); m.get_by_text("Send",exact=True).click(); m.wait_for_timeout(700); check("asked again before sending",said==["Really send?"]*2 and n==1 and panel.own.got[-1].get("sure") and panel.own.got[-1]["phone"] is True and m.inner_text(".osay")=="Sent"); m.screenshot(path=O/"phone-own.png")
        for w in ("iPhone","Android"): g.locator("#ph li",has_text=w).get_by_text("Remove").click(); g.wait_for_timeout(400)
        check("a removed phone is out",get(H+"words",c)[0]==403 and phone.load()["phones"]==[]); panel.push("state",panel.view()); panel.push("state",panel.view()); m.wait_for_timeout(1200); m.reload(); m.wait_for_timeout(500); i.reload(); i.wait_for_timeout(500); check("also the page that was open, and the icon",m.locator("#room").count()==0 and i.locator("#room").count()==0)
        g.click("text=Turn off"); g.wait_for_timeout(500); check("closed again",get(H)[0]==0); check("no page errors",not errs); print(errs or ""); b.close()
    v=phone.act("/phone/on",dict(on=True)); f=phone.fresh(); [phone.pair("WRONG",None) for _ in range(8)]; check("guessing ends the code",phone.pair(f,None) is None)
finally: shutil.rmtree(T,ignore_errors=True)
print("failed: "+", ".join(bad) if bad else "all ok",flush=True); os._exit(bool(bad))
