// What the assistant needs from the user before it can go on: one row, one button. It uses the desk's own page (panel.html).
(()=>{
const box=()=>$('need'),IC={link:'M9 5H5v14h14v-4M13 4h7v7M20 4l-9 9',download:'M12 4v11M7.500 10.500L12 15l4.500-4.500M5 19.500h14',ability:'M12 3.500v7M7 6.500a7.500 7.500 0 1 0 10 0',page:'M4 5h16v14H4zM4 9.500h16',service:'M9 7V3.500M15 7V3.500M6.500 7h11v4a5.500 5.500 0 0 1-11 0zM12 16.500V21',file:'M6 3.500h8l4 4v13H6zM14 3.500v4h4',choice:'M5 7h14M5 12h14M5 17h9',text:'M5 19h14M6 15.500L16.500 5l2.500 2.500L8.500 18H6z',yes:'M5 12.500l4.500 4.500L19 7.500'};
const b_=(t,c,fn)=>{const b=el('button',c||'',t);b.type='button';b.onclick=async()=>{b.disabled=true;try{await fn(b)}finally{b.disabled=false}};return b};
const put=(i,d)=>send('/need/do',{chat,id:i.id,...d}).then(r=>{if(!r&&box()){const e=box().querySelector('.bad');e.textContent=$('err').textContent;$('err').hidden=true}return r});
let sig='';
function row(i){const r=el('li',i.state),ic=el('i'),t=el('div','t'),g=el('div','g');ic.innerHTML=`<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${i.state=='done'?IC.yes:IC[i.kind]}"/></svg>`;t.append(el('b','',i.title));if(i.why&&i.state!='done')t.append(el('span','',i.why));
 const from=i.kind=='download'?f('nd_from',i.host)+(i.size?', '+i.size:''):i.kind=='link'||i.kind=='service'?i.host:'',pc=PH&&(i.kind=='page'||i.kind=='service'||i.pc);if(!['done','no'].includes(i.state)){if(from)t.append(el('span','h',from));if(pc)t.append(el('span','h',L.nd_pc))}
 r.append(ic,t,g);if(i.state=='done'||i.state=='no'){g.append(el('em','',i.state=='no'?L.nd_no:i.answer||L.nd_ok));return r}
 const open=()=>{if(i.kind=='link'&&PH&&!i.pc)window.open(i.url,'_blank','noopener,noreferrer');return put(i,{how:'open',here:PH&&!i.pc})},label=i.button;
 if(i.kind=='link'||i.kind=='page'){const o=i.kind=='link'?label||f('nd_go',i.host):label||L.nd_page;if(i.state=='open')g.append(b_(L.nd_ok,'main',()=>put(i,{how:'done'})),b_(L.nd_again,'',open));else g.append(b_(o,'main',open))}
 else if(i.kind=='service'){if(i.state=='open')t.append(el('span','h',L.li_login));g.append(b_(i.state=='open'?L.nd_again:label||f('nd_join',i.name),i.state=='open'?'':'main',open))}
 else if(i.kind=='choice')i.options.forEach(o=>g.append(b_(o,'main',()=>put(i,{how:'done',text:o}))));
 else if(i.kind=='text'){const q=el('form','q'),x=el('input'),b=el('button','main',L.nd_send);x.setAttribute('aria-label',i.title);x.maxLength=2000;q.append(x,b);q.onsubmit=e=>{e.preventDefault();x.value.trim()?put(i,{how:'done',text:x.value}):x.focus()};g.append(q)}
 else if(i.kind=='file'){const x=el('input');x.type='file';x.multiple=true;x.hidden=true;const b=b_(label||L.nd_file,'main',()=>x.click());x.onchange=async()=>{if(!x.files.length)return;b.disabled=true;b.textContent=L.nd_up;const ids=[];for(const f of x.files){try{const j=await(await fetch('/attach?name='+encodeURIComponent(f.name),{method:'POST',headers:{'X-Kit':'1'},body:f})).json();if(j.error)throw j.error;ids.push(j.id)}catch(e){box().querySelector('.bad').textContent=typeof e=='string'?e:L.lost}}if(!ids.length||!await put(i,{how:'done',files:ids})){b.disabled=false;b.textContent=label||L.nd_file}};g.append(x,b)}
 else g.append(b_(label||L[{download:'nd_dl',ability:'nd_on',yes:'nd_yes'}[i.kind]],'main',()=>put(i,{how:'done'})));
 g.append(b_(L.nd_no,'no',()=>put(i,{how:'no'})));return r}
window.needs=(x,force)=>{if(x)NEEDS=x;const n=NEEDS[chat],e=box();if(!e||!L._code)return;const s=JSON.stringify([n,L._code,chat]);if(s==sig&&!force)return;const typed_=e.querySelector('input:not([type=file])'),keep=typed_&&typed_.value;sig=s;e.hidden=!n;document.documentElement.classList.toggle('needy',!!n);if(!n)return e.replaceChildren();
 const h=el('header'),ul=el('ul'),bad=el('p','bad');bad.setAttribute('role','alert');h.append(el('h2','',n.note||f('nd_t',n.items.length)),el('p','',L.nd_wait));ul.append(...n.items.map(row));e.replaceChildren(h,ul,bad);if(keep){const y=e.querySelector('input:not([type=file])');if(y)y.value=keep}you()};
window.needs();
})();
