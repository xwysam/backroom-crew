"""How much is left on the connected accounts. Runs in the engine's Python, because the engine holds the sign-ins. Prints one JSON line; never a key."""
import json, os, re, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
def ask(url,key):
    with urllib.request.urlopen(urllib.request.Request(url,headers={"Authorization":"Bearer "+key,"Accept":"application/json"}),timeout=15) as r: return json.load(r)
def money(x,c): return dict(left=round(float(x),2),cur=c)
def pool():
    """Every ChatGPT account that is signed in, the one that is used first in front. Only looks: nothing is renewed."""
    import base64, hashlib
    from agent.credential_pool import load_pool
    from agent.account_usage import fetch_account_usage
    def seat(e):
        d=dict(id=e.id,label=e.label or "",who="",mail="",plan="",windows=[])
        try:
            t=e.runtime_api_key.split(".")[1]; c=json.loads(base64.urlsafe_b64decode(t+"="*(-len(t)%4))); d["who"]=hashlib.sha256(str((c.get("https://api.openai.com/auth") or {}).get("chatgpt_account_id") or t).encode()).hexdigest()[:10]
            m=str((c.get("https://api.openai.com/profile") or {}).get("email") or ""); d["mail"]=m[:2]+"***"+m[m.index("@"):] if "@" in m else ""
        except Exception: pass
        try:
            s=fetch_account_usage("openai-codex",api_key=e.runtime_api_key,read_only=True)
            if s: d.update(plan=s.plan or "",windows=[dict(name=w.label,used=float(w.used_percent),reset=w.reset_at.timestamp() if w.reset_at else 0) for w in s.windows if w.used_percent is not None])
        except Exception as x: print("seat",type(x).__name__,file=sys.stderr)
        return d
    with ThreadPoolExecutor(4) as t: return list(t.map(seat,sorted(load_pool("openai-codex").entries(),key=lambda e:e.priority)))
def one(p):
    if p=="openai-codex":
        try: seats=pool()
        except Exception as x: print("pool",type(x).__name__,file=sys.stderr); seats=[]
        if len(seats)>1:   # what counts is the account in use: the first one that is not used up
            s=next((s for s in seats if s["windows"] and all(w["used"]<100 for w in s["windows"])),seats[0]); return dict(plan=s["plan"],windows=s["windows"],seats=seats)
        r=ask_one(p); return dict(r or dict(windows=[]),seats=seats) if seats else r
    return ask_one(p)
def ask_one(p):
    try:
        if p=="deepseek": return dict(windows=[],**money(*[(b["total_balance"],b["currency"]) for b in ask("https://api.deepseek.com/user/balance",os.environ["DEEPSEEK_API_KEY"])["balance_infos"]][0]))
        if p=="kimi-coding-cn": return dict(windows=[],**money(ask("https://api.moonshot.cn/v1/users/me/balance",os.environ["KIMI_CN_API_KEY"])["data"]["available_balance"],"CNY"))
        from agent.account_usage import fetch_account_usage
        s=fetch_account_usage(p)
        if not s or s.unavailable_reason: return None
        d=dict(plan=s.plan or "",windows=[dict(name=w.label,used=float(w.used_percent),reset=w.reset_at.timestamp() if w.reset_at else 0) for w in s.windows if w.used_percent is not None])
        m=next((m for x in s.details if (m:=re.search(r"balance:\s*\$([\d.,]+)",x,re.I))),None)
        if m: d.update(money(m[1].replace(",",""),"USD"))
        return d if d["windows"] or m else None
    except Exception as x: print(p,type(x).__name__,file=sys.stderr); return None
LADDER=["none","minimal","low","medium","high","xhigh","max"]
def steps(p,m,raw):
    """The thinking levels this model really has, weakest first; "none" is off. None when nobody knows."""
    if raw.get("reasoning") is False: return []
    o=raw.get("reasoning_options") or []; v=[x for i in o if i.get("type")=="effort" for x in i.get("values") or []]; kinds={i.get("type") for i in o}
    if not v and "budget_tokens" in kinds: v=["low","medium","high","xhigh"]
    if not v and "toggle" in kinds: v=["medium"]
    if "toggle" in kinds: v=["none",*v]
    if p=="openai-codex":   # the plan's own route can differ from the paid interface
        try:
            from agent.reasoning_effort import route_supported_efforts
            r=route_supported_efforts(p,m); v=[x for x in (v or r) if x in r]
        except Exception: pass
    return [x for x in LADDER if x in v] or None
def about(all_):
    """Price, release date and whether it can think, for each model, as far as the engine's own catalogue knows."""
    from agent.models_dev import fetch_models_dev, get_model_info, PROVIDER_TO_MODELS_DEV as known
    try: book=fetch_models_dev()
    except Exception: book={}
    out={}
    for p,ms in all_.items():
        for m in ms:
            try: i=get_model_info({"openai-codex":"openai"}.get(p,p),m)
            except Exception: i=None
            q={"openai-codex":"openai","openai-api":"openai"}.get(p) or known.get(p,p); raw=((book.get(q) or {}).get("models") or {}).get(m) or {}
            if i: a,b=(getattr(i,k,None) for k in("cost_input","cost_output")); out[p+"|"+m]=dict(price=(a*3+b)/4 if a and b else None,date=getattr(i,"release_date","") or "",think=getattr(i,"reasoning",None),sees=bool(i.supports_vision()) if hasattr(i,"supports_vision") else None,steps=steps(p,m,raw) if raw else None)
    return out
if __name__=="__main__":
    if sys.argv[1:]==["about"]: print("\n"+json.dumps(about(json.load(sys.stdin)))); sys.exit()
    f=os.path.join(os.environ["HERMES_HOME"],".env")
    if os.path.exists(f):
        for l in open(f,encoding="utf-8"):
            k,e,v=l.strip().partition("=")
            if e and k not in os.environ: os.environ[k]=v
    ps=sys.argv[1:]
    with ThreadPoolExecutor(4) as t: print("\n"+json.dumps(dict(zip(ps,t.map(one,ps)))))
