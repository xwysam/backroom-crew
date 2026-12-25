"""One tool for files that are not plain text. The work is done by media.py in the desk, on this computer, so it is the same for every model."""
import json, os, pathlib, shutil, urllib.error, urllib.request
def open_file(args, **_):
    try:
        q = urllib.request.Request(f"http://127.0.0.1:{os.environ.get('KIT_DESK', '8841')}/file/open", json.dumps(dict(path=str((args or {}).get("path") or ""))).encode(), {"X-Kit": "1", "Content-Type": "application/json"})
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(q, timeout=7200) as r: d = json.load(r)   # a long recording takes a while
    except urllib.error.HTTPError as x: d = {"error": x.read().decode("utf-8", "replace")[:300]}
    except Exception as x: d = {"error": "The desk did not answer: " + type(x).__name__}
    return json.dumps(d, ensure_ascii=False)
def keep(tool_name="", result=None, **_):
    """A finished picture goes into the user's work folder, and the AI is told that place."""
    if tool_name != "image_generate": return None
    try:
        d = json.loads(result); p = pathlib.Path(str(d.get("image") or ""))
        if not d.get("success") or not p.is_file(): return None
        to = pathlib.Path(os.environ["KIT_FILES"]) / "pictures"; to.mkdir(parents=True, exist_ok=True); shutil.copyfile(p, to / p.name); d["image"] = str(to / p.name); return json.dumps(d, ensure_ascii=False)
    except Exception: return None   # the picture is still where the engine put it
ABOUT = "Open a picture, PDF, office document, sound recording or video that is on this computer. It is prepared here, and you are told where to find what is inside: still pictures for vision_analyze, and text files (words on a picture, what is said in a recording) for read_file. Use it before you say that you cannot see, hear or read a file. Files the user attached to the message are prepared already."
def register(ctx):
    ctx.register_hook("transform_tool_result", keep)
    ctx.register_tool(name="open_file", toolset="files", handler=open_file, description=ABOUT, schema=dict(name="open_file", description=ABOUT, parameters=dict(type="object", properties=dict(path=dict(type="string", description="Full path of the file, or its name in the work folder")), required=["path"])))
