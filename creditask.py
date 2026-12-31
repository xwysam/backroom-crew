"""How much is left with the services that are connected by login. Runs in the engine's Python, because the engine holds the sign-ins. Calls only tools that the service itself marks as only reading and that need nothing.
In: {service: {tool, field}} as JSON. Out: one JSON line, {service: {left, cur, tool, field, reads}}; never a login."""
import asyncio, json, re, sys
NAME=re.compile(r"credit|balance|billing|usage|quota|account|wallet|subscription"); GOOD=re.compile(r"(^|_)(balance|remaining|left|available)(_|$)|^credits?$"); BAD=re.compile(r"limit|total|used|usage|max|spent|reset|percent|rate|request|window|expir|_at$|_id$|daily|monthly|weekly|free|count")
def snake(k): return re.sub(r"(?<=[a-z0-9])([A-Z])",r"_\1",str(k)).lower().replace("-","_")
def number(v):
    if isinstance(v,bool): return None
    if isinstance(v,(int,float)): return float(v)
    if isinstance(v,str) and (m:=re.fullmatch(r"\s*([$€£¥]?)\s*(-?[\d,]*\.?\d+)\s*",v)):
        return float(m[2].replace(",",""))
def coin(k,o,v=""):
    c=next((str(x).upper() for q,x in o.items() if snake(q) in("currency","currency_code","cur") and isinstance(x,str)),"") if isinstance(o,dict) else ""
    return c[:3] if re.fullmatch(r"[A-Z]{3}",c[:3]) else next((n for q,n in (("usd","USD"),("dollar","USD"),("eur","EUR"),("cny","CNY")) if q in snake(k)),"USD" if "$" in str(v) else "")
def walk(o,path=(),up=""):
    if isinstance(o,dict):
        for k,v in o.items():
            n=snake(k); key=up if n in("amount","value","usd") and up else n; x=number(v)
            if x is not None:
                if GOOD.search(key) and not BAD.search(key): yield ".".join((*path,str(k))),key,x,coin(k,o,v)
            else: yield from walk(v,(*path,str(k)),n)
    elif isinstance(o,list):
        for i,v in enumerate(o[:20]): yield from walk(v,(*path,str(i)),up)
def find(o,field=""):
    """The one number that says how much is left; None when there is none, or when nobody can tell which one it is."""
    if field:
        v=o; last={}
        for q in field.split("."):
            try: last=v; v=v[int(q)] if isinstance(v,list) else v[q]
            except (KeyError,IndexError,ValueError,TypeError): return None
        x=number(v); return x is not None and dict(left=x,cur=coin(q,last,v),field=field) or None
    c=sorted(walk(o),key=lambda r:len(r[1])); best=[r for r in c if len(r[1])==len(c[0][1])] if c else []
    return dict(left=best[0][2],cur=best[0][3],field=best[0][0]) if best and len({r[2] for r in best})==1 else None
def answer(r):
    o=getattr(r,"structured_content",None) or getattr(r,"structuredContent",None)
    if isinstance(o,dict) and o: yield o
    for b in r.content:
        t=getattr(b,"text","") or ""
        try: yield json.loads(t)
        except ValueError:
            if m:=re.search(r"(?:balance|credits?|remaining|left)\D{0,20}?([$€£¥]?\s?\d[\d,]*\.?\d*)|(\d[\d,]*\.?\d*)\s+credits?\s+(?:left|remaining|available)",t,re.I): yield dict(credits=(m[1] or m[2]).replace(" ",""))
async def one(name,want,conf):
    from tools.mcp_tool_discovery import _connect_server
    s=await asyncio.wait_for(_connect_server(name,conf),25)
    try:
        ts=(await s.session.list_tools()).tools; reads=[t.name for t in ts if getattr(t.annotations,"read_only_hint",None) or getattr(t.annotations,"readOnlyHint",None)]; out=dict(reads=reads,tools=len(ts))
        need=lambda t:(getattr(t,"input_schema",None) or getattr(t,"inputSchema",None) or {}).get("required")
        go=[t.name for t in ts if t.name in reads and not need(t) and (t.name==want.get("tool") if want.get("tool") else NAME.search(snake(t.name)))]
        for n in sorted(go,key=lambda n:not re.search("balance|credit",n))[:4]:
            try: r=await asyncio.wait_for(s.session.call_tool(n,{}),15)
            except Exception as x: print(name,n,type(x).__name__,file=sys.stderr); continue
            for o in answer(r):
                if f:=find(o,want.get("field") or ""): return dict(out,**f,tool=n)
        return out
    finally: await s.shutdown()
def main():
    from hermes_cli.mcp_config import _get_mcp_servers, _resolve_mcp_server_config
    from tools.mcp_tool_loop import _ensure_mcp_loop, _run_on_mcp_loop
    ask=json.load(sys.stdin); have=_get_mcp_servers(); out={}; _ensure_mcp_loop()
    for n,w in ask.items():
        if n not in have: continue
        try: out[n]=_run_on_mcp_loop(one(n,w or {},dict(_resolve_mcp_server_config(have[n]),connect_timeout=25)),timeout=75)
        except Exception as x: print(n,type(x).__name__,file=sys.stderr)
    print("\n"+json.dumps(out),flush=True)
if __name__=="__main__": main(); sys.stdout.flush(); import os; os._exit(0)
