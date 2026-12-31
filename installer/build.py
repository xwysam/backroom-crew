"""Build dist/BackroomCrew-Setup.exe: one file with everything inside. Only the files listed below go in.
Needs Windows (its built-in C# compiler) and Pillow: pip install pillow"""
import hashlib, io, os, re, subprocess, sys, urllib.request, zipfile
from pathlib import Path
from PIL import Image, ImageDraw
I=Path(__file__).resolve().parent; R=I.parent; O=R/os.environ.get("BC_OUT","dist"); B=R/"build"; O.mkdir(exist_ok=True); B.mkdir(exist_ok=True); EXE=O/"BackroomCrew-Setup.exe"
FILES=[R/x for x in("panel.py","panel.html","setup.py","media.py","media.ps1","able.py","skillbox.py","skills.html","setup.html","gateway.py","chats.py","board.py","board.html","flow.js","stage.js","show.js","show.css","can.js","stage.css","three.js","widget.py","hands.py","need.py","need.js","times.py","links.py","vault.py","purse.py","creditask.py","film.py","update.py","voice.ps1","links.html","times.html","ring.py","mind.py","widgets.js","ai.py","plan.py","proof.py","better.py","better.html","move.py","move.html","post.py","posts.html","drive.py","drives.html","phone.py","qr.py","pair.html","ai.html","guide.html","app.css","app.js","art/icon.png","art/home.png","limits.py","agents/templates.json","LICENSE","THIRD-PARTY-NOTICES.md")]+sorted((R/"lang").glob("*.json"))+sorted((R/"lang"/"guide").glob("*.json"))+sorted((R/"art").glob("*.webp"))+sorted((R/"skills").glob("*/SKILL.md"))+[f for f in sorted((R/"plugins").rglob("*")) if f.is_file() and "__pycache__" not in f.parts]+[I/"install.ps1",I/"commit.txt",I/"LICENSE-hermes.txt"]
# Microsoft's window component, one pinned version, checked before use
N="1.0.4443.33"; K=B/"wv2.nupkg"; SUM="a570cb0767db31c525040c4f889aa32cedbd71ff92d5fc2e0e98b85f9530d44b"
if not K.exists(): urllib.request.urlretrieve(f"https://api.nuget.org/v3-flatcontainer/microsoft.web.webview2/{N}/microsoft.web.webview2.{N}.nupkg",K)
if hashlib.sha256(K.read_bytes()).hexdigest()!=SUM: raise SystemExit("wv2.nupkg is not the expected file")
with zipfile.ZipFile(K) as z: WV={"app/"+n:z.read(p) for n,p in {"Microsoft.Web.WebView2.Core.dll":"lib/net462/Microsoft.Web.WebView2.Core.dll","Microsoft.Web.WebView2.WinForms.dll":"lib/net462/Microsoft.Web.WebView2.WinForms.dll","x64/WebView2Loader.dll":"runtimes/win-x64/native/WebView2Loader.dll","arm64/WebView2Loader.dll":"runtimes/win-arm64/native/WebView2Loader.dll","LICENSE-WebView2.txt":"LICENSE.txt"}.items()}
for n in("Core","WinForms"): (B/f"Microsoft.Web.WebView2.{n}.dll").write_bytes(WV[f"app/Microsoft.Web.WebView2.{n}.dll"])
b=io.BytesIO(); V=re.search(r'^VERSION="([\d.]+)"',(R/"better.py").read_text(encoding="utf-8"),re.M)[1]
if f'AssemblyVersion("{V}.0")' not in (I/"BackroomCrew.cs").read_text(encoding="utf-8"): raise SystemExit("the version in better.py and in BackroomCrew.cs differ")
with zipfile.ZipFile(b,"w",zipfile.ZIP_DEFLATED) as z:
    for f in FILES: z.write(f,f.relative_to(R).as_posix())
    for n,x in WV.items(): z.writestr(n,x)
(B/"kit.zip").write_bytes(b.getvalue()); h=hashlib.sha256((I/"BackroomCrew.cs").read_bytes()+(I/"Desk.cs").read_bytes()+N.encode())
for f in FILES: h.update(f.read_bytes())
(B/"stamp.txt").write_text(h.hexdigest()[:16])
# icon: the lead, with round corners
m=Image.open(R/"art"/"home.png").convert("RGBA").resize((512,512),Image.LANCZOS); k=Image.new("L",(2048,2048)); ImageDraw.Draw(k).rounded_rectangle((0,0,2047,2047),440,fill=255); m.putalpha(k.resize((512,512),Image.LANCZOS))
m.save(B/"icon.ico",sizes=[(s,s) for s in(16,24,32,48,64,128,256)]); m.resize((256,256)).save(B/"icon.png")
a=Image.open(R/"art"/"lead.webp").convert("RGBA"); a.crop((0,a.height//2,a.width//2,a.height)).resize((424,424),Image.LANCZOS).save(B/"lead.png")
CSC=r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
r=subprocess.run([CSC,"/nologo","/codepage:65001","/target:winexe","/optimize",f"/out:{EXE}",f"/win32icon:{B/'icon.ico'}",f"/win32manifest:{I/'app.manifest'}",f"/resource:{B/'kit.zip'},kit",f"/resource:{B/'stamp.txt'},stamp",f"/resource:{B/'lead.png'},lead",*(f"/r:{B/('Microsoft.Web.WebView2.'+n+'.dll')}" for n in("Core","WinForms")),*("/r:"+x for x in("System.dll","System.Core.dll","System.Drawing.dll","System.Windows.Forms.dll","System.IO.Compression.dll","System.IO.Compression.FileSystem.dll","Microsoft.CSharp.dll","System.Web.Extensions.dll")),str(I/"BackroomCrew.cs"),str(I/"Desk.cs")],capture_output=True,text=True,errors="replace")
print(r.stdout)
if r.returncode: raise SystemExit("compile failed")
if os.environ.get("BC_SIGN_KEY"): subprocess.run([sys.executable,str(I/"release.py"),str(O)],check=True)
s=hashlib.sha256(EXE.read_bytes()).hexdigest(); (O/"SHA256SUMS.txt").write_text(f"{s}  {EXE.name}\n"); print(len(FILES),"files",EXE.stat().st_size//1024,"KB",s)
