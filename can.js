// What it can do: the whole list with sentences to tap, always one press away, and a button for it under the answer when somebody asks.
(()=>{
let list=null,at=0,want=false;const W=()=>L.cn||[],f1=(t,a)=>(t||'').replace('{0}',a),mk=(t,c,x)=>el(t,c||'',x);
async function load(){try{list=(await(await fetch('/can/state')).json()).list}catch(e){}return list||[]}
function put(t,d){d&&d.close();const b=$('t');b.value=t;window.talk&&talk(true);typed();b.focus()}
function cards(d){const w=mk('div','cnl');(list||[]).forEach(x=>{const s=mk('section',x.k=='own'?'own':'');s.append(mk('h3','',x.t),mk('p','',x.s));if(x.off)s.append(mk('p','off',W()[3]));x.ex.forEach(t=>{const b=mk('button','',t);b.type='button';b.onclick=()=>put(t,d);s.append(b)});w.append(s)});return w}
async function open(){await load();let d=$('can');if(!d){d=mk('dialog');d.id='can';document.body.append(d);d.onclick=e=>{if(e.target==d)d.close()}}const h=mk('header'),t=mk('h2','',W()[0]),x=mk('button','x'),g=mk('button','gd',W()[4]);t.id='canh';d.setAttribute('aria-labelledby','canh');x.type=g.type='button';x.setAttribute('aria-label',L.close||'×');x.onclick=()=>d.close();g.onclick=()=>location='/guide#a1';h.append(t,x);d.replaceChildren(h,mk('p','n',W()[1]),cards(d),g);d.showModal();d.scrollTop=0}
window.canOpen=open;
const o=window.showItem;window.showItem=i=>{o&&o(i);if(i.kind=='task')want=false;if(i.kind=='do'&&i.screen&&i.screen.menu)want=true;if(i.kind=='end'&&want){want=false;const n=N[i.id];if(n.querySelector('.cnb'))return;const b=mk('button','cnb',W()[0]);b.type='button';b.onclick=open;n.append(b);n.scrollIntoView({block:'nearest'})}};
// one press away on the start page, and a different example in the empty box now and then
let b=null;setInterval(()=>{const q=$('quick');if(W().length&&q&&(!b||!b.isConnected)){b=mk('button','cn po',W()[0]);b.type='button';b.onclick=open;const s=$('guide');q.prepend(b);if(s&&!$('canb')){const c=mk('button','',W()[0]);c.id='canb';c.type='button';c.onclick=open;s.before(c)}}},600);
let ph='';setInterval(async()=>{const t=$('t');if(document.hidden||!t||t.value||document.activeElement==t||typeof busy!='function'||busy()||!W().length)return;if(!list)await load();const c=document.createElement('canvas').getContext('2d'),s=getComputedStyle(t),room=t.clientWidth-parseFloat(s.paddingLeft)-parseFloat(s.paddingRight)-4;c.font=s.fontSize+' '+s.fontFamily;const a=(list||[]).filter(x=>!x.off).flatMap(x=>x.ex.map(e=>f1(W()[2],e))).filter(e=>c.measureText(e).width<room);if(a.length)t.placeholder=a[(at+=7)%a.length]},9000);
})();
