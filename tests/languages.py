"""Every language: same lines as English, and every page fits a computer and a phone. Uses example data; no AI is called. Name languages to check only those; SHOT_PORT lets several run side by side."""
import json, os, re, sys
from pathlib import Path
R=Path(__file__).resolve().parent.parent; only=sys.argv[1:]; sys.argv=[sys.argv[0],"--import"]; bad=[]
D={f.stem:json.loads(f.read_text(encoding="utf-8")) for f in (R/"lang").glob("*.json")}; E=D["en"]; ph=lambda v:sorted(set(re.findall(r"\{\d\}",str(v))))
for l,d in D.items():
    for k in set(E)|set(d):
        if k not in d or k not in E or ph(d[k])!=ph(E[k]) or type(d[k])!=type(E[k]): bad.append((l,k))
Q={f.stem:json.loads(f.read_text(encoding="utf-8")) for f in (R/"lang"/"guide").glob("*.json")}; shape=lambda v:[shape(x) for x in v] if isinstance(v,list) else {k:shape(x) for k,x in v.items()} if isinstance(v,dict) else 0; names=lambda v:set(re.findall(r"\{(\w+)\}",json.dumps(v)))
for l in D:
    if l not in Q or shape(Q[l])!=shape(Q["en"]) or names(Q[l])!=names(Q["en"]) or names(Q[l])-{"0"}-set(D[l]): bad.append((l,"guide"))
sys.path.insert(0,str(R/"tests"))
import screenshots as S
O=R/"tests"/"out"; O.mkdir(exist_ok=True); U=f"http://127.0.0.1:{os.environ['KIT_PORT']}/"
with S.sync_playwright() as p:
    b=p.chromium.launch(channel="chrome")
    for l in only or S.setup.langs():
        for w,h in((1100,800),(390,800)):
            c=S.fill(l); g=b.new_page(viewport={"width":w,"height":h}); g.on("pageerror",lambda e:bad.append((l,str(e)))); H=lambda n:(g.wait_for_timeout(500),g.evaluate("document.documentElement.scrollWidth")>w and bad.append((l,w,n,"too wide")),g.screenshot(path=O/f"{l}-{w}-{n}.png"))
            g.goto(f"{U}#{c}"); g.wait_for_timeout(900); H("desk"); g.evaluate("phones({on:true,phones:[{id:'1',name:'iPhone',t:1700000000}],codes:[{kind:'home',url:'x',svg:'<svg xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"0 0 9 9\"/>'},{kind:'away',url:'x',svg:'<svg xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"0 0 9 9\"/>'}]})"); H("phone"); g.evaluate("document.getElementById('ph').scrollWidth>document.getElementById('ph').clientWidth+1") and bad.append((l,w,"phone dialog too wide")); g.keyboard.press("Escape"); S.panel.S.update(state="done",ask=None); S.flow(l,c); g.reload(); g.wait_for_timeout(900); H("plan"); g.locator("#map .nd").nth(2).click(); H("plan-step"); g.keyboard.press("Escape"); S.flow(l,c,"draft"); g.reload(); g.wait_for_timeout(900); H("draw"); g.locator("#map .nd").nth(2).click(); H("draw-form"); g.keyboard.press("Escape"); S.cards(l); g.goto(U+"ai"); g.wait_for_timeout(700); H("ais"); g.goto(U+"skills"); g.wait_for_timeout(700); H("skills"); g.click("#more summary"); H("skills-more"); g.goto(U+"board"); g.wait_for_timeout(700); H("board"); g.locator("#tabs button").nth(2).click() if w<1000 else None; H("board-ask"); g.locator(".card.wait .t").click(); H("board-card"); g.keyboard.press("Escape"); g.locator("#crew button").first.click(); H("board-agent"); g.goto(f"{U}#{c}"); g.wait_for_timeout(900); g.evaluate("document.documentElement.classList.remove(\"simple\")"); g.click("#t"); g.click("#use"); H("usage"); g.keyboard.press("Escape")
            S.panel.S.update(state="idle",ask=None); g.goto(U+"guide"); g.wait_for_timeout(700); H("guide"); g.click("#tour"); g.wait_for_timeout(1700)
            for n in range(12):
                g.wait_for_timeout(300); q=g.evaluate("(()=>{const r=document.querySelector('#tour .say').getBoundingClientRect();return r.left>=0&&r.top>=0&&r.right<=innerWidth&&r.bottom<=innerHeight})()"); q or bad.append((l,w,"tour",n)); n==2 and g.screenshot(path=O/f"{l}-{w}-tour.png")
                if g.locator("#tour .go").inner_text()==S.setup.guide("x")["end"]: break
                g.click("#tour .go")
            g.click("#tour .go"); g.goto(U+"setup"); g.wait_for_timeout(700); H("set"); g.evaluate("set=false;show(1)"); H("1"); g.click(".pick[aria-pressed=true]"); H("2"); g.click("#b>.pick:nth-child(2)"); H("3"); g.evaluate("show(5)"); H("5"); g.evaluate("set=true;show(5)"); H("set-5")
            g.goto(f"{U}#{c}"); g.wait_for_timeout(500); X=lambda k:g.evaluate("k=>posting({id:k,kind:k,site:'Facebook',url:'',where:'My shop',title:'Rain',text:'It rains.',pics:[],times:3,same:true})",k); X("on"); H("post-on"); X("post"); H("post"); X("drive"); H("drive"); X("aion"); H("ai-on"); X("ai"); H("ai"); g.evaluate("(d=>d.scrollWidth>d.clientWidth+1)(document.getElementById('po'))") and bad.append((l,w,"post too wide")); g.goto(U+"skills"); g.wait_for_timeout(600); H("skills"); S.panel.post.D["posts"]=[dict(id="a",site="TikTok",where="My shop",title="Rain",text="It rains.",pics=["no.mp4"],sent=""),dict(id="b",site="小红书",where="",title="",text="x",pics=[],sent="2026-12-25")]; g.goto(U+"posts"); g.wait_for_selector("article"); H("posts"); "po_" in g.inner_text("main") and bad.append((l,"posts: a text is missing"))
            if g.evaluate("document.documentElement.lang")!=S.setup.words(l)["_code"]: bad.append((l,"page language"))
            g.close()
    b.close()
S.close(); print(len(D),"languages,",len(E),"lines each;","all ok" if not bad else bad); sys.exit(bool(bad))
