"""The living stage: the same desk with light, the crew on both sides, steps as beads, a film taken apart, and the way back to the plain look. No engine, no account."""
import json, os, sys, tempfile, threading, time
from pathlib import Path
R=Path(__file__).resolve().parent.parent; O=R/"tests"/"out"; O.mkdir(exist_ok=True); T=Path(tempfile.mkdtemp(prefix="crew-stage-")); bad=[]
os.environ.update(KIT_NO_TOUR="1",KIT_NO_BROWSER="1",KIT_HOME=str(T/"home"),KIT_WORK=str(T/"work"),KIT_PORT="8886",KIT_API_PORT="8726"); sys.path.insert(0,str(R)); (T/"home"/"own").mkdir(parents=True)
def check(n,ok): print("ok  " if ok else "FAIL",n,flush=True); ok or bad.append(n)
(T/"home"/"own"/"screens.py").write_text('''
import json
from pathlib import Path
def view(): return [dict(id="film",name="Film",art="extra1",pose="work",line="Shot 2 of 4",screen=dict(k="say",h="Film",b="x"),parts=[],flow=[dict(t="Story",s="done"),dict(t="Shots",s="doing"),dict(t="Cut",s="todo")],burst=[dict(id="a",title="A film",src="/own/p/film/a",pic="")])]
def get(way,phone=False): return (200,dict(cols=2,sheet="/own/pic/sheet",film="",page="/x",shots=[dict(id=str(i),see=f"Shot {i}",at=0,secs=1) for i in range(4)]),None)
def pic(name): return Path(r"%s").read_bytes(),"image/webp"
'''%(R/"art"/"lead.webp"),encoding="utf-8")
import setup, panel, gateway
gateway.python=lambda:None; setup.save(lang="en",done=True,which="openrouter",provider="custom",model="stand-in",card="general",name="")
threading.Thread(target=panel.main,daemon=True).start(); U="http://127.0.0.1:8886/"; e=time.time()+20
while not panel.serving and time.time()<e: time.sleep(.2)
from playwright.sync_api import sync_playwright
OVER="""()=>{const r=[...document.querySelectorAll('#small .pc')].map(e=>e.getBoundingClientRect()),b=document.querySelector('footer').getBoundingClientRect(),l=document.querySelector('#live').getBoundingClientRect(),x=(p,q)=>p.left<q.right-1&&p.right>q.left+1&&p.top<q.bottom-1&&p.bottom>q.top+1;return r.some((p,i)=>x(p,b)||x(p,l)||p.left<0||p.right>innerWidth||r.some((q,j)=>j>i&&x(p,q)))}"""
try:
    with sync_playwright() as p:
        b=p.chromium.launch(channel="chrome",args=["--use-angle=d3d11"]); g=b.new_page(viewport=dict(width=1366,height=820)); errs=[]; g.on("pageerror",lambda x:errs.append(str(x))); g.goto(U); g.wait_for_timeout(2500)
        cls=lambda c:g.evaluate("c=>document.documentElement.classList.contains(c)",c)
        if not cls("stage"): check("without a graphics card the plain look is used",g.locator("#stg").is_hidden() and g.locator("#small .pc").first.is_visible())
        else:
            check("the light is on",cls("lit")); g.screenshot(path=O/"stage.png")
            for w,h in((1366,820),(1100,700),(1920,1040),(920,680)): g.set_viewport_size(dict(width=w,height=h)); g.wait_for_timeout(900); check(f"nobody stands in the way at {w} x {h}",not g.evaluate(OVER) and g.evaluate("document.documentElement.scrollWidth<=innerWidth"))
            g.set_viewport_size(dict(width=1366,height=820)); g.wait_for_timeout(900); check("a bead for each step, the one being done is marked",g.locator("#beads i").count()==3 and g.locator("#beads i.doing").count()==1)
            g.evaluate("talk(true)"); g.wait_for_timeout(900); check("the chat stands beside the crew",g.evaluate("(c=>[...document.querySelectorAll('#small .pc')].every(e=>e.getBoundingClientRect().right<=c.left+1))(document.querySelector('#cw').getBoundingClientRect())")); g.evaluate("talk(false)"); g.wait_for_timeout(500)
            g.click("#bst"); check("a film comes apart",g.wait_for_selector("#burst .x") is not None); g.wait_for_timeout(2500); check("and says how many shots","4 shots" in g.inner_text("#burst")); g.keyboard.press("ArrowRight"); g.wait_for_timeout(300); check("a shot says what it is","Shot 0" in g.inner_text("#burst footer")); g.keyboard.press("Escape"); g.keyboard.press("Escape"); g.wait_for_timeout(400); check("Escape puts it back together",g.locator("#burst").count()==0 and not cls("bursting"))
            g.evaluate("document.querySelector('#stg').click()"); g.reload(); g.wait_for_timeout(1200); check("the plain look stays when chosen",not cls("stage") and g.locator("#small .pc .scr").first.is_visible()); g.evaluate("document.querySelector('#stg').click()"); g.wait_for_timeout(900); check("and back",cls("stage"))
        check("no page errors",not errs); errs and print(errs); b.close()
finally: print("\nfailed: "+", ".join(bad) if bad else "\nall good",flush=True); os._exit(bool(bad))
