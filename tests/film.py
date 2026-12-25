"""Films out of pictures, clips, a voice and music, really cut on this computer. The company that makes moving shots is played by this test; nothing is paid."""
import base64, importlib.util, json, math, os, shutil, struct, sys, tempfile, threading, time, types, wave
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
R=Path(__file__).resolve().parent.parent; O=R/"tests"/"out"; O.mkdir(exist_ok=True); T=Path(tempfile.mkdtemp(prefix="crew-film-")); bad=[]; made=[]; fail=[]
def check(n,ok): print("ok  " if ok else "FAIL",n,flush=True); ok or bad.append(n)
CAT=[dict(id="minimax/hailuo-3-max",name="MiniMax: Hailuo 3 Max",supported_durations=[5,6,8],supported_resolutions=["768p"],supported_frame_images=["first_frame"],pricing_skus={"duration_seconds":"0.08","duration_seconds_768p":"0.08"}),dict(id="x-ai/grok-imagine-video-1.5-lite",name="xAI: Grok Lite",supported_durations=[1,2,3,4,5],supported_resolutions=["720p"],supported_frame_images=["first_frame"],pricing_skus={"cents_per_image_input":"1","cents_per_video_output_second_720p":"3"})]
class Shop(BaseHTTPRequestHandler):
    def log_message(s,*a): pass
    def out(s,b,c=200): b=b if isinstance(b,bytes) else json.dumps(b).encode(); s.send_response(c); s.send_header("Content-Length",str(len(b))); s.end_headers(); s.wfile.write(b)
    def do_GET(s): s.out(dict(data=CAT) if s.path.endswith("/models") else (T/"moving.mp4").read_bytes() if s.path.endswith("/content") else dict(status="completed",usage=dict(cost=.4)))
    def do_POST(s):
        d=json.loads(s.rfile.read(int(s.headers["Content-Length"])))
        if fail: return s.out(dict(error=dict(message="no credits")),402)
        made.append((d,s.headers["Authorization"])); s.out(dict(id=f"job{len(made)}"))
shop=ThreadingHTTPServer(("127.0.0.1",0),Shop); threading.Thread(target=shop.serve_forever,daemon=True).start()
os.environ.update(KIT_NO_TOUR="1",KIT_NO_BROWSER="1",KIT_HOME=str(T/"home"),KIT_WORK=str(T/"work"),KIT_PORT="8915",KIT_API_PORT="8755",KIT_DESK="8915",KIT_PHONE_HOST="127.0.0.1",HERMES_HOME=str(T/"home"),KIT_OPENROUTER=f"http://127.0.0.1:{shop.server_port}",KIT_POLL="0.1"); sys.path[:0]=[str(R),str(R/"plugins"/"kit-meter")]
import setup, panel, gateway, chats, board, film, media
gateway.python=lambda:None; panel.restart=lambda *a:True; setup.config=lambda *a:None; panel.worker=lambda:None; setup.save(lang="en",done=True,which="openrouter",provider="custom",model="stand-in",card="general",name="",tour=True); threading.Thread(target=panel.main,daemon=True).start()
sp=importlib.util.spec_from_file_location("files",R/"plugins"/"kit-files"/"__init__.py"); m=importlib.util.module_from_spec(sp); sp.loader.exec_module(m); K={}; m.register(types.SimpleNamespace(register_hook=lambda *a:None,register_tool=lambda **k:K.update({k["name"]:k}))); make=lambda **a:json.loads(K["make_film"]["handler"](a))
def until(f,s=30):
    e=time.time()+s
    while time.time()<e:
        if f(): return True
        time.sleep(.05)
    return False
def frame(f,t):
    from PIL import Image
    p=T/f"f{time.time_ns()}.png"; film.ff("-ss",t,"-i",f,"-frames:v","1",p); return Image.open(p).convert("RGB")
def loud(f,a,b): import re; return float(re.search(r"mean_volume: (-?[\d.]+)",media.run([media.ffmpeg(),"-ss",str(a),"-t",str(b-a),"-i",str(f),"-af","volumedetect","-f","null","-"]).stderr.decode())[1])
try:
    until(lambda:panel.serving,20); board.B["paused"]=True; W=T/"work"; W.mkdir(exist_ok=True); from PIL import Image, ImageDraw
    for n,c,s in(("red",(170,40,40),(1600,900)),("green",(40,140,60),(1024,1536)),("blue",(40,60,170),(1600,900))):
        i=Image.new("RGB",s,c); d=ImageDraw.Draw(i); [d.line((x,0,x,s[1]),fill=(230,230,230),width=3) for x in range(0,s[0],80)]; d.ellipse((s[0]//2-90,s[1]//2-90,s[0]//2+90,s[1]//2+90),fill="#fff"); i.save(W/f"{n}.png")
    with wave.open(str(W/"song.wav"),"wb") as w: w.setparams((1,2,22050,0,"NONE","")); w.writeframes(b"".join(struct.pack("<h",int(9000*math.sin(k/9))) for k in range(22050*3)))
    film.ff("-f","lavfi","-i","testsrc2=s=1280x720:r=24:d=3","-f","lavfi","-i","sine=f=600:d=3","-c:v","libx264","-c:a","aac",W/"clip.mp4"); film.ff("-f","lavfi","-i","testsrc2=s=1344x768:r=24:d=5","-c:v","libx264",T/"moving.mp4")
    t0=time.time(); r=make(name="My: film",shots=[dict(picture="red.png",title="Hello",seconds=2),dict(picture="green.png",say="This is the first sentence. And here comes a second one, a little longer than the first."),dict(clip="clip.mp4",sound=True,start=1),dict(picture="blue.png",text="这是一行中文字幕，看看它会不会好好地换行，因为它真的很长很长很长很长很长很长。",seconds=3,fade=True)],music="song.wav"); print("    ",round(time.time()-t0,1),"s",{k:v for k,v in r.items() if k!="next"}); f=W/str(r.get("film")); p=media.probe(f)
    check("a film out of pictures, a clip, a voice and music",r.get("film")=="Videos/My film.mp4" and (p["wide"],p["high"],p["sound"])==(1920,1080,True) and abs(p["length"]-(r["starts"][3]+3))<.3); check("the shot is as long as the voice",r["starts"][2]-r["starts"][1]>4 and r["starts"][3]-r["starts"][2]==2); 
    s=r["starts"]; a,b=frame(f,.3),frame(f,1.7); g=frame(f,s[1]+1.5); print("    ",g.getpixel((960,200)),g.getpixel((60,540))); check("the picture moves slowly",a.tobytes()!=b.tobytes()); check("beside it is a dark copy of itself",g.getpixel((960,200))[1]>110 and g.getpixel((60,540))[1]<110); q=frame(f,s[3]+.1); check("it melts into the last one",q.getpixel((100,300))!=frame(f,s[3]+1).getpixel((100,300))); check("music, and loud enough",-30<loud(f,.4,1.8)<-8)
    for n,t in(("title",1),("voice",s[1]+1.5),("chinese",s[3]+1.5)): frame(f,t).save(O/f"film-{n}.png")
    shutil.copy(r["look_at"][0],O/"film-sheet.jpg"); check("a sheet to look at",Path(r["look_at"][0]).is_file())
    old=f.stat().st_mtime_ns; t0=time.time(); r2=make(name="My: film",change=[dict(shot=1,title="Hello again")],music="none"); print("    ",round(time.time()-t0,1),"s"); check("a repair changes only that shot, in the same file",r2.get("film")==r["film"] and f.stat().st_mtime_ns!=old and r2["starts"]==r["starts"] and loud(f,.4,1.8)<-60); parts=len(list(film.KEEP.glob("part-*"))); check("the other shots were kept",parts==5)
    (W/"Videos"/"Mine.mp4").write_bytes(b"x"); r=make(name="Mine",shape="tall",shots=[dict(title="一个很短的标题",seconds=1.5),dict(picture="green.png",say="你好，欢迎来到我们的小店。今天有新鲜的面包！",seconds=2)]); p=media.probe(W/r["film"]); check("a file of the user is never replaced",r["film"]=="Videos/Mine 2.mp4" and (W/"Videos"/"Mine.mp4").read_bytes()==b"x" and (p["wide"],p["high"])==(1080,1920)); frame(W/r["film"],2.6).save(O/"film-tall.png"); frame(W/r["film"],1).save(O/"film-tall-title.png")
    for n,a in(("nothing outside the folder",dict(name="a",shots=[dict(picture="C:/Windows/System32/oobe/info/backgrounddefault.jpg")])),("an empty shot",dict(name="a",shots=[dict(seconds=3)])),("a change without a film",dict(name="new",change=[dict(shot=1,text="x")])),("too long",dict(name="a",shots=[dict(picture="red.png",seconds=60)]*20))): r=make(**a); print("    ",r); check(n,"error" in r and "film" not in r)
    # moving shots
    mv=dict(name="Moves",shots=[dict(picture="red.png",motion="The ball rolls to the left and stops.",seconds=5),dict(picture="blue.png",seconds=1)]); r=make(**mv); check("without a key it says what to do","need_user" in r["error"] and "OpenRouter" in r["error"]); (T/"home"/".env").write_text("OPENROUTER_API_KEY=sk-secret\n"); r=make(**mv); check("nobody is there to say yes","asked for the price" in r["error"] and not made)
    c=chats.new("Film"); work=lambda:panel.state(state="working",chat=c,run="r1",task="Film",start=time.time(),last=time.time()); out={}; go=lambda **k:(out.clear(),threading.Thread(target=lambda:out.update(r=make(**k)),daemon=True).start()); work(); go(**mv); check("the price is shown first",until(lambda:panel.S["state"]=="ask") and "0.40" in panel.S["ask"]["what"] and "Hailuo 3 Max" in panel.S["ask"]["what"] and not made); print("    ",panel.S["ask"]["what"]); panel.act("/answer",dict(yes=False)); check("no means nothing is made",until(lambda:"r" in out) and "error" in out["r"] and not made)
    go(**mv); until(lambda:panel.S["state"]=="ask"); panel.act("/answer",dict(yes=True)); check("after a yes it is made",until(lambda:"r" in out) and out["r"].get("paid_usd")==.4 and len(made)==1); print("    ",out["r"].get("notes"),out["r"].get("look_at")); d,k=made[0]; i=base64.b64decode(d["frame_images"][0]["image_url"]["url"].split(",")[1]); check("the picture goes along, in the right shape",i[:2]==b"\xff\xd8" and d["duration"]==5 and d["aspect_ratio"]=="16:9" and k=="Bearer sk-secret"); check("a sheet of the moving shot",any("moving shot 1" in x for x in out["r"]["look_at"]))
    r=make(name="Moves",change=[dict(shot=2,text="New words")]); check("a shot that was paid for is not paid again",r.get("film") and len(made)==1 and "paid_usd" not in r)
    fail.append(1); go(name="Broke",quality="cheap",shots=[dict(picture="green.png",motion="It spins.",seconds=3)]); until(lambda:panel.S["state"]=="ask"); w=panel.S["ask"]["what"]; panel.act("/answer",dict(yes=True)); until(lambda:"r" in out); print("    ",w,out["r"].get("notes")); check("no credit: the film is made all the same and it says so","0.10" in w and out["r"].get("film") and "credits" in out["r"]["notes"][0] and "secret" not in json.dumps(out["r"])); fail.clear()
    panel.S["_timed"]=("x",0,False); r=make(name="Broke",shots=[dict(picture="red.png",motion="It runs.",seconds=3)]); check("nothing is paid in a planned job","planned" in r["error"]); panel.S["_timed"]=("",0,False)
    f=T/"home"/"own"; f.mkdir(exist_ok=True); (f/"movers.py").write_text("import shutil\ndef ways(): return [dict(id='mine',name='My engine',usd=0,secs=[5,10],minutes=1)]\ndef make(way,picture,prompt,seconds,shape,out,note): shutil.copy(r'"+str(T/"moving.mp4")+"',out); return 0\n"); go(name="Own",shots=[dict(picture="green.png",motion="It hops.",seconds=3)]); until(lambda:panel.S["state"]=="ask"); w=panel.S["ask"]["what"]; panel.act("/answer",dict(yes=True)); until(lambda:"r" in out); print("    ",w); check("an engine of the user's own goes first, for free","My engine" in w and "$" not in w and out["r"].get("film") and len(made)==1)
    go(name="Long",shots=[dict(picture=p,seconds=9,text=str(k)) for k in range(8) for p in("red.png","blue.png")]); time.sleep(2); panel.state(state="done"); check("stop stops it",until(lambda:"r" in out,25) and "stopped" in out["r"].get("error","")); check("nothing is left lying around",not list((T/"home"/"films").glob("now-*")))
    os.environ["HERMES_HOME"]=str(T/"home"); import slim; q=lambda k,o=():[x["name"] for x in slim.slim(dict(tools=[dict(name="make_film"),dict(name="read_file")]),k,o)["tools"]]; check("its manual travels only when it is opened",q("chat")==["read_file"] and "make_film" in q("chat",("video",)) and "make_film" in q("card",("video",)))
except Exception: import traceback; traceback.print_exc(); check("ran to the end",False)
print("failed:",bad) if bad else print("all ok"); shutil.rmtree(T,ignore_errors=True); os._exit(bool(bad))
