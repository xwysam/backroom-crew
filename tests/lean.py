"""Less luggage: what is cut from a request, in all three shapes, and what must stay. No engine, no cost."""
import sys
from pathlib import Path
R=Path(__file__).resolve().parent.parent; sys.path.insert(0,str(R/"plugins"/"kit-meter")); import slim; bad=[]
def check(n,ok): print("ok  " if ok else "FAIL",n,flush=True); ok or bad.append(n)
S="""You are Hermes Agent. Be direct.

For help with Hermes Agent itself — read the docs so you don't guess or invent workarounds.

# Finishing the job
Do it. Reporting a blocker is always better than inventing a result.

# Parallel tool calls
Batch them.

When you work out a non-trivial workflow, record it with skill_manage for future reuse.

## Mid-turn user steering
Marker (replayed copies in earlier history are already handled).

You're responding through an API server. Use a path instead of a MEDIA: tag.

## Skills
Before replying, scan the skills below. You MUST. Then update it before finishing.

<available_skills>
  - pdf: PDF files
</available_skills>

Only proceed without loading a skill if genuinely none are relevant to the task.

Active Hermes profile: default. More.

Current working directory: C:\\work
Shell: on this Windows host your terminal is bash.

You are Writer. The user's rules stay."""
T=["read_file","write_file","delegate_task","skill_manage","skill_view","skills_list","web_search","terminal","vision_analyze","open_tools","plan_work","remember","open_file","board_add","computer_use"]; names=lambda r:[slim.name(t) for t in r.get("tools",[])]
def ask(shape):
    if shape=="messages": return dict(model="m",messages=[dict(role="system",content=S),dict(role="user",content=S)],tools=[dict(type="function",function=dict(name=n)) for n in T],tool_choice="auto")
    if shape=="chatgpt": return dict(model="m",instructions=S,input=[dict(role="user",content="hi")],tools=[dict(type="function",name=n) for n in T],tool_choice="auto",parallel_tool_calls=True)
    return dict(model="m",system=[dict(type="text",text=S,cache_control=dict(type="ephemeral"))],messages=[dict(role="user",content="hi")],tools=[dict(name=n) for n in T])
text=lambda r:r.get("instructions") or (r["system"][0]["text"] if "system" in r else r["messages"][0]["content"])
for shape in("messages","chatgpt","claude"):
    q=ask(shape); a={k:slim.slim(q,k) for k in("chat","card","chk","pick")}; t={k:text(r) for k,r in a.items()}
    check(shape+": who the member is and the user's rules always stay",all(x.endswith("You are Writer. The user's rules stay.") and "Current working directory" in x for x in t.values()))
    check(shape+": the lead keeps its team, its skills and being interrupted",{"plan_work","open_tools","skill_view","terminal"}<=set(names(a["chat"])) and "Mid-turn" in t["chat"] and "- pdf" in t["chat"] and "skill_manage" not in names(a["chat"]))
    check(shape+": a member keeps its tools and skills",{"read_file","write_file","terminal","skill_view","skills_list","web_search","vision_analyze","open_tools","remember","open_file"}==set(names(a["card"])) and "- pdf" in t["card"] and "Finishing the job" in t["card"] and "You MUST" not in t["card"])
    check(shape+": a checker can look but gets nothing that writes",set(names(a["chk"]))=={"read_file","open_file","open_tools"} and "Skills" not in t["chk"] and "Shell:" not in t["chk"])
    check(shape+": choosing a member needs no tools at all","tools" not in a["pick"] and "tool_choice" not in a["pick"])
    check(shape+": the request that came in is left as it was",q==ask(shape))
    m={"messages":lambda q:q["messages"][0].update(content=S+slim.tag(["web"])),"chatgpt":lambda q:q.update(instructions=S+slim.tag(["web"])),"claude":lambda q:q["system"][0].update(text=S+slim.tag(["web"]))}; q=ask(shape); m[shape](q); r=slim.slim(q,"card"); check(shape+": a step gets only the domains it was given",{"web_search","open_tools","write_file"}<=set(names(r)) and not {"terminal","vision_analyze"}&set(names(r)) and "tool domains" not in text(r))
    check(shape+": a domain that was opened is there from then on","terminal" in names(slim.slim(q,"card",["commands"])) and "delegate_task" in names(slim.slim(ask(shape),"chat",["team"])))
    check(shape+": a member cannot open what belongs to the lead",not {"computer_use","delegate_task","board_add"}&set(names(slim.slim(q,"card",["screen","team","board"]))))
big="<available_skills>\n  - loose-one: About it\n  creative:\n"+"".join(f"    - skill{n}: {'words '*12}\n" for n in range(50))+"  office:\n    - pdf: PDF files\n</available_skills>"; o=slim.lean(big,"card"); check("many skills are first shown by name only, in their kinds",len(o)<len(big)/5 and "creative: skill0, skill1" in o and "office: pdf" in o and "loose-one" in o and "words" not in o and "skills_list(category)" in o)
check("the user's own words are never touched",slim.slim(ask("messages"),"chk")["messages"][1]["content"]==S)
check("cached parts keep their mark",slim.slim(ask("claude"),"card")["system"][0]["cache_control"]["type"]=="ephemeral")
check("the same work always gets the same text, so that it can be reused",slim.slim(ask("chatgpt"),"card")==slim.slim(ask("chatgpt"),"card"))
check("changed words in Hermes break nothing",slim.lean("Something new.","card")=="Something new.")
check("kinds are told apart",[slim.kind(x,{"later"}) for x in("chat_1","card_2","chk_3","pick_4","later","other")]==["chat","card","chk","pick","card",""])
sys.exit(bool(bad))
