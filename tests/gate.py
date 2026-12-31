"""A step that needs a word of the user first: the desk stops before it, shows what was found, and goes on with the answer."""
import re
from pathlib import Path
src=(Path(__file__).parent/"plans.py").read_text("utf-8").split("import board as b_")[0].replace("8857","8873").replace("8697","8713")
src=re.sub(r"(?m)^SMALL=.*$",'SMALL=dict(title="Pick job",goal="Small",steps=[st("STEP-E look","Researcher",[]),dict(st("STEP-L write","Writer",[1]),ask_user="Which of these do you want?")])',src)
exec(compile(src,str(Path(__file__).parent/"plans.py"),"exec"))
import board as b_, plan as pl
C=lambda t:next(c for c in b_.B["cards"] if t in c["title"]); PL=lambda:b_.B["plans"][-1]
try:
    check("the engine starts",until(lambda:panel.serving and panel.up(),120)); setup.save(levels=dict(easy="custom|light",normal="custom|middle",hard="custom|strong"))
    with sync_playwright() as p:
        b=p.chromium.launch(); g=b.new_page(viewport=dict(width=1200,height=900)); errs=[]; g.on("pageerror",lambda x:errs.append(str(x))); g.goto(U); g.wait_for_timeout(2500)
        g.fill("#t","MAKE THE SMALL PLAN"); g.click("#go"); check("the desk stops before the step",until(lambda:len(b_.B["cards"])==2 and C("STEP-L")["state"]=="ask",70)); n=sum("STEP-L" in u and "(yours)" in u.split("STEP-L")[1][:20] for _,u in seen); check("and no AI has worked on it",n==0 and C("STEP-E")["state"]=="done")
        pl.act("/plan/stop",dict(id=PL()["id"])); check("stopping takes the question away",C("STEP-L")["state"]=="todo" and PL()["state"]=="stop"); pl.act("/plan/go",dict(id=PL()["id"])); check("going on brings it back",until(lambda:C("STEP-L")["state"]=="ask",10))
        g.wait_for_timeout(600); g.locator("#map .nd",has_text="STEP-L").click(); g.wait_for_timeout(300); d=g.locator("#man"); check("the question stands with what was found","Which of these" in d.inner_text() and "5 dollars for E" in d.inner_text()); g.screenshot(path=O/"gate.png")
        d.locator("textarea").fill("Only number TWO"); d.locator("button.go").click(); check("the answer lets it go on to the end",until(lambda:PL()["state"]=="done",70)); u=[u for _,u in seen if "Only number TWO" in u]; print("     now:",C("STEP-L")["state"],C("STEP-L").get("reply"),PL()["state"],g.locator("#err").inner_text()[:200]); check("the member reads the question and the answer",bool(u) and "Which of these" in u[0] and "Do STEP-L" in u[0])
        check("no page errors",not errs); print(errs or ""); b.close()
except Exception as x: print("FAIL",repr(x)[:600]); bad.append("crash")
print("failed: "+", ".join(bad) if bad else "all ok",flush=True); gateway.kill(panel.child); time.sleep(1); shutil.rmtree(T,ignore_errors=True); os._exit(bool(bad))
