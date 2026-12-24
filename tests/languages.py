"""Every language: same lines as English, and every page fits a computer and a phone. Uses example data; no AI is called."""
import json, os, re, sys
from pathlib import Path
R=Path(__file__).resolve().parent.parent; sys.argv=[sys.argv[0],"--import"]; bad=[]
D={f.stem:json.loads(f.read_text(encoding="utf-8")) for f in (R/"lang").glob("*.json")}; E=D["en"]; ph=lambda v:sorted(set(re.findall(r"\{\d\}",str(v))))
for l,d in D.items():
    for k in set(E)|set(d):
        if k not in d or k not in E or ph(d[k])!=ph(E[k]) or type(d[k])!=type(E[k]): bad.append((l,k))
sys.path.insert(0,str(R/"tests"))
import screenshots as S
O=R/"tests"/"out"; O.mkdir(exist_ok=True); U="http://127.0.0.1:8853/"
with S.sync_playwright() as p:
    b=p.chromium.launch(channel="chrome")
    for l in S.setup.langs():
        for w,h in((1100,800),(390,800)):
            c=S.fill(l); g=b.new_page(viewport={"width":w,"height":h}); g.on("pageerror",lambda e:bad.append((l,str(e)))); H=lambda n:(g.wait_for_timeout(500),g.evaluate("document.documentElement.scrollWidth")>w and bad.append((l,w,n,"too wide")),g.screenshot(path=O/f"{l}-{w}-{n}.png"))
            g.goto(f"{U}#{c}"); g.wait_for_timeout(900); H("desk"); g.click("#use"); H("usage"); g.keyboard.press("Escape")
            S.panel.S.update(state="idle",ask=None); g.goto(U+"setup"); g.wait_for_timeout(700); H("1"); g.click(".pick[aria-pressed=true]"); H("2"); g.click("#b>.pick:nth-child(2)"); H("3"); g.evaluate("show(5)"); H("5")
            if g.evaluate("document.documentElement.lang")!=S.setup.words(l)["_code"]: bad.append((l,"page language"))
            g.close()
    b.close()
S.close(); print(len(D),"languages,",len(E),"lines each;","all ok" if not bad else bad); sys.exit(bool(bad))
