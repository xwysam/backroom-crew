"""Skills from the engine and from other people. Runs in the engine's Python. Prints one JSON line. Nothing is installed without passing the engine's own safety check."""
import contextlib, io, json, re, shutil, sys
from pathlib import Path
def ident(q):
    """A GitHub page's address becomes the name the engine uses; anything else stays as it is."""
    q=q.strip().rstrip("/"); m=re.match(r"https?://github\.com/([\w.-]+)/([\w.-]+?)(?:\.git)?(?:/(?:tree|blob)/[^/]+/(.+?))?$",q)
    if not m: return q
    return "/".join(x for x in(m[1],m[2],re.sub(r"/?SKILL\.md$","",m[3] or "")) if x)
def search(q):
    from hermes_cli.skills_hub import _sources
    from tools.skills_hub_search import unified_search
    return [dict(id=r.identifier,name=r.name,about=r.description or "",source=r.source,trust=r.trust_level) for r in unified_search(q,_sources(),limit=12)]
def look(q):
    """Fetch a skill into quarantine, read it and scan it. Nothing is installed."""
    from hermes_cli.skills_hub import _resolve_source_meta_and_bundle, _scan_quarantined, _sources
    from rich.console import Console
    from tools.skills_guard import should_allow_install
    from tools.skills_hub import HubLockFile, ensure_hub_dirs
    from tools.skills_hub_install import discard_quarantine, quarantine_bundle
    if Path(q).is_absolute(): return local(Path(q))
    ensure_hub_dirs(); i=ident(q); meta,b,src=_resolve_source_meta_and_bundle(i,_sources())
    if not b: return dict(error="none")
    q_=quarantine_bundle(b)
    try:
        r=_scan_quarantined(Console(file=io.StringIO()),q_,b,meta,i,src); ok,_=should_allow_install(r); t=(q_/"SKILL.md").read_text(encoding="utf-8",errors="replace") if (q_/"SKILL.md").exists() else ""
        return dict(id=i,name=b.name,about=about(t) or (meta and meta.description or ""),files=sorted(b.files),verdict=r.verdict,trust=r.trust_level,ok=bool(ok),have=bool(HubLockFile().get_installed(b.name)),text=t[:6000],why=why(r))
    finally: discard_quarantine(q_)
def about(t):
    from agent.skill_utils import parse_frontmatter
    return str(parse_frontmatter(t)[0].get("description") or "")
def why(r): return [dict(what=f.description,where=f"{f.file}:{f.line}",line=str(f.match or "")[:160]) for f in r.findings if f.severity in("critical","high","medium")][:8]
def local(d):
    """A skill another assistant on this computer already uses: scanned the same way, only something dangerous is refused."""
    from tools.skills_guard import scan_skill, should_allow_install
    r=scan_skill(d,trust_level="trusted"); ok,_=should_allow_install(r); t=(d/"SKILL.md").read_text(encoding="utf-8",errors="replace"); fs=[f for f in d.rglob("*") if f.is_file()]
    return dict(id=str(d),name=name(t,d),about=about(t),files=sorted(f.relative_to(d).as_posix() for f in fs)[:200],verdict=r.verdict,trust="own",ok=bool(ok) and sum(f.stat().st_size for f in fs)<50<<20,have=False,text=t[:6000],why=why(r))
def name(t,d):
    from agent.skill_utils import parse_frontmatter
    return re.sub(r"[^a-z0-9._-]+","-",str(parse_frontmatter(t)[0].get("name") or d.name).lower()).strip("-.")[:64]
def home():
    from hermes_constants import get_hermes_home
    return Path(get_hermes_home())/"skills"/"mine"
def bring(q):
    d=Path(q); x=local(d); to=home()/x["name"]
    if not x["ok"] or to.exists() or not x["name"]: return dict(ok=False,error="refused")
    if any(f.is_symlink() for f in d.rglob("*")): return dict(ok=False,error="refused")
    shutil.copytree(d,to,ignore=shutil.ignore_patterns(".git","node_modules","__pycache__",".env*")); return dict(ok=True,name=x["name"])
def drop(n):
    to=(home()/n).resolve()
    if to.parent!=home().resolve() or not to.is_dir(): return dict(ok=False)
    shutil.rmtree(to); return dict(ok=True)
def add(i):
    from hermes_cli.skills_hub import do_install
    from rich.console import Console
    from tools.skills_hub import HubLockFile
    names=lambda:{x["name"] for x in HubLockFile().list_installed()}; was=names(); o=io.StringIO(); do_install(ident(i),console=Console(file=o,width=200),skip_confirm=True); new=names()-was; print(o.getvalue()[-600:],file=sys.stderr); return dict(ok=bool(new),name=next(iter(new),""),**({} if new else dict(error="refused")))
def remove(n):
    from tools.skills_hub_install import uninstall_skill
    ok,said=uninstall_skill(n); return dict(ok=ok,said=said)
if __name__=="__main__":
    with contextlib.redirect_stdout(io.StringIO()):
        try: d=dict(search=search,look=look,add=add,remove=remove,bring=bring,drop=drop)[sys.argv[1]](sys.argv[2] if len(sys.argv)>2 else "")
        except Exception as x: print(type(x).__name__,x,file=sys.stderr); d=dict(error=type(x).__name__)
    print("\n"+json.dumps(d))
