"""Go through the first-run guide like a new user, in a temporary folder. Uses no real account and costs nothing.
Set HERMES_PY to test with a particular engine. Screenshots go to tests/out."""
import os, shutil, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright
R=Path(__file__).resolve().parent.parent; O=R/"tests"/"out"; O.mkdir(exist_ok=True); T=Path(tempfile.mkdtemp(prefix="crew-new-")); U="http://127.0.0.1:8851/"; FAKE="sk-or-v1-"+"0"*64; bad=[]
def check(n,ok): print("ok  " if ok else "FAIL",n,flush=True); ok or bad.append(n)
p0=subprocess.Popen([sys.executable,"-X","utf8",str(R/"panel.py")],env=dict(os.environ,KIT_HOME=str(T/"home"),KIT_WORK=str(T/"work"),KIT_PORT="8851",KIT_API_PORT="8692",KIT_NO_BROWSER="1"),stdout=open(O/"panel.txt","w",encoding="utf-8"),stderr=subprocess.STDOUT)
try:
    for _ in range(30):
        try: urllib.request.urlopen(U,timeout=2); break
        except Exception: time.sleep(1)
    with sync_playwright() as p:
        b=p.chromium.launch(channel="chrome"); g=b.new_context(viewport={"width":1100,"height":860},locale="en-US").new_page(); errs=[]; g.on("pageerror",lambda e:errs.append(str(e))); g.goto(U); g.wait_for_timeout(900); H=lambda:g.inner_text("#h")
        def until(f,t):
            e=time.time()+t
            while time.time()<e:
                if f(): return True
                g.wait_for_timeout(250)
            return False
        check("starts in the browser's language",g.locator(".pick[aria-pressed=true]").inner_text()=="English"); g.click(".pick:has-text('English')"); check("English, then AI choice",until(lambda:"Which AI" in H(),8)); g.screenshot(path=O/"ai-en.png")
        check("two AI choices, no Claude plan sign-in",g.locator("#b>.pick").count()==2 and "Claude plan" not in g.inner_text("#b"))
        g.click(".pick:has-text('ChatGPT')"); check("ChatGPT opens OpenAI's own page",until(lambda:g.locator("#b a").count()>0,90) and "openai.com" in (g.locator("#b a").first.get_attribute("href") or "")); g.click("#back"); g.wait_for_timeout(1200)
        r=g.evaluate("fetch('/setup/login',{method:'POST',headers:{'X-Kit':'1'},body:JSON.stringify({kind:'claude'})}).then(r=>r.status)"); check("Claude plan sign-in is refused by the server too",r==400)
        g.click(".pick:has-text('Another AI')"); g.wait_for_timeout(500); check("Claude is offered with an API key",g.locator(".pick:has-text('Claude API')").count()==1); g.fill("#k","abc"); g.click("#next"); g.wait_for_timeout(500); check("a short key is refused",g.locator("#err:visible").count()==1)
        g.fill("#k",FAKE); g.click("#next"); check("a wrong key gives a clear message",until(lambda:"Not connected" in H(),240)); print("    ",g.inner_text("#b")[:160].replace("\n"," ")); g.screenshot(path=O/"wrong-key.png")
        for _ in range(3): g.click("#back"); g.wait_for_timeout(500)
        g.click(".pick:has-text('简体中文')"); check("Chinese",until(lambda:"哪" in H(),8)); g.screenshot(path=O/"ai-zh.png")
        g.set_viewport_size({"width":390,"height":800}); g.wait_for_timeout(400); check("fits a phone-size window",g.evaluate("document.documentElement.scrollWidth")<=390); check("no page errors",not errs); b.close()
finally:
    subprocess.run(["taskkill","/T","/F","/PID",str(p0.pid)],capture_output=True); time.sleep(2)
    leak=[str(f) for f in T.rglob("*") if f.is_file() and f.name!=".env" and f.stat().st_size<9e6 and FAKE.encode() in f.read_bytes()]; check("the key is only in .env",not leak); shutil.rmtree(T,ignore_errors=True)
sys.exit(bool(bad))
