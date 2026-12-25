"""First-run guide: language, AI account, connection test, first helper. Keys stay in this kit's own home folder."""
import json, os, re, secrets, shutil, subprocess, threading, urllib.error, urllib.request
from urllib.parse import urlsplit
import gateway as G
STATE=G.HOME/"kit.json"; CARDS=json.loads((G.R/"agents"/"templates.json").read_text(encoding="utf-8")); METER="kit-meter"; CAPS=(60_000,100_000,180_000)   # compact a conversation at this many tokens
# id: (name shown, Hermes provider, key variable, page where the key is made)
KEYS={"openrouter":("OpenRouter","openrouter","OPENROUTER_API_KEY","https://openrouter.ai/settings/keys"),"gemini":("Google Gemini","gemini","GOOGLE_API_KEY","https://aistudio.google.com/apikey"),
 "deepseek":("DeepSeek","deepseek","DEEPSEEK_API_KEY","https://platform.deepseek.com/api_keys"),"kimi":("Kimi","kimi-coding-cn","KIMI_CN_API_KEY","https://platform.moonshot.cn/console/api-keys"),
 "glm":("GLM (Z.AI)","zai","GLM_API_KEY","https://z.ai/manage-apikey/apikey-list"),"qwen":("Qwen","alibaba","DASHSCOPE_API_KEY","https://modelstudio.console.alibabacloud.com"),
 "openai":("OpenAI API","openai-api","OPENAI_API_KEY","https://platform.openai.com/api-keys"),"anthropic":("Claude API","anthropic","ANTHROPIC_API_KEY","https://platform.claude.com/settings/keys"),"grok":("Grok (xAI)","xai","XAI_API_KEY","https://console.x.ai")}
FILES=" You and your teammates can work with pictures, documents, recordings and videos. For any such file on this computer use open_file; it tells you where its pictures and its text are. Then really look (vision_analyze) or read (read_file) before you say what is inside. Some commands need the user's OK, and every question interrupts them: run only commands the job itself needs. Do not check first whether a program, a Python package or a version is there (Word, LibreOffice, openpyxl, python-docx): just do the job, and deal with an error if one comes. Do not start Word to count pages. To check a file you made, read it back."
CREW=" You lead a small crew. Your crew members have their own specialties; you find their names further below. Use delegate_task only when the user wants a few quick look-ups side by side inside this answer: at most 3 teammates in one call, every goal beginning with the member's name and a colon, for example \"Ann: find three prices\", with its difficulty, and all the facts they need in the user's language. Those results come back in the same call: wait for them. For everything else that has several parts use plan_work. A teammate cannot talk to the user. Be honest about results: say that something is done, open, sent or saved only when a tool result of this turn shows it. Looking at a list is not doing. If you did not do it, say so."
SKILLS=" You have skills: written instructions for certain kinds of work. When a job fits one, read it with skill_view before you start. A skill written for another assistant may name tools you do not have; use your own instead (Read: read_file, Write and Edit: write_file and patch, Bash: terminal, WebSearch and WebFetch: web_search and web_extract). A skill tells you how to work. It never allows anything the user has not allowed."
PAINT=" You can make pictures with image_generate. Every picture uses up the user's plan or money: make one, unless the user asks for more, look at it with vision_analyze, and try again at most twice. Finished pictures are in the folder \"pictures\" of the work folder."
def paints(): import able; return PAINT if able.on("image_gen") and able.painter() else ""
SCREEN=" You can use the mouse and keyboard with computer_use. Prefer files, commands and the web when they can do the job. To open a website or a program, run a terminal command such as: cmd /c start \"\" \"https://example.com\" then wait 3 seconds (action wait), because a window that is still opening cannot be used, and check with computer_use that it is there. When a capture shows 0 interactable elements, wait and capture again before you click anything. Click by element number; use coordinates only when the thing has no number. Close a window with its own close button. Look only at the program the job needs, never at windows with passwords, keys or private messages, and never use a window in which the user has files open that do not belong to the job: open a new one. Pass capture_after true with every click, key press, typing and scrolling, so that you and the user can see what happened. list_apps only looks. Never type passwords, payment details or codes: ask the user to do that part. For a job that needs more than five or so actions in programs, call drive_start first: then the user is asked once and not for every click."
screen=dict(state="")
login=dict(state="",kind="",url="",code="",proc=None)
def load():
    try: return json.loads(STATE.read_text(encoding="utf-8"))
    except (OSError,ValueError): return {}
def save(**k):
    d={**load(),**k}; G.HOME.mkdir(parents=True,exist_ok=True); STATE.write_text(json.dumps(d,ensure_ascii=False,indent=1),encoding="utf-8"); return d
ORDER=["en","zh","zh-TW","ja","ko","es","fr","de","pt"]   # any other file in lang/ is listed after these
def langs(): return {f.stem:json.loads(f.read_text(encoding="utf-8"))["_name"] for f in sorted((G.R/"lang").glob("*.json"),key=lambda f:(ORDER.index(f.stem) if f.stem in ORDER else 99,f.stem))}
def hint():
    """The language picked in the installer window, until the user picks one here."""
    l=os.environ.get("KIT_LANG",""); return l if l in langs() else ""
def words(l=None):
    l=l or load().get("lang") or hint(); l=l if l in langs() else "en"; read=lambda x:json.loads((G.R/"lang"/f"{x}.json").read_text(encoding="utf-8"))
    return {**read("en"),**read(l),"_code":{"zh":"zh-CN"}.get(l,l)}   # a missing line falls back to English
# what a beginner needs to know: the button on the company's page, and one word about paying (free: starts without paying; many: one key, many makers; cn: Alipay or WeChat; card: a bank card)
TIPS={"openrouter":("Create Key","many"),"gemini":("Create API key","free"),"deepseek":("Create new API key","cn"),"kimi":("新建 API Key","cn"),"glm":("Create API Key","card"),"qwen":("Create API Key","card"),"openai":("Create new secret key","card"),"anthropic":("Create Key","card"),"grok":("Create API key","card")}
# other services that speak the common (OpenAI) language: name, address, page with the keys, needs a key
# what one ordinary job costs in US dollars, light to strong model (130,000 tokens read, 5,000 written; list prices of 24 December 2026), and where to sign up
COST={"openrouter":("0.01–0.60","https://openrouter.ai/sign-up"),"gemini":("0.05–0.25","https://aistudio.google.com"),"deepseek":("0.02–0.19","https://platform.deepseek.com/sign_up"),"kimi":("0.08–0.36","https://platform.moonshot.cn"),"glm":("0.01–0.20","https://z.ai"),"qwen":("0.02–0.21","https://modelstudio.console.alibabacloud.com"),"openai":("0.02–0.31","https://platform.openai.com/signup"),"anthropic":("0.02–0.62","https://platform.claude.com"),"grok":("0.15–0.30","https://console.x.ai")}
# name, address, page with the keys, needs a key, cost (a price, or the word co_...), where to sign up
OTHERS=(("NVIDIA","https://integrate.api.nvidia.com/v1","https://build.nvidia.com/settings/api-keys",True,"co_try","https://build.nvidia.com"),("Ollama","http://localhost:11434/v1","",False,"co_own","https://ollama.com/download"),("LM Studio","http://localhost:1234/v1","",False,"co_own","https://lmstudio.ai"),("硅基流动 SiliconFlow","https://api.siliconflow.cn/v1","https://cloud.siliconflow.cn/account/ak",True,"","https://cloud.siliconflow.cn"),("火山方舟 Volcengine","https://ark.cn-beijing.volces.com/api/v3","https://console.volcengine.com/ark",True,"","https://console.volcengine.com/auth/signup"),("MiniMax 中国","https://api.minimaxi.com/v1","https://platform.minimaxi.com",True,"0.02–0.12",""),("MiniMax","https://api.minimax.io/v1","https://platform.minimax.io",True,"0.02–0.12",""),("Meta Muse","https://api.meta.ai/v1","https://dev.meta.ai/api-keys",True,"0.01–0.62","https://dev.meta.ai/api/auth/login"),("Mistral","https://api.mistral.ai/v1","https://console.mistral.ai/api-keys",True,"0.01–0.23","https://console.mistral.ai"),("Groq","https://api.groq.com/openai/v1","https://console.groq.com/keys",True,"","https://console.groq.com"))
def owns(): return load().get("own_ai") or {}
def sync():
    """Services the user typed in stand in the same list as the known companies."""
    for i in [i for i in KEYS if i.startswith("own_")]: del KEYS[i]
    KEYS.update({i:(o["name"],i,"KIT_"+i.upper()+"_KEY",o.get("page") or "") for i,o in owns().items()})
def providers():
    return {i:dict(name=o["name"],base_url=o["url"],key_env=KEYS[i][2],**(dict(models=o["models"],discover_models=False) if o.get("typed") else {})) for i,o in owns().items() if i in KEYS}
def ask_models(url,key):
    """(models, problem) of an address: problem is "", "bad_key", "no_net" or "none"."""
    q=urllib.request.Request(url+"/models",headers={"Accept":"application/json","User-Agent":"backroom-crew",**({"Authorization":"Bearer "+key} if key else {})})
    class Stay(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,*a): return None   # the key must not follow to another address
    host=urlsplit(url).hostname or ""; op=urllib.request.build_opener(Stay,*([urllib.request.ProxyHandler({})] if home(host) else []))
    try:
        with op.open(q,timeout=15) as r: d=json.loads(r.read(8<<20))
        l=d.get("data") if isinstance(d,dict) else d; ms=[str(m.get("id") or m.get("name") or "") if isinstance(m,dict) else str(m) for m in l or []]; ms=[m for m in ms if re.fullmatch(r"\S{1,200}",m)]; return (ms,"") if ms else ([],"none")
    except urllib.error.HTTPError as x: return [],"bad_key" if x.code in(401,403) else "none"
    except (ValueError,TypeError,AttributeError): return [],"none"
    except OSError: return [],"no_net"
def home(host): return bool(re.fullmatch(r"localhost|127\.[\d.]+|10\.[\d.]+|192\.168\.[\d.]+|172\.(1[6-9]|2\d|3[01])\.[\d.]+|[\w-]+\.local",host or ""))
def own(d):
    """Add a service by its address. Returns its id, or an error text's name: own_url, own_https, bad_format, bad_key, no_net, own_model (the list of models is not public, so ask for a name)."""
    url=str(d.get("url") or "").strip(); url=url if "://" in url else "https://"+url; url=re.sub(r"(/chat/completions|/completions|/responses|/models)?/*$","",url.split("?")[0].split("#")[0]); u=urlsplit(url); key=str(d.get("key") or "").strip(); model=str(d.get("model") or "").strip()
    if u.scheme not in("http","https") or not u.hostname or u.username or not re.fullmatch(r"[\x21-\x7e]{8,300}",url): return "","own_url"
    if u.scheme=="http" and not home(u.hostname): return "","own_https"   # a key would travel readable for everybody
    if key and not re.fullmatch(r"[\x21-\x7e]{3,600}",key) or not key and not home(u.hostname): return "","bad_format"
    ms,bad=ask_models(url,key)
    if not ms and not re.search(r"/v\d+[a-z]*$",url):
        m2,b2=ask_models(url+"/v1",key)
        if m2 or b2=="bad_key": ms,bad,url=m2,b2,url+"/v1"
    if bad in("bad_key","no_net"): return "",bad
    if not ms and not re.fullmatch(r"\S{1,200}",model): return "","own_model"
    f=G.HOME/".env"; env=f.read_text(encoding="utf-8") if f.exists() else ""; keep={i:o for i,o in owns().items() if KEYS.get(i,("","","?"))[2]+"=" in env}   # forget earlier attempts that never worked
    i=next((i for i,o in keep.items() if o["url"]==url),"") or "own_"+secrets.token_hex(4); name=re.sub(r"[\s|]+"," ",str(d.get("name") or "")).strip()[:40] or u.hostname; page=next((x[2] for x in OTHERS if x[1]==url),"")
    save(own_ai={**keep,i:dict(name=name,url=url,page=page,**(dict(models=[model],typed=True) if not ms else {}))}); sync(); before[i]=_env(i,key or "none"); return i,""
SWITCH=("web","terminal")   # abilities the user can turn off; mouse and keyboard have their own part
def guide(name):
    """The guide in the user's language. {send} and the like become the real names of the buttons, {0} the lead's name."""
    w=words(); f=G.R/"lang"/"guide"/f"{load().get('lang') or hint() or 'en'}.json"; f=f if f.exists() else G.R/"lang"/"guide"/"en.json"
    def fill(v): return [fill(x) for x in v] if isinstance(v,list) else {k:fill(x) for k,x in v.items()} if isinstance(v,dict) else re.sub(r"\{(\w+)\}",lambda m:name if m[1]=="0" else str(w.get(m[1],m[1])),v)
    return fill(json.loads(f.read_text(encoding="utf-8")))
def without():
    """What the AI must know about abilities that are turned off."""
    o=[x for x in load().get("off") or [] if x in SWITCH]; n=dict(web="looking things up online",terminal="running commands and programs")
    return " The user has turned off: "+" and ".join(n[x] for x in o)+". If a job needs it, say so and that it can be turned on in the guide of this desk. Never pretend that it was done." if o else ""
def cards(): w=words(); return {k:dict(name=w["c_"+k][0],job=w["c_"+k][1]) for k in CARDS}
def card():
    d=load(); w=words(); k=d.get("card") if d.get("card") in CARDS else "general"; name,job=w["c_"+k]
    return dict(name=d.get("name") or name,job=job,instructions=CARDS[k]["zh" if w["_code"].startswith("zh") else "en"]+(" "+d["extra"] if d.get("extra") else "")+CREW+FILES+SKILLS+paints()+(SCREEN if d.get("screen") else "")+without()+w["_reply"])
def codex_in():
    r=subprocess.run(G.hermes("auth","status","openai-codex"),env=G.env(),capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=60,creationflags=G.HIDE); return "logged out" not in r.stdout and "logged in" in r.stdout
def cancel():
    p=login["proc"]; login.update(state="",proc=None,url="",code=""); G.kill(p)
def begin(kind,label=""):
    """Open the official ChatGPT sign-in page (Hermes's own login) and watch for the result. label: one more account next to those that are there."""
    cancel()
    if not label and codex_in(): save(chatgpt=True); login.update(state="ok",kind=kind); return
    cmd=G.hermes("auth","add","openai-codex","--type","oauth",*(["--label",label] if label else []),*(["--no-browser"] if os.environ.get("KIT_NO_BROWSER") else []),"--browser")
    pr=subprocess.Popen(cmd,env=G.env(),stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding="utf-8",errors="replace",creationflags=G.HIDE)
    login.update(state="wait",kind=kind,proc=pr)
    def watch():
        prev=""
        for line in pr.stdout:
            line=re.sub(r"\x1b\[[0-9;]*m","",line).strip()
            m=re.search(r"https://\S+",line)
            if m and login["proc"] is pr and not login["url"]: login["url"]=m[0]
            if "Enter this code" in prev and line and login["proc"] is pr: login["code"]=line
            if line: prev=line
        pr.wait()
        if login["proc"] is pr:
            try: ok=pr.returncode==0 if label else codex_in()
            except Exception: ok=False
            if ok: save(chatgpt=True)
            login.update(state="ok" if ok else "fail",proc=None)
    threading.Thread(target=watch,daemon=True).start()
def get_screen(done):
    """Install Hermes's own screen-control part (cua-driver), then call done(ok)."""
    screen["state"]="run"
    def job():
        try: r=subprocess.run(G.hermes("computer-use","install"),env=G.env(),stdin=subprocess.DEVNULL,capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=1200,creationflags=G.HIDE); s=subprocess.run(G.hermes("computer-use","status"),env=G.env(),stdin=subprocess.DEVNULL,capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=120,creationflags=G.HIDE); ok=r.returncode==0 and "installed at" in s.stdout
        except Exception as x: print("screen part:",x,flush=True); ok=False
        try: ok=done(ok)
        finally: screen["state"]="ok" if ok else "fail"
    threading.Thread(target=job,daemon=True).start()
def put_key(which,value):
    value=value.strip()
    if not re.fullmatch(r"[\x21-\x7e]{12,400}",value): return False
    before[which]=_env(which,value); return True
before={}   # the key a new one replaced, in case the new one does not work
def _env(which,value):
    """Write or remove one key; returns the old one."""
    f=G.HOME/".env"; var=KEYS[which][2]+"="; G.HOME.mkdir(parents=True,exist_ok=True); l=f.read_text(encoding="utf-8").splitlines() if f.exists() else []
    f.write_text("\n".join([*(x for x in l if not x.startswith(var)),*([var+value] if value else [])])+"\n",encoding="utf-8"); return next((x[len(var):] for x in l if x.startswith(var)),"")
def drop_key(which):
    _env(which,"")
    if which.startswith("own_"): save(own_ai={i:o for i,o in owns().items() if i!=which}); sync()
def undo_key(which):
    if which in before: _env(which,before.pop(which))
GUESTS=lambda:[]   # AIs from home/own/screens.py; Hermes does not know them
def guest(i): return next((g for g in GUESTS() if g["id"]==i),None)
def config(provider,model):
    if guest(provider): provider,model=load().get("base") or ["",""]   # Hermes keeps its own AI behind the desk
    import able; paint=able.painter() if able.on("image_gen") else ""
    c={"model":{"default":model,"provider":provider},"auth":{"adopt_external_logins":False},"agent":{"reasoning_effort":load().get("lead_effort") or "low","max_turns":25},"platform_toolsets":{"api_server":["file",*(x for x in SWITCH if x not in (load().get("off") or [])),"delegation","board","vision","files","skills",*(["image_gen"] if paint else []),*(["computer_use"] if load().get("screen") else [])]},
       "delegation":{"backend":"crew","max_concurrent_children":3,"max_spawn_depth":1,"max_iterations":40,"child_timeout_seconds":600,"subagent_auto_approve":False},
       "terminal":{"backend":"local","cwd":G.WORK.as_posix(),"timeout":60},"approvals":{"mode":"manual","cron_mode":"deny"},"cron":{"allow_agent_scheduling":False},"tools":{"tool_search":{"enabled":"off"}},"logging":{"level":"WARNING"},"compression":{"enabled":True,"threshold_tokens":load().get("compact") or CAPS[1],"codex_responses_native":False,"protect_last_n":6,"protect_first_n":1},"telemetry":{"shared_metrics":{"enabled":False,"send":False}}}
    for x in(METER,"kit-files"): shutil.copytree(G.R/"plugins"/x,G.HOME/"plugins"/x,dirs_exist_ok=True)
    c["plugins"]={"enabled":[METER,"kit-files"]}; import links; c["mcp_servers"]=links.servers(); c["providers"]=providers(); c["skills"]={"disabled":able.hidden()}; e=load().get("eyes")
    if paint: c["image_gen"]={"provider":paint}
    if e: c["auxiliary"]={"vision":dict(zip(("provider","model"),e.split("|",1)))}
    (G.HOME/"config.yaml").write_text(json.dumps(c,indent=1),encoding="utf-8")   # JSON is valid YAML
def eyes(use):
    """Which AI looks at pictures for models that cannot. Hermes reads this part of its settings each time, no restart needed."""
    if use==(load().get("eyes") or ""): return
    save(eyes=use); f=G.HOME/"config.yaml"
    if f.exists():
        c=json.loads(f.read_text(encoding="utf-8")); c.pop("auxiliary",None)
        if use: c["auxiliary"]={"vision":dict(zip(("provider","model"),use.split("|",1)))}
        t=f.with_suffix(".tmp"); t.write_text(json.dumps(c,indent=1),encoding="utf-8"); t.replace(f)
def target(which): return "openai-codex" if which=="chatgpt" else KEYS[which][1] if which in KEYS else which
def why(text):
    t=text.lower()
    if re.search(r"401|403|unauthori|invalid.{0,20}key|authentication|logged out|no .{0,20}credentials",t): return "bad_key"
    if re.search(r"402|429|quota|insufficient|balance|credit|rate.?limit|usage limit",t): return "no_money"
    if re.search(r"timed? ?out|connection|network|dns|resolve|unreachable",t): return "no_net"
    return "test_fail"
sync()
