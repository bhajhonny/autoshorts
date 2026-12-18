// Detailed flat 2D backgrounds (1080x1920), cached per set+mood
import {OUT} from './d2_chars.js';
import {normSet,normMood} from './enums.js';
const W=1080,H=1920,GY=1260,TAU=Math.PI*2;
let seed=1;const rnd=()=>{seed=(seed*16807)%2147483647;return(seed-1)/2147483646};
function rr(c,x,y,w,h,r,f,s=5){c.beginPath();c.roundRect(x,y,w,h,r);if(f){c.fillStyle=f;c.fill()}if(s){c.lineWidth=s;c.strokeStyle=OUT;c.stroke()}}
function ell(c,x,y,rx,ry,f,s=5){c.beginPath();c.ellipse(x,y,rx,ry,0,0,TAU);if(f){c.fillStyle=f;c.fill()}if(s){c.lineWidth=s;c.strokeStyle=OUT;c.stroke()}}
function poly(c,pts,f,s=5){c.beginPath();pts.forEach(([x,y],i)=>i?c.lineTo(x,y):c.moveTo(x,y));c.closePath();if(f){c.fillStyle=f;c.fill()}if(s){c.lineWidth=s;c.strokeStyle=OUT;c.stroke()}}
function grad(c,y0,y1,a,b){const g=c.createLinearGradient(0,y0,0,y1);g.addColorStop(0,a);g.addColorStop(1,b);return g}
function txt(c,s,x,y,size,col='#fff',w=900,align='center'){c.font=`${w} ${size}px "Noto Sans","Noto Sans Devanagari","Segoe UI",Arial,sans-serif`;c.textAlign=align;c.textBaseline='middle';c.fillStyle=col;c.fillText(s,x,y)}
function cloud(c,x,y,s){c.fillStyle='#fff';c.globalAlpha=.9;for(const [dx,dy,r] of[[0,0,48],[50,-14,58],[104,0,44],[52,18,50]])ell(c,x+dx*s,y+dy*s,r*s,r*s*0.8,'#fff',0);c.globalAlpha=1}
function sky(c,top,bot,sun){c.fillStyle=grad(c,0,GY,top,bot);c.fillRect(0,0,W,GY+40);if(sun){ell(c,sun[0],sun[1],sun[2],sun[2],'#ffe27a',0);ell(c,sun[0],sun[1],sun[2]*1.5,sun[2]*1.5,'rgba(255,230,120,.25)',0)}}
function ground(c,col,col2,y=GY){c.fillStyle=col;c.fillRect(0,y,W,H-y);c.fillStyle=col2;c.fillRect(0,y,W,16);c.strokeStyle=OUT;c.lineWidth=5;c.beginPath();c.moveTo(0,y);c.lineTo(W,y);c.stroke()}
function windowRect(c,x,y,w,h,lit){rr(c,x,y,w,h,8,lit?'#ffd86a':'#9fd0e8',4);c.strokeStyle=OUT;c.lineWidth=3;c.beginPath();c.moveTo(x+w/2,y);c.lineTo(x+w/2,y+h);c.moveTo(x,y+h/2);c.lineTo(x+w,y+h/2);c.stroke()}
function building(c,x,w,h,col,lit,sign){const y=GY-h;rr(c,x,y,w,h,6,col,6);for(let fy=y+40;fy<GY-120;fy+=110)for(let fx=x+24;fx<x+w-60;fx+=84){windowRect(c,fx,fy,56,72,lit&&rnd()<0.6);}
  if(sign){rr(c,x+10,GY-210,w-20,60,8,sign[1],4);txt(c,sign[0],x+w/2,GY-180,32,'#fff',900)}rr(c,x-8,y-14,w+16,26,6,'#8a6a50',5)}
function bunting(c,y,cols){c.strokeStyle=OUT;c.lineWidth=4;c.beginPath();c.moveTo(0,y);c.quadraticCurveTo(W/2,y+90,W,y);c.stroke();for(let i=0;i<12;i++){const t=(i+0.5)/12,x=t*W,yy=y+Math.sin(t*Math.PI)*90*0.97;poly(c,[[x-26,yy],[x+26,yy],[x,yy+52]],cols[i%cols.length],4)}}
function marigold(c,y,n=26){for(let i=0;i<=n;i++){const t=i/n,x=t*W,yy=y+Math.sin(t*Math.PI)*60;ell(c,x,yy,19,19,i%2?'#ff9a1a':'#ffc21a',3)}}
function tree(c,x,gy,s,col='#3f9a4a'){rr(c,x-16*s,gy-220*s,32*s,220*s,8,'#8a5a32',5);for(const [dx,dy,r] of[[0,-290,120],[-80,-230,90],[80,-230,92],[0,-210,80]])ell(c,x+dx*s,gy+dy*s,r*s,r*s*0.9,col,5)}

const SCENES={
 shop(c,o){sky(c,'#9ad6ff','#e8f6ff');cloud(c,120,200,1.2);cloud(c,760,330,1);building(c,-30,300,820,'#e8b878',true);building(c,820,300,760,'#8fb8d8',true);
  rr(c,70,380,940,920,10,'#f4d9a8',6);
  // shelves with jars
  for(let r=0;r<3;r++){const y=640+r*170;rr(c,100,y+112,880,18,4,'#9a6a3a',4);for(let i=0;i<10;i++){const jc=['#e8483a','#3a8fe0','#f2c230','#4ac06a','#b05ad0'][(i+r*2)%5];rr(c,116+i*86,y+32,64,80,10,jc,4);rr(c,124+i*86,y+14,48,24,6,'#fff',4);rr(c,128+i*86,y+60,40,26,4,'#fffbe6',3)}}
  // awning
  for(let i=0;i<9;i++){c.beginPath();c.roundRect(40+i*110,420,110,150,[0,0,55,55]);c.fillStyle=i%2?'#fff':'#d62a2a';c.fill();c.lineWidth=5;c.strokeStyle=OUT;c.stroke()}rr(c,30,396,1020,40,10,'#b81e1e',6);
  marigold(c,610,22);
  rr(c,150,250,780,120,16,'#c8261e',7);rr(c,166,266,748,88,10,null,3);txt(c,(o.sign||'GOLU SAMOSA CORNER').toUpperCase(),540,308,o.sign&&o.sign.length>18?44:54,'#fff3d0',900);
  // counter
  rr(c,40,1000,1000,330,12,'#c98a52',7);for(let i=0;i<5;i++)rr(c,70+i*194,1030,170,270,8,'#b6763e',4);rr(c,30,980,1020,40,10,'#e0a468',6);
  // kadhai + samosas
  ell(c,230,960,130,36,'#2a2a30',5);ell(c,230,950,110,26,'#e0a020',0);for(let i=0;i<5;i++)poly(c,[[170+i*26,950],[196+i*26,950],[183+i*26,918]],'#e69a2e',3);
  rr(c,660,880,300,110,10,'#e8f0f4',5);for(let i=0;i<4;i++)poly(c,[[690+i*66,980],[740+i*66,980],[715+i*66,920]],'#e69a2e',4);
  ground(c,'#d9b98a','#c8a574',1330)},
 street(c,o){sky(c,'#8ccbff','#fff1d0',[860,300,90]);cloud(c,80,260,1);cloud(c,600,180,.8);
  building(c,-40,330,980,'#e87a6a',true,['MEDICAL','#2a8f5a']);building(c,300,300,760,'#7ab8e0',true,['CHAI','#c8261e']);building(c,610,260,900,'#f2c470',true);building(c,860,260,820,'#a98ad8',true,['KIRANA','#2a5fc8']);
  c.strokeStyle=OUT;c.lineWidth=5;for(const y of[420,470]){c.beginPath();c.moveTo(0,y);c.quadraticCurveTo(540,y+60,1080,y);c.stroke()}rr(c,520,380,26,880,6,'#6a5a4a',5);rr(c,470,420,126,18,6,'#6a5a4a',5);
  ground(c,'#6a6f78','#8a8f98',GY+40);c.fillStyle='#d8dde2';for(let i=0;i<6;i++)c.fillRect(i*200,1530,110,16);c.fillStyle='#c8a574';c.fillRect(0,GY+20,W,22);
  // auto rickshaw far
  rr(c,740,1120,230,100,20,'#f2c230',5);poly(c,[[760,1120],[800,1050],[930,1050],[950,1120]],'#2a8f5a',5);ell(c,790,1226,26,26,'#222',4);ell(c,930,1226,26,26,'#222',4)},
 home(c,o){c.fillStyle='#f4d6b0';c.fillRect(0,0,W,H);c.fillStyle='#e8bf8c';c.fillRect(0,0,W,120);
  // wallpaper stripes
  c.fillStyle='rgba(200,130,90,.12)';for(let x=0;x<W;x+=90)c.fillRect(x,120,44,1140);
  windowRect(c,90,320,360,420,false);rr(c,60,300,420,36,8,'#b05a3a',5);for(const x of[60,420])rr(c,x,310,70,460,14,'#d8453a',5);
  rr(c,640,330,300,220,10,'#fff',6);ell(c,790,440,70,70,'#ffcf6a',4);txt(c,'♥',790,438,70,'#d8261c');
  rr(c,560,620,150,110,8,'#fff',5);rr(c,570,630,130,90,6,'#8fd0a8',3);rr(c,760,600,150,140,8,'#fff',5);rr(c,770,610,130,120,6,'#f0a8a8',3);
  // TV unit
  rr(c,560,930,460,24,6,'#6a3a1e',5);rr(c,600,780,380,150,10,'#222',6);rr(c,612,792,356,126,6,'#4a8fd8',3);rr(c,580,954,420,180,10,'#a8683a',6);
  // sofa
  rr(c,40,980,500,300,40,'#2a8f8a',7);rr(c,70,900,440,150,34,'#38a8a2',6);rr(c,20,1010,90,250,30,'#2a8f8a',6);rr(c,470,1010,90,250,30,'#2a8f8a',6);ell(c,170,990,52,40,'#f2c230',5);
  // plant
  rr(c,900,1130,110,130,16,'#c8573a',6);for(const [x,y,r] of[[955,1040,0],[920,1070,-0.5],[990,1070,0.5]])ell(c,x,y,28,64,'#3f9a4a',5);
  ground(c,'#b8825a','#9a6a42',1280);for(let i=0;i<8;i++){c.strokeStyle='rgba(60,30,10,.25)';c.lineWidth=3;c.beginPath();c.moveTo(i*160,1280);c.lineTo(i*160-60,H);c.stroke()}},
 class(c,o){c.fillStyle='#f0e6c8';c.fillRect(0,0,W,H);c.fillStyle='#d6c79a';c.fillRect(0,1000,W,260);
  rr(c,120,300,840,420,12,'#2f6f55',9);rr(c,100,280,880,30,6,'#9a6a3a',5);rr(c,110,700,860,26,6,'#9a6a3a',5);txt(c,(o.board||'SCHOOL').slice(0,26),540,420,70,'#f4f4f4',800);c.strokeStyle='#f4f4f4';c.lineWidth=5;c.beginPath();c.moveTo(220,520);c.lineTo(700,520);c.moveTo(220,580);c.lineTo(560,580);c.stroke();
  ell(c,880,160,70,70,'#fff',6);c.strokeStyle=OUT;c.lineWidth=5;c.beginPath();c.moveTo(880,160);c.lineTo(880,110);c.moveTo(880,160);c.lineTo(920,175);c.stroke();
  windowRect(c,30,120,180,260,false);windowRect(c,860,780,170,0,false);rr(c,40,800,140,180,6,'#f5f5f5',5);rr(c,50,810,120,100,4,'#d8453a',3);rr(c,860,120,150,0,6,'#fff',0);
  // desks
  for(const [x,y,w] of[[60,1040,420],[600,1040,420]]){rr(c,x,y,w,36,10,'#c98a52',6);rr(c,x+20,y+36,24,150,6,'#6a6a72',5);rr(c,x+w-44,y+36,24,150,6,'#6a6a72',5);rr(c,x+60,y-30,90,40,6,'#fff',4);rr(c,x+220,y-24,70,30,4,'#4a8fd8',4)}
  ground(c,'#a8764a','#8a5c36',1290);},
 park(c,o){sky(c,'#87ceff','#e6f7ff',[170,250,80]);cloud(c,560,200,1.2);cloud(c,300,420,.8);
  c.fillStyle='#6cc070';c.beginPath();c.ellipse(260,GY,520,170,0,Math.PI,TAU);c.fill();c.lineWidth=5;c.strokeStyle=OUT;c.stroke();c.fillStyle='#58b062';c.beginPath();c.ellipse(860,GY,480,230,0,Math.PI,TAU);c.fill();c.stroke();
  tree(c,170,GY+60,1.3);tree(c,880,GY+50,1.5,'#4aa855');tree(c,540,GY-10,0.8,'#5ab860');
  rr(c,380,1120,320,26,6,'#8a5a32',6);rr(c,396,1060,288,20,6,'#8a5a32',5);rr(c,410,1146,22,100,4,'#4a3a2a',4);rr(c,648,1146,22,100,4,'#4a3a2a',4);
  ground(c,'#7ccc7e','#5ab860');c.fillStyle='#d8c08a';c.beginPath();c.moveTo(380,H);c.quadraticCurveTo(520,1500,540,GY+30);c.lineTo(640,GY+30);c.quadraticCurveTo(700,1500,860,H);c.fill();
  for(let i=0;i<40;i++){const x=rnd()*W,y=GY+80+rnd()*540;const col=['#ff6a8a','#ffd23f','#fff','#b07aff'][i%4];ell(c,x,y,8,8,col,2)}},
 temple(c,o){sky(c,'#ffb37a','#ffe6bf',[540,420,110]);cloud(c,80,240,.9);
  // shikhara
  for(let i=0;i<6;i++){const w=560-i*80,y=900-i*110;poly(c,[[540-w/2,y],[540+w/2,y],[540+w/2-30,y-110],[540-w/2+30,y-110]],i%2?'#e8a860':'#d8924a',6)}poly(c,[[400,300],[680,300],[540,140]],'#e0a050',6);rr(c,525,60,30,90,6,'#ffd23f',5);poly(c,[[555,70],[640,95],[555,120]],'#d8261c',4);
  rr(c,330,930,420,340,10,'#e8a860',6);rr(c,440,1000,200,270,90,'#3a1c10',6);marigold(c,960,20);
  for(const x of[250,830]){rr(c,x-34,780,68,490,10,'#d89a58',6);rr(c,x-52,760,104,34,8,'#c8844a',6)}
  for(let i=0;i<6;i++)rr(c,150-i*0+i*0,1270+i*28,780+0,28,2,i%2?'#e0b078':'#d8a468',5);
  ell(c,160,1010,20,20,'#ffd23f',5);rr(c,150,1030,20,60,6,'#ffd23f',4);ground(c,'#d8b078','#c89a60',1380);},
 rooftop(c,o){sky(c,'#14183a','#4a3a7a');for(let i=0;i<70;i++)ell(c,rnd()*W,rnd()*700,2+rnd()*3,2+rnd()*3,'#fff',0);ell(c,820,240,80,80,'#fff6d0',0);ell(c,850,225,70,70,'#14183a',0);
  for(let i=0;i<9;i++){const x=i*125-20,h=300+rnd()*420;rr(c,x,GY-h-60,120,h+60,4,['#232a52','#2c3466','#1e2448'][i%3],5);for(let y=GY-h-30;y<GY-90;y+=64)for(let xx=x+14;xx<x+100;xx+=36)if(rnd()<0.5)rr(c,xx,y,18,28,2,'#ffd86a',0)}
  rr(c,40,860,180,200,12,'#5a4a6a',6);for(let i=0;i<3;i++)rr(c,40,880+i*60,180,8,2,'#3a2a4a',0);rr(c,60,1060,24,200,4,'#4a3a5a',5);rr(c,176,1060,24,200,4,'#4a3a5a',5);
  c.strokeStyle='#d8d8e0';c.lineWidth=4;c.beginPath();c.moveTo(300,900);c.lineTo(1040,920);c.stroke();for(let i=0;i<4;i++)rr(c,360+i*160,918,70,100,8,['#e8483a','#f2c230','#4ac06a','#4a8fd8'][i],4);
  ground(c,'#4a4a62','#6a6a86');rr(c,-10,1200,1100,80,4,'#3a3a52',6);},
 office(c,o){c.fillStyle='#e8eef4';c.fillRect(0,0,W,H);c.fillStyle='#d4dde8';c.fillRect(0,1060,W,200);
  rr(c,70,200,560,560,10,'#9fd0e8',8);for(let i=0;i<7;i++){rr(c,100+i*76,520-(i%3)*60-40,52,220+(i%3)*60+40,4,'#6a8aa8',4)}c.strokeStyle=OUT;c.lineWidth=6;c.beginPath();c.moveTo(350,200);c.lineTo(350,760);c.stroke();
  ell(c,860,300,90,90,'#fff',7);c.lineWidth=6;c.beginPath();c.moveTo(860,300);c.lineTo(860,240);c.moveTo(860,300);c.lineTo(910,320);c.stroke();rr(c,720,470,300,200,8,'#fff',5);txt(c,'TEAM',870,520,36,'#2a5fc8');for(let i=0;i<3;i++){c.strokeStyle='#8a9ab0';c.lineWidth=5;c.beginPath();c.moveTo(750,570+i*30);c.lineTo(990,570+i*30);c.stroke()}
  rr(c,620,900,430,34,8,'#8a5a32',6);rr(c,640,934,26,230,4,'#6a4220',5);rr(c,1000,934,26,230,4,'#6a4220',5);rr(c,720,780,180,120,8,'#222',6);rr(c,732,792,156,96,4,'#6ad0ff',3);rr(c,790,900,40,0,0,0,0);rr(c,60,960,160,300,8,'#8a98aa',6);for(let i=0;i<3;i++)rr(c,76,980+i*92,128,76,6,'#a8b6c8',4);
  rr(c,940,1090,100,170,12,'#c8573a',6);for(const [x,r] of[[990,0],[960,-.5],[1020,.5]])ell(c,x,1030,26,60,'#3f9a4a',5);ground(c,'#9aa4b2','#b4bcc8',1280)},
 village(c,o){sky(c,'#8fd0ff','#fff3d6',[840,260,90]);cloud(c,100,230,1.1);c.fillStyle='#7ccc7e';c.beginPath();c.ellipse(220,GY,560,260,0,Math.PI,TAU);c.fill();c.lineWidth=5;c.strokeStyle=OUT;c.stroke();c.fillStyle='#6cc070';c.beginPath();c.ellipse(900,GY,520,180,0,Math.PI,TAU);c.fill();c.stroke();
  rr(c,150,880,380,380,8,'#c8884e',7);poly(c,[[110,890],[540,890],[420,720],[230,720]],'#a8683a',7);for(let i=0;i<6;i++){c.strokeStyle='rgba(60,30,10,.35)';c.lineWidth=3;c.beginPath();c.moveTo(250+i*34,730);c.lineTo(230+i*40,885);c.stroke()}rr(c,280,1040,120,220,60,'#3a1c10',6);rr(c,180,980,70,70,6,'#9fd0e8',5);
  tree(c,780,GY+30,1.4,'#3f9a4a');ell(c,980,1180,70,50,'#e8c050',6);ground(c,'#a8d878','#88c058');c.fillStyle='#d8b878';c.beginPath();c.moveTo(450,H);c.quadraticCurveTo(540,1500,560,GY+10);c.lineTo(640,GY+10);c.quadraticCurveTo(700,1500,900,H);c.fill()},
 market(c,o){sky(c,'#9ad6ff','#ffeacc');bunting(c,150,['#e8483a','#f2c230','#4ac06a','#4a8fd8']);
  for(let i=0;i<3;i++){const x=20+i*350;for(let k=0;k<4;k++){c.beginPath();c.roundRect(x+k*80,420,80,120,[0,0,40,40]);c.fillStyle=(k+i)%2?'#fff':['#2a8f5a','#d62a2a','#2a5fc8'][i];c.fill();c.lineWidth=5;c.strokeStyle=OUT;c.stroke()}rr(c,x,950,320,330,8,'#c98a52',6);rr(c,x-10,930,340,34,8,'#e0a468',6);
   for(let j=0;j<8;j++)ell(c,x+40+(j%4)*80,890-(j>3?36:0),30,28,['#e8483a','#ffa31a','#4ac06a','#f2c230'][(j+i)%4],5)}
  for(const x of[100,450,800])rr(c,x,540,12,420,2,'#6a4a2a',4);ground(c,'#d8b88a','#c8a474',1330)},
};
const TINT={day:null,dusk:['rgba(255,140,60,.28)','rgba(120,60,140,.22)'],night:['rgba(10,14,60,.55)','rgba(10,14,60,.55)'],rainnight:['rgba(10,20,50,.6)','rgba(10,20,50,.6)'],storm:['rgba(30,36,60,.5)','rgba(30,36,60,.5)'],stormdusk:['rgba(60,30,70,.45)','rgba(60,30,70,.45)'],class:null};
export function buildScene(set,mood,opts={}){set=normSet(set,'2d');mood=normMood(mood,'day');seed=7;const cv=document.createElement('canvas');cv.width=W;cv.height=H;const c=cv.getContext('2d');(SCENES[set]||SCENES.park)(c,opts);
  const t=TINT[mood];if(t){const g=c.createLinearGradient(0,0,0,H);g.addColorStop(0,t[0]);g.addColorStop(1,t[1]);c.fillStyle=g;c.fillRect(0,0,W,H);
    if(set!=='rooftop'&&(mood==='night'||mood==='rainnight')){c.fillStyle='rgba(255,255,255,.0)'}}
  // soft vignette
  const v=c.createRadialGradient(W/2,H*0.5,H*0.35,W/2,H*0.5,H*0.75);v.addColorStop(0,'rgba(0,0,0,0)');v.addColorStop(1,'rgba(20,10,30,.22)');c.fillStyle=v;c.fillRect(0,0,W,H);return cv}
export const SCENE_NAMES=Object.keys(SCENES);
