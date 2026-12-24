"""Build dist/BackroomCrew-Setup.exe: one file with everything inside. Only the files listed below go in.
Needs Windows (its built-in C# compiler) and Pillow: pip install pillow"""
import hashlib, io, subprocess, zipfile
from pathlib import Path
from PIL import Image, ImageDraw
I=Path(__file__).resolve().parent; R=I.parent; O=R/"dist"; B=R/"build"; O.mkdir(exist_ok=True); B.mkdir(exist_ok=True); EXE=O/"BackroomCrew-Setup.exe"
FILES=[R/x for x in("panel.py","panel.html","setup.py","setup.html","gateway.py","chats.py","agents/templates.json","LICENSE","THIRD-PARTY-NOTICES.md")]+sorted((R/"lang").glob("*.json"))+[f for f in sorted((R/"plugins").rglob("*")) if f.is_file() and "__pycache__" not in f.parts]+[I/"install.ps1",I/"commit.txt",I/"LICENSE-hermes.txt"]
b=io.BytesIO()
with zipfile.ZipFile(b,"w",zipfile.ZIP_DEFLATED) as z:
    for f in FILES: z.write(f,f.relative_to(R).as_posix())
(B/"kit.zip").write_bytes(b.getvalue()); h=hashlib.sha256((I/"BackroomCrew.cs").read_bytes())
for f in FILES: h.update(f.read_bytes())
(B/"stamp.txt").write_text(h.hexdigest()[:16])
# icon: a shopkeeper's abacus
m=Image.new("RGBA",(512,512)); d=ImageDraw.Draw(m); d.rounded_rectangle((16,16,496,496),110,fill="#17323a"); d.rounded_rectangle((92,112,420,400),30,outline="#fff",width=26)
for x,up in((172,0),(256,1),(340,0)):
    d.line((x,120,x,392),fill="#fff",width=12)
    for y in((160,300,352) if up else (190,248,352)): d.rounded_rectangle((x-36,y-21,x+36,y+21),21,fill="#ffd23f")
m.save(B/"icon.ico",sizes=[(s,s) for s in(16,24,32,48,64,128,256)]); m.resize((256,256)).save(B/"icon.png")
CSC=r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
r=subprocess.run([CSC,"/nologo","/codepage:65001","/target:winexe","/optimize",f"/out:{EXE}",f"/win32icon:{B/'icon.ico'}",f"/win32manifest:{I/'app.manifest'}",f"/resource:{B/'kit.zip'},kit",f"/resource:{B/'stamp.txt'},stamp",*("/r:"+x for x in("System.dll","System.Core.dll","System.Drawing.dll","System.Windows.Forms.dll","System.IO.Compression.dll","System.IO.Compression.FileSystem.dll","Microsoft.CSharp.dll","System.Web.Extensions.dll")),str(I/"BackroomCrew.cs")],capture_output=True,text=True,errors="replace")
print(r.stdout)
if r.returncode: raise SystemExit("compile failed")
s=hashlib.sha256(EXE.read_bytes()).hexdigest(); (O/"SHA256SUMS.txt").write_text(f"{s}  {EXE.name}\n"); print(len(FILES),"files",EXE.stat().st_size//1024,"KB",s)
