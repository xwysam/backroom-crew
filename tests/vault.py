"""Services with a key: the key is pasted on the page, stored encrypted, sent only to its own addresses, never shown to the AI; several calls with one yes. Also: the guide answers questions. A small service on this computer, no account, no cost."""
import importlib.util, json, os, shutil, sys, tempfile, threading, time, types
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
R=Path(__file__).resolve().parent.parent; O=R/"tests"/"out"; O.mkdir(exist_ok=True); T=Path(tempfile.mkdtemp(prefix="crew-vault-")); bad=[]; seen=[]; polls=[0]; KEY="secret-key-1234567890"
PNG=bytes.fromhex("89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4890000000d49444154789c6360f8cfc0f01f0005000201a2b1d5b40000000049454e44ae426082")
class S(BaseHTTPRequestHandler):
    def log_message(s,*a): pass
    def go(s):
        b=s.rfile.read(int(s.headers.get("Content-Length") or 0)); seen.append((s.command,s.path,s.headers.get("Authorization"),b)); h=f"http://127.0.0.1:{s.server.server_port}"; code,t,o=200,"application/json",{}
        if s.path=="/submit": o=dict(status="IN_QUEUE",status_url=h+"/status",response_url=h+"/result",echo=s.headers.get("Authorization"))
        elif s.path=="/status": polls[0]+=1; o=dict(status="COMPLETED" if polls[0]>2 else "IN_PROGRESS")
        elif s.path=="/result": o=dict(images=[dict(url=other+"/a.png")])
        elif s.path=="/a.png": t,o="image/png",PNG
        elif s.path=="/away": s.send_response(302); s.send_header("Location",other+"/a.png"); s.end_headers(); return
        else: code,o=402,dict(detail="no credit")
        o=o if isinstance(o,bytes) else json.dumps(o).encode(); s.send_response(code); s.send_header("Content-Type",t); s.send_header("Content-Length",str(len(o))); s.end_headers(); s.wfile.write(o)
    do_GET=do_POST=go
a,b=[ThreadingHTTPServer(("127.0.0.1",0),S) for _ in(1,2)]; [threading.Thread(target=x.serve_forever,daemon=True).start() for x in(a,b)]; base=f"http://127.0.0.1:{a.server_port}"; other=f"http://127.0.0.1:{b.server_port}"
os.environ.update(KIT_NO_TOUR="1",KIT_NO_BROWSER="1",KIT_HOME=str(T/"home"),KIT_WORK=str(T/"work"),KIT_PORT="8927",KIT_API_PORT="8767",KIT_DESK="8927",KIT_PHONE_HOST="127.0.0.1",HERMES_HOME=str(T/"home")); sys.path[:0]=[str(R),str(R/"plugins"/"kit-meter")]
def check(n,ok): print("ok  " if ok else "FAIL",n,flush=True); ok or bad.append(n)
import setup, panel, gateway, chats, hands, vault, links, need, able, media, film, slim
gateway.python=lambda:None; panel.restart=lambda *a:True; setup.config=lambda *a:None; setup.save(lang="en",done=True,which="openrouter",provider="custom",model="stand-in",card="general",name=""); threading.Thread(target=panel.main,daemon=True).start(); U="http://127.0.0.1:8927/"; tr=panel.tr
sp=importlib.util.spec_from_file_location("files",R/"plugins"/"kit-files"/"__init__.py"); m=importlib.util.module_from_spec(sp); sp.loader.exec_module(m); K={}; m.register(types.SimpleNamespace(register_hook=lambda *a:None,register_tool=lambda **k:K.update({k["name"]:k})))
use=lambda n,**d:json.loads(K[n]["handler"](d))
def until(f,s=8):
    e=time.time()+s
    while time.time()<e:
        if f(): return True
        time.sleep(.05)
    return False
def answered(yes,f):
    r={}; t=threading.Thread(target=lambda:r.update(f()),daemon=True); t.start(); ok=until(lambda:panel.S["state"]=="ask"); what=(panel.S["ask"] or {}).get("what",""); panel.act("/answer",dict(yes=yes)); t.join(20); return r,ok and what
try:
    until(lambda:panel.serving,20); c=chats.new("Desk"); work=lambda:panel.state(state="working",chat=c,task="x",start=time.time(),last=time.time(),run="r1"); work()
    # asking for a key
    q=dict(kind="key",title="Connect Painter",why="It makes the pictures.",name="Painter",hosts=["api.painter.example.com"],before="Key ",url="https://painter.example.com/keys")
    for w in(dict(hosts=["localhost"]),dict(header="Host"),dict(before="Bearer\r\nX: 1"),dict(url="http://x.com")): check("refused: "+str(w)[:50],isinstance(vault.spec(dict(q,**w)),str))
    r=use("need_user",note="For pictures",needs=[q]); check("the user gets a button",r.get("shown") is True and vault.view()["want"][0]["hosts"]==["api.painter.example.com"])
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        g=pw.chromium.launch(channel="chrome").new_page(viewport=dict(width=1200,height=900)); errs=[]; g.on("pageerror",lambda e:errs.append(str(e))); g.goto(U+"links#keys"); g.wait_for_selector("#kbox:not([hidden])"); t=g.inner_text("#kbox"); check("the page says where the key goes","Painter" in t and "api.painter.example.com" in t); g.wait_for_timeout(300); g.screenshot(path=str(O/"vault.png")); i=need.N[c]["items"][0]; i["state"]="open"
        g.fill("#kbox input",KEY); g.click("#kbox .main:not(a)"); check("connected",until(lambda:(g.wait_for_timeout(100),vault.names()==["Painter"])[1])); g.wait_for_timeout(2300); check("shown as connected","Painter" in g.inner_text("#khas") and g.locator("#kbox").is_hidden()); check("the job goes on by itself",until(lambda:c not in need.N,6)); g.screenshot(path=str(O/"vault-on.png"))
        # the guide page
        g.goto(U+"guide"); g.wait_for_selector(".ls"); check("lessons and pages are there",g.locator(".ls").count()==9 and g.locator("#pages article").count()==12); g.locator("#l-video summary").click(); g.wait_for_timeout(300); g.screenshot(path=str(O/"guide-lesson.png"),full_page=True); g.locator("#l-video .main").click(); g.wait_for_timeout(1200); check("a lesson is put into the message box",g.input_value("#t")==setup.guide("x")["lessons"][1]["say"]); check("no page errors",not errs); print(errs or "")
    panel.waiting.clear(); work()
    raw=(T/"home"/"keys.json").read_text(encoding="utf-8"); check("stored encrypted",KEY not in raw); check("no AI and no page gets it",KEY not in json.dumps(links.view())+json.dumps(use("desk_look",about=["accounts"]))); check("not from the phone",vault.act("/links/key",dict(phone=True))==tr("li_here"))
    # using it
    r=use("call_service",service="painter",calls=[dict(url=base+"/submit")]); check("nothing inside this computer or home",bool(r.get("error")) and not seen); vault.TEST=base; vault.K[0]["hosts"]=[f"127.0.0.1:{a.server_port}"]; real=vault.public; vault.public=lambda u:u.split("/")[2] if u.startswith((base,other)) else real(u)
    (T/"work").mkdir(exist_ok=True); (T/"work"/"in.png").write_bytes(PNG); job=[dict(url=base+"/submit",json=dict(prompt="a cat",image="{file:in.png}")),dict(url="{1.status_url}",wait=dict(field="status",until=["COMPLETED"],every=1)),dict(url="{1.response_url}"),dict(url="{3.images.0.url}",save=True)]
    check("a price is needed",bool(use("call_service",service="Painter",calls=job).get("error")) and not seen)
    r,w=answered(False,lambda:use("call_service",service="Painter",calls=job,why="Draw a cat",cost="US$0.03")); check("no means no","no" in r.get("error","") and not seen and "Draw a cat" in w and "0.03" in w)
    r,w=answered(True,lambda:use("call_service",service="Painter",calls=job,why="Draw a cat",cost="US$0.03")); f=(r.get("done") or [{}])[-1].get("file",""); print("    ",json.dumps(r)[:300]); check("one yes: sent, waited, fetched, saved",len(r.get("done",[]))==4 and Path(f).is_file() and Path(f).read_bytes()==PNG and polls[0]==3 and b"data:image/png;base64," in seen[0][3])
    check("the key goes only to its service",all(k=="Key "+KEY for _,p,k,_ in seen if p!="/a.png") and all(k is None for _,p,k,_ in seen if p=="/a.png")); check("an echo of the key is hidden",KEY not in json.dumps(r))
    r=use("call_service",service="Painter",calls=[dict(url=base+"/away",save=True)]); check("a redirect does not take the key along","file" in r["done"][0] and seen[-1][2] is None)
    r=use("call_service",service="Painter",calls=[dict(url=base+"/none"),dict(url=base+"/result")]); check("an error stops the rest",r.get("stopped_at")==1 and r["done"][0]["error"]==402)
    (T/"home"/"x.txt").write_text("x"); r,_=answered(True,lambda:use("call_service",service="Painter",calls=[dict(url=base+"/submit",json=dict(a="{file:../home/keys.json}"))],why="x",cost="0")); check("only pictures, clips and sounds of the work folder leave","error" in r)
    check("a film can take a clip from an address",film.file(other+"/a.png",("picture",),"Shot 1").read_bytes()==PNG)
    # the lead knows
    x=use("desk_look",about=["guide"],question="How do I connect fal.ai or ComfyUI?")["now"]["guide"]; check("the guide answers: "+x["fits"][0]["title"],"fal.ai" in x["fits"][0]["title"]); x=use("desk_look",about=["guide"],question="the video is too expensive")["now"]["guide"]; print("    ",[y["title"] for y in x["fits"]]); check("another question",any("video" in y["title"].lower() for y in x["fits"]))
    setup.save(lang="zh"); panel.reload_words(); x=use("desk_look",about=["guide"],question="怎么在手机上用")["now"]["guide"]; print("    ",[y["title"] for y in x["fits"]]); check("in Chinese","手机" in x["fits"][0]["title"]); size=len(json.dumps(x,ensure_ascii=False)); check(f"short enough ({size})",size<6000)
    n=[x["name"] for x in able.view()["skills"] if x["on"]]; check("the four own skills are there and on",{"make-video","film-director","ai-services","set-everything-up"}<=set(n)); x=links.find(dict(words=["video"])); check("video services are offered",{"fal","comfy","runway","higgsfield","heygen","replicate"}<={y["service"] for y in x["can_be_connected"]}); check("only the lead may call services",slim.fits("call_service","chat",{"keys"}) and not slim.fits("call_service","card",set(slim.MORE["card"])))
    # new settings
    for k in hands.HOW: use("desk_look",about=[k])["now"][k]
    r=use("desk_do",changes=[dict(do="member_note",name=panel.board.crew()[0]["name"],text="Likes short answers"),dict(do="improve_auto",on=False),dict(do="open_page",page="lessons"),dict(do="lead_kind",card="nonsense")]); print("    ",r); check("new settings work",r["done"]==["member_note","improve_auto"] and panel.board.crew()[0]["memory"][-1]["text"]=="Likes short answers" and panel.better.D["auto"] is False and len(r["not_done"])==1)
    r=use("desk_do",changes=[dict(do="member_forget",name=panel.board.crew()[0]["name"],text="short answers")]); check("and forgotten",r["done"]==["member_forget"] and not panel.board.crew()[0]["memory"])
    r,w=answered(False,lambda:use("desk_do",changes=[dict(do="ability",name="posting",on=True)])); check("posting asks with its risk",w and tr("po_on_t") in w)
except Exception: import traceback; traceback.print_exc(); check("ran to the end",False)
print("failed:",bad) if bad else print("all ok"); sys.stdout.flush(); shutil.rmtree(T,ignore_errors=True); os._exit(bool(bad))
