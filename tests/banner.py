"""Draw the README banners: the lead hands work to three teammates, as steps on a flow chart. Uses the app's own drawings."""
import base64, io
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright
R=Path(__file__).resolve().parent.parent
def face(n,k):   # one of the four poses: 0 asleep, 1 at work, 2 hand up, 3 done
    a=Image.open(R/"art"/f"{n}.webp").convert("RGBA"); w,h=a.width//2,a.height//2; x,y=k%2*w,k//2*h; b=io.BytesIO(); a.crop((x,y,x+w,y+h)).save(b,"PNG"); return "data:image/png;base64,"+base64.b64encode(b.getvalue()).decode()
T={"en":("Backroom Crew","One sentence in.<br>Verified work out.","An AI crew that plans, works, checks itself and gets better, on your own PC","Segoe UI",("You","one sentence"),("The lead","plans and directs"),("Research","checked"),("Writing","at work"),("Files","checked"),("Final check","delivered")),
 "zh":("AI 伙计","一句话交代，<br>验收过的成品交到你手上","会规划、会动手、会自查的 AI 团队，<br>就在你自己的电脑上，越用越好","Microsoft YaHei UI",("你","一句话"),("领头的","规划和调度"),("小查","检查通过"),("小编","正在做"),("小管家","检查通过"),("总验收","交到你手上"))}
CSS="""*{box-sizing:border-box}body{margin:0;width:1280px;height:560px;position:relative;overflow:hidden;color:#fff;background:radial-gradient(900px 620px at 74% 46%,#1f5560,#12313a 55%,#0b2027)}
.g{position:absolute;inset:0;background-image:radial-gradient(#ffffff1c 1.3px,transparent 1.4px);background-size:26px 26px;-webkit-mask:linear-gradient(90deg,transparent 30%,#000 60%)}
.t{position:absolute;left:60px;top:0;height:560px;width:480px;display:flex;flex-direction:column;justify-content:center}.t b{font-size:30px;color:#ffd23f}.t h1{margin:16px 0 20px;line-height:1.18;font-weight:700}.t p{margin:0;font-size:20px;line-height:1.55;color:#c5dade;width:420px}
svg{position:absolute;inset:0}.n{position:absolute;border-radius:16px;background:linear-gradient(#1e4a55,#163740);box-shadow:0 14px 34px #0008,inset 0 0 0 2px #3b7480;text-align:center;padding:8px 8px 12px}.n img{display:block;margin:0 auto}.n b{display:block;font-size:17px;margin-top:5px}.n i{display:block;font-style:normal;font-size:14px;color:#9fd8c9}
.ok{box-shadow:0 14px 34px #0008,inset 0 0 0 2px #6fd39a}.on{box-shadow:0 0 34px #5fe0cf66,inset 0 0 0 2.5px #62e3d2}.on i{color:#62e3d2}.y{box-shadow:0 0 44px #ffd23f55,inset 0 0 0 3px #ffd23f}.y i{color:#ffe28a}"""
def node(x,y,w,c,img,h,t): return f'<div class="n {c}" style="left:{x}px;top:{y}px;width:{w}px"><img src="{img}" height="{h}">'+f'<b>{t[0]}</b><i>{t[1]}</i></div>'
line=lambda a,b,c,d,col,dash="":f'<path d="M{a} {b} C {(a+c)/2} {b} {(a+c)/2} {d} {c} {d}" fill="none" stroke="{col}" stroke-width="4" {dash}/><circle cx="{a}" cy="{b}" r="6" fill="{col}"/><circle cx="{c}" cy="{d}" r="6" fill="{col}"/>'
if __name__=="__main__":
    with sync_playwright() as p:
        b=p.chromium.launch(channel="chrome")
        for l,(name,big,small,font,you,lead,a,w,f,z) in T.items():
            g=b.new_page(viewport={"width":1280,"height":560},device_scale_factor=1.5); G,C="#6fd39a","#62e3d2"
            svg='<svg width="1280" height="560">'+line(772,280,846,102,G)+line(772,280,846,280,C,'stroke-dasharray="11 8"')+line(772,280,846,458,G)+line(1000,102,1074,280,G)+line(1000,280,1074,280,C,'stroke-dasharray="11 8"')+line(1000,458,1074,280,G)+'</svg>'
            art=node(572,170,200,"y",face("lead",1),150,lead)+node(846,26,154,"ok",face("research",3),96,a)+node(846,204,154,"on",face("writer",1),96,w)+node(846,382,154,"ok",face("files",3),96,f)+node(1074,192,164,"",face("lead",3),118,z)
            g.set_content(f'<style>{CSS}</style><body style="font-family:{font}"><div class="g"></div>{svg}{art}<div class="t"><b>{name}</b><h1 style="font-size:{46 if l=="en" else 40}px">{big}</h1><p>{small}</p></div></body>'); g.wait_for_timeout(300); g.screenshot(path=R/"docs"/f"banner-{l}.png"); g.close()
        b.close()
