// How the assistant does it: every step of the present job as a small scene, part after part, while it happens and once more afterwards.
(()=>{
const box=el('section'),IMG=/\.(png|jpe?g|webp|gif)$/i,calm=()=>matchMedia('(prefers-reduced-motion:reduce)').matches;box.id='show';box.hidden=true;$('cw').querySelector('main').before(box);
let list=[],at=-1,seen=new Set(),timer=0,task=0,live_=false,shut=false,follow=true,sig='',tick=[];
const fresh_=i=>i.busy||Date.now()/1000+(off||0)-i.t<20,scn=i=>{const p=(i.screen||{}).parts||[];return{k:i.file&&IMG.test(i.file)?'img':p.length?p[0].i=='step'?'flow':p[0].i=='hit'?'web':'list':(i.screen||{}).k||'tool',p}},
 need=i=>{const {p}=scn(i);return calm()?900:Math.min(9000,1500+p.length*650)};
const mk=(t,c,x)=>el(t,c||'',x),L_=()=>L.sh||{},later=(f,ms)=>tick.push(setTimeout(f,ms));
function say(i){return i.text.split('\n')[0]}
// one part after the other
function deal(host,nodes,quick){nodes.forEach((n,j)=>{host.append(n);if(quick||calm())return n.classList.add('in');later(()=>{n.classList.add('in');host.scrollTo({top:n.offsetTop-host.clientHeight+n.offsetHeight+14,behavior:'smooth'})},250+j*650)})}
function scene(i,quick){const w=mk('div','sc'),{k,p}=scn(i),g=L_();w.dataset.k=k;
 if(k=='flow'){deal(w,p.flatMap((x,j)=>{const n=mk('div','shn'),a=mk('span','no',j+1),t=mk('div'),who=B.agents.find(b=>b.name==x.w);t.append(mk('b','',x.v),mk('span','',[x.w,x.g].filter(Boolean).join(' · ')));n.append(a,t);if(who){const f=mk('i','fa');f.style.backgroundImage='url(/art/'+(['research','writer','files'].includes(who.art)?who.art:'extra1')+'.webp)';n.append(f)}if(j&&x.a.length&&!x.a.includes(j))n.classList.add('side');return[n]}),quick)}
 else if(k=='web'||k=='list'){if(k=='web')w.append(mk('div','bar',(i.screen||{}).h||''));const u=mk('div','ls');w.append(u);deal(u,p.map(x=>{const n=mk('div','shp '+x.i),t=mk('div'),v=(g.v||{})[x.i],a=(g.g||{})[x.g];if(x.i=='hit')t.append(mk('b','',x.v),mk('span','',x.w));else{t.append(mk('span','',[v,a].filter(Boolean).join(' ')));if(x.v)t.append(mk('b','',x.v))}n.append(mk('i'),t);return n}),quick)}
 else if(k=='img'){const m=mk('img');m.src='/file/'+encodeURIComponent(i.file);m.alt='';w.append(m)}
 else{const v={...(i.screen||{k:'tool',h:i.text,b:''})};delete v.parts;if(!v.shot&&!v.h)v.h=say(i);if(v.k=='tool')v.b='';if(!quick)v.live=1;paint(w,v)}
 return w}
function dots(){const d=mk('div','dt');list.slice(-24).forEach(id=>{const i=I[id],n=list.indexOf(id),b=mk('button',(i.busy?'w':i.bad?'x':'')+(n==at?' on':''));b.type='button';b.setAttribute('aria-label',(n+1)+'. '+say(i));b.onclick=()=>{follow=false;go(n)};d.append(b)});return d}
function draw(quick){const i=I[list[at]],g=L_();if(!i){box.hidden=true;return}const s0=JSON.stringify([i.id,i.busy,i.bad,i.text,i.file,i.screen,list.length,shut,busy()&&s.chat==chat]);if(s0==sig&&!quick)return;const same=box.dataset.id==i.id&&box.dataset.p==JSON.stringify(scn(i));sig=s0;box.hidden=false;box.classList.toggle('shut',shut);
 const h=mk('header'),t=mk('button','tt',shut?f_(g.again,list.length):f_(g.title,at+1,list.length));t.type='button';t.onclick=()=>{if(shut){shut=false;replay()}else{shut=true;stop();sig='';draw()}};t.setAttribute('aria-expanded',!shut);h.append(t);
 if(!shut){const r=mk('button','re');r.type='button';r.setAttribute('aria-label',g.replay);r.title=g.replay||'';r.onclick=replay;h.append(r)}
 const c=mk('p','cp',(i.name?i.name+': ':'')+say(i));c.className='cp'+(i.busy?' w':i.bad?' x':'');
 if(same&&!shut&&box.querySelector('.sc')){box.querySelector('header').replaceWith(h);box.querySelector('.cp').replaceWith(c);box.querySelector('.dt').replaceWith(dots());return}
 tick.forEach(clearTimeout);tick=[];box.dataset.id=i.id;box.dataset.p=JSON.stringify(scn(i));if(shut){box.replaceChildren(h);return}
 const o=[h,scene(i,quick),c];if(scn(i).k=='flow'){const b=mk('button','op',L.fc_t);b.type='button';b.onclick=()=>fc(true);c.append(' ',b)}box.replaceChildren(...o,dots())}
const f_=(t,...a)=>(t||'').replace(/\{(\d)\}/g,(_,n)=>a[n]??'');
function stop(){clearTimeout(timer);timer=0}
function go(n){stop();if(n<0||n>=list.length)return;at=n;sig='';box.dataset.id='';draw();timer=setTimeout(next,need(I[list[n]])/(list.length-n>4&&follow?2:1))}
function next(){timer=0;const i=I[list[at]];if(!i)return;if(at<list.length-1)return go(at+1);follow=true;if(!(busy()&&s.chat==chat))timer=setTimeout(()=>{if(at==list.length-1&&!(busy()&&s.chat==chat)){shut=true;sig='';draw()}},$('plan').hidden?7000:1200)}
function replay(){shut=false;follow=true;go(0)}
window.showItem=i=>{if(i.kind=='task'){if(i.id!=task){task=i.id;stop();list=[];at=-1;shut=false;sig='';box.hidden=true;box.dataset.id=''}return}
 if(i.kind=='end'&&list.length){if(!timer&&at==list.length-1)next();return}
 if(i.kind!='do'||(i.screen||{}).menu)return;const had=list.includes(i.id);if(!had){list.push(i.id);if(!fresh_(i)){at=list.length-1;shut=true;clearTimeout(showItem.t);showItem.t=setTimeout(()=>{sig='';draw()},60);return}if(shut&&at<list.length-1)shut=false}
 if(!had&&!timer&&(follow||at<0))go(list.length-1);else if(list[at]==i.id){draw();if(!i.busy&&scn(i).p.length&&follow){stop();timer=setTimeout(next,need(i))}}else if(!shut){const d=box.querySelector('.dt');d&&d.replaceWith(dots())}};
// phone: a chart that waits is what one sees first
let was='';const top_=()=>{const c=$('cw'),p=$('plan'),k=document.documentElement.classList.contains('zoom')&&!p.hidden&&p.parentNode==c?chat+(P||{}).id:'';if(k&&k!=was)requestAnimationFrame(()=>{c.scrollTop+=p.getBoundingClientRect().top-c.getBoundingClientRect().top-110});was=k};if(PH)new MutationObserver(top_).observe(document.documentElement,{attributes:true,attributeFilter:['class']}),new MutationObserver(top_).observe($('plan'),{attributes:true,attributeFilter:['hidden']});
window.showClear=()=>{stop();list=[];at=-1;task=0;box.hidden=true;box.dataset.id='';sig=''};
})();
