"""A window that seems to hold passwords or keys is never shown to the AI or kept. No engine, no AI, no cost."""
import importlib.util, json, os, sys, tempfile, types
from pathlib import Path
R=Path(__file__).resolve().parent.parent; T=Path(tempfile.mkdtemp(prefix="crew-private-")); sys.modules["hermes_constants"]=types.SimpleNamespace(get_hermes_home=lambda:T); bad=[]
s=importlib.util.spec_from_file_location("meter",R/"plugins"/"kit-meter"/"__init__.py"); m=importlib.util.module_from_spec(s); sys.modules["meter"]=m; s.loader.exec_module(m)
def check(n,ok): print("ok  " if ok else "FAIL",n); ok or bad.append(n)
def cap(title,*tabs):
    f=T/f"computer_use_{os.urandom(4).hex()}.png"; f.write_bytes(b"x"); x=f"capture mode=som 1200x700 app=Notepad.exe window={title!r}\\n9 interactable element(s):\\n  (shareable screenshot saved to {f})\\n"+"\\n".join(f"  #{i} TabItem '{n}' @ (1, 2, 3, 4)" for i,n in enumerate(tabs))
    return f,dict(_multimodal=True,content=[dict(type="text",text=x),dict(type="image_url",image_url=dict(url="data:image/png;base64,AAAA"))],text_summary=x,meta=dict(screenshot_path=str(f)))
for n,a in(("a title with a key",("telegram api key.txt - Notepad",)),("a tab with settings",("list.txt - Notepad","list.txt","shop.env. unchanged")),("a tab named like a key",("notes","aB3dE5fG7hI9jK1lM3nO5pQ7rS9tU1")),("Chinese",("我的密码.txt - 记事本",)),("a password program",("KeePass",)),("a quote in the title",("Tom's passwords.txt - Notepad",))):
    f,r=cap(*a); o=m.hide("computer_use",r); check(n+" is hidden",isinstance(o,str) and "AAAA" not in o and a[0] not in o and not f.exists()); f,r=cap(*a); check("  also as text",bool(m.hide("computer_use",json.dumps(r))) and not f.exists())
for a in(("计算器",),("Report 2026.docx - Word",),("shopping list.txt - Notepad","shopping list.txt","Christmas"),("The history of keyboards - Chrome","Monkey island","Environment Canada")):
    f,r=cap(*a); check(a[0]+" is shown",m.hide("computer_use",r) is None and f.exists())
check("other tools are left alone",m.hide("read_file","window='password'") is None)
f,r=cap("telegram api key.txt - Notepad"); m.did(session_id="s",tool_name="computer_use",args={},result=r); log="".join(x.read_text(encoding="utf-8") for x in T.rglob("crew.jsonl")); check("the log does not have it either",log and "telegram" not in log and not list(T.rglob("shots/*")))
b=lambda **a:(m.doing(session_id="s",tool_name="computer_use",args=a) or {}).get("action"); check("the AI must name the program",b(action="capture")=="block" and b(action="capture",app="Notepad") is None and b(action="click",element=1) is None)
print("failed: "+", ".join(bad) if bad else "all ok"); sys.exit(bool(bad))
