"""Light, middle and strong models are told apart for every company, not only one. Lists and prices as seen in December 2026; no AI is called."""
import sys;from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent));import ai
def f(p,rows): ai.have["about"].update({p+"|"+m:dict(price=c,date=d,think=t) for m,c,d,t in rows}); return [r[0] for r in rows]
T=[("openai-codex","gpt-5.6-terra",[("gpt-5.6-terra",4.5,"2026-07-09",1),("gpt-6.3-astra",16,"2026-12-11",1),("gpt-6.2-sol",4,"2026-11-17",1),("gpt-6.1-terra",2,"2026-10-26",1),("gpt-6.1-sol",4,"2026-09-29",1),("gpt-6-luna",.2,"2026-09-22",1),("gpt-6-luna-900k",None,"",1),("gpt-5.6-luna",.45,"2026-07-09",1)],("gpt-6-luna","gpt-6.1-terra","gpt-6.2-sol")),
("anthropic","claude-sonnet-5-6",[("claude-fable-5-2",16,"2026-12-01",1),("claude-opus-5-6",8,"2026-12-01",1),("claude-opus-4-20250514",30,"2025-05-14",1),("claude-sonnet-5-6",4,"2026-12-01",1),("claude-sonnet-4-6",6,"2026-02-01",1),("claude-haiku-5-5",.2,"2026-11-01",1),("claude-haiku-4-5-20251001",2,"2025-10-01",1)],("claude-haiku-5-5","claude-sonnet-5-6","claude-opus-5-6")),
("gemini","gemini-3.8-flash",[("gemini-3.8-flash",3,"2026-11-01",1),("gemini-pro-latest",4.5,"2026-06-01",1),("gemini-2.5-flash-lite",.17,"2025-07-01",1),("gemini-3.5-flash-lite",.85,"2026-06-01",1),("gemini-3.1-pro-preview",4.5,"2026-02-01",1)],("gemini-3.5-flash-lite","gemini-3.8-flash","gemini-pro-latest")),
("deepseek","deepseek-flash",[("deepseek-v4-pro",.99,"2026-08-13",1),("deepseek-flash",.26,"2026-12-14",1)],("deepseek-flash","deepseek-flash","deepseek-v4-pro")),
("kimi-coding-cn","kimi-k3",[("kimi-k3",6,"2026-10-01",1),("kimi-k2.7-code",1.7,"2026-07-01",1),("kimi-k2.6",1.7,"2026-04-01",1)],("kimi-k2.7-code","kimi-k2.7-code","kimi-k3")),
("zai","glm-5.2",[("glm-5.2",2.15,"2026-06-01",1),("glm-5",1.55,"2026-02-01",1)],("glm-5","glm-5.2","glm-5.2")),
("alibaba","qwen3.8-max",[("qwen3.8-max",3,"2026-09-02",1),("qwen3.7-plus",.48,"2026-06-01",1),("qwen3.6-flash",.56,"2026-04-01",1),("MiniMax-M2.5",None,"",1)],("qwen3.7-plus","qwen3.7-plus","qwen3.8-max")),
("xai","grok-4.7",[("grok-4.7",3,"2026-10-01",1),("grok-4.3",1.56,"2026-04-01",1),("grok-4.20-0309-non-reasoning",1.56,"2026-03-09",0)],("grok-4.3","grok-4.7","grok-4.7")),
("openrouter","anthropic/claude-sonnet-5.6",[("anthropic/claude-opus-5.6",8,"2026-12-01",1),("anthropic/claude-sonnet-5.6",4,"2026-12-01",1),("anthropic/claude-haiku-5.5",.2,"2026-11-01",1),("openai/gpt-6-luna",.2,"2026-09-22",1),("qwen/qwen3.8-max-0902",3,"2026-09-02",1)],("anthropic/claude-haiku-5.5","anthropic/claude-sonnet-5.6","anthropic/claude-opus-5.6")),
("unknown shop","a-1",[("a-1",None,"",None),("b-2",None,"",None)],("","",""))]
bad=0
for steps,want,right in((["none","low","medium","high"],"high","high"),(["low","high","max"],"medium","low"),(["high","max"],"low","high"),(["none","medium"],"low","medium"),([],"high",""),(None,"max","max"),(["none"],"low","none"),(["low","medium"],"none","low")):
    ai.have["about"]["t|m"]=dict(steps=steps); got=ai.fit("t|m",want); ok=got==right; bad+=not ok; print("ok  " if ok else "FAIL","levels",steps,"wanted",want,"gets",got or "nothing")
for p,me,rows,want in T:
    got=tuple(ai.best(p,f(p,rows),me).values()); ok=got==want; bad+=not ok; print("ok  " if ok else "FAIL",p,"easy/normal/hard:",*got,"" if ok else f"wanted {want}")
sys.exit(bool(bad))
