"""Films: pictures and clips become one finished video, with slow camera moves, a voice, subtitles and music. All of it on this computer and free.
Only shots that really move cost something: they are made by a company, after the user saw the price and said yes. A shot that was paid for is kept and never paid twice."""
import base64, hashlib, io, json, os, re, shutil, threading, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import gateway, hands, media, setup, vault
P=None; W=gateway.WORK; HOME=gateway.HOME/"films"; KEEP=HOME/"shots"; PAID=HOME/"paid.json"; FPS=30; L=threading.Lock(); OR=os.environ.get("KIT_OPENROUTER","https://openrouter.ai/api/v1")
SIZE=dict(wide=(1920,1080),tall=(1080,1920),square=(1080,1080)); RATIO=dict(wide="16:9",tall="9:16",square="1:1"); MOVES=("in","left","out","right"); MOVE=(*MOVES,"up","down","still"); MAX=80; LONG=900
FIELDS="picture clip start seconds move title text say motion sound fade".split()
class No(Exception): pass   # said to the lead in plain words
def jload(f,d):
    try: return json.loads(f.read_text(encoding="utf-8"))
    except (OSError,ValueError): return d
def jsave(f,d): f.parent.mkdir(parents=True,exist_ok=True); t=f.with_suffix(".tmp"); t.write_text(json.dumps(d,ensure_ascii=False,indent=1),encoding="utf-8"); t.replace(f)
def h(*a):
    x=hashlib.sha256()
    for i in a: x.update(i if isinstance(i,bytes) else json.dumps(i,sort_keys=True,default=str).encode()); x.update(b"|")
    return x.hexdigest()[:20]
def mark(f): s=f.stat(); return [str(f),s.st_size,s.st_mtime_ns]
def ff(*a,t=900):
    r=media.run([media.ffmpeg(),"-y","-v","error",*map(str,a)],t)
    if r.returncode: raise RuntimeError("ffmpeg: "+r.stderr.decode("utf-8","replace")[-300:])
def file(x,kinds,what):
    if re.match(r"https?://",str(x)):
        try: x=vault.clip(str(x),kinds)
        except vault.No as e: raise No(f"{what}: {e}")
    f=Path(str(x)); f=(f if f.is_absolute() else W/f).resolve(); roots=(W.resolve(),gateway.HOME.resolve())
    if not any(r in f.parents for r in roots) or not f.is_file(): raise No(f"{what}: only files in the work folder. Not there: {f.name}")
    if media.kind(f.name) not in kinds: raise No(f"{what}: {f.name} is not a "+" or ".join(kinds))
    return f

# --- the words on the picture
def tongue(t):
    if re.search(r"[\u3040-\u30ff]",t): return "ja"
    if re.search(r"[\uac00-\ud7af]",t): return "ko"
    if re.search(r"[\u4e00-\u9fff]",t): return "zh"
    l=media.lang().split("-")[0]; return "en" if l in("zh","ja","ko") else l
def font(t,size):
    from PIL import ImageFont
    b=Path(os.environ.get("WINDIR","C:/Windows"))/"Fonts"
    for n in {"zh":("msyhbd.ttc","msyh.ttc","simhei.ttf"),"ja":("YuGothB.ttc","meiryob.ttc","msgothic.ttc"),"ko":("malgunbd.ttf","malgun.ttf")}.get(tongue(t),())+("segoeuib.ttf","arialbd.ttf"):
        if (b/n).exists(): return ImageFont.truetype(str(b/n),size)
    return ImageFont.load_default(size)
def lines(t,f,wide):
    """As few lines as fit, all about the same length. Chinese and Japanese break anywhere but not before a comma or full stop."""
    cjk=tongue(t) in("zh","ja"); w=re.findall(r"[A-Za-z0-9'’.%-]+|\s|[^\s][，。、！？：；）」』”’,.!?:;)]*",t) if cjk else [x+" " for x in t.split()]
    def wrap(k):
        o=[""]
        for x in w:
            if o[-1] and f.getlength((o[-1]+x).rstrip())>k: o.append("")
            o[-1]+=x if o[-1] or x.strip() else ""
        return [x.strip() for x in o if x.strip()]
    n=len(wrap(wide)); k=wide
    while n>1 and len(wrap(k-20))==n and k>wide*.4: k-=20
    return wrap(k)
def words_png(t,size,big,out):
    from PIL import Image, ImageDraw
    w,h_=size; s=round(min(w,h_)*(.092 if big else .054)); f=font(t,s); ls=[l for p in t.splitlines() if p.strip() for l in lines(p.strip(),f,w*(.84 if big else .86))]; step=round(s*1.32); i=Image.new("RGBA",size,(0,0,0,0)); d=ImageDraw.Draw(i)
    y=(h_-step*len(ls))//2 if big else h_-round(h_*(.2 if h_>w else .075))-step*len(ls)
    for l in ls: d.text((w/2,y+step/2),l,font=f,fill="#fff",anchor="mm",stroke_width=max(2,round(s*.075)),stroke_fill=(12,14,18,235)); y+=step
    i.save(out); return len(ls)
def split(t,size):
    """A long text becomes several subtitles of at most two lines."""
    f=font(t,round(min(size)*.054)); o=[]
    for x in re.findall(r"[^。！？!?；;\n]+?(?:[。！？；!?;\n]+|\.(?=\s|$)|$)[\"”』」]*",t):
        x=x.strip(); l=lines(x,f,size[0]*.86) if x else []; cj=tongue(t) in("zh","ja")
        for k in range(0,len(l),2): o.append(("" if cj else " ").join(l[k:k+2]))
    return [x for x in o if x]

# --- one shot
def shot_png(f,size,out):
    """The picture fills the frame. When too much of it would be cut off, all of it is shown on a soft copy of itself."""
    from PIL import Image, ImageFilter, ImageOps
    src=f
    if f.suffix.lower() in(".heic",".heif",".avif"): src=out.with_suffix(".open.png"); ff("-i",f,"-frames:v","1",src)
    with Image.open(src) as i: i=ImageOps.exif_transpose(i).convert("RGB")
    w,h_=size; a=i.width/i.height; b=w/h_; kept=min(a,b)/max(a,b); soft=max(w/i.width,h_/i.height)
    if kept<.6: g=ImageOps.fit(i,size).filter(ImageFilter.GaussianBlur(46)).point(lambda v:round(v*.55)); c=ImageOps.contain(i,size,Image.LANCZOS); g.paste(c,((w-c.width)//2,(h_-c.height)//2)); soft=min(w/i.width,h_/i.height)
    else: g=ImageOps.fit(i,size,Image.LANCZOS,centering=(.5,.42))   # faces sit a little above the middle
    g.save(out); return kept,soft
def camera(m,sec):
    """The part of the picture that is seen, moving with less than a pixel's steps. No trembling as with ffmpeg's own zoom."""
    if m=="still": return ""
    p=f"(on/{max(1,round(sec*FPS)-1)})"; z=min(.14,.025*sec); q=f"(1-1/(1+{z:.4f}))"   # q: the share that is left out
    if m in("in","out"): e=f"(1-1/(1+{z:.4f}*{p if m=='in' else f'(1-{p})'}))"; l=r=t=b=f"{e}/2"
    else:
        a,c=(p,f"(1-{p})") if m in("right","down") else (f"(1-{p})",p); l=r=t=b=f"{q}/2"
        if m in("left","right"): l,r=f"{q}*{a}",f"{q}*{c}"
        else: t,b=f"{q}*{a}",f"{q}*{c}"
    return f"perspective=x0='W*{l}':y0='H*{t}':x1='W*(1-{r})':y1='H*{t}':x2='W*{l}':y2='H*(1-{b})':x3='W*(1-{r})':y3='H*(1-{b})':interpolation=cubic:sense=source:eval=frame,"
def shot(s,size,out,tmp,before=None,last=False):
    """One silent piece of the film with its words. before: the picture that dissolves into it."""
    w,h_=size; sec=s["_sec"]; a=[]; note=""; n=1
    if s.get("_clip"):
        a+=["-stream_loop","-1"] if s["_loop"] else []; a+=["-ss",f"{s['_from']:.2f}","-t",f"{sec:.3f}","-i",s["_clip"]]; k=s["_kept"]
        g=f"[0:v]fps={FPS},scale={w}:{h_}:force_original_aspect_ratio=increase:flags=lanczos,crop={w}:{h_},setsar=1,tpad=stop_mode=clone:stop_duration=30[v]" if k>=.6 else f"[0:v]fps={FPS},split[a][b];[a]scale={w}:{h_}:force_original_aspect_ratio=increase,crop={w}:{h_},boxblur=40:2,eq=brightness=-.18[a];[b]scale={w}:{h_}:force_original_aspect_ratio=decrease:flags=lanczos[b];[a][b]overlay=(W-w)/2:(H-h)/2,setsar=1,tpad=stop_mode=clone:stop_duration=30[v]"
    else:
        p=tmp/(out.stem+".png")
        if s.get("_pic"):
            kept,soft=shot_png(s["_pic"],size,p)
            if soft>1.7: note=f"{s['_pic'].name} is small and will look soft."
        else:
            from PIL import Image
            Image.new("RGB",size,"#11161c").save(p)
        a+=["-loop","1","-framerate",FPS,"-t",f"{sec:.3f}","-i",p]; g=f"[0:v]{camera(s['_move'],sec) if s.get('_pic') else ''}setsar=1[v]"
    if before: a+=["-loop","1","-framerate",FPS,"-t","0.6","-i",before]; g+=f";[{n}:v]format=yuva420p,fade=t=out:st=0:d=0.5:alpha=1[p];[v][p]overlay=eof_action=pass[v]"; n+=1
    for k,(t,big,x,y) in enumerate(s["_words"]):
        f=tmp/f"{out.stem}-{k}.png"; words_png(t,size,big,f); a+=["-loop","1","-framerate",FPS,"-t",f"{sec:.3f}","-i",f]; g+=f";[{n}:v]format=rgba,fade=t=in:st={x:.2f}:d=0.18:alpha=1,fade=t=out:st={max(x,y-.18):.2f}:d=0.18:alpha=1[t{k}];[v][t{k}]overlay=enable='between(t,{x:.2f},{y:.2f})'[v]"; n+=1
    ff(*a,"-filter_complex",g+f";[v]{f'fade=t=out:st={max(0,sec-.7):.2f}:d=0.7,' if last else ''}format=yuv420p[o]","-map","[o]","-an","-frames:v",round(sec*FPS),"-r",FPS,"-c:v","libx264","-preset","veryfast","-crf","18","-g",FPS*2,"-video_track_timescale","30000",tmp/(out.stem+".mp4")); (tmp/(out.stem+".mp4")).replace(out); return note
def speak(texts,tmp,voice,rate):
    """The texts read by a voice of this computer, one file each."""
    if not texts: return {},""
    o={}; who=""; by={}
    for t in texts: by.setdefault(tongue(t),[]).append(t)
    for l,ts in by.items():
        it=[dict(text=t,out=str(tmp/(h(t,l,voice,rate)+".wav"))) for t in ts]; j=tmp/"voice.json"; j.write_text(json.dumps(dict(lang=l,voice=voice,rate=rate,items=it)),encoding="utf-8")
        try: r=json.loads(media.run(["powershell.exe","-NoProfile","-ExecutionPolicy","Bypass","-File",str(gateway.R/"voice.ps1"),"-Job",str(j)],900).stdout.decode("utf-8").strip().splitlines()[-1])
        except (IndexError,ValueError): raise No("The voice of this computer did not answer. Make the film without say, or with a recording as sound.")
        if not r.get("voice"): raise No(f"This computer has no voice for the language {l}. Voices here: {', '.join(r.get('voices') or [])}. The user can add one in Windows: Settings, Time and language, Speech. Or use text instead of say.")
        who=r["voice"]; o.update({x["text"]:Path(x["out"]) for x in it})
    return o,who

# --- shots that really move
GOOD=(("minimax/hailuo-3-max","768p"),("google/veo-3.1-lite","720p"),("alibaba/wan-3.0","720p")); CHEAP=(("x-ai/grok-imagine-video-1.5-lite","720p"),("tbc/mischief-1","720p"),("google/veo-3.1-lite","720p")); _cat=[0,[]]
def okey():
    f=gateway.HOME/".env"; m=re.search(r"^OPENROUTER_API_KEY=(\S+)",f.read_text(encoding="utf-8") if f.exists() else "",re.M); return m[1].strip("\"'") if m else ""
def net(url,d=None,key="",raw=False,t=60):
    q=urllib.request.Request(url,None if d is None else json.dumps(d).encode(),{"User-Agent":"BackroomCrew","Content-Type":"application/json",**({"Authorization":"Bearer "+key} if key else {})})
    with urllib.request.urlopen(q,timeout=t) as r: b=r.read(400_000_000)
    return b if raw else json.loads(b)
def price(e,res):
    """Dollars for a second, from the public price list, or None when that cannot be read from it for certain."""
    p=e.get("pricing_skus") or {}; g=lambda *k:next((float(p[x]) for x in k if x in p),None)
    v=g(f"duration_seconds_without_audio_{res}","duration_seconds_without_audio",f"duration_seconds_{res}","duration_seconds"); c=g(f"cents_per_video_output_second_{res}",f"cents_per_second_output_{res}","cents_per_second_output"); return v if v is not None else c/100 if c is not None else None
def ways(quality):
    """Who can make a shot move: the user's own ways first (home/own/movers.py), then OpenRouter with the user's key."""
    o=[]; f=gateway.HOME/"own"/"movers.py"
    if f.is_file():
        try:
            import importlib.util as iu
            s=iu.spec_from_file_location("own_movers",f); m=iu.module_from_spec(s); s.loader.exec_module(m); o=[dict(x,make=m.make) for x in m.ways()]
        except Exception as e: print("own movers:",type(e).__name__,e,flush=True)
    if okey():
        if time.time()-_cat[0]>600: _cat[:]=[time.time(),net(OR+"/videos/models").get("data") or []]
        for i,res in CHEAP+GOOD if quality=="cheap" else GOOD:
            e=next((x for x in _cat[1] if x.get("id")==i),None); u=e and price(e,res)
            if e and u is not None and "first_frame" in (e.get("supported_frame_images") or []) and res in (e.get("supported_resolutions") or []): o.append(dict(id=i,name=(e.get("name") or i).split(": ")[-1],usd=u,once=float((e.get("pricing_skus") or {}).get("cents_per_image_input") or 0)/100,res=res,secs=sorted(x for x in e.get("supported_durations") or [5] if x>0),make=openrouter,purse="OpenRouter")); break
    return o
def openrouter(way,picture,prompt,seconds,shape,out,note):
    """note(id) is called before waiting, so that a film that was interrupted finds its shot again instead of paying twice."""
    k=okey(); j=way.get("job")
    if not j: j=net(OR+"/videos",dict(model=way["id"],prompt=prompt,duration=seconds,resolution=way["res"],aspect_ratio=RATIO[shape],frame_images=[dict(type="image_url",image_url=dict(url="data:image/jpeg;base64,"+base64.b64encode(picture).decode()),frame_type="first_frame")]),k).get("id"); note(j)
    end=time.time()+1500
    while time.time()<end:
        r=net(f"{OR}/videos/{j}",key=k); st=str(r.get("status")).lower()
        if st=="completed": out.write_bytes(net(f"{OR}/videos/{j}/content",key=k,raw=True,t=300)); return float((r.get("usage") or {}).get("cost") or 0)
        if st in("failed","cancelled","canceled","expired"): note(None); raise No("The company could not make this shot: "+str(r.get("error") or st)[:200])
        alive(); time.sleep(float(os.environ.get("KIT_POLL","6")))
    raise No("The company takes too long. Call make_film again later: the shot is fetched then, not paid again.")
def move_all(ss,shape,d,size,tmp):
    """Every shot with motion becomes a clip. Asks once, with the price of all together."""
    from PIL import Image
    paid=jload(PAID,{}); todo=[]; bad=[]; new=[]
    for n,s in enumerate(ss,1):
        if not s.get("motion") or s.get("_clip"): continue
        if not s.get("_pic"): raise No(f"Shot {n}: motion needs a picture that starts to move.")
        p=tmp/f"first-{n}.png"; shot_png(s["_pic"],size,p); b=io.BytesIO(); i=Image.open(p); i.thumbnail((1344,1344)); i.save(b,"JPEG",quality=92); s["_first"]=b.getvalue(); s["_id"]=h(s["_pic"].read_bytes(),s["motion"],shape,round(s["_want"])); f=KEEP/f"{s['_id']}.mp4"
        if f.exists(): s["_clip"]=f
        else: todo.append((n,s,f))
    if todo:
        if P.times.on(): raise No("Nothing is paid for in a planned job. Leave motion out: the pictures then move slowly by themselves, for free.")
        ws=ways(d.get("quality")); w=next((x for x in ws if x["id"]==d.get("way")),None if d.get("way") and ws else ws[0] if ws else None); other="; ".join(f"{x['id']} ({x['name']}, "+(f"US${x['usd']} a second" if x["usd"] else "free on this computer, slow")+")" for x in ws)
        if ws and not w: raise No("way: "+other)
        if not w: raise No("Shots that really move are made by a company and cost money. For that the user needs a key from OpenRouter: ask for it with need_user, kind page, page ai. Other ways to buy moving clips, with a login instead of a key: find_service (fal.ai, Comfy Cloud, Runway, Higgsfield); put the address of each finished clip into clip. Free without a key: leave motion out, then every picture gets a slow camera move, or let the user's Gemini or Muse make the clips (open_tools web_ai) and use them as clip.")
        secs=lambda s:min((x for x in w["secs"] if x>=s["_want"]-.4),default=max(w["secs"])); wait=[x for x in todo if (paid.get(x[1]["_id"]) or {}).get("job")]; pay=[x for x in todo if x not in wait]; usd=sum(w["usd"]*secs(s)+w.get("once",0) for _,s,_ in pay); total=sum(secs(s) for _,s,_ in pay)
        if pay and usd>float(d.get("most_usd") or 20): raise No(f"This would cost about US${usd:.2f}. Use fewer or shorter moving shots.")
        if pay:
            if P.S["state"]!="working": raise No("Nobody can be asked for the price now. Leave motion out, and say in your result which shots should move.")
            if not hands.ask(P.tr("fm_pay",len(pay),total,f"{usd:.2f}",w["name"],w.get("purse") or w["name"]) if w["usd"] else P.tr("fm_own",len(pay),w["name"],max(1,round(total*w.get("minutes",1))))): raise No("The user does not want that. Leave motion out: the pictures then get a slow camera move, for free."+(" Other ways: "+other if len(ws)>1 else ""))
        spent=0
        for k,(n,s,f) in enumerate(todo,1):
            alive(); say("fm_move",k,len(todo)); i=s["_id"]; old=paid.get(i) or {}; x=dict(w,**({"job":old["job"]} if old.get("job") else {})); sec=secs(s); part=tmp/f"{i}.mp4"
            if old.get("way") and old["way"]!=w["id"]: x=dict(next((y for y in ws if y["id"]==old["way"]),w),job=old["job"])
            def note(j,i=i): paid[i]=dict(job=j,way=x["id"]) if j else {}; jsave(PAID,paid)
            try:
                c=x["make"](x,s["_first"],s["motion"],sec,shape,part,note); media.probe(part)["wide"] or 1/0; KEEP.mkdir(parents=True,exist_ok=True); shutil.move(str(part),f); s["_clip"]=f; new.append((n,f)); spent+=c or w["usd"]*sec+w.get("once",0); paid[i]=dict(done=time.strftime("%Y-%m-%d"),usd=round(c or w["usd"]*sec,3),way=x["id"]); jsave(PAID,paid)
            except Stop: raise
            except urllib.error.HTTPError as e:
                b=e.read()[:300].decode("utf-8","replace").replace(okey() or "\0",""); bad.append(f"Shot {n} does not move: "+("the user's balance is used up; they can add credit at https://openrouter.ai/settings/credits" if e.code==402 else f"error {e.code}: {b}"))
                if e.code in(401,402,403): break   # it would be the same for every other shot
            except Exception as e: bad.append(f"Shot {n} does not move: {e if isinstance(e,No) else type(e).__name__}")
            if usd and spent>usd*1.2+.05: bad.append("It cost more than was said, so no further shots were made."); break
        return bad,new,round(spent,2)
    return bad,new,0

# --- the whole film
class Stop(Exception): pass
_run=[None]
def alive():
    if _run[0] and (P.S.get("run")!=_run[0] or P.S["state"] not in("working","ask")): raise Stop()
def say(k,*a):
    if P.S["state"]=="working": P.state(now=P.tr(k,*a))
def read(d):
    """The order, checked. With change only some shots of a film made before are different."""
    name=" ".join(re.sub(r'[\\/:*?"<>|\x00-\x1f]+'," ",str(d.get("name") or "")).split()).strip(" .")[:60]
    if not name: raise No("name: what the film is called")
    f=HOME/(h(name)+".json"); old=jload(f,{}); o={k:d[k] if d.get(k) not in(None,"") else old.get(k) for k in("shape","music","voice","speed","subtitles","shots")}
    if d.get("change"):
        if not old.get("shots"): raise No("change: there is no film with this name yet. Give all shots.")
        o["shots"]=[dict(x) for x in old["shots"]]
        for c in d["change"]:
            n=c.get("shot") if isinstance(c,dict) else None
            if not isinstance(n,(int,float)) or not 1<=n<=len(o["shots"]): raise No(f"change: shot is a number from 1 to {len(o['shots'])}")
            for k in FIELDS:
                if k in c: o["shots"][int(n)-1][k]=c[k]
    ss=[{k:v for k,v in x.items() if k in FIELDS and v not in(None,"")} for x in o["shots"] or [] if isinstance(x,dict)]
    if not 1<=len(ss)<=MAX: raise No(f"shots: 1 to {MAX}")
    o.update(name=name,shape=o["shape"] if o["shape"] in SIZE else "wide",shots=ss); return o,f,old
def make(d):
    if not media.ffmpeg(): return dict(error="The program for videos is missing on this computer.")
    if not L.acquire(blocking=False): return dict(error="Another film is being made. Wait until it is ready.")
    tmp=HOME/f"now-{os.getpid()}-{time.time_ns()}"; _run[0]=P.S.get("run") if P.S["state"]=="working" else None
    try: tmp.mkdir(parents=True,exist_ok=True); return film(d,tmp)
    except No as e: return dict(error=str(e))
    except Stop: return dict(error="The user stopped it.")
    except Exception as e: print("film:",type(e).__name__,str(e)[:400],flush=True); return dict(error=f"The film could not be made: {type(e).__name__}. {str(e)[-200:] if isinstance(e,RuntimeError) else ''}")
    finally: shutil.rmtree(tmp,ignore_errors=True); L.release()
def num(x,d,a,b):
    try: return min(b,max(a,float(x)))
    except (TypeError,ValueError): return d
def film(d,tmp):
    o,saved,old=read(d); ss=[dict(s) for s in o["shots"]]; size=SIZE[o["shape"]]; notes=[]; music=file(o["music"],("sound","video"),"music") if o.get("music") and o["music"]!="none" else None; k=0
    for n,s in enumerate(ss,1):
        if s.get("clip"): s["_clip"]=file(s["clip"],("video",),f"Shot {n}, clip"); s.pop("motion",None)
        elif s.get("picture"): s["_pic"]=file(s["picture"],("picture",),f"Shot {n}, picture")
        elif not s.get("title") and not s.get("text") and not s.get("say"): raise No(f"Shot {n} is empty: it needs a picture, a clip or a title.")
        s["_move"]=s.get("move") if s.get("move") in MOVE else MOVES[k%4]; k+=1
    say("fm_say") if any(s.get("say") for s in ss) else None; voices,who=speak(list(dict.fromkeys(str(s["say"]).strip() for s in ss if str(s.get("say") or "").strip())),tmp,str(o.get("voice") or ""),num(o.get("speed"),1.0,.6,1.8)); at=0
    for s in ss:
        s["_say"]=voices.get(str(s.get("say") or "").strip()); s["_talk"]=media.probe(s["_say"])["length"] if s["_say"] else 0
        s["_want"]=max(num(s.get("seconds"),4 if not s["_say"] else 0,1,60),s["_talk"]+.7 if s["_say"] else 1)
    bad,new,usd=move_all(ss,o["shape"],d,size,tmp); notes+=bad
    for n,s in enumerate(ss,1):
        s["_sec"]=round(s["_want"]*FPS)/FPS
        if s.get("_clip"):
            m=media.probe(s["_clip"])
            if not m["wide"]: raise No(f"Shot {n}: {s['_clip'].name} has no picture.")
            s["_from"]=num(s.get("start"),0,0,max(0,m["length"]-.5)); left=m["length"]-s["_from"]; a,b=m["wide"]/m["high"],size[0]/size[1]; s["_kept"]=min(a,b)/max(a,b); s["_sound"]=m["sound"] and bool(s.get("sound"))
            if not s.get("seconds") and not s["_say"]: s["_sec"]=round(min(60,left)*FPS)/FPS
            s["_loop"]=False
            if s["_sec"]>left+.2: notes.append(f"Shot {n}: the clip is {left:.1f} s long, the shot {s['_sec']:.1f} s. The last picture stands still for the rest.")
        w=[(str(s["title"]),True,.15,s["_sec"])] if s.get("title") else []; t=str(s.get("text") or ""); sp=str(s.get("say") or "").strip()
        if t: w.append((t,False,.1,s["_sec"]))
        elif sp and o.get("subtitles") is not False:
            p=split(sp,size); all_=sum(map(len,p)); x=.25
            for q in p: y=x+s["_talk"]*len(q)/all_; w.append((q,False,x,min(y,s["_sec"]))); x=y
        s["_words"]=w; s["_at"]=at; at+=s["_sec"]
    if at>LONG: raise No(f"The film would be {at/60:.0f} minutes long. At most {LONG//60}.")
    # every shot by itself; one that has not changed is taken from before
    KEEP.mkdir(parents=True,exist_ok=True); prev=""; box=[]
    for n,s in enumerate(ss):
        fade=bool(s.get("fade")) and n>0; last=n==len(ss)-1; x=s.get("_clip") or s.get("_pic"); key=h("v1",size,mark(x) if x else "",s["_sec"],s.get("_from"),s.get("_kept"),s["_move"] if not s.get("_clip") else "",s["_words"],last,prev if fade else ""); s["_file"]=KEEP/f"part-{key}.mp4"; prev=key; box.append((s,fade,last))
    done=[0]; todo=[x for x in box if not x[0]["_file"].exists()]
    def one(x):
        alive(); s,fade,last=x; i=box.index(x); b=None
        if fade: b=tmp/f"before-{i}.png"; ff("-sseof","-0.2","-i",box[i-1][0]["_file"],"-update","1",b)
        r=shot(s,size,s["_file"],tmp,b,last); done[0]+=1; say("fm_now",done[0],len(todo)); return r
    if todo: say("fm_now",0,len(todo))
    with ThreadPoolExecutor(2) as x: notes+=[r for r in x.map(one,[t for t in todo if not t[1]]) if r]
    notes+=[r for r in map(one,[t for t in todo if t[1]]) if r]; [os.utime(s["_file"]) for s in ss]
    # one after the other, with the sound
    alive(); say("fm_mix"); l=tmp/"list.txt"; l.write_text("".join(f"file '{s['_file'].as_posix()}'\n" for s in ss),encoding="utf-8"); a=["-f","concat","-safe","0","-i",l]; g=[]; talk=[]; n=1
    for s in ss:
        if s["_say"]: a+=["-i",s["_say"]]; g.append(f"[{n}:a]aresample=48000,aformat=channel_layouts=stereo,adelay={round((s['_at']+.25)*1000)}:all=1[a{n}]"); talk.append(f"[a{n}]"); n+=1
        if s.get("_sound"): a+=["-ss",f"{s['_from']:.2f}","-t",f"{s['_sec']:.3f}","-i",s["_clip"]]; g.append(f"[{n}:a]aresample=48000,aformat=channel_layouts=stereo,afade=t=in:d=0.05,afade=t=out:st={max(0,s['_sec']-.15):.2f}:d=0.15,adelay={round(s['_at']*1000)}:all=1[a{n}]"); talk.append(f"[a{n}]"); n+=1
    a+=["-f","lavfi","-t",f"{at:.3f}","-i","anullsrc=r=48000:cl=stereo"]; base=f"[{n}:a]"; n+=1; g.append(base+"".join(talk)+f"amix=inputs={len(talk)+1}:normalize=0:duration=first[t]")
    if music:
        if not media.probe(music)["sound"]: raise No("music: this file has no sound.")
        a+=["-stream_loop","-1","-t",f"{at:.3f}","-i",music]; g.append(f"[{n}:a]aresample=48000,aformat=channel_layouts=stereo,loudnorm=I=-16:TP=-2,aresample=48000,volume={'0.5' if talk else '1'},afade=t=in:d=0.3,afade=t=out:st={max(0,at-1.8):.2f}:d=1.8[m]")
        g.append("[t]asplit[t][k];[m][k]sidechaincompress=threshold=0.02:ratio=6:attack=80:release=600[m];[t][m]amix=inputs=2:normalize=0:duration=first[t]" if talk else "[t][m]amix=inputs=2:normalize=0:duration=first[t]")
    g.append(f"[t]{'loudnorm=I=-14:TP=-1.5,' if talk or music else ''}aresample=48000[o]"); f=tmp/"film.mp4"; ff(*a,"-filter_complex",";".join(g),"-map","0:v","-map","[o]","-c:v","copy","-c:a","aac","-b:a","192k","-t",f"{at:.3f}","-movflags","+faststart",f,t=1800)
    m=media.probe(f)
    if abs(m["length"]-at)>.6 or (m["wide"],m["high"])!=size: raise RuntimeError(f"wrong result {m}")
    out=Path(old["file"]) if old.get("file") and Path(old["file"]).parent.is_dir() else W/"Videos"/f"{o['name']}.mp4"; k=2
    while not old.get("file") and out.exists(): out=W/"Videos"/f"{o['name']} {k}.mp4"; k+=1
    out.parent.mkdir(parents=True,exist_ok=True); shutil.copyfile(f,out); jsave(saved,dict(o,file=str(out))); clean()
    see=HOME/"look"/h(str(out)); shutil.rmtree(see,ignore_errors=True); see.mkdir(parents=True); pics,_=media.sheets(out,see,m["length"]); more=[]
    for n,c in new[:8]: q=see/f"shot-{n}"; q.mkdir(); more+=[(n,x) for x in media.sheets(c,q,media.probe(c)["length"])[0]]
    return {k:v for k,v in dict(film=out.relative_to(W).as_posix() if W in out.parents else str(out),length=media.clock(at),size=f"{size[0]}x{size[1]}",voice=who,starts=[round(s["_at"],1) for s in ss],paid_usd=usd,notes=notes,look_at=[p.as_posix() for p in pics]+[f"{x.as_posix()} (moving shot {n})" for n,x in more],
        next="Before you show it: look at the sheets with vision_analyze. Is every shot the right one, are the words readable and nothing cut off, does a person look the same everywhere, are hands and faces right, does the order tell the story? Repair with change, at most twice; say honestly what is still not good.").items() if v not in("",[],0,None)}
def clean():
    """Parts of films nobody touched for a month are made again when needed. What was paid for stays."""
    for f in KEEP.glob("part-*.mp4"):
        if time.time()-f.stat().st_mtime>30*86400: f.unlink(missing_ok=True)
    for f in HOME.glob("now-*"):
        if f.is_dir() and time.time()-f.stat().st_mtime>86400: shutil.rmtree(f,ignore_errors=True)
def act(p,d):
    if p=="/film/make": return make(d if isinstance(d,dict) else {})
