"""Make the README pictures: the real desk with example data. No AI is called."""
import os, sys, tempfile, threading, time, shutil
from pathlib import Path
R=Path(__file__).resolve().parent.parent; T=Path(tempfile.mkdtemp(prefix="crew-shot-")); os.environ.update(KIT_NO_TOUR="1",KIT_HOME=str(T/"home"),KIT_WORK=str(T/"work"),KIT_PORT=os.environ.get("SHOT_PORT","8853"),KIT_API_PORT="8694"); sys.path.insert(0,str(R))
import chats, panel, setup
panel.able.P=panel.ai.P=panel.widget.P=panel; panel.able.USER=T/"user"
for r,n,x in[*((T/"home"/"skills"/"in",n,"Example") for n in panel.able.GOOD),*((T/"home"/"skills"/"in",n,x) for n,x in(("obsidian","Read, search, create, and edit notes in the Obsidian vault."),("github","GitHub via gh CLI: PRs, issues, reviews, repos, auth."))),(T/"user"/".claude"/"skills","my-newsletter","Write the weekly newsletter in our own style.")]: d=r/n; d.mkdir(parents=True); (d/"SKILL.md").write_text(f"---\nname: {n}\ndescription: {x}\n---\n",encoding="utf-8")
from playwright.sync_api import sync_playwright
TEXT={"en":dict(chats=["Thank-you note for the team","Compare three printers"],title="Weekend food stall",task="Plan a weekend food stall: what to sell, what to buy, and a price list.",say="Three parts, so three teammates. I will check their work and put it together.",jobs=[("Find out what sells well at winter markets","web_search","popular winter market food"),("Write the shopping list for 80 portions","write_file","shopping-list.txt"),("Compare prices and draft the price list","write_file","price-list.txt")],me="No fried food, please. We have no fryer.",cmd="Remove-Item old-draft -Recurse",found="Hot soup, dumplings and roasted sweet potato sell best when it is cold.",paper=["Leeks 4 kg\nFlour 6 kg\nEggs 60\nPork 5 kg\nPaper bowls 100","Dumplings (8)   6.00\nHot soup        4.50\nSweet potato    3.00"]),
 "zh":dict(chats=["给同事写感谢信","比较三款打印机"],title="周末摆摊计划",task="帮我计划周末摆摊：卖什么、要买什么，再列一张价目表。",say="可以分成三份，交给三个伙计。我来检查，再合在一起。",jobs=[("查一查冬天夜市什么好卖","web_search","冬天夜市 热门小吃"),("写 80 份的采购清单","write_file","采购清单.txt"),("比一比价钱，起草价目表","write_file","价目表.txt")],me="不要油炸的，我们没有炸锅。",cmd="Remove-Item 旧草稿 -Recurse",found="天冷时最好卖的是热汤、饺子和烤红薯。",paper=["大葱 4 公斤\n面粉 6 公斤\n鸡蛋 60 个\n猪肉 5 公斤\n纸碗 100 个","饺子（8 个） 6 元\n热汤 4.5 元\n烤红薯 3 元"])}
def fill(l,ask=True):
    t=TEXT.get(l,TEXT["zh" if l.startswith("zh") else "en"]); setup.save(lang=l,done=True,which="openrouter",provider="openrouter",model="x",card="general",name=""); panel.reload_words(); chats.load("")
    for c in list(chats.idx): chats.drop(c)
    for x in t["chats"]: chats.new(x)
    example(); c=chats.new(t["title"]); chats.idx[c].update(context=18400,total=52300); panel.S.update(chat=c,state="working",task=t["task"],steps=3,start=time.time()-74,last=time.time(),ask=None); a=panel.add
    a("task",t["task"]); a("say",t["say"]); a("me",t["me"])
    B=panel.board.B; B["agents"]=[]; B["cards"]=[]; B["plans"]=[]; panel.board.load(panel); ppl=panel.board.crew()
    for n,(goal,tool,what) in enumerate(t["jobs"],1):
        e={"is":"do" if n>1 else "did","sid":"x","id":"1","tool":tool,"args":dict(query=what) if tool=="web_search" else dict(path=what,content=t["paper"][n-2]),"got":"ok"}
        a("mate",goal,n=n,busy=n>1,now=panel.say(tool,0,what) if n>1 else panel.tr("mate_ok"),model=["gpt-6-luna","gpt-6.1-terra","gpt-6-luna"][n-1],level=["easy","normal","easy"][n-1],effort=["low","medium","low"][n-1],who=ppl[n-1]["id"],name=ppl[n-1]["name"],detail="" if n>1 else t["found"],steps=[dict(id="1",tool=tool,t=time.time(),busy=n>1,bad=False,text=panel.tell(tool,e["args"],int(n<2)),detail=panel.inside(e),screen=panel.screen(e))])
    if ask: a("ask",panel.tr("ask"),detail=t["cmd"],why=panel.T["w_recursive delete"]); panel.S.update(state="ask",ask=dict(what=t["cmd"],why=panel.T["w_recursive delete"]),now=panel.tr("n_ask"))
    else: panel.S.update(now=panel.tr("n_crew",2))
    return c
def example():
    """Example accounts, so that the page with the AIs has something to show."""
    ai=panel.ai; now=time.time(); setup.save(which="chatgpt",provider="openai-codex",model="gpt-5.6-terra",chatgpt=True); ai.mine=lambda:["chatgpt","deepseek","gemini"]; ai.refresh=lambda *a:None
    ai.now.update(t=now,left={"chatgpt":dict(plan="Plus",windows=[dict(name="Session",used=43,reset=now+9000),dict(name="Weekly",used=88,reset=now+200000)]),"deepseek":dict(windows=[],left=8.42,cur="CNY"),"gemini":None})
    panel.board.ais=lambda *a:[dict(id="openai-codex",name="ChatGPT",models=["gpt-5.6-terra","gpt-6.3-astra","gpt-6.2-sol","gpt-6.1-terra","gpt-6-luna","gpt-6-luna-900k","gpt-5.6-luna"]),dict(id="deepseek",name="DeepSeek",models=["deepseek-chat"])]
    full=["none","low","medium","high","xhigh","max"]; ai.have["about"].update({"openai-codex|"+m:dict(steps=full[1:] if "sol" in m or "astra" in m else full) for m in panel.board.ais()[0]["models"]}); ai.have["about"]["deepseek|deepseek-chat"]=dict(steps=[])
    l=panel.board.ais(); [x.update(steps={m:ai.steps(x["id"]+"|"+m) for m in x["models"]}) for x in l]; panel.board.ais=lambda *a:l
    ai.have.update(t=now,list=l); chats.METER.mkdir(parents=True,exist_ok=True); (chats.METER/"spent.json").write_text(__import__("json").dumps({time.strftime("%Y-%m-%d"):{"openai-codex":182400,"deepseek":20100}}))
srv=panel.ThreadingHTTPServer(("127.0.0.1",int(os.environ["KIT_PORT"])),panel.H); threading.Thread(target=srv.serve_forever,daemon=True).start(); (R/"docs").mkdir(exist_ok=True)
CARDS={"en":[("Compare prices at three suppliers","done",0,"The leek supplier on Mill Road is cheapest for 80 portions.",["prices.txt"]),("Write the menu","run",1,"menu.txt",[]),("Clear last year's drafts","ask",2,"Remove-Item old-draft -Recurse",[]),("Design a sign for the stall","todo",1,"",[]),("Find out which permit a weekend stall needs","todo",0,"",[])],
 "zh":[("比较三家供货商的价钱","done",0,"磨坊路那家的大葱最便宜，够做 80 份。",["价格.txt"]),("写菜单","run",1,"菜单.txt",[]),("清掉去年的草稿","ask",2,"Remove-Item 旧草稿 -Recurse",[]),("给摊位写一块招牌","todo",1,"",[]),("查一查周末摆摊要办什么证","todo",0,"",[])]}
PLAN={"en":("Saturday stall plan","Everything needed to run a food stall on Saturday",[("Find what sells in winter",0,[],"Three foods with prices from two sources","done",0),("Find the permit rules",0,[],"Names the office and the fee","run",0),("Write the menu with prices",1,[1],"Every dish has a price and earns at least 40%","check",1),("Write the shopping list",2,[3],"Amounts for 80 portions","todo",0),("Design the sign",1,[3],"The three dishes and prices are on it","todo",0)]),
"zh":("周六摆摊计划","周六摆一个小吃摊要准备的全部东西",[("查冬天什么小吃好卖",0,[],"三样小吃，价格有两个来源","done",0),("查摆摊要什么许可",0,[],"写明找哪个部门、多少钱","run",0),("写菜单和定价",1,[1],"每样都有价格，毛利至少四成","check",1),("算采购清单",2,[3],"按 80 份算好数量","todo",0),("写招牌上的字",1,[3],"三样小吃和价格都在上面","todo",0)])}
def flow(l,c,state="run"):
    """An example plan in the conversation c."""
    B=panel.board.B; ppl=panel.board.crew(); t,g,st=PLAN.get(l,PLAN["zh" if l.startswith("zh") else "en"]); now=time.time(); B["paused"]=True; B["plans"]=[dict(id="p1",chat=c,title=t,goal=g,state=state,t=now,start=now-200,end=0)]; B["cards"]=[]
    for n,(title,who,af,chk,s,tries) in enumerate(st,1):
        if state=="draft": s,tries="todo",0
        B["cards"].append(dict(id=f"s{n}",plan="p1",back="",max=2,title=title,task=title+". "+g,body=title+". "+g,who=ppl[who]["id"],why="",after=[f"s{i}" for i in af],by="lead",state=s,t=now,start=now-90,end=now if s=="done" else 0,steps=2,now={"run":panel.say("web_search",0,title),"check":panel.tr("p_checking")}.get(s,""),ask=None,log=[],files=["menu.txt"] if n==3 and s=="check" else [],result=chk if s in("done","check") else "",total=9000,sids=[],check=chk,writes=[],fix=[dict(t=now,why=chk)] if tries else [],tries=tries,checked="ok" if s=="done" else "",seen=chk if s=="done" else "",level=["normal","easy","normal","easy","easy"][n-1],model="" if s=="todo" else ["gpt-6.1-terra","gpt-6-luna","gpt-6.1-terra"][n-1],effort=""))
def cards(l):
    B=panel.board.B; B["agents"]=[]; B["plans"]=[]; panel.board.load(panel); B["cards"]=[]; B["paused"]=True; now=time.time()
    for n,(title,st,who,x,files) in enumerate(CARDS.get(l,CARDS["zh" if l.startswith("zh") else "en"])):
        B["cards"].append(dict(id=f"c{n}",title=title,body=title,who=B["agents"][who]["id"],why="",after=["c1"] if n==3 else [],by="lead" if n<3 else "you",state=st,t=now,start=0 if st=="todo" else now-130+20*n,end=now-45 if st=="done" else 0,steps=2,now=panel.say("write_file",0,x) if st=="run" else panel.tr("n_ask") if st=="ask" else "",ask=dict(what=x,why=panel.T["w_recursive delete"]) if st=="ask" else None,log=[],files=files,result=x if st=="done" else "",total=14200 if st=="done" else 6100,sids=[f"card_c{n}"]))
    B["paused"]=False
def learned(l):
    import better, board; better.P=panel; zh=l.startswith("zh"); a=board.crew()
    better.D.update(jobs=[dict(id=f"j{n}",chat="",t=time.time()-90000*(20-n),title="x",n=4,first=2 if n<10 else 4 if n%3 else 3,tokens=180000 if n<10 else 96000,ok=True,faults=[],last="") for n in range(20)],faults=[],charts=[dict(id="r1",title="周末摊位准备" if zh else "Weekend stall",goal="",steps=[1,2,3,4])],used=[dict(id="u1",t=0,at=time.time()-90000*10,kind="note",who=a[1]["id"],what="价目表交出去之前，再加一遍总数" if zh else "Add up every price list again before handing it in",why="")],
        ideas=[dict(id="i1",t=0,kind="note",who=a[0]["id"],what="价格写明查到的日期" if zh else "Write the date next to every price you look up",why="两次因为价格过时被退回。" if zh else "Two steps came back because prices were out of date."),dict(id="i2",t=0,kind="find",what="x/menu-design",label="menu-design",about="Layouts and wording for menus and price boards",source="skills.sh",risk=0,why="你常做菜单和价目表，这个技能专门讲怎么排。" if zh else "You often need menus and price lists; this skill is made for them.")]); better.now.update(state="ok")
def close(): srv.shutdown(); shutil.rmtree(T,ignore_errors=True)
if __name__=="__main__":
    U=f"http://127.0.0.1:{os.environ['KIT_PORT']}/"
    with sync_playwright() as p:
        b=p.chromium.launch(channel="chrome")
        for l in TEXT:
            def shot(n,ms=1200): g.wait_for_timeout(ms); g.screenshot(path=R/"docs"/f"{n}-{l}.png")
            c=fill(l,False); L=__import__("json").loads((R/"lang"/f"{l}.json").read_text(encoding="utf-8"))
            g=b.new_page(viewport={"width":1360,"height":850}); panel.S.update(state="done",ask=None); flow(l,c); g.goto(f"{U}#{c}"); g.reload(); shot("desk",1800)
            g.set_viewport_size({"width":1360,"height":600}); g.evaluate("fc(true,false,false,'all')"); shot("crew",1500); g.set_viewport_size({"width":1360,"height":850})
            flow(l,c,"draft"); g.goto(U+"guide"); g.goto(f"{U}#{c}"); g.wait_for_timeout(1500); g.evaluate("fc(true)"); g.wait_for_timeout(1500)
            g.get_by_role("button",name=L["g_best"],exact=True).first.click(); shot("design",500); g.close()
            g=b.new_page(viewport={"width":1200,"height":820}); g.goto(U+"guide#a1"); shot("guide",1500); cards(l); g.goto(U+"board"); shot("board"); g.goto(U+"ai"); shot("ais"); g.close()
            learned(l); g=b.new_page(viewport={"width":1200,"height":760}); g.goto(U+"better"); shot("better"); g.close()
        b.close()
    close()
