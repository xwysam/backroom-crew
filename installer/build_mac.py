"""Build dist/BackroomCrew.dmg on a Mac: one app for Apple chips and Intel, macOS 12 or newer. Needs Xcode's command line tools, cmake, and Pillow.
The app is signed for this build only, not by Apple: the first start needs one click in System Settings, Privacy & Security."""
import hashlib, os, plistlib, re, shutil, subprocess, sys
from pathlib import Path
from PIL import Image
from files import ALL, R
I=R/"installer"; M=I/"mac"; O=R/"dist"; B=R/"build"/"mac"; A=B/"Backroom Crew.app"; C=A/"Contents"; K=C/"Resources"/"kit"
def sh(*a,**k): print("+",*[str(x) for x in a][:6],flush=True); subprocess.run([str(x) for x in a],check=True,**k)
shutil.rmtree(B,ignore_errors=True); O.mkdir(exist_ok=True); [p.mkdir(parents=True) for p in(C/"MacOS",C/"Helpers",K)]
V=re.search(r'"(\d+\.\d+\.\d+)"',(R/"better.py").read_text(encoding="utf-8"))[1]
FILES=[(f,f.relative_to(R).as_posix()) for f in ALL+[R/"media.js",R/"lang"/"mac"/"words.json"]]+[(M/"install.sh","installer/install.sh")]; h=hashlib.sha256((M/"main.swift").read_bytes())
for f,n in FILES: (K/n).parent.mkdir(parents=True,exist_ok=True); shutil.copyfile(f,K/n); h.update(n.encode()+f.read_bytes())
(K/"stamp.txt").write_text(h.hexdigest()[:16]); a=Image.open(R/"art"/"lead.webp").convert("RGBA"); a.crop((0,a.height//2,a.width//2,a.height)).resize((424,424),Image.LANCZOS).save(K/"lead.png")
# the icon, with the margin a Mac expects
S=B/"icon.iconset"; S.mkdir(); i=Image.open(R/"art"/"icon.png").convert("RGBA"); big=Image.new("RGBA",(1024,1024)); big.alpha_composite(i.resize((824,824),Image.LANCZOS),(100,100))
for n in(16,32,128,256,512): big.resize((n,n),Image.LANCZOS).save(S/f"icon_{n}x{n}.png"); big.resize((2*n,2*n),Image.LANCZOS).save(S/f"icon_{n}x{n}@2x.png")
sh("iconutil","-c","icns","-o",C/"Resources"/"icon.icns",S)
for t in("arm64","x86_64"): sh("swiftc","-O","-swift-version","5","-target",f"{t}-apple-macos12.0","-o",B/f"app-{t}",M/"main.swift")
sh("lipo","-create","-output",C/"MacOS"/"BackroomCrew",B/"app-arm64",B/"app-x86_64")
# whisper.cpp writes down what is said in a recording. It is part of the app because its makers offer no ready program for Macs.
T="b5130"; W=R/"build"/"whisper.cpp"
if not W.exists(): sh("git","clone","-q","--depth","1","--branch",T,"https://github.com/ggml-org/whisper.cpp",W)
for t in("arm64","x86_64"): sh("cmake","-S",W,"-B",B/f"w-{t}",f"-DCMAKE_OSX_ARCHITECTURES={t}","-DCMAKE_OSX_DEPLOYMENT_TARGET=12.0","-DCMAKE_BUILD_TYPE=Release","-DBUILD_SHARED_LIBS=OFF","-DGGML_NATIVE=OFF","-DGGML_METAL=OFF","-DGGML_OPENMP=OFF","-DWHISPER_BUILD_TESTS=OFF","-DWHISPER_SDL2=OFF",*([f"-DCMAKE_SYSTEM_NAME=Darwin",f"-DCMAKE_SYSTEM_PROCESSOR={t}"]),stdout=subprocess.DEVNULL); sh("cmake","--build",B/f"w-{t}","-j",os.cpu_count(),"--target","whisper-cli",stdout=subprocess.DEVNULL)
sh("lipo","-create","-output",C/"Helpers"/"whisper-cli",*(B/f"w-{t}"/"bin"/"whisper-cli" for t in("arm64","x86_64"))); shutil.copyfile(W/"LICENSE",C/"Resources"/"LICENSE-whisper.cpp.txt")
(C/"Info.plist").write_bytes(plistlib.dumps(dict(CFBundleIdentifier="io.github.xwysam.backroomcrew",CFBundleName="Backroom Crew",CFBundleDisplayName="Backroom Crew",CFBundleExecutable="BackroomCrew",CFBundleIconFile="icon",CFBundlePackageType="APPL",CFBundleShortVersionString=V,CFBundleVersion=V,LSMinimumSystemVersion="12.0",NSHighResolutionCapable=True,LSApplicationCategoryType="public.app-category.productivity",
 NSMicrophoneUsageDescription="So you can talk to your crew instead of typing.",NSAppleEventsUsageDescription="Only when you let your crew work in another program.",CFBundleDevelopmentRegion="en",CFBundleLocalizations=["en","zh-Hans","zh-Hant","ja","ko","es","fr","de","pt"],NSAppTransportSecurity=dict(NSAllowsLocalNetworking=True))))
sh("codesign","--force","-s","-",C/"Helpers"/"whisper-cli"); sh("codesign","--force","--deep","-s","-",A); sh("codesign","--verify","--strict",A)
D=B/"dmg"; D.mkdir(); sh("ditto",A,D/A.name); os.symlink("/Applications",D/"Applications"); E=O/"BackroomCrew.dmg"; E.unlink(missing_ok=True)
sh("hdiutil","create","-quiet","-volname","Backroom Crew","-srcfolder",D,"-format","UDZO",E); s=hashlib.sha256(E.read_bytes()).hexdigest(); (O/"SHA256SUMS-mac.txt").write_text(f"{s}  {E.name}\n"); print(V,len(FILES),"files",E.stat().st_size//1024,"KB",s)
