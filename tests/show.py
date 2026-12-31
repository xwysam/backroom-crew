"""How a step is shown: the parts the desk takes out of it, and the player on the page. No AI, no network."""
import json, os, shutil, sys, tempfile, threading, time
from pathlib import Path
R=Path(__file__).resolve().parent.parent; O=R/"tests"/"out"; O.mkdir(exist_ok=True); T=Path(tempfile.mkdtemp(prefix="crew-show-")); bad=[]
os.environ.update(KIT_NO_TOUR="1",KIT_NO_BROWSER="1",KIT_HOME=str(T/"home"),KIT_WORK=str(T/"work"),KIT_PORT="8891",KIT_API_PORT="8731"); sys.path.insert(0,str(R)); (T/"work").mkdir()
def check(n,ok): print("ok  " if ok else "FAIL",n,flush=True); ok or bad.append(n)
import setup, panel, gateway, chats
gateway.python=lambda:None; setup.save(lang="en",done=True,which="chatgpt",provider="openai-codex",model="gpt-x",card="general",name="",chatgpt=True)
threading.Thread(target=panel.main,daemon=True).start()
while not panel.serving: time.sleep(.1)
e=lambda tool,args=None,got=None,i="did":dict(sid="s",id="1",tool=tool,args=args or {},got=got,**{"is":i})
p=panel.screen(e("plan_work",dict(steps=[dict(title="Find",who="Researcher",goal="Ten names"),dict(title="Write",after=[1]),"x"])))["parts"]; check("a chart comes apart into its steps",[x["v"] for x in p]==["Find","Write"] and p[0]["w"]=="Researcher" and p[1]["a"]==[1])
p=panel.screen(e("desk_do",dict(changes=['{"do":"widget_add","kind":"clock","title":"Time"}',dict(do="lead_ai",ai="x|big-one",thinking="low"),'{"do":"member_remove","name":"Bob"}',"{broken",7])))["parts"]; check("changes at the desk come one by one",[(x["i"],x["g"]) for x in p[:3]]==[("add","widget"),("edit","ai"),("del","crew")] and p[1]["v"]=="big-one low" and len(p)==4)
p=panel.screen(e("web_search",dict(query="q"),json.dumps(dict(data=dict(web=[dict(title="One",url="https://www.a.com/x"),dict(title="Two",url="http://b.org")])))))["parts"]; check("what a search found",[(x["v"],x["w"]) for x in p]==[("One","a.com"),("Two","b.org")]); check("nothing before it is there","parts" not in panel.screen(e("web_search",dict(query="q"),i="do")))
check("odd input does no harm",all(isinstance(panel.screen(e(t,a,g)),dict) for t in("plan_work","desk_do","web_search","other") for a in(None,dict(steps="x",changes=None),dict(steps=[None],changes=[None])) for g in(None,"{",[1],dict(a=[dict(title=1,url=2)]))))
from playwright.sync_api import sync_playwright
try:
    while not panel.serving: time.sleep(.1)
    with sync_playwright() as pw:
        b=pw.chromium.launch(); g=b.new_page(viewport=dict(width=1200,height=860)); errs=[]; g.on("pageerror",lambda x:errs.append(str(x))); c=chats.new("Show"); g.goto("http://127.0.0.1:8891/#"+c); g.wait_for_function("live&&L.sh"); g.wait_for_timeout(500); g.evaluate("c=>{chat=c}",c)
        put=lambda i,**k:g.evaluate("i=>item(i)",dict(dict(id=i,c=c,t=time.time(),kind="do",text="Step %d"%i),**k)); st=lambda w:g.evaluate("([w,c])=>{state({...s,state:w,chat:c});talk(true)}",[w,c]); tt=lambda:g.inner_text("#show .tt")
        put(1,t=time.time()-900,kind="task"); put(2,t=time.time()-900,screen=dict(k="tool",h="old",b="")); g.wait_for_timeout(300); check("an old job is not played by itself","Watch again" in tt() and g.locator("#show .sc").count()==0)
        st("working"); put(3,kind="task",text="New"); check("a new job starts empty",not g.is_visible("#show")); put(4,busy=True,screen=dict(k="tool",h="",b="")); check("the scene opens with the first step","step 1 of 1" in tt())
        put(4,screen=dict(k="tool",h="",b="",parts=[dict(i="step",v=v,w="",g="",a=[]) for v in("One","Two","<b>Three</b>")])); g.wait_for_timeout(500); a=g.locator("#show .shn.in").count(); g.wait_for_timeout(1700); check("the steps appear one after the other",a==1 and g.locator("#show .shn.in").count()==3); check("words stay words","<b>Three</b>" in g.inner_text("#show .sc"))
        put(5,screen=dict(k="write",h="a.txt",b="Hello")); check("the next step waits its turn","step 1" in tt()); g.wait_for_timeout(3600); check("then it comes","step 2 of 2" in tt()); g.screenshot(path=O/"show.png"); g.locator("#show .dt button").first.click(); check("a dot goes back to a step","step 1 of 2" in tt())
        st("done"); put(6,kind="end",ok=True,text="Done"); g.locator("#show .tt").click(); check("it can be folded","Watch again" in tt()); g.locator("#show .tt").click(); check("and played again","step 1 of 2" in tt()); check("the old bar is not there twice",not g.is_visible("#prog"))
        g.set_viewport_size(dict(width=390,height=800)); g.wait_for_timeout(300); check("nothing sticks out",g.evaluate("document.documentElement.scrollWidth<=innerWidth&&[...document.querySelectorAll('#show .shn')].every(n=>n.getBoundingClientRect().right<=document.querySelector('#show .sc').getBoundingClientRect().right)")); check("no page errors",not errs); print(errs or ""); b.close()
except Exception: import traceback; traceback.print_exc(); check("ran to the end",False)
print("bad:",bad); sys.stdout.flush(); shutil.rmtree(T,ignore_errors=True); os._exit(bool(bad))
