// Flat 2D cartoon characters: front view, thick outline, big head, expressive face, 2-bone arms
import {normExpr,normPose,normHair,normOutfit} from './enums.js';
export const OUT='#2a1712',LW=6;
const TAU=Math.PI*2,sin=Math.sin,cos=Math.cos;
const clamp=(x,a,b)=>Math.min(b,Math.max(a,x));
function ell(c,x,y,rx,ry,fill,stroke=LW,rot=0){c.beginPath();c.ellipse(x,y,Math.max(0.1,rx),Math.max(0.1,ry),rot,0,TAU);if(fill){c.fillStyle=fill;c.fill()}if(stroke){c.lineWidth=stroke;c.strokeStyle=OUT;c.stroke()}}
function rr(c,x,y,w,h,r,fill,stroke=LW){c.beginPath();c.roundRect(x,y,w,h,r);if(fill){c.fillStyle=fill;c.fill()}if(stroke){c.lineWidth=stroke;c.strokeStyle=OUT;c.stroke()}}
function shade(hex,k){const n=parseInt(hex.slice(1),16);let r=n>>16,g=n>>8&255,b=n&255;const f=k<0?0:255,p=Math.abs(k);r=Math.round((f-r)*p+r);g=Math.round((f-g)*p+g);b=Math.round((f-b)*p+b);return'#'+((1<<24)+(r<<16)+(g<<8)+b).toString(16).slice(1)}
let checker=null;function checkerPat(c){if(checker)return checker;const k=document.createElement('canvas');k.width=k.height=24;const g=k.getContext('2d');g.fillStyle='#d0262c';g.fillRect(0,0,24,24);g.fillStyle='#fff';g.fillRect(0,0,12,12);g.fillRect(12,12,12,12);checker=c.createPattern(k,'repeat');return checker}

export const EXPR={
  neutral:{ba:0,bl:0,sm:0.25,lid:0,es:1},smile:{ba:-4,bl:-6,sm:0.9,lid:0.12,es:1},happy:{ba:-4,bl:-8,sm:1,lid:0.15,es:1},
  sad:{ba:-15,bl:3,sm:-0.7,lid:0.25,es:1},worry:{ba:-13,bl:-6,sm:-0.3,lid:0,es:1.05,sweat:1},nervous:{ba:-12,bl:-6,sm:-0.2,lid:0,es:1.05,sweat:1},
  shock:{ba:-3,bl:-24,sm:0,lid:0,es:1.28,om:0.85,ps:0.55},angry:{ba:17,bl:6,sm:-0.55,lid:0.2,es:1,red:1},determined:{ba:11,bl:2,sm:0.25,lid:0.1,es:1},
  smug:{ba:6,bl:-4,sm:0.65,lid:0.42,es:1},deadpan:{ba:0,bl:0,sm:0,lid:0.45,es:1},soft:{ba:-6,bl:-2,sm:0.5,lid:0.15,es:1},
  wink:{ba:-4,bl:-6,sm:0.9,lid:0.1,es:1,wink:1},love:{ba:-6,bl:-8,sm:0.9,lid:0,es:1,love:1},think:{ba:-6,bl:-8,sm:0,lid:0,es:1,up:1}
};
const POSE={ // hand targets relative to each shoulder (x forward-outward positive for near arm)
  idle:{R:(t)=>[18,150+sin(t*2)*4],L:(t)=>[-18,150+sin(t*2+1)*4]},
  talk:{R:(t)=>[70+sin(t*6.5)*24,30+cos(t*4.7)*34],L:(t)=>[-22,150]},
  point:{R:(t)=>[170,-10+sin(t*8)*6],L:(t)=>[-18,150]},
  up:{R:(t)=>[70,-200+sin(t*10)*22],L:(t)=>[-70,-200+cos(t*10)*22]},
  shrug:{R:(t)=>[120,40+sin(t*3)*6],L:(t)=>[-120,40+sin(t*3)*6]},
  palm:{R:(t)=>[120,40],L:(t)=>[-120,40]},
  hold:{R:(t)=>[100,-10+sin(t*2.5)*5],L:(t)=>[-18,150]},
  wave:{R:(t)=>[90,-170+sin(t*11)*26],L:(t)=>[-18,150]},
  think:{R:(t)=>[28,-120],L:(t)=>[-60,40]},
  cover:{R:(t)=>[26,-180],L:(t)=>[-26,-180]},
  cross:{R:(t)=>[-70,30],L:(t)=>[70,30]},
  wipe:{R:(t)=>[40+sin(t*9)*30,-170],L:(t)=>[-18,150]},
  hips:{R:(t)=>[110,60],L:(t)=>[-110,60]},
};
POSE.walk=POSE.idle;POSE.run=POSE.idle;POSE.sit=POSE.idle;
function ik(sx,sy,hx,hy,out){const U=96,F=96;let dx=hx-sx,dy=hy-sy,d=Math.hypot(dx,dy);const m=U+F-2;if(d>m){dx*=m/d;dy*=m/d;d=m}if(d<30){dx=dx/(d||1)*30;dy=dy/(d||1)*30;d=30}
  const a=(U*U-F*F+d*d)/(2*d),h=Math.sqrt(Math.max(0,U*U-a*a));const mx=sx+dx*a/d,my=sy+dy*a/d;let px=-dy/d,py=dx/d;if(px*out<0){px=-px;py=-py}return{e:[mx+px*h,my+py*h],h:[sx+dx,sy+dy]}}

function limb(c,S,E,Hh,spec){c.lineCap='round';c.lineJoin='round';
  c.strokeStyle=OUT;c.lineWidth=46;c.beginPath();c.moveTo(S[0],S[1]);c.lineTo(E[0],E[1]);c.lineTo(Hh[0],Hh[1]);c.stroke();
  const long=spec.longSleeve!==false;
  c.strokeStyle=spec.sleeve;c.lineWidth=34;c.beginPath();c.moveTo(S[0],S[1]);c.lineTo(E[0],E[1]);c.stroke();
  c.strokeStyle=long?spec.sleeve:spec.skin;c.beginPath();c.moveTo(E[0],E[1]);c.lineTo(Hh[0],Hh[1]);c.stroke();
  if(long){c.strokeStyle=shade(spec.sleeve,-0.2);c.lineWidth=36;c.beginPath();const dx=Hh[0]-E[0],dy=Hh[1]-E[1],l=Math.hypot(dx,dy)||1;c.moveTo(Hh[0]-dx/l*14,Hh[1]-dy/l*14);c.lineTo(Hh[0]-dx/l*6,Hh[1]-dy/l*6);c.stroke()}
  ell(c,Hh[0],Hh[1],25,25,spec.skin,5);
  if(spec.kada){c.strokeStyle='#cfd3da';c.lineWidth=7;c.beginPath();const dx=Hh[0]-E[0],dy=Hh[1]-E[1],l=Math.hypot(dx,dy)||1;c.arc(Hh[0]-dx/l*28,Hh[1]-dy/l*28,16,0,TAU);c.stroke()}}

function hairBack(c,s){const h=s.hair;
  if(h==='long'){rr(c,-150,-560,300,330,90,s.hc);}
  if(h==='bun'){ell(c,0,-572,46,42,s.hc)}
}
function hairFront(c,s){const h=s.hair,hc=s.hc;if(h==='bald'||!h)return;
  const cap=()=>{c.beginPath();c.moveTo(-128,-430);c.bezierCurveTo(-150,-580,150,-580,128,-430);c.quadraticCurveTo(110,-492,0,-486);c.quadraticCurveTo(-110,-492,-128,-430);c.closePath();c.fillStyle=hc;c.fill();c.lineWidth=LW;c.strokeStyle=OUT;c.stroke()};
  if(h==='quiff'){c.save();c.translate(0,18);cap();c.restore();ell(c,-40,-538,70,38,hc,LW,-0.15);ell(c,34,-552,84,44,hc,LW,-0.4);ell(c,86,-536,44,28,hc,LW,-0.8);for(const x of[-1,1])ell(c,x*128,-470,30,38,hc);}
  else if(h==='short'||h==='bun'||h==='long'){cap();if(h==='long'){for(const x of[-1,1]){rr(c,x*126-20,-520,40,150,20,hc)}}}
  else if(h==='tuft'){cap();c.fillStyle=hc;c.strokeStyle=OUT;c.lineWidth=5;for(const [x,r] of[[-30,-0.3],[0,0],[30,0.3]]){c.save();c.translate(x,-560);c.rotate(r);c.beginPath();c.moveTo(-14,0);c.lineTo(0,-52);c.lineTo(14,0);c.closePath();c.fill();c.stroke();c.restore()}}
  else if(h==='curly'){cap();for(let i=0;i<9;i++){const a=Math.PI+i/8*Math.PI;ell(c,cos(a)*118,-455+sin(a)*118,30,30,hc)}}
  else if(h==='white'){cap();}
  else if(h==='cap'){c.beginPath();c.moveTo(-132,-455);c.bezierCurveTo(-140,-600,140,-600,132,-455);c.closePath();c.fillStyle=s.capc||'#d62a2a';c.fill();c.lineWidth=LW;c.strokeStyle=OUT;c.stroke();ell(c,0,-546,12,12,shade(s.capc||'#d62a2a',-0.3),4);
    c.beginPath();c.ellipse(55,-462,118,24,-0.06,0,TAU);c.fillStyle=shade(s.capc||'#d62a2a',-0.15);c.fill();c.stroke()}
  else if(h==='turban'){const tc=s.capc||'#e07a1f';c.beginPath();c.moveTo(-140,-440);c.bezierCurveTo(-170,-640,170,-640,140,-440);c.quadraticCurveTo(0,-500,-140,-440);c.closePath();c.fillStyle=tc;c.fill();c.lineWidth=LW;c.strokeStyle=OUT;c.stroke();
    c.strokeStyle=shade(tc,-0.3);c.lineWidth=7;for(let i=0;i<4;i++){c.beginPath();c.moveTo(-140+i*8,-452-i*28);c.quadraticCurveTo(0,-520-i*34,140-i*8,-452-i*28);c.stroke()}ell(c,0,-505,16,12,'#ffd23f',4)}
  else if(h==='copcap'){c.beginPath();c.moveTo(-134,-470);c.bezierCurveTo(-130,-610,130,-610,134,-470);c.closePath();c.fillStyle='#c8b27a';c.fill();c.lineWidth=LW;c.strokeStyle=OUT;c.stroke();rr(c,-120,-492,240,32,12,'#2a2a30');ell(c,0,-520,17,17,'#ffd23f',4)}
}

export function drawChar(c,s,st){s=Object.assign({},s,{hair:normHair(s.hair,'2d','short'),outfit:normOutfit(s.outfit,'shirt')});
  const t=st.t,ex=EXPR[normExpr(st.expr,'neutral')]||EXPR.neutral,m=clamp(st.mouth||0,0,1),ph=st.ph||0;
  const bobAmp=st.walking?9:3,bob=sin(t*(st.walking?9:2.3)+ph)*bobAmp+(m>0.1?Math.abs(sin(t*8))*3:0);
  c.save();c.translate(st.x,st.y);c.scale(st.flip*st.sc,st.sc);
  ell(c,0,4,125,20,'rgba(0,0,0,.22)',0);
  c.translate(0,bob*0.4);
  const sw=st.walking?sin(t*9)*26:0;
  // legs
  const lc=s.bottom||'#3a4a6a';
  for(const [x,o] of[[-38,sw],[38,-sw]]){rr(c,x-24,-135,48,118,20,lc);ell(c,x+6+(o>0?o*0.4:0),-14,40,20,s.shoes||'#3a2418');}
  c.save();c.translate(0,bob);
  // body
  const longBody=s.outfit==='kurta'||s.outfit==='saree'||s.outfit==='dress';
  const top=s.top||'#4a8fd8',bw=s.fat?112:90,bt=-302,bb=longBody?-52:-120;
  c.beginPath();c.moveTo(-bw*0.88,bt+16);c.quadraticCurveTo(-bw*0.88,bt,-bw*0.55,bt);c.lineTo(bw*0.55,bt);c.quadraticCurveTo(bw*0.88,bt,bw*0.88,bt+16);c.lineTo(bw+(longBody?14:0),bb);c.quadraticCurveTo(0,bb+18,-bw-(longBody?14:0),bb);c.closePath();c.fillStyle=top;c.fill();c.lineWidth=LW;c.strokeStyle=OUT;c.stroke();
  c.strokeStyle=shade(top,-0.18);c.lineWidth=4;
  if(longBody){for(const x of[-0.4,0.42]){c.beginPath();c.moveTo(bw*x,bt+120);c.quadraticCurveTo(bw*x*1.1,bt+170,bw*x*1.2,bb-4);c.stroke()}}
  const o=s.outfit;
  if(o==='kurta'||o==='shirt'||o==='uniform'||o==='suit'){ // collar + buttons
    const coll=o==='kurta'?shade(top,-0.12):(o==='suit'?'#f5f5f5':'#fff');
    c.beginPath();c.moveTo(-34,bt);c.lineTo(0,bt+44);c.lineTo(34,bt);c.closePath();c.fillStyle=o==='suit'||o==='uniform'||o==='shirt'?'#fff':coll;c.fill();c.lineWidth=5;c.strokeStyle=OUT;c.stroke();
    if(o==='uniform'||o==='suit'||s.tie){c.beginPath();c.moveTo(-10,bt+20);c.lineTo(10,bt+20);c.lineTo(15,bt+110);c.lineTo(0,bt+130);c.lineTo(-15,bt+110);c.closePath();c.fillStyle=s.tie||'#c0202a';c.fill();c.lineWidth=4;c.stroke()}
    else for(let i=0;i<3;i++)ell(c,0,bt+60+i*34,6,6,'#f2c230',3);
  }
  if(o==='tshirt'){c.beginPath();c.arc(0,bt,38,0.1,Math.PI-0.1);c.lineWidth=5;c.strokeStyle=OUT;c.fillStyle=s.skin;c.fill();c.stroke();if(s.logo){c.font='900 46px sans-serif';c.textAlign='center';c.fillStyle=shade(top,0.7);c.fillText(s.logo,0,bt+110)}}
  if(o==='saree'){c.beginPath();c.moveTo(-bw*0.7,bt);c.lineTo(-bw*0.1,bt);c.lineTo(bw*0.95,bb);c.lineTo(bw*0.35,bb);c.closePath();c.fillStyle=s.accent||'#f2c230';c.fill();c.lineWidth=5;c.strokeStyle=OUT;c.stroke();c.strokeStyle='#fff3b0';c.lineWidth=5;c.beginPath();c.moveTo(-bw*0.35,bt);c.lineTo(bw*0.65,bb);c.stroke()}
  if(s.vest){const vc=s.vest;for(const sg of[-1,1]){c.beginPath();c.moveTo(sg*bw*0.28,bt+4);c.lineTo(sg*bw*0.88,bt+16);c.lineTo(sg*(bw+4),bb+36);c.lineTo(sg*bw*0.22,bb+36);c.closePath();c.fillStyle=vc;c.fill();c.lineWidth=LW;c.strokeStyle=OUT;c.stroke();c.strokeStyle='#e6b422';c.lineWidth=5;c.beginPath();c.moveTo(sg*bw*0.28,bt+8);c.lineTo(sg*bw*0.22,bb+32);c.stroke()}
    rr(c,bw*0.35,bt+70,40,30,6,shade(vc,-0.2),4);for(let i=0;i<2;i++)ell(c,-bw*0.1,bt+80+i*50,7,7,'#e6b422',3)}
  if(s.scarf){const p=checkerPat(c);c.beginPath();c.roundRect(-bw*0.82,bt-16,bw*1.64,40,18);c.fillStyle=p;c.fill();c.lineWidth=LW;c.strokeStyle=OUT;c.stroke();c.save();c.translate(-bw*0.42,bt+20);c.rotate(0.06);c.beginPath();c.roundRect(-22,0,46,150,10);c.fillStyle=p;c.fill();c.stroke();c.restore()}
  // neck
  rr(c,-22,bt-30,44,40,10,s.skin,5);
  // arms (after body)
  const pose=POSE[normPose(st.pose,'2d','idle')]||POSE.idle,hands={};
  for(const [sd,key] of[[1,'R'],[-1,'L']]){const sx=sd*(bw*0.86),sy=bt+26,[dx,dy]=pose[key](t+(sd>0?0:1.3));const h=ik(sx,sy,sx+dx,sy+dy,sd);limb(c,[sx,sy],h.e,h.h,{sleeve:s.sleeve||top,skin:s.skin,longSleeve:s.longSleeve!==false&&(o==='kurta'||o==='shirt'||o==='suit'||o==='uniform'||o==='saree'),kada:s.kada&&sd>0});hands[key]=[st.flip*st.sc*h.h[0]+st.x,st.sc*(h.h[1]+bob)+st.y]}
  st.hands=hands;
  // head
  const tilt=sin(t*1.7+ph)*0.025+(m>0.1?sin(t*6)*0.02:0);
  c.translate(0,0);c.rotate(tilt);
  hairBack(c,s);
  for(const x of[-1,1])ell(c,x*128,-415,26,32,s.skin,5);
  const hw=s.headW||132,hh=s.headH||122;
  ell(c,0,-420,hw,hh,s.skin,LW+1);
  if(s.hair==='white'||s.hair==='baldside'){for(const x of[-1,1])ell(c,x*118,-440,20,36,s.hc||'#eee')}
  if(s.beard){c.beginPath();c.moveTo(-122,-410);c.bezierCurveTo(-124,-250,124,-250,122,-410);c.quadraticCurveTo(80,-340,0,-346);c.quadraticCurveTo(-80,-340,-122,-410);c.closePath();c.fillStyle=s.hc;c.fill();c.lineWidth=LW;c.strokeStyle=OUT;c.stroke()}
  hairFront(c,s);
  // cheeks
  for(const x of[-1,1])ell(c,x*80,-388,24,15,ex.red?'rgba(230,60,50,.55)':'rgba(240,110,100,.32)',0);
  // eyes
  const blink=(t*0.9+ph)%3.4>3.28?1:0,gx=(st.gaze||0)*11,gy=ex.up?-10:0,es=ex.es;
  const continue_brow=(x,ex0)=>{c.save();c.translate(ex0,-488+ex.bl-(ex.es>1?6:0));c.rotate(-x*ex.ba*Math.PI/180);c.lineCap='round';c.strokeStyle=s.brow||(s.hair==='white'?'#ddd':(s.hc||'#241210'));c.lineWidth=s.thickBrow?16:11;c.beginPath();c.moveTo(-26,0);c.quadraticCurveTo(0,-9,26,0);c.stroke();c.restore()};
  for(const x of[-1,1]){const ex0=x*47,ey=-432,rx=31*es,ry=37*es;
    const lid0=Math.max(ex.lid,blink?1:0,(ex.wink&&x>0)?1:0);
    if(lid0>0.95){c.beginPath();c.lineWidth=7;c.lineCap='round';c.strokeStyle=OUT;c.arc(ex0,ey+8,rx*0.8,Math.PI*1.1,Math.PI*1.9);c.stroke();continue_brow(x,ex0);continue}
    ell(c,ex0,ey,rx,ry,'#fff',5);
    c.save();c.beginPath();c.ellipse(ex0,ey,rx-1,ry-1,0,0,TAU);c.clip();
    if(ex.love){c.font='900 46px sans-serif';c.textAlign='center';c.textBaseline='middle';c.fillStyle='#e8244a';c.fillText('♥',ex0,ey+2)}
    else{const pr=14*(ex.ps||1);ell(c,ex0+gx,ey+gy+4,pr,pr*1.1,'#241210',0);ell(c,ex0+gx+4,ey+gy-3,4.5,4.5,'#fff',0)}
    const lid=Math.max(ex.lid,blink?1:0,(ex.wink&&x>0)?1:0);if(lid>0){c.fillStyle=s.skin;c.fillRect(ex0-rx-2,ey-ry-2,rx*2+4,(ry*2)*lid+2);c.strokeStyle=OUT;c.lineWidth=5;c.beginPath();c.moveTo(ex0-rx,ey-ry+ry*2*lid);c.lineTo(ex0+rx,ey-ry+ry*2*lid);c.stroke()}
    c.restore();
    continue_brow(x,ex0);
  }
  if(s.glasses){c.strokeStyle='#2a2a30';c.lineWidth=6;for(const x of[-1,1]){c.beginPath();c.ellipse(x*47,-432,42,44,0,0,TAU);c.fillStyle='rgba(180,220,255,.18)';c.fill();c.stroke()}c.beginPath();c.moveTo(-5,-436);c.lineTo(5,-436);c.stroke()}
  // nose
  ell(c,0,-396,s.bigNose?20:14,s.bigNose?17:12,shade(s.skin,-0.1),4);
  if(s.tilak){rr(c,-6,-506,12,36,6,'#d8261c',3)}if(s.bindi)ell(c,0,-492,8,8,'#d8261c',2);
  // mouth
  const my=s.mustache?-346:-358,sm=ex.sm,mo=Math.max(m,ex.om||0);
  if(mo>0.06){const ow=34+18*mo,oh=8+46*mo;c.beginPath();c.ellipse(0,my+oh*0.3,ow,oh,0,0,TAU);c.fillStyle='#6b1d27';c.fill();c.lineWidth=5;c.strokeStyle=OUT;c.stroke();c.save();c.clip();ell(c,0,my+oh*0.9,ow*0.7,oh*0.5,'#e8607a',0);rr(c,-ow*0.6,my+oh*0.3-oh,ow*1.2,oh*0.55,6,'#fff',0);c.restore();}
  else{c.beginPath();c.moveTo(-40,my);c.quadraticCurveTo(0,my+sm*34,40,my);c.lineWidth=6;c.lineCap='round';c.strokeStyle=OUT;c.stroke()}
  if(s.mustache){const mc=s.mc||s.hc||'#241210';c.fillStyle=mc;c.lineWidth=5;c.strokeStyle=OUT;for(const x of[-1,1]){c.beginPath();c.moveTo(0,-384);c.bezierCurveTo(x*30,-402,x*88,-392,x*100,-362);c.bezierCurveTo(x*96,-374,x*62,-366,x*0,-368);c.closePath();c.fill();c.stroke();}}
  if(ex.sweat){c.fillStyle='#8fd8ff';c.strokeStyle=OUT;c.lineWidth=4;c.beginPath();const sy=-470+((t*60)%30);c.moveTo(118,sy);c.quadraticCurveTo(138,sy+34,118,sy+40);c.quadraticCurveTo(98,sy+34,118,sy);c.fill();c.stroke()}
  c.restore();c.restore();
  st.head=[st.x,st.y-st.sc*470];
}
