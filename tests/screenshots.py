"""Make the README pictures: the real desk with example data. No AI is called."""
import os, sys, tempfile, threading, time, shutil
from pathlib import Path
R=Path(__file__).resolve().parent.parent; T=Path(tempfile.mkdtemp(prefix="crew-shot-")); os.environ.update(KIT_HOME=str(T/"home"),KIT_WORK=str(T/"work"),KIT_PORT="8853",KIT_API_PORT="8694"); sys.path.insert(0,str(R))
import chats, panel, setup
from playwright.sync_api import sync_playwright
TEXT={"en":dict(chats=["Thank-you note for the team","Compare three printers"],title="Plan a street food stall",task="Plan a weekend street food stall: what to sell, what to buy, and a price list.",say="I will look up what sells well first, then write the price list.",web="popular street food winter market",me="No fried food, please. We have no fryer.",say2="Got it: nothing fried. I will switch to soup and wraps and update the list.",file="price-list.txt",cmd="Remove-Item old-draft -Recurse"),
 "zh":dict(chats=["给同事写感谢信","比较三款打印机"],title="周末摆摊计划",task="帮我计划周末摆摊：卖什么、要买什么，再列一张价目表。",say="我先查一下什么好卖，再写价目表。",web="冬天夜市 热门小吃",me="不要油炸的，我们没有炸锅。",say2="明白，不做油炸。我改成热汤和卷饼，价目表也一起改。",file="价目表.txt",cmd="Remove-Item 旧草稿 -Recurse")}
def fill(l):
    t=TEXT.get(l,TEXT["zh" if l.startswith("zh") else "en"]); setup.save(lang=l,done=True,which="openrouter",provider="openrouter",model="x",card="general",name=""); panel.reload_words(); chats.load("")
    for c in list(chats.idx): chats.drop(c)
    for x in t["chats"]: chats.new(x)
    c=chats.new(t["title"]); chats.idx[c].update(context=18400,total=52300); panel.S.update(chat=c,state="working",task=t["task"],steps=3,start=time.time()-74,last=time.time(),ask=None); a=panel.add; w=lambda k,n: panel.say(k,1,n)
    a("task",t["task"]); a("say",t["say"]); a("do",w("web_search",t["web"]),busy=False); a("do",w("write_file",t["file"]),busy=False,file=t["file"]); a("me",t["me"]); a("say",t["say2"]); a("do",w("patch",t["file"]),busy=False,file=t["file"])
    a("ask",panel.tr("ask"),detail=t["cmd"],why=panel.T["w_recursive delete"]); panel.S.update(state="ask",ask=dict(what=t["cmd"],why=panel.T["w_recursive delete"]),now=panel.tr("n_ask")); return c
srv=panel.ThreadingHTTPServer(("127.0.0.1",8853),panel.H); threading.Thread(target=srv.serve_forever,daemon=True).start(); (R/"docs").mkdir(exist_ok=True)
def close(): srv.shutdown(); shutil.rmtree(T,ignore_errors=True)
if __name__=="__main__":
    with sync_playwright() as p:
        b=p.chromium.launch(channel="chrome")
        for l in TEXT:
            c=fill(l); g=b.new_page(viewport={"width":1200,"height":900}); g.goto(f"http://127.0.0.1:8853/?c={c}"); g.wait_for_timeout(1500); g.screenshot(path=R/"docs"/f"desk-{l}.png"); g.close()
        b.close()
    close()
