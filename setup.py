"""First-run guide: language, AI account, connection test, first helper. Keys stay in this kit's own home folder."""
import json, os, re, shutil, subprocess, threading
import gateway as G
STATE=G.HOME/"kit.json"; CARDS=json.loads((G.R/"agents"/"templates.json").read_text(encoding="utf-8")); METER="kit-meter"; CAPS=(60_000,100_000,180_000)   # compact a conversation at this many tokens
# id: (name shown, Hermes provider, key variable, page where the key is made)
KEYS={"openrouter":("OpenRouter","openrouter","OPENROUTER_API_KEY","https://openrouter.ai/settings/keys"),"gemini":("Google Gemini","gemini","GOOGLE_API_KEY","https://aistudio.google.com/apikey"),
 "deepseek":("DeepSeek","deepseek","DEEPSEEK_API_KEY","https://platform.deepseek.com/api_keys"),"kimi":("Kimi","kimi-coding-cn","KIMI_CN_API_KEY","https://platform.moonshot.cn/console/api-keys"),
 "glm":("GLM (Z.AI)","zai","GLM_API_KEY","https://z.ai/manage-apikey/apikey-list"),"qwen":("Qwen","alibaba","DASHSCOPE_API_KEY","https://modelstudio.console.alibabacloud.com"),
 "openai":("OpenAI API","openai-api","OPENAI_API_KEY","https://platform.openai.com/api-keys"),"anthropic":("Claude API","anthropic","ANTHROPIC_API_KEY","https://platform.claude.com/settings/keys"),"grok":("Grok (xAI)","xai","XAI_API_KEY","https://console.x.ai")}
CREW=" You lead a small crew. When a task has two or more parts that can be done separately, hand them out in one delegate_task call, at most 3 teammates at a time. Give each teammate a short goal in the user's language and all the facts it needs. Then check what comes back and put it together yourself. Do small tasks yourself, because teammates use extra tokens. The results come back in the same delegate_task call: wait for them and never end your turn early. A teammate cannot talk to the user."
SCREEN=" You can use the mouse and keyboard with computer_use. Prefer files, commands and the web when they can do the job. Never type passwords, payment details or codes: ask the user to do that part."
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
def cards(): w=words(); return {k:dict(name=w["c_"+k][0],job=w["c_"+k][1]) for k in CARDS}
def card():
    d=load(); w=words(); k=d.get("card") if d.get("card") in CARDS else "general"; name,job=w["c_"+k]
    return dict(name=d.get("name") or name,job=job,instructions=CARDS[k]["zh" if w["_code"].startswith("zh") else "en"]+(" "+d["extra"] if d.get("extra") else "")+CREW+(SCREEN if d.get("screen") else "")+w["_reply"])
def codex_in():
    r=subprocess.run(G.hermes("auth","status","openai-codex"),env=G.env(),capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=60,creationflags=G.HIDE); return "logged out" not in r.stdout and "logged in" in r.stdout
def cancel():
    p=login["proc"]; login.update(state="",proc=None,url="",code=""); G.kill(p)
def begin(kind):
    """Open the official ChatGPT sign-in page (Hermes's own login) and watch for the result."""
    cancel()
    if codex_in(): login.update(state="ok",kind=kind); return
    cmd=G.hermes("auth","add","openai-codex","--type","oauth",*(["--no-browser"] if os.environ.get("KIT_NO_BROWSER") else []),"--browser")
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
            try: ok=codex_in()
            except Exception: ok=False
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
    f=G.HOME/".env"; var=KEYS[which][2]; G.HOME.mkdir(parents=True,exist_ok=True)
    old=[l for l in f.read_text(encoding="utf-8").splitlines() if not l.startswith(var+"=")] if f.exists() else []
    f.write_text("\n".join([*old,f"{var}={value}"])+"\n",encoding="utf-8"); return True
def config(provider,model):
    c={"model":{"default":model,"provider":provider},"auth":{"adopt_external_logins":False},"agent":{"reasoning_effort":"low","max_turns":25},"platform_toolsets":{"api_server":["file","web","terminal","delegation",*(["computer_use"] if load().get("screen") else [])]},
       "delegation":{"max_concurrent_children":3,"max_spawn_depth":1,"max_iterations":40,"child_timeout_seconds":600,"subagent_auto_approve":False},
       "terminal":{"backend":"local","cwd":G.WORK.as_posix(),"timeout":60},"approvals":{"mode":"manual","cron_mode":"deny"},"cron":{"allow_agent_scheduling":False},"logging":{"level":"WARNING"},"compression":{"enabled":True,"threshold_tokens":load().get("compact") or CAPS[1],"codex_responses_native":False,"protect_last_n":6,"protect_first_n":1},"telemetry":{"shared_metrics":{"enabled":False,"send":False}}}
    shutil.copytree(G.R/"plugins"/METER,G.HOME/"plugins"/METER,dirs_exist_ok=True); c["plugins"]={"enabled":[METER]}
    (G.HOME/"config.yaml").write_text(json.dumps(c,indent=1),encoding="utf-8")   # JSON is valid YAML
def target(which): return "openai-codex" if which=="chatgpt" else KEYS[which][1]
def why(text):
    t=text.lower()
    if re.search(r"401|403|unauthori|invalid.{0,20}key|authentication|logged out|no .{0,20}credentials",t): return "bad_key"
    if re.search(r"402|429|quota|insufficient|balance|credit|rate.?limit|usage limit",t): return "no_money"
    if re.search(r"timed? ?out|connection|network|dns|resolve|unreachable",t): return "no_net"
    return "test_fail"
