"""What the lead remembers about the user by itself, next to what was brought over (move.py keeps both, one page shows and deletes them), and looking something up in earlier conversations."""
import re, secrets, time
import chats, move
P=None; MOST=120
def load(desk):
    global P
    P=desk
def words(t): return [w for w in re.findall(r"[a-z0-9]{2,}|[^\W\da-z_]{2,}",str(t).lower()) if w]
def grams(t):
    """Words, and pairs of signs where a language writes without spaces."""
    o=set()
    for w in words(t): o|={w} if re.fullmatch(r"[a-z0-9]+",w) or re.fullmatch(r"[\u0400-\u04ff\u00c0-\u024f]+",w) else {w[i:i+2] for i in range(len(w)-1)}
    return o
def find(q):
    g=grams(q); hits=[]
    if not g: return dict(error="text: what to look for")
    for c,d in list(chats.idx.items()):
        if c==P.S["chat"]: continue
        its=[i for i in chats.items(c) if i["kind"] in("task","me","say") and not i.get("live")]
        for n,i in enumerate(its):
            t=i["text"].lower(); s=sum(w in t for w in g)
            if s>=max(1,len(g)*.6): hits.append((s,i["t"],d["title"],i,its[n+1]["text"][:300] if i["kind"]!="say" and n+1<len(its) else ""))
    hits.sort(key=lambda h:(-h[0],-h[1])); return dict(found=[dict(conversation=t,day=time.strftime("%Y-%m-%d",time.localtime(at)),who="you" if i["kind"]=="say" else "user",text=i["text"][:600],**({"your_answer":a} if a else {})) for _,at,t,i,a in hits[:8]],note="" if hits else "Nothing was found. Say so, do not guess.")
def keep(t,old=""):
    t=move.one(t,240)
    if not move.D["on"]: return dict(error="The user has switched the memory off. Do not keep anything.")
    if len(t)<4: return dict(error="text: one short sentence")
    with move.L:
        hs=move.D["habits"]
        if old:
            e=drop(old)
            if e.get("error"): return e
        if any(h["text"].lower()==t.lower() for h in hs): return dict(kept=True,note="It was there already.")
        if sum(h["src"]=="" for h in hs)>=MOST: return dict(error="The memory is full. Forget something outdated first.")
        hs.append(dict(id=secrets.token_hex(4),text=t,src="",t=time.time())); move.me(); move.save()
    return dict(kept=True)
def drop(t):
    with move.L:
        hs=move.D["habits"]; w=str(t).strip().lower(); hit=[h for h in hs if h["text"].lower()==w] or [h for h in hs if w and w in h["text"].lower()]
        if len(hit)!=1: return dict(error="There is no such note." if not hit else "Several notes fit: "+" | ".join(h["text"] for h in hit[:6]))
        hs.remove(hit[0]); move.me(); move.save(); return dict(forgotten=hit[0]["text"])
def act(p,d):
    if d.get("phone") or P.S["state"] not in("working","ask"): return P.tr("x_ref")
    a=d.get("action"); t=str(d.get("text") or "")
    return find(t) if a=="look_back" else keep(t,str(d.get("instead_of") or "")) if a=="keep" else drop(t) if a=="forget" else dict(error="action: keep, forget or look_back")
