"""Extra screens of the user's own (home/own/screens.py): nothing without the file, a screen and its window with it, and a broken file harms nothing. No engine, no account."""
import json, os, shutil, sys, tempfile, threading, time, urllib.request
from pathlib import Path
R=Path(__file__).resolve().parent.parent; O=R/"tests"/"out"; O.mkdir(exist_ok=True); T=Path(tempfile.mkdtemp(prefix="crew-own-")); bad=[]
os.environ.update(KIT_NO_TOUR="1",KIT_NO_BROWSER="1",KIT_HOME=str(T/"home"),KIT_WORK=str(T/"work"),KIT_PORT="8864",KIT_API_PORT="8704"); sys.path.insert(0,str(R)); (T/"home"/"own").mkdir(parents=True); F=T/"home"/"own"/"screens.py"
def check(n,ok): print("ok  " if ok else "FAIL",n,flush=True); ok or bad.append(n)
import setup, panel, gateway
gateway.python=lambda:None; setup.save(lang="en",done=True,which="openrouter",provider="custom",model="stand-in",card="general",name="")
check("no file, no screens",panel.own is None)
F.write_text("1/0",encoding="utf-8"); check("a broken file is left out",panel.own_() is None)
F.write_text('''
from pathlib import Path
n=[0]
def view():
    n[0]+=1
    if n[0]==-1: raise OSError
    return [dict(id="oven",name="Oven",job="Bakes the bread",art="extra1",pose="work",line="Loaf 3 of 8",tag="Kitchen",screen=dict(k="pic",h="In the oven",src="/own/pic/loaf"),parts=[dict(h="Loaves",items=[dict(s="doing",t="Loaf 3 <b>x</b>"),dict(s="done",t="Loaf 2",n="golden")]),dict(h="Heat today",lines=[dict(label="Oven 1",points=[[1700000000,180],[1700000300,200],[1700000600,198]])],shots=[["loaf","Loaf 2"]]),dict(h="Order",cards=[dict(id="c1",title="Rye?",text="Two loaves",pics=["loaf"],note="Your words",acts=[["bake","Bake it","main"]])],picks=[dict(label="Heat",do="heat",value="200",options=[["180","180"],["200","200"]])]),dict(hero=dict(big="42 loaves",sub="up 2",facts=[["Goal","50"]],line=dict(points=[[1700000000,38],[1700086400,41],[1700172800,42]],day=True,refs=[[50,"Goal 50"]]))),dict(tell=dict(k="ask",h="Bake more <i>",b="Two are left")),dict(h="Per kind",bars=[dict(id="r",t="Rye",s="dark",v=3,text="+3",facts=[["Left","2"]],say=["Good"],line=dict(points=[[1700000000,1],[1700000300,3]])),dict(id="w",t="White",v=-1,text="-1")]),dict(h="Note",text="Turn at noon",link=["http://127.0.0.1:1/","Open the oven page"])]),
            dict(id="shop",name="Shop",art="extra2",pose="ask",line="1 waits for you",screen=dict(k="say",h="Quiet",b="Sold 12",spark=[[1,3],[2,5],[3,4]]),parts=[])]
said=[]
def act(d): said.append(d); return "Pick a size" if d["do"]=="bake" and not d["note"] else dict(say="In it goes")
def tell(): return "The oven is hot."
def pic(name): return (Path(r"%s").read_bytes(),"image/webp") if name=="loaf" else None
'''%(R/"art"/"lead.webp"),encoding="utf-8")
threading.Thread(target=panel.main,daemon=True).start(); U="http://127.0.0.1:8864/"
def get(p):
    try:
        with urllib.request.urlopen(U+p,timeout=5) as r: return r.status,r.read()
    except urllib.error.HTTPError as e: return e.code,b""
from playwright.sync_api import sync_playwright
try:
    e=time.time()+20
    while not panel.serving and time.time()<e: time.sleep(.2)
    check("without the file the list is empty",get("own")==(200,b"[]"))
    with sync_playwright() as p:
        b=p.chromium.launch(); g=b.new_page(viewport=dict(width=1366,height=820)); errs=[]; g.on("pageerror",lambda x:errs.append(str(x))); g.goto(U); g.wait_for_timeout(1200); crew=g.locator(".pc").count(); check("the crew is there, nothing else",crew==3)
        panel.own=panel.own_(); g.goto(U); g.wait_for_timeout(1500); check("two more screens",g.locator(".pc").count()==crew+2 and "Loaf 3 of 8" in g.inner_text("#small"))
        check("the picture shows",g.evaluate("(i=>i&&i.naturalWidth>0)(document.querySelector('.v.pic img'))")); check("pictures only by name",get("own/pic/x")[0]==404 and get("own/pic/../../kit.json")[0]==404); g.screenshot(path=O/"own.png")
        g.locator(".pc",has_text="Oven").click(); g.wait_for_timeout(400); check("the cursor does not jump into a field",g.evaluate("document.activeElement.tagName")=="H2"); t=g.inner_text("#man"); check("the window tells more",all(x in t for x in("Bakes the bread","Loaf 3 <b>x</b>","golden","Turn at noon","Open the oven page"))); g.screenshot(path=O/"own-open.png")
        g.locator("#man button",has_text="Open the oven page").focus(); panel.own.n[0]=5; g.wait_for_timeout(5600); check("it stays open and keeps the focus",g.evaluate("document.activeElement.textContent")=="Open the oven page")
        g.locator(".oline svg").scroll_into_view_if_needed(); q=g.locator(".oline svg").bounding_box(); check("a line shows its last value",g.inner_text(".oline figcaption").replace("\n"," ").startswith("Oven 1 198.00  +10.00%")); g.mouse.move(q["x"]+q["width"]/2,q["y"]+20); check("and any other when touched","200.00" in g.inner_text(".oline figcaption")); g.mouse.move(0,0); check("small pictures",g.evaluate("document.querySelector('.oshots img').naturalWidth")>0)
        g.click("text=Bake it"); g.wait_for_timeout(500); check("a refusal is shown",g.inner_text(".osay")=="Pick a size"); g.fill(".ocard textarea","round"); g.wait_for_timeout(5600); check("half-written words stay",g.input_value(".ocard textarea")=="round")
        g.click("text=Bake it"); g.wait_for_timeout(500); x=panel.own.said[-1]; check("a button reaches the file",(x["screen"],x["do"],x["id"],x["note"])==("oven","bake","c1","round") and g.inner_text(".osay")=="In it goes" and g.input_value(".ocard textarea")=="")
        q=lambda e:g.evaluate(e); check("a large number with its line",g.inner_text(".ohero .big")=="42 loaves" and g.locator(".ohero .ochart .b").count()==1 and g.inner_text(".ref")=="Goal 50"); check("a verdict, as plain text",g.inner_text(".otell.ask b")=="Bake more <i>"); check("bars go both ways from one zero",q("(()=>{const a=[...document.querySelectorAll('.obar .trk i')].map(x=>x.getBoundingClientRect());return Math.abs(a[0].left-a[1].right)<2&&a[0].width>a[1].width*2.5})()")); g.locator(".obar summary").first.click(); g.wait_for_timeout(200); check("a bar opens",g.locator(".obar[open] .more .ochart").count()==1 and "Good" in g.inner_text(".obar[open]"))
        g.select_option(".opick select","180"); g.wait_for_timeout(500); check("so does a choice",panel.own.said[-1]["value"]=="180"); check("the lead is told",panel.own_tell()=="\nThe oven is hot."); check("not from another site",g.evaluate("fetch('/own/act',{method:'POST',body:'{}'}).then(r=>r.status)")==403)
        g.keyboard.press("Escape"); panel.own.n[0]=-2; g.wait_for_timeout(5600); check("an error keeps the last picture",g.locator(".pc").count()==crew+2)
        g.locator(".pc").first.click(); g.wait_for_timeout(500); check("the crew's own windows still open",g.evaluate("document.getElementById('man').open") and "Oven" not in g.inner_text("#man")); g.keyboard.press("Escape")
        check("a small line on the small screen",g.locator(".pc .spark path").count()==2); g.set_viewport_size(dict(width=390,height=800)); g.wait_for_timeout(500); check("it fits a phone",g.evaluate("document.documentElement.scrollWidth")<=390); g.screenshot(path=O/"own-phone.png"); check("no page errors",not errs); print(errs or ""); b.close()
finally: shutil.rmtree(T,ignore_errors=True)
print("failed: "+", ".join(bad) if bad else "all ok",flush=True); os._exit(bool(bad))
