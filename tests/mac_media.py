"""On a Mac: text on pictures, scanned PDFs, a recording and a video, read with the Mac's own tools. Set HERMES_PY and KIT_EARS_CLI (tests/mac.sh writes them to tests/out)."""
import os, subprocess, sys, tempfile, time
from pathlib import Path
T=Path(tempfile.mkdtemp()); os.environ.update(KIT_HOME=str(T/"home"),KIT_WORK=str(T/"work")); sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
import gateway, media, types
from PIL import Image, ImageDraw, ImageFont
bad=[]
def check(n,ok): print("ok  " if ok else "FAIL",n,flush=True); ok or bad.append(n)
media.P=types.SimpleNamespace(T={"_code":"en"},push=lambda *a:None); gateway.ENGINES=(Path(os.environ["HERMES_PY"]).parents[6],); print(gateway.ENGINES,media.ffmpeg()); check("the engine's ffmpeg is found",bool(media.ffmpeg()))
def pic(text,f,font="/System/Library/Fonts/Supplemental/Arial.ttf"): i=Image.new("RGB",(1000,560),"white"); ImageDraw.Draw(i).text((60,120),text,font=ImageFont.truetype(font,54),fill="black"); i.save(f); return Path(f)
a=media.prepare(pic("CORNER BAKERY\nInvoice 4711\nTotal 86.40",T/"bill.png")); t=Path(a["text"]).read_text(encoding="utf-8") if a["text"] else ""; print(repr(t)); check("text on a picture","4711" in t and "86.40" in t)
b=media.prepare(pic("SCANNED PAGE\nRent 1250",T/"scan.pdf")); t=Path(b["text"]).read_text(encoding="utf-8") if b["text"] else ""; print(repr(t),b["info"]); check("a scanned PDF","1250" in t and b["info"]=="1")
media.P.T["_code"]="zh-CN"; c=media.prepare(pic("今天的面包卖完了",T/"cn.png","/System/Library/Fonts/STHeiti Medium.ttc" if Path("/System/Library/Fonts/STHeiti Medium.ttc").exists() else "/System/Library/Fonts/Hiragino Sans GB.ttc")); t=Path(c["text"]).read_text(encoding="utf-8") if c["text"] else ""; print(repr(t)); check("Chinese text on a picture","面包" in t)
check("Chinese in the user's way of writing",media.script("麵包賣完了")=="面包卖完了"); media.P.T["_code"]="en"
subprocess.run(["say","-o",str(T/"v.aiff"),"The bread is sold out. Please call me back at four o'clock."],check=True); subprocess.run([media.ffmpeg(),"-y","-v","error","-i",str(T/"v.aiff"),str(T/"v.m4a")],check=True); subprocess.run([media.ffmpeg(),"-y","-v","error","-f","lavfi","-i","testsrc=size=640x360:rate=12:duration=4","-i",str(T/"v.m4a"),"-pix_fmt","yuv420p","-shortest",str(T/"v.mp4")],check=True)
d=media.prepare(T/"v.mp4"); check("a video becomes a sheet of pictures",len(d["pictures"])==1 and d["deaf"])
media.get_ears(); end=time.time()+600
while media.ear["state"]=="run" and time.time()<end: time.sleep(1)
check("the hearing part is ready",media.hears())
if media.hears(): e=media.prepare(T/"v.m4a"); t=Path(e["text"]).read_text(encoding="utf-8"); print(repr(t)); check("the words of a recording","bread" in t.lower() and "call" in t.lower())
print("all ok" if not bad else "FAILED: "+", ".join(bad)); sys.exit(bool(bad))
