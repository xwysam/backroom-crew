"""What is left with every connected service, and one line for every use. The services are played here; nothing goes out, no AI."""
import json, os, shutil, sys, tempfile, threading, time, types
from pathlib import Path
R=Path(__file__).resolve().parent.parent; O=R/"tests"/"out"; O.mkdir(exist_ok=True); T=Path(tempfile.mkdtemp(prefix="crew-purse-")); bad=[]
os.environ.update(KIT_NO_TOUR="1",KIT_NO_BROWSER="1",KIT_HOME=str(T/"home"),KIT_WORK=str(T/"work"),KIT_PORT="8937",KIT_API_PORT="8777",KIT_DESK="8937",KIT_PHONE_HOST="127.0.0.1",HERMES_HOME=str(T/"home")); sys.path.insert(0,str(R))
def check(n,ok): print("ok  " if ok else "FAIL",n,flush=True); ok or bad.append(n)
import setup, panel, gateway, chats, board, links, vault, purse, creditask as c, hands
gateway.python=lambda:"x"; panel.restart=lambda *a:True; setup.config=lambda *a:None; panel.worker=lambda:None; import ai; ai.refresh=lambda *a:None; board.ais=lambda *a:[]; setup.save(lang=os.environ.get("SHOT_LANG","en"),done=True,which="openrouter",provider="custom",model="stand-in",card="general",name="",tour=True)
def until(f,s=8):
    e=time.time()+s
    while time.time()<e:
        if f(): return True
        time.sleep(.05)
    return False
try:
    check("the number is found",c.find(dict(account=dict(credits_remaining=50,monthly_limit=500)))["left"]==50 and c.find(dict(balance=dict(amount="12.50",currency="USD")))==dict(left=12.5,cur="USD",field="balance.amount") and c.find(dict(data=dict(balanceUsd=3)))["cur"]=="USD")
    check("no guessing",c.find(dict(credits=5,x=dict(credits=7))) is None and c.find(dict(status="ready",request_count=4,free_credits=2)) is None and c.find(dict(a=[dict(b=7)]),"a.0.b")["left"]==7 and c.find(dict(a=1),"b") is None)
    r=types.SimpleNamespace(structured_content=None,content=[types.SimpleNamespace(text="You have 1,250 credits left this month")]); check("also in a sentence",c.find(next(c.answer(r)))["left"]==1250)
    def ann(ro): return types.SimpleNamespace(read_only_hint=ro)
    called=[]
    class Srv:
        class session:
            async def list_tools(): return types.SimpleNamespace(tools=[types.SimpleNamespace(name=n,annotations=ann(ro),input_schema=dict(required=q)) for n,ro,q in(("get_balance",True,[]),("reset_credits",False,[]),("credit_history",True,["day"]),("run_model",False,[]))])
            async def call_tool(n,a): called.append(n); return types.SimpleNamespace(structured_content=dict(balance=9.5,currency="usd"),content=[])
        async def shutdown(): pass
    async def conn(n,k): return Srv
    sys.modules["tools"]=types.ModuleType("tools"); m=types.ModuleType("tools.mcp_tool_discovery"); m._connect_server=conn; sys.modules["tools.mcp_tool_discovery"]=m
    import asyncio; a=asyncio.run(c.one("x",{},{})); check("only a tool that reads and needs nothing is called",called==["get_balance"] and a["left"]==9.5 and a["cur"]=="USD" and a["reads"]==["get_balance","credit_history"])

    links.D["on"]=["fal","notion"]; money=dict(fal=77.906); purse.LATE=(.05,.4); purse.by_login=lambda ids:{i:dict(reads=["search_models"],**(dict(left=money[i],cur="USD") if i in money else {})) for i in ids}
    threading.Thread(target=panel.main,daemon=True).start(); purse.load(panel); until(lambda:panel.serving,20)
    purse.ask_all(); S=purse.D["s"]; check("what is left, and nothing invented",S["fal"]["left"]==77.906 and S["notion"]["left"] is None and purse.D["log"]==[])
    ev=lambda tool,ok=True,**a:purse.saw({"is":"did","tool":tool,"ok":ok,"args":a})
    ev("mcp__fal__search_models"); ev("mcp__fal__get_model_schema"); ev("mcp__fal__run_model",False,endpoint_id="x"); ev("web_search"); check("looking and failing are no use",purse.D["log"]==[])
    ev("mcp__fal__run_model",endpoint_id="meta/muse-video-2"); l=purse.D["log"]; check("a use is written down at once",len(l)==1 and l[0]["cost"] is None and l[0]["what"]=="run model: meta/muse-video-2")
    time.sleep(.2); money["fal"]=77.706; check("the cost follows when it is booked",until(lambda:l[0]["cost"]==.2 and l[0]["left"]==77.706)); until(lambda:not purse.now["busy"])
    money["fal"]=77.506; purse.ask_all({"fal"}); check("a late part of the same use is added",len(l)==1 and l[0]["cost"]==.4)
    l[0]["t"]-=7200; money["fal"]=76.506; purse.ask_all(); check("used elsewhere is said so",len(l)==2 and l[1]["k"]=="out" and l[1]["cost"]==1.0); money["fal"]=96.506; purse.ask_all(); check("more money too",l[2]["k"]=="in" and l[2]["cost"]==20)
    f=vault.fetch; urls=[]; vault.K[:]=[dict(id="k1",name="Voice Shop",hosts=["api.voice.example"],header="Authorization",before="Bearer",key="",n=1)]; vault.public=lambda u:u.split("/")[2]; vault.fetch=lambda u,k,*a:(urls.append(u),(200,"",json.dumps(dict(data=dict(credits_left=40,plan=dict(x=1)))).encode()))[1]
    purse.ask_all(); check("a key without a known address is not tried",urls==[] and S["k:k1"]["left"] is None and "unknown" in purse.brief()["left"]["Voice Shop"])
    check("not to somebody else",("must belong" in purse.teach(dict(name="Voice Shop",url="https://evil.example/x",field="a"))) and urls==[]); check("a wrong field is not kept","No number" in purse.teach(dict(name="Voice Shop",url="https://api.voice.example/me",field="nope")) and S["k:k1"]["how"]=={})
    check("the lead teaches it once",purse.teach(dict(name="Voice Shop",url="https://api.voice.example/me",field="data.credits_left"))=="" and S["k:k1"]["left"]==40); purse.used("k:k1","Voice Shop","Read the story aloud"); check("a call with a key is a use",l[-1]["what"]=="Read the story aloud")
    panel.own=types.SimpleNamespace(left=lambda:[dict(id="suno",name="Suno",left=2480,cur="")]); purse.ask_all(); check("the user's own services too",S["suno"]["left"]==2480)
    vault.K[:]=[]; purse.ask_all(); check("what is no longer connected goes, its lines stay","k:k1" not in S and any(e["name"]=="Voice Shop" for e in l)); check("kept over a restart",json.loads(purse.F.read_text(encoding="utf-8"))["s"]["fal"]["left"]==96.506)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        w=p.chromium.launch(); er=[]
        for n,v in(("pc",dict(width=1200,height=800)),("phone",dict(width=390,height=844))):
            g=w.new_page(viewport=v); g.on("pageerror",lambda e:er.append(str(e))); g.goto("http://127.0.0.1:8937/ai"); g.wait_for_selector("#pur .pu"); g.click("#plog summary"); g.wait_for_timeout(300); check(n+": left and the lines are shown","96.51" in g.inner_text("#pur") and "2,480" in g.inner_text("#pur") and "muse-video-2" in g.inner_text("#plog")); check(n+": nothing is too wide",g.evaluate("document.documentElement.scrollWidth<=innerWidth")); g.screenshot(path=O/f"purse-{n}.png",full_page=True); g.close()
        g=w.new_page(); g.on("pageerror",lambda e:er.append(str(e))); g.goto("http://127.0.0.1:8937/links"); g.wait_for_selector(".apps .lf"); check("also where services are connected","96.51" in g.inner_text(".apps .lf")); check("no page errors",not er); print(er or ""); w.close()
finally: shutil.rmtree(T,ignore_errors=True)
print("bad:",bad); sys.stdout.flush(); os._exit(bool(bad))
