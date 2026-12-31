"""What it can do: the list, the answer it is told to give, the button and the sentences to tap. No AI, no network."""
import json, os, shutil, sys, tempfile, threading, time
from pathlib import Path
R=Path(__file__).resolve().parent.parent; T=Path(tempfile.mkdtemp(prefix="crew-can-")); bad=[]
os.environ.update(KIT_NO_TOUR="1",KIT_NO_BROWSER="1",KIT_HOME=str(T/"home"),KIT_WORK=str(T/"work"),KIT_PORT="8892",KIT_API_PORT="8732"); sys.path.insert(0,str(R)); (T/"work").mkdir()
def check(n,ok): print("ok  " if ok else "FAIL",n,flush=True); ok or bad.append(n)
import setup, panel, gateway, chats, hands, plan
gateway.python=lambda:None; setup.save(lang="en",done=True,which="chatgpt",provider="openai-codex",model="gpt-x",card="general",name="",chatgpt=True)
G={p.stem:json.loads(p.read_text("utf8")) for p in (R/"lang"/"guide").glob("*.json")}; check("every language has the same list",len({tuple((c[0],len(c)) for c in g["can"]) for g in G.values()})==1 and len(G)==9 and all(c[3] for g in G.values() for c in g["can"]))
check("every language has the words",all(len(json.loads((R/"lang"/f"{k}.json").read_text("utf8"))["cn"])==5 for k in G))
threading.Thread(target=panel.main,daemon=True).start()
while not panel.serving: time.sleep(.1)
d=hands.look(dict(about=["everything"]))["now"]["everything"]; check("the lead gets all of it and how to answer",len(d["list"])==len(G["en"]["can"]) and all(x["the_user_can_say"] for x in d["list"]) and "two sentences" in d["how_to_answer"]); check("what is switched off is said",[x["title"] for x in d["list"] if x.get("switched_off")]==[c[1] for c in G["en"]["can"] if c[0]=="screen"])
check("the step is marked for the page",panel.screen(dict(sid="s",id="1",tool="desk_look",args=dict(about=["everything"]),got=None,**{"is":"did"})).get("menu") is True and "menu" not in panel.screen(dict(sid="s",id="1",tool="desk_look",args=dict(about=["ai"]),got=None,**{"is":"did"})))
from playwright.sync_api import sync_playwright
try:
    with sync_playwright() as pw:
        b=pw.chromium.launch(); g=b.new_page(viewport=dict(width=1200,height=860)); errs=[]; g.on("pageerror",lambda x:errs.append(str(x))); c=chats.new("Can"); g.goto("http://127.0.0.1:8892/#"+c); g.wait_for_function("live&&L.cn"); g.wait_for_timeout(1500)
        n=len(G["en"]["can"]); g.evaluate("canOpen()"); g.wait_for_selector("#can section"); check("the list opens with everything",g.locator("#can section").count()==n and g.evaluate("document.querySelector('#can').offsetWidth>800")); s=g.locator("#can section button").nth(2); x=s.inner_text(); s.click(); check("a sentence goes into the box and is not sent",g.input_value("#t")==x and panel.S["state"]=="idle" and not g.locator("#can").evaluate("d=>d.open"))
        g.evaluate("c=>{chat=c;const t=Date.now()/1000+(off||0);[['task',{}],['do',{screen:{k:'tool',h:'',b:'',menu:true}}],['end',{ok:true}]].forEach(([k,o],n)=>item({id:n+1,c,t,kind:k,text:k,...o}))}",c); check("under the answer stands one button",g.locator(".cnb").count()==1); check("looking it up is not played as a scene",not g.is_visible("#show")); g.evaluate("talk(true)"); g.locator(".cnb").click(); g.wait_for_timeout(300); check("it opens the list",g.locator("#can").evaluate("d=>d.open"))
        g.set_viewport_size(dict(width=390,height=800)); check("it fits a phone",g.evaluate("(d=>d.scrollWidth<=d.clientWidth&&d.getBoundingClientRect().right<=innerWidth)(document.querySelector('#can'))")); g.keyboard.press("Escape"); g.fill("#t",""); g.evaluate("document.activeElement.blur()"); p=g.get_attribute("#t","placeholder"); g.wait_for_timeout(9600); check("the empty box gives an example now and then",g.get_attribute("#t","placeholder")!=p); check("no page errors",not errs); print(errs or ""); b.close()
except Exception: import traceback; traceback.print_exc(); check("ran to the end",False)
print("bad:",bad); sys.stdout.flush(); shutil.rmtree(T,ignore_errors=True); os._exit(bool(bad))
