"""Recordings are written down, also from paths with other letters. Uses the speech files of this desk if they are there, and a voice of Windows; nothing is downloaded, no AI, no cost."""
import os, subprocess, sys, tempfile, time
from pathlib import Path
R=Path(__file__).resolve().parent.parent; sys.path.insert(0,str(R)); import gateway, media
media.EARS=Path(os.environ.get("KIT_EARS") or Path(os.environ["LOCALAPPDATA"])/"BackroomCrew"/"home"/"ears"); bad=[]
if not media.hears(): print("skipped: the speech files are not installed"); sys.exit()
def check(n,ok,why=""): print("ok  " if ok else "FAIL",n,"" if ok else why,flush=True); ok or bad.append(n)
T=Path(tempfile.mkdtemp(prefix="crew-听-")); ff=lambda *a:subprocess.run([media.ffmpeg(),"-y","-v","error",*map(str,a)],check=True)
subprocess.run(["powershell","-NoProfile","-Command","Add-Type -AssemblyName System.Speech; $v=New-Object System.Speech.Synthesis.SpeechSynthesizer; $v.SelectVoiceByHints('Female',0,0,[Globalization.CultureInfo]'en-US'); $v.SetOutputToWaveFile('"+str(T/"say.wav")+"'); $v.Speak('The delivery will arrive on Monday. Please check that there are forty two boxes.'); $v.Dispose()"],check=True)
ff("-i",T/"say.wav",T/"会议 録音.mp3"); ff("-f","lavfi","-i","color=c=gray:s=320x240:r=5","-i",T/"say.wav","-shortest",T/"видео.mp4"); ff("-f","lavfi","-i","anoisesrc=a=0.002:d=8",T/"leise.mp3"); ff("-f","lavfi","-i","sine=f=330:d=8,volume=0.5",T/"ton.mp3")
for n in("会议 録音.mp3","видео.mp4"):
    t=time.time(); w,s=media.words(T/n,T); x=" ".join(a[2] for a in w).lower(); check(f"{n} is understood ({time.time()-t:.0f}s)","monday" in x and ("42" in x or "forty" in x) and not s,x)
for n in("leise.mp3","ton.mp3"): w,s=media.words(T/n,T); check(n+": nobody speaks",not w,str(w))
media.lang=lambda:"zh"; check("Chinese in the way the user writes it",media.script("會議開始")=="会议开始"); media.lang=lambda:"zh-TW"; check("  also in Taiwan",media.script("会议开始")=="會議開始")
print("failed: "+", ".join(bad) if bad else "all ok"); sys.exit(bool(bad))
