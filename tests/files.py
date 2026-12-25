"""Pictures, documents, recordings and videos on their way to the AI, with a stand-in AI on this computer: no account, no cost."""
import json, os, re, shutil, sys, tempfile, threading, time, urllib.request, zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
R=Path(__file__).resolve().parent.parent; O=R/"tests"/"out"; O.mkdir(exist_ok=True); T=Path(tempfile.mkdtemp(prefix="crew-files-")); bad=[]; log=[]
os.environ.update(KIT_NO_TOUR="1",KIT_HOME=str(T/"home"),KIT_WORK=str(T/"work"),KIT_PORT="8859",KIT_API_PORT="8699"); sys.path.insert(0,str(R)); (T/"work").mkdir(); (T/"mine").mkdir()
def check(n,ok): print("ok  " if ok else "FAIL",n,flush=True); ok or bad.append(n)
def parts(m): return [p for x in m for p in (x.get("content") if isinstance(x.get("content"),list) else []) if isinstance(p,dict)]
def reply(m):
    """Does what a real AI would: takes the first way the desk offered for the file."""
    txt=lambda x:x if isinstance(x,str) else " ".join(p.get("text","") for p in x or [] if isinstance(p,dict)); k=max((i for i,x in enumerate(m) if x["role"]=="user" and "stand" in txt(x.get("content")).lower()),default=0); u=txt(m[k].get("content")) if m else ""; done=[txt(x.get("content")) for x in m[k:] if x["role"]=="tool"]
    if "describe" in u.lower() and "STAND" not in u: return "EYES SEE A RECEIPT",None,None
    if "STAND-OPEN" in u and not done: return "","open_file",dict(path="scan.pdf")
    if "STAND-OPEN" in u: return ("","read_file",dict(path=re.search(r"read (\S+text\.txt) instead",done[0])[1])) if len(done)==1 else ("DONE "+done[-1][:400],None,None)
    if done: return "DONE "+done[-1][:400],None,None
    if "STAND-LOOK" in u: return "","vision_analyze",dict(image_url=re.search(r"vision_analyze: (\S+?\.(?:jpg|png))",u)[1],question="What is on it?")
    if "STAND-TEXT" in u: return "","read_file",dict(path=re.search(r"possible mistakes: (\S+text\.txt)",u)[1])
    if "STAND-DOC" in u: return "","read_file",dict(path=re.search(r"read_file: (.+?\.docx)\.",u)[1])
    return "OK",None,None
class AI(BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def do_GET(self): self.send(json.dumps(dict(object="list",data=[dict(id="stand-in",object="model",context_length=200000)])).encode(),"application/json")
    def send(self,b,t):
        self.send_response(200); self.send_header("Content-Type",t); self.send_header("Content-Length",str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_POST(self):
        d=json.loads(self.rfile.read(int(self.headers["Content-Length"]))); m=d.get("messages") or []; pics=[p["image_url"]["url"] for p in parts(m) if p.get("type")=="image_url"]; log.append((d.get("model"),pics,[x["function"]["name"] for x in d.get("tools") or [] if x.get("function")])); say,tool,args=reply(m); use=dict(prompt_tokens=1000,completion_tokens=50,total_tokens=1050)
        call=[dict(index=0,id="call_"+os.urandom(4).hex(),type="function",function=dict(name=tool,arguments=json.dumps(args)))] if tool else None; end="tool_calls" if tool else "stop"; base=dict(id="x",created=int(time.time()),model="stand-in")
        try:
            if not d.get("stream"): return self.send(json.dumps(dict(base,object="chat.completion",choices=[dict(index=0,message=dict(role="assistant",content=say,**(dict(tool_calls=call) if call else {})),finish_reason=end)],usage=use)).encode(),"application/json")
            c=lambda **k:b"data: "+json.dumps(dict(base,object="chat.completion.chunk",**k)).encode()+b"\n\n"
            self.send(c(choices=[dict(index=0,delta=dict(role="assistant",content=say,**(dict(tool_calls=call) if call else {})),finish_reason=None)])+c(choices=[dict(index=0,delta={},finish_reason=end)])+c(choices=[],usage=use)+b"data: [DONE]\n\n","text/event-stream")
        except OSError: pass
ai=ThreadingHTTPServer(("127.0.0.1",0),AI); threading.Thread(target=ai.serve_forever,daemon=True).start()
import setup, panel, chats, gateway, media
real=setup.config; sees=True
def config(p,m):
    real(p,m); f=gateway.HOME/"config.yaml"; c=json.loads(f.read_text(encoding="utf-8")); c["model"]=dict(default="stand-in",provider="custom",base_url=f"http://127.0.0.1:{ai.server_port}/v1",api_key="stand-in-key",context_length=200000,supports_vision=sees); f.write_text(json.dumps(c),encoding="utf-8")
setup.config=config; setup.save(lang="en",done=True,which="openrouter",provider="custom",model="stand-in",card="general",name="")
from PIL import Image, ImageDraw, ImageFont
Image.init(); F=ImageFont.truetype("C:/Windows/Fonts/arial.ttf",46); i=Image.new("RGB",(1000,560),"white"); d=ImageDraw.Draw(i); [d.text((60,60+n*100),t,font=F,fill="black") for n,t in enumerate(["CORNER SHOP RECEIPT","Leeks 4 kg","Total 45.60"])]; A=T/"mine"; i.save(A/"receipt with space.png"); i.save(T/"work"/"scan.pdf"); (A/"bad.exe").write_bytes(b"MZ"); (A/"broken.jpg").write_bytes(b"no picture")
with zipfile.ZipFile(A/"menu.docx","w") as z: z.writestr("[Content_Types].xml",'<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>'); z.writestr("_rels/.rels",'<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="r1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>'); z.writestr("word/document.xml",'<?xml version="1.0"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>Dumplings cost eighteen</w:t></w:r></w:p></w:body></w:document>')
media.run([media.ffmpeg(),"-y","-v","error","-f","lavfi","-i","testsrc=s=640x360:d=12","-f","lavfi","-i","sine=440:d=12","-shortest",str(A/"clip.mp4")])
threading.Thread(target=panel.main,daemon=True).start(); U="http://127.0.0.1:8859/"
def until(f,t):
    e=time.time()+t
    while time.time()<e:
        if f(): return True
        time.sleep(.3)
    return False
def last(k): return [i for i in chats.items(panel.S["chat"]) if i["kind"]==k][-1]
from playwright.sync_api import sync_playwright
try:
    check("the engine starts",until(lambda:panel.serving and panel.up(),120) and until(lambda:any(True for _ in [urllib.request.urlopen(U+"words")]),20))
    with sync_playwright() as p:
        b=p.chromium.launch(channel="chrome"); g=b.new_page(viewport={"width":1200,"height":900}); errs=[]; g.on("pageerror",lambda e:errs.append(str(e))); g.goto(U+"#new"); g.wait_for_timeout(800)
        def ready(f,t):
            e=time.time()+t
            while time.time()<e:
                if f(): return True
                g.wait_for_timeout(150)
            return False
        def attach(*n): g.set_input_files("#pick",[str(A/x) for x in n]); return ready(lambda:g.locator("#fs .fc").count()==len(n) and not g.locator("#fs .fc.up, #fs .fc.work").count(),60)
        def ask(t,want="done"): g.fill("#t",t); g.click("#go"); ready(lambda:panel.S["state"] not in("working",) and not panel.waiting and g.locator("#fs .fc").count()==0,5); return ready(lambda:panel.S["state"]==want and not panel.waiting,90)
        check("a picture is added and shows a preview",attach("receipt with space.png") and g.locator("#fs .fc img").count()==1); g.wait_for_timeout(300); g.screenshot(path=O/"files-picture.png")
        n=len(log); check("the job runs",ask("STAND-LOOK at it")); new=log[n:]; check("the AI gets the picture itself",any(x[1] and x[1][0].startswith("data:image/") for x in new)); check("and has the tools for it",{"vision_analyze","read_file"}<=set(new[0][2]) and {"open_file","tool_search"}&set(new[0][2]) or print("     tools:",new[0][2]))
        check("the chat shows the file",last("task")["files"][0]["thumb"] is True and ready(lambda:g.locator("#flow .task .fc img").count()==1,5)); print("     said:",last("say")["text"][:120])
        sees=False; setup.config("custom","stand-in"); check("restart with an AI that cannot see",panel.restart())
        attach("receipt with space.png"); n=len(log); ask("STAND-TEXT please"); check("an AI that cannot see gets the text on the picture","Leeks 4 kg" in last("say")["text"] and not any(x[1] for x in log[n:])); print("     said:",last("say")["text"][:160].replace("\n"," "))
        f=gateway.HOME/"config.yaml"; setup.eyes("custom|stand-in-eyes"); attach("receipt with space.png"); n=len(log); ask("STAND-LOOK again"); check("another connected AI looks for it",any(x[0]=="stand-in-eyes" and x[1] for x in log[n:]) and "EYES SEE" in last("say")["text"]); print("     models:",[(x[0],len(x[1])) for x in log[n:]],last("say")["text"][:120])
        check("a Word document",attach("menu.docx") and ask("STAND-DOC read it") and "eighteen" in last("say")["text"]); print("     said:",last("say")["text"][:120])
        g.fill("#t",""); check("a scanned PDF in the work folder, opened by the AI itself",ask("STAND-OPEN the scan") and "Leeks 4 kg" in last("say")["text"]); print("     said:",last("say")["text"][:160].replace("\n"," "))
        check("a video becomes sheets of pictures",attach("clip.mp4") and "1" in g.inner_text("#fs .fc small") or bool(print("     ",g.inner_text("#fs")))); check("the desk offers the listening program",g.is_visible("#ear") and str(media.SIZE) in g.inner_text("#ear")); g.screenshot(path=O/"files-video.png")
        t=time.time(); x=media.told([i for i in media.files if media.files[i]["name"]=="clip.mp4"]); check("the AI is told honestly that it could not hear","could not be heard" in x and "sheet-1.jpg" in x); g.locator("#fs .fc button").click(); check("a removed file is gone",ready(lambda:not (media.IN/"clip.mp4").exists(),5) and not g.is_visible("#ear"))
        g.set_input_files("#pick",str(A/"bad.exe")); check("programs are refused",ready(lambda:"Programs" in g.inner_text("#err"),10) and not g.locator("#fs .fc").count()); check("a broken picture says so",attach("broken.jpg") and g.locator("#fs .fc.fail").count()==1); g.locator("#fs .fc button").click()
        drop="""(b64)=>{const d=new DataTransfer();d.items.add(new File([Uint8Array.from(atob(b64),c=>c.charCodeAt(0))],'image.png',{type:'image/png'}));return d}"""
        import base64; h=g.evaluate_handle(drop,base64.b64encode((A/"receipt with space.png").read_bytes()).decode()); g.dispatch_event("body","dragenter",{"dataTransfer":h}); g.wait_for_timeout(150); check("dragging shows where to drop",g.is_visible("#hover")); g.screenshot(path=O/"files-drop.png"); g.dispatch_event("body","drop",{"dataTransfer":h}); check("a dropped file is added",ready(lambda:g.locator("#fs .fc img").count()==1,20) and not g.is_visible("#hover"))
        g.evaluate("d=>document.getElementById('t').dispatchEvent(new ClipboardEvent('paste',{clipboardData:d,bubbles:true,cancelable:true}))",h); check("a pasted screenshot is added",ready(lambda:g.locator("#fs .fc img").count()==2,20) and "screenshot-" in g.inner_text("#fs"))
        rd=media.prepare; media.prepare=lambda *a:(time.sleep(6),rd(*a))[1]; g.set_input_files("#pick",str(A/"menu.docx")); ready(lambda:g.locator("#fs .fc").count()==3 and not g.locator("#fs .fc.up").count(),10); g.fill("#t",""); g.click("#go"); ready(lambda:panel.S.get("_prep"),5); g.click("#stop",timeout=4000); check("Stop works while files are being prepared",ready(lambda:panel.S["state"]=="stopped",5)); media.prepare=rd; check("files alone are enough for a message","look at these files" in last("task")["text"] and len(last("task")["files"])==3)
        q=urllib.request.Request(U+"attach?name=..%2F..%2Fevil.txt",b"x",{"X-Kit":"1"}); j=json.load(urllib.request.urlopen(q)); check("a file cannot leave the work folder",Path(media.files[j["id"]]["path"]).parent==media.IN)
        try: urllib.request.urlopen(urllib.request.Request(U+"attach?name=a.txt",b"x")); ok=False
        except urllib.error.HTTPError as x: ok=x.code==403
        check("other websites cannot add files",ok); check("no page errors",not errs or print(errs)); b.close()
finally:
    gateway.kill(panel.child); (O/"files-engine.txt").write_bytes((gateway.LOGS/"gateway.txt").read_bytes() if (gateway.LOGS/"gateway.txt").exists() else b""); time.sleep(1); shutil.rmtree(T,ignore_errors=True)
sys.stdout.flush(); os._exit(bool(bad))
