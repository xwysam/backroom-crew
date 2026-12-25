"""Draw the README banners: a lead bead that hands work to three teammates on an abacus frame."""
from pathlib import Path
from playwright.sync_api import sync_playwright
R=Path(__file__).resolve().parent.parent
T={"en":("Backroom Crew","Plans, works, checks itself, gets better. On your own PC.","Segoe UI"),"zh":("AI 伙计","自己规划，自己验收，越用越好的 AI 团队","Microsoft YaHei UI")}
rod=lambda y,x,c:f'<path d="M560 210 C 680 210 660 {y} 780 {y} H1200" fill="none" stroke="#3d6a75" stroke-width="7"/>'+"".join(f'<rect x="{a}" y="{y-27}" width="64" height="54" rx="27" fill="{f}"/>' for a,f in zip(x,c))
Y,G,W="#ffd23f","#bfe0c4","#fff"
art='<svg viewBox="0 0 1200 420" width="1200" height="420" style="position:absolute;left:80px;top:0">'+rod(90,(830,902,1090),(G,G,Y))+rod(210,(830,1018,1090),(G,Y,W))+rod(330,(830,902,974),(G,G,G))+f'<circle cx="560" cy="210" r="52" fill="{Y}"/><circle cx="560" cy="210" r="20" fill="#17323a"/></svg>'
with sync_playwright() as p:
    b=p.chromium.launch(channel="chrome")
    for l,(name,line,font) in T.items():
        g=b.new_page(viewport={"width":1280,"height":420}); g.set_content(f'<body style="margin:0;background:#17323a;color:#fff;font-family:{font};height:420px;position:relative;overflow:hidden">{art}<div style="position:absolute;left:64px;top:0;height:420px;width:500px;display:flex;flex-direction:column;justify-content:center"><div style="font-size:{62 if l=="en" else 84}px;font-weight:700;line-height:1.1;white-space:nowrap">{name}</div><div style="font-size:27px;line-height:1.4;margin-top:18px;color:#c3d2d5;width:430px">{line}</div></div></body>'); g.screenshot(path=R/"docs"/f"banner-{l}.png"); g.close()
    b.close()
