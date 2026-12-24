"""Make the README pictures: the real desk with example data. No AI is called."""
import os, sys, tempfile, threading, time, shutil
from pathlib import Path
R=Path(__file__).resolve().parent.parent; T=Path(tempfile.mkdtemp(prefix="crew-shot-")); os.environ.update(KIT_HOME=str(T/"home"),KIT_WORK=str(T/"work"),KIT_PORT="8853",KIT_API_PORT="8694"); sys.path.insert(0,str(R))
import chats, panel, setup
from playwright.sync_api import sync_playwright
TEXT={"en":dict(chats=["Thank-you note for the team","Compare three printers"],title="Weekend food stall",task="Plan a weekend food stall: what to sell, what to buy, and a price list.",say="Three parts, so three teammates. I will check their work and put it together.",jobs=[("Find out what sells well at winter markets","web_search","popular winter market food"),("Write the shopping list for 80 portions","write_file","shopping-list.txt"),("Compare prices and draft the price list","write_file","price-list.txt")],me="No fried food, please. We have no fryer.",cmd="Remove-Item old-draft -Recurse"),
 "zh":dict(chats=["给同事写感谢信","比较三款打印机"],title="周末摆摊计划",task="帮我计划周末摆摊：卖什么、要买什么，再列一张价目表。",say="可以分成三份，交给三个伙计。我来检查，再合在一起。",jobs=[("查一查冬天夜市什么好卖","web_search","冬天夜市 热门小吃"),("写 80 份的采购清单","write_file","采购清单.txt"),("比一比价钱，起草价目表","write_file","价目表.txt")],me="不要油炸的，我们没有炸锅。",cmd="Remove-Item 旧草稿 -Recurse")}
def fill(l,ask=True):
    t=TEXT.get(l,TEXT["zh" if l.startswith("zh") else "en"]); setup.save(lang=l,done=True,which="openrouter",provider="openrouter",model="x",card="general",name=""); panel.reload_words(); chats.load("")
    for c in list(chats.idx): chats.drop(c)
    for x in t["chats"]: chats.new(x)
    c=chats.new(t["title"]); chats.idx[c].update(context=18400,total=52300); panel.S.update(chat=c,state="working",task=t["task"],steps=3,start=time.time()-74,last=time.time(),ask=None); a=panel.add
    a("task",t["task"]); a("say",t["say"]); a("me",t["me"])
    for n,(goal,tool,what) in enumerate(t["jobs"],1): a("mate",goal,n=n,busy=n>1,now=panel.say(tool,0,what) if n>1 else panel.tr("mate_ok"))
    if ask: a("ask",panel.tr("ask"),detail=t["cmd"],why=panel.T["w_recursive delete"]); panel.S.update(state="ask",ask=dict(what=t["cmd"],why=panel.T["w_recursive delete"]),now=panel.tr("n_ask"))
    else: panel.S.update(now=panel.tr("n_crew",2))
    return c
srv=panel.ThreadingHTTPServer(("127.0.0.1",8853),panel.H); threading.Thread(target=srv.serve_forever,daemon=True).start(); (R/"docs").mkdir(exist_ok=True)
def close(): srv.shutdown(); shutil.rmtree(T,ignore_errors=True)
if __name__=="__main__":
    with sync_playwright() as p:
        b=p.chromium.launch(channel="chrome")
        for l in TEXT:
            c=fill(l,False); g=b.new_page(viewport={"width":1200,"height":820}); g.goto(f"http://127.0.0.1:8853/?c={c}"); g.wait_for_timeout(1500); g.screenshot(path=R/"docs"/f"desk-{l}.png"); g.close()
        b.close()
    close()
