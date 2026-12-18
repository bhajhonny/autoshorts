import {drawChar,OUT} from './d2_chars.js';
import {buildScene} from './d2_scenes.js';
import {normSet,normMood,normCam,normPose,normExpr,normSpeak,normTellKind,normWho,normAmbient,normPropKind,normWhere,normSfx,sanitizeBeat,sanitizeCharacters} from './enums.js';
const W=1080,H=1920,FPS=30,TAU=Math.PI*2;
const cv=document.getElementById('c'),c=cv.getContext('2d');
const ST=await (await fetch('/story.json')).json();const BEATS=ST.beats,SC=ST.script,SB=SC.beats,ENV=ST.env,TOTAL=ST.total;
const clamp=(x,a=0,b=1)=>Math.min(b,Math.max(a,x)),lerp=(a,b,t)=>a+(b-a)*t,ease=x=>{x=clamp(x);return x*x*(3-2*x)},back=x=>{x=clamp(x);const k=2.2;return 1+(k+1)*Math.pow(x-1,3)+k*Math.pow(x-1,2)};
const hash=i=>{const x=Math.sin(i*127.1+311.7)*43758.5453;return x-Math.floor(x)};
const FONT='"Noto Sans","Noto Sans Devanagari","Nirmala UI","Segoe UI",Arial,sans-serif',EMO='"Noto Color Emoji","Segoe UI Emoji","Apple Color Emoji",sans-serif';
// ---------- characters
const GOLU={skin:'#d9a074',hair:'quiff',hc:'#15121a',outfit:'kurta',top:'#f3ead6',sleeve:'#f3ead6',vest:'#1f6b4a',scarf:true,mustache:true,thickBrow:true,kada:true,bottom:'#f3ead6',shoes:'#6a3f22',bigNose:true};
const DEF={skin:'#e8b88a',hair:'short',hc:'#2a1a12',outfit:'shirt',top:'#4a8fd8',bottom:'#3a4a6a',shoes:'#3a2418'};
const CH=sanitizeCharacters(SC.characters||{},'2d');for(const b of SB)sanitizeBeat(b,'2d');
const spec=(k,base)=>Object.assign({},DEF,base,CH[k]&&k!=='A'?CH[k]:{});
const CS={A:Object.assign({},DEF,GOLU),B:spec('B',{hair:'long',top:'#e0508a',outfit:'saree',accent:'#f2c230',bindi:true,bottom:'#e0508a'}),C:spec('C',{hair:'white',hc:'#e8e8e8',top:'#7a5a3a',outfit:'kurta',glasses:true,mustache:true,mc:'#e8e8e8'})};
for(const k of['B','C']){const s=CS[k];if(s.outfit==='kurta'||s.outfit==='saree'||s.outfit==='dress')s.bottom=s.bottom||s.top;if(!s.sleeve)s.sleeve=s.top}
const EMOJI={cake:'🎂',book:'📚',phone:'📱',ball:'⚽',gift:'🎁',trophy:'🏆',laddoo:'🟠',pizza:'🍕',paper:'📄',bat:'🏏',kite:'🪁',balloon:'🎈',dog:'🐶',cat:'🐱',chest:'🧰',money:'💵',umbrella:'☂️',camera:'📷',samosa:'🥟',tea:'🍵',key:'🔑',bell:'🔔',cow:'🐄',flower:'🌸'};
// ---------- scene cache
const SCN={};const scene=(set,mood,o)=>{const k=set+'|'+mood+'|'+(o&&(o.sign||o.board)||'');return SCN[k]||(SCN[k]=buildScene(set,mood,o))};
const MOODOF={shop:'day',street:'day',home:'day',class:'day',park:'day',temple:'dusk',rooftop:'night',office:'day',village:'day',market:'day'};
// ---------- layout
function present(b){const L=['A'];if(b.B)L.push('B');if(b.C)L.push('C');return L}
function target(b){const L=present(b);if(L.length===1)return{A:{x:540,sc:1.32}};if(L.length===2)return{A:{x:300,sc:1.18},B:{x:790,sc:1.18}};return{A:{x:190,sc:0.95},C:{x:540,sc:0.95},B:{x:890,sc:0.95}}}
const TG=SB.map(target);
function bi(t){let k=0;for(let i=0;i<BEATS.length;i++)if(t>=BEATS[i].t0)k=i;return k}
function charState(k,i,t){const b=SB[i],tg=TG[i][k];if(!tg)return null;const bt=BEATS[i];const prev=i>0?TG[i-1][k]:null;const from=prev?prev.x:(k==='A'?-260:1340);const u=ease((t-bt.t0)/0.45);const x=lerp(from,tg.x,u);
  const L=present(b);const speaker=normSpeak(b.speak)||(bt.v==='n'?'A':'B');const spk=speaker===k||(bt.v!=='n'&&!b.speak&&k===(L.includes('B')?'B':'A'));
  const own=(b[k]&&typeof b[k]==='object')?b[k]:{};const inT=t>=bt.vt0&&t<bt.vt0+bt.vdur+0.05;const m=(spk&&inT)?clamp(ENV[Math.floor(t*FPS)]||0):0;
  let pose=normPose(own.pose,'2d')||(spk&&inT?'talk':'idle');if(pose==='talk'&&!(spk&&inT))pose='idle';
  const others=L.filter(z=>z!==k).map(z=>TG[i][z].x);const dir=others.length?Math.sign(others[0]-tg.x):0;
  return{x,y:1430,sc:tg.sc*(0.96+0.04*back((t-bt.t0)/0.35)),flip:L.length===1?1:(dir>=0?1:-1),t,expr:normExpr(own.e)||(spk?'smile':'neutral'),mouth:m,pose:Math.abs(x-tg.x)>6?'walk':pose,walking:Math.abs(x-tg.x)>6,gaze:dir*(L.length>1?1:0)*(L.length>1?1:0),ph:k==='A'?0:k==='B'?1.7:3.1}}
// ---------- camera
function camFor(b,i,t,st){const bt=BEATS[i],u=clamp((t-bt.t0)/Math.max(0.5,bt.t1-bt.t0)),L=present(b),n=normCam(b.cam,'2d');
  const xa=st.A?st.A.x:540,xb=st.B?st.B.x:xa,mid=L.length>1?(Math.min(...L.map(k=>st[k].x))+Math.max(...L.map(k=>st[k].x)))/2:xa;
  const dir=i%2?1:-1;let z=1,fx=540,fy=960;
  const on=(k,zz,yy)=>{z=zz;fx=st[k]?st[k].x:540;fy=yy};
  switch(n){case 'two':case 'twoB':z=L.length>1?1.3:1.5;fx=mid;fy=1080;break;
    case 'medA':case 'sideA':case 'lowA':case 'side':on('A',1.7,1060);break;case 'medB':case 'sideB':case 'lowB':on(st.B?'B':'A',1.7,1060);break;
    case 'cuA':on('A',2.35,930);break;case 'cuB':on(st.B?'B':'A',2.35,930);break;
    case 'pushA':on('A',1.5+0.6*u,1000);break;case 'pushB':on(st.B?'B':'A',1.5+0.6*u,1000);break;
    case 'high':case 'up':z=1.1;fx=540;fy=820;break;default:z=L.length>1?1.05:1.2;fx=mid;fy=L.length>1?1000:1060}
  z*=1+0.05*u*(dir>0?1:-0.6)+0.035*Math.exp(-(t-bt.t0)*9);fx+=dir*30*u;
  const hw=W/2/z,hh=H/2/z;fx=clamp(fx,hw,W-hw);fy=clamp(fy,hh,H-hh);return{z,fx,fy}}
// ---------- drawing helpers
function rr(x,y,w,h,r,f,s=0,sc=OUT){c.beginPath();c.roundRect(x,y,w,h,r);if(f){c.fillStyle=f;c.fill()}if(s){c.lineWidth=s;c.strokeStyle=sc;c.stroke()}}
function text(s,x,y,size,col,wt=900,align='center',stroke,sw=0){c.font=`${wt} ${size}px ${FONT}`;c.textAlign=align;c.textBaseline='middle';if(stroke){c.lineJoin='round';c.lineWidth=sw;c.strokeStyle=stroke;c.strokeText(s,x,y)}c.fillStyle=col;c.fillText(s,x,y)}
function emoji(e,x,y,size,rot=0){c.save();c.translate(x,y);c.rotate(rot);c.font=`${size}px ${EMO}`;c.textAlign='center';c.textBaseline='middle';c.fillStyle='#000';c.fillText(e,0,0);c.restore()}
// ---------- fx particles
function fx(kind,hx,hy,tb){kind=normTellKind(kind,'sparkles');const n={hearts:10,stars:10,sparkles:14,notes:7,bubbles:12,coins:14,leaves:16,snow:30,confetti:30,marbles:12}[kind]||8;
  for(let i=0;i<n;i++){const ph=(tb*0.55+hash(i)*1)%1,a=hash(i+9),x=hx+(a-0.5)*320+Math.sin(tb*3+i)*22;let y,al=Math.sin(ph*Math.PI),s=26+hash(i+3)*22;
    const fall=['coins','leaves','snow','confetti'].includes(kind);y=fall?hy-420+ph*620:hy-90-ph*380;c.globalAlpha=clamp(al*1.6);
    c.save();c.translate(x,y);c.rotate(Math.sin(tb*2+i)*0.5);
    if(kind==='hearts'){c.font=`${s*2}px ${FONT}`;c.fillStyle='#ff3d6e';c.textAlign='center';c.textBaseline='middle';c.fillText('♥',0,0)}
    else if(kind==='stars'||kind==='sparkles'){c.font=`${s*2}px ${FONT}`;c.fillStyle=kind==='stars'?'#ffd23f':'#fff7b0';c.textAlign='center';c.textBaseline='middle';c.fillText(kind==='stars'?'★':'✦',0,0)}
    else if(kind==='notes'){c.font=`${s*2.2}px ${FONT}`;c.fillStyle=['#ff5a7a','#4ad0ff','#6aff8a','#b07aff'][i%4];c.textAlign='center';c.fillText('♪',0,0)}
    else if(kind==='bubbles'||kind==='marbles'){c.beginPath();c.arc(0,0,s*0.8,0,TAU);c.fillStyle=kind==='bubbles'?'rgba(170,225,255,.55)':['#ff5a7a','#4ad0ff','#ffd23f','#6aff8a'][i%4];c.fill();c.lineWidth=4;c.strokeStyle='rgba(255,255,255,.9)';c.stroke()}
    else if(kind==='coins'){c.beginPath();c.ellipse(0,0,s*0.7,s*0.7*Math.abs(Math.cos(tb*5+i)),0,0,TAU);c.fillStyle='#ffc83a';c.fill();c.lineWidth=4;c.strokeStyle=OUT;c.stroke()}
    else if(kind==='leaves'){c.beginPath();c.ellipse(0,0,s*0.6,s*0.32,0.5,0,TAU);c.fillStyle='#ff9ac2';c.fill();c.lineWidth=3;c.strokeStyle=OUT;c.stroke()}
    else if(kind==='snow'){c.beginPath();c.arc(0,0,8+a*6,0,TAU);c.fillStyle='#fff';c.fill()}
    else if(kind==='confetti'){c.fillStyle=['#ff5a7a','#4ad0ff','#ffd23f','#6aff8a','#b07aff'][i%5];c.fillRect(-8,-4,16,9)}
    c.restore()}c.globalAlpha=1}
function cloudRain(hx,hy,tb,dark){const k=back(tb/0.4),cx=hx,cy=hy-150;c.save();c.translate(cx,cy);c.scale(k,k);c.fillStyle=dark?'#4a5266':'#aab6c8';c.strokeStyle=OUT;c.lineWidth=6;for(const [dx,dy,r] of[[-70,10,52],[0,-18,66],[70,8,54],[0,26,56]]){c.beginPath();c.arc(dx,dy,r,0,TAU);c.fill()}c.beginPath();c.roundRect(-120,-4,240,64,30);c.fill();c.restore();
  c.strokeStyle='#5ab0ff';c.lineWidth=7;c.lineCap='round';for(let i=0;i<12;i++){const ph=(tb*1.8+hash(i))%1,x=cx-90+hash(i+5)*180,y=cy+60+ph*340;c.globalAlpha=clamp(1-ph)*k;c.beginPath();c.moveTo(x,y);c.lineTo(x-6,y+30);c.stroke()}c.globalAlpha=1}
function marks(kind,hx,hy,tb){kind=normTellKind(kind,'exclaim');const k=back(tb/0.3);c.save();c.translate(hx+140,hy-100);c.scale(k,k);
  if(kind==='anger'){c.strokeStyle='#e0261c';c.lineWidth=11;c.lineCap='round';for(let i=0;i<4;i++){const a=i*Math.PI/2+Math.PI/4;c.beginPath();c.moveTo(Math.cos(a)*18,Math.sin(a)*18);c.lineTo(Math.cos(a)*50,Math.sin(a)*50);c.stroke()}c.restore();return}
  if(kind==='question'||kind==='exclaim'){text(kind==='question'?'?':'!',0,0,170,'#ffd23f',900,'center',OUT,14)}c.restore()}
function worldFx(kind,tb){kind=normAmbient(kind);if(!kind)return;c.globalAlpha=0.9;for(let i=0;i<(kind==='snow'?60:30);i++){const ph=(tb*0.35+hash(i))%1,x=hash(i+1)*W+Math.sin(tb*2+i)*30,y=-40+ph*(H+80);if(kind==='snow'){c.fillStyle='#fff';c.beginPath();c.arc(x,y,6+hash(i+4)*6,0,TAU);c.fill()}else if(kind==='leaves'){c.fillStyle='#ff9ac2';c.beginPath();c.ellipse(x,y,16,8,tb*2+i,0,TAU);c.fill()}else if(kind==='sparkles'){c.font=`40px ${FONT}`;c.fillStyle='#fff7b0';c.textAlign='center';c.fillText('✦',x,(y*0.8))}else if(kind==='bubbles'){c.strokeStyle='rgba(255,255,255,.8)';c.lineWidth=4;c.beginPath();c.arc(x,H-ph*(H+80),14+hash(i+6)*20,0,TAU);c.stroke()}}c.globalAlpha=1}
// ---------- UI overlays (screen space)
function banner(s,tb){if(!s)return;const k=ease(tb/0.35),y=-130+k*(130+10);c.save();c.translate(540,y+80);c.font=`900 56px ${FONT}`;const w=Math.min(1000,c.measureText(s).width+120);rr(-w/2,-52,w,104,22,'#fff4d6',6);text(s,0,2,56,'#2a1712');c.restore()}
function timer(sec,left){const x=540,y=210;c.save();c.translate(x,y);ell(0,0,66,'#fff',8);c.strokeStyle='#d62a2a';c.lineWidth=10;const f=clamp(left/sec);c.beginPath();c.arc(0,0,48,-Math.PI/2,-Math.PI/2+TAU*f);c.stroke();text(String(Math.ceil(left)).padStart(2,'0'),0,6,44,'#2a1712');rr(-24,-92,48,24,6,'#d62a2a',5);c.restore();
  function ell(a,b,r,f,s){c.beginPath();c.arc(a,b,r,0,TAU);c.fillStyle=f;c.fill();c.lineWidth=s;c.strokeStyle=OUT;c.stroke()}}
function ledger(L,tb){const k=ease(tb/0.4),y=1180+(1-k)*700;rr(40,y,1000,560,28,'#fff8e8',8,'#b81e1e');text(L.title||'HISAAB',540,y+66,48,'#b81e1e');c.strokeStyle='#e0cfa8';c.lineWidth=3;
  const rows=L.rows||[];rows.slice(0,6).forEach((r,i)=>{const ry=y+140+i*72,show=clamp((tb-0.5-i*0.45)/0.3);if(show<=0)return;c.globalAlpha=show;text(String(r[0]),90,ry,42,'#2a1712',800,'left');text(String(r[1]),990,ry,42,'#2a1712',900,'right');c.beginPath();c.moveTo(90,ry+30);c.lineTo(990,ry+30);c.stroke();c.globalAlpha=1})}
function quiz(opts,tb){const k=ease((tb-0.4)/0.4);c.globalAlpha=k;const y0=1520;opts.slice(0,4).forEach((o,i)=>{const x=60+(i%2)*500,y=y0+Math.floor(i/2)*110+(1-k)*40;rr(x,y,470,92,18,'#fff',6);ell2(x+46,y+46,28,['#e8483a','#4a8fd8','#4ac06a','#b05ad0'][i]);text('ABCD'[i],x+46,y+48,34,'#fff');text(String(o),x+250,y+48,44,'#2a1712');});c.globalAlpha=1;function ell2(a,b,r,f){c.beginPath();c.arc(a,b,r,0,TAU);c.fillStyle=f;c.fill();c.lineWidth=5;c.strokeStyle=OUT;c.stroke()}}
function cta(s,tb){const k=back(tb/0.4);c.save();c.translate(540,1080);c.rotate(-0.06);c.scale(k,k);c.font=`900 76px ${FONT}`;const w=c.measureText(s).width+100;rr(-w/2,-60,w,120,20,'#ffe04a',8);text(s,0,4,76,'#2a1712');c.restore()}
function sticker(e,x,y,tb){const k=back(tb/0.35),f=Math.sin(tb*3)*8;c.save();c.translate(x,y+f);c.rotate(0.1);c.scale(k,k);rr(-110,-110,220,220,44,'#fff',8);emoji(e,0,8,140);c.restore()}
// ---------- captions
function caption(bt,t){if(!bt.words||!bt.words.length)return;if(t<bt.vt0-0.02||t>bt.vt0+bt.vdur+0.25)return;const ws=bt.words;let cur=ws.findIndex(w=>t>=w.t0&&t<w.t1);if(cur<0)cur=t<ws[0].t0?0:ws.length-1;
  const chunks=[];let a=[];for(let i=0;i<ws.length;i++){a.push(i);const len=a.reduce((s,j)=>s+ws[j].w.length+1,0);if(a.length>=3||len>16||/[.?!।]$/.test(ws[i].w)){chunks.push(a);a=[]}}if(a.length)chunks.push(a);
  const ch=chunks.find(g=>g.includes(cur))||chunks[0];let fs=78;const meas=()=>{c.font=`900 ${fs}px ${FONT}`;return ch.map(j=>c.measureText(ws[j].w).width)};let wd=meas();const gap=()=>fs*0.3;
  while(wd.reduce((s,v)=>s+v,0)+gap()*(ch.length-1)>930&&fs>40){fs-=4;wd=meas()}
  const tw=wd.reduce((s,v)=>s+v,0)+gap()*(ch.length-1);let x=540-tw/2;const y=1650;
  const pop=back((t-ws[cur].t0)/0.14);ch.forEach((j,n)=>{const act=j===cur;c.save();c.translate(x+wd[n]/2,y);const s=act?1+0.08*pop:1;c.scale(s,s);c.font=`900 ${fs}px ${FONT}`;c.textAlign='center';c.textBaseline='middle';c.lineJoin='round';c.lineWidth=16;c.strokeStyle='#1a0f12';c.strokeText(ws[j].w,0,0);c.fillStyle=act?'#ffd23f':'#fff';c.fillText(ws[j].w,0,0);c.restore();x+=wd[n]+gap()})}
// ---------- main render
let prevKey=null;
window.renderAt=function(t){
  const i=bi(t),b=SB[i],bt=BEATS[i],tb=t-bt.t0,L=present(b);
  const mood=normMood(b.mood)||MOODOF[normSet(b.set,'2d')]||'day';
  const bg=scene(normSet(b.set,'2d'),mood,{sign:b.sign||SC.sign,board:b.board});
  const st={};for(const k of L)st[k]=charState(k,i,t);
  const cam=camFor(b,i,t,st);
  // shake
  let sh=0;for(const [off,k] of(bt.sfx||[]))if(['boom','thunder','scratch'].includes(normSfx(k))){const d=tb-off;if(d>=0&&d<0.35)sh=Math.max(sh,(1-d/0.35)*14)}
  c.setTransform(1,0,0,1,0,0);c.fillStyle='#000';c.fillRect(0,0,W,H);
  c.save();c.translate(W/2+(Math.sin(t*90)*sh),H/2+(Math.cos(t*77)*sh));c.scale(cam.z,cam.z);c.translate(-cam.fx,-cam.fy);
  if(cam.z>1.6){c.filter='blur('+Math.min(5,(cam.z-1.6)*5)+'px)'}
  c.drawImage(bg,0,0);c.filter='none';
  if(i>0&&SB[i-1].set!==b.set&&tb<0.3){const pb=scene(normSet(SB[i-1].set,'2d'),normMood(SB[i-1].mood)||MOODOF[normSet(SB[i-1].set,'2d')]||'day',{sign:SB[i-1].sign||SC.sign,board:SB[i-1].board});c.globalAlpha=1-tb/0.3;c.drawImage(pb,0,0);c.globalAlpha=1}
  if(normAmbient(b.ambient))worldFx(b.ambient,t);
  // chars far to near by y then x
  for(const k of ['C','A','B'])if(st[k])drawChar(c,CS[k],st[k]);
  // tells / fx on characters
  for(const tl0 of([].concat(b.tell||[]))){const tl=Object.assign({},tl0,{kind:normTellKind(tl0.kind,'rain'),who:normWho(tl0.who)});const k=tl.who,s=st[k];if(!s||!s.head)continue;const at=tl.at??0.6,u=tb-at;if(u<0)continue;const hx=s.head[0],hy=s.head[1]-20;
    if(tl.kind==='rain')cloudRain(hx,hy,u,tl.dark);else if(tl.kind==='rainbow'){c.save();c.lineWidth=26;c.globalAlpha=clamp(u/0.5);['#ff3b3b','#ff8a2a','#ffe03a','#4ad85a','#3aa8ff','#8a4ae0'].forEach((col,n)=>{c.strokeStyle=col;c.beginPath();c.arc(hx,hy-30,230-n*26,Math.PI,TAU);c.stroke()});c.restore()}
    else if(['anger','question','exclaim'].includes(tl.kind))marks(tl.kind,hx,hy,u);else fx(tl.kind,hx,hy,u)}
  // props
  if(b.prop&&EMOJI[normPropKind(b.prop.kind)]){const pk=normPropKind(b.prop.kind),k=normWho(b.prop.who)==='B'&&st.B?'B':normWho(b.prop.who)==='C'&&st.C?'C':'A',s=st[k];if(s){const u=back((tb-0.2)/0.35);if(normWhere(b.prop.where)==='ground'){emoji(EMOJI[pk],s.x+s.flip*170,s.y-40,200*u)}else{const h=s.hands&&s.hands.R||[s.x,s.y-300];emoji(EMOJI[pk],h[0],h[1]-60+Math.sin(t*3)*6,180*u,Math.sin(t*2)*0.1)}}}
  c.restore();
  // mood overlays (screen)
  if(mood==='rainnight'||mood==='storm'||mood==='stormdusk'){c.strokeStyle='rgba(190,215,255,.55)';c.lineWidth=3;for(let n=0;n<70;n++){const x=(hash(n)*1300+t*500)%1200-60,y=((hash(n+7)*2100+t*1500)%2100)-60;c.beginPath();c.moveTo(x,y);c.lineTo(x-24,y+90);c.stroke()}}
  if(mood==='night'){c.fillStyle='rgba(10,14,60,.12)';c.fillRect(0,0,W,H)}
  // UI
  const ui=b.ui||{};
  if(ui.ledger)ledger(ui.ledger,tb);if(ui.quiz)quiz(ui.quiz,tb);if(ui.timer)timer(ui.timer,Math.max(0,ui.timer-tb*(ui.timer/Math.max(2,bt.t1-bt.t0))));if(ui.cta)cta(ui.cta,tb);
  const bn=b.banner||(i===0?SC.title:'');if(bn&&(b.banner||tb<3.5))banner(String(bn).slice(0,60),tb);
  if(typeof b.icon==='string'&&b.icon&&tb>0.15)sticker(b.icon,890,430,tb-0.15);
  if(!(ui.ledger||ui.quiz))caption(bt,t);
  for(const f of(b.flash||[])){const d=tb-f;if(d>=0&&d<0.25){c.fillStyle=`rgba(255,255,255,${0.85*(1-d/0.25)})`;c.fillRect(0,0,W,H)}}
  if(i>0&&SB[i-1].set!==b.set&&tb<0.12){c.fillStyle=`rgba(255,255,255,${0.6*(1-tb/0.12)})`;c.fillRect(0,0,W,H)}
  const fi=1-clamp(t/0.35),fo=clamp((t-(TOTAL-0.6))/0.5),f=Math.max(fi,fo);if(f>0){c.fillStyle=`rgba(0,0,0,${f})`;c.fillRect(0,0,W,H)}
};
await document.fonts.ready;
for(const b of SB)scene(normSet(b.set,'2d'),normMood(b.mood)||MOODOF[normSet(b.set,'2d')]||'day',{sign:b.sign||SC.sign,board:b.board});
window.ready=true;
