import * as THREE from 'three';
import {RoundedBoxGeometry} from 'three/addons/geometries/RoundedBoxGeometry.js';
export {THREE};
export const clamp=(x,a=0,b=1)=>Math.min(b,Math.max(a,x));
export const ease=x=>{x=clamp(x);return x*x*(3-2*x)};
export const backOut=x=>{x=clamp(x);const c=2.2;return 1+(c+1)*Math.pow(x-1,3)+c*Math.pow(x-1,2)};
export const lerp=(a,b,t)=>a+(b-a)*t;
export const mulberry=a=>()=>{a|=0;a=a+0x6D2B79F5|0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296};
const gc={};
export const rb=(w,h,d,r=0.1,seg=3)=>{const k=[w,h,d,r,seg].join();return gc[k]||(gc[k]=new RoundedBoxGeometry(w,h,d,seg,Math.max(0.001,Math.min(r,Math.min(w,h,d)/2-0.002))))};
export const bx=(w,h,d)=>{const k='b'+[w,h,d].join();return gc[k]||(gc[k]=new THREE.BoxGeometry(w,h,d))};
export const cyl=(rt,rb_,h,s=16)=>{const k='c'+[rt,rb_,h,s].join();return gc[k]||(gc[k]=new THREE.CylinderGeometry(rt,rb_,h,s))};
export const SPH=new THREE.SphereGeometry(1,20,14);
const mc={};
export const mat=(c,o={})=>{const k=c+JSON.stringify(o);return mc[k]||(mc[k]=new THREE.MeshStandardMaterial({color:c,roughness:o.r??0.6,metalness:o.m??0,emissive:o.e??0,emissiveIntensity:o.ei??1,transparent:!!o.tr,opacity:o.op??1,map:o.map||null,side:o.side||THREE.FrontSide}))};
export const mesh=(g,m,x=0,y=0,z=0,cast=false,recv=true)=>{const o=new THREE.Mesh(g,m);o.position.set(x,y,z);o.castShadow=cast;o.receiveShadow=recv;return o};
export const sph=(r,m,x=0,y=0,z=0,sx=1,sy=1,sz=1,cast=false)=>{const o=new THREE.Mesh(SPH,m);o.position.set(x,y,z);o.scale.set(r*sx,r*sy,r*sz);o.castShadow=cast;return o};
export const BLACK=mat(0x15101f,{r:0.3});
export const WHITE=mat(0xffffff,{r:0.4,e:0xffffff,ei:0.5});
export function canvasTex(w,h,draw,rep){const c=document.createElement('canvas');c.width=w;c.height=h;const g=c.getContext('2d');draw(g,w,h);const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;t.anisotropy=8;if(rep){t.wrapS=t.wrapT=THREE.RepeatWrapping;t.repeat.set(rep[0],rep[1])}return t}
export function cobbleTex(rep=40,tint=[1,1,1]){return canvasTex(512,512,(g)=>{g.fillStyle='#55555e';g.fillRect(0,0,512,512);const r=mulberry(4);
  for(let y=0;y<512;y+=32){const off=(y/32%2)*20;for(let x=-40;x<512;x+=40){const w=33+r()*6,h=26+r()*4,v=118+Math.floor(r()*44);
   g.fillStyle=`rgb(${v*tint[0]|0},${(v-2)*tint[1]|0},${(v+6)*tint[2]|0})`;g.beginPath();g.roundRect(x+off,y+2,w,h,7);g.fill()}}},[rep,rep])}
export function woodTex(rep=[6,6]){return canvasTex(512,512,(g)=>{const r=mulberry(9);for(let x=0;x<512;x+=64){const v=150+Math.floor(r()*30);g.fillStyle=`rgb(${v},${v*0.66|0},${v*0.38|0})`;g.fillRect(x,0,62,512);g.fillStyle='rgba(0,0,0,0.25)';g.fillRect(x+62,0,2,512)}},rep)}
export function boardTex(){return canvasTex(1024,512,(g,w,h)=>{g.fillStyle='#1f4a3a';g.fillRect(0,0,w,h);g.strokeStyle='rgba(255,255,255,0.9)';g.fillStyle='rgba(255,255,255,0.92)';g.lineWidth=6;g.lineCap='round';
  g.font='bold 92px sans-serif';g.fillText('RAIN RULES',60,120);g.font='bold 70px sans-serif';g.fillText('TRUTH = DRY',60,260);g.fillText('LIE = WET',60,360);
  g.beginPath();g.arc(760,170,60,Math.PI,0);g.arc(840,170,50,Math.PI,0);g.arc(700,190,40,Math.PI,0);g.moveTo(660,190);g.lineTo(890,190);g.stroke();
  for(const x of[720,780,840]){g.beginPath();g.moveTo(x,215);g.lineTo(x-14,260);g.stroke()}
  g.beginPath();g.arc(800,400,70,Math.PI,0);g.moveTo(800,400);g.lineTo(800,455);g.arc(784,455,16,0,Math.PI);g.stroke()})}
export function clockTex(){return canvasTex(512,512,(g)=>{g.fillStyle='#f4ead0';g.beginPath();g.arc(256,256,250,0,7);g.fill();g.strokeStyle='#3a2a1a';g.lineWidth=14;g.stroke();
  g.fillStyle='#3a2a1a';g.font='bold 56px serif';g.textAlign='center';g.textBaseline='middle';for(let i=1;i<=12;i++){const a=i/12*Math.PI*2-Math.PI/2;g.fillText(String(i),256+Math.cos(a)*195,256+Math.sin(a)*195)}
  g.lineWidth=16;g.lineCap='round';g.beginPath();g.moveTo(256,256);g.lineTo(256,120);g.stroke();g.lineWidth=12;g.beginPath();g.moveTo(256,256);g.lineTo(340,290);g.stroke()})}
