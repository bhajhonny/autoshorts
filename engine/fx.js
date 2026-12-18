// Visual "tell" effects that float around a character: rainbow, hearts, stars, notes, bubbles, coins, marbles, sparkles, leaves, snow
import {THREE,mat,mesh,sph,clamp,ease,backOut,lerp,mulberry} from './lib.js';
import {normTellKind,normWho} from './enums.js';
const heart=()=>{const s=new THREE.Shape();s.moveTo(0,-0.5);s.bezierCurveTo(-0.9,0.1,-0.5,0.9,0,0.45);s.bezierCurveTo(0.5,0.9,0.9,0.1,0,-0.5);return s};
const star=()=>{const s=new THREE.Shape();for(let i=0;i<10;i++){const r=i%2?0.22:0.55,a=i/10*Math.PI*2+Math.PI/2;if(i)s.lineTo(Math.cos(a)*r,Math.sin(a)*r);else s.moveTo(Math.cos(a)*r,Math.sin(a)*r)}s.closePath();return s};
const ext=sh=>new THREE.ExtrudeGeometry(sh,{depth:0.2,bevelEnabled:true,bevelSize:0.05,bevelThickness:0.05,bevelSegments:2}).center();
const glow=(c,ei=0.7,o={})=>new THREE.MeshStandardMaterial(Object.assign({color:c,emissive:c,emissiveIntensity:ei,roughness:0.4},o));
const HEART=ext(heart()),STAR=ext(star()),OCT=new THREE.OctahedronGeometry(0.28),CYL=new THREE.CylinderGeometry(0.4,0.4,0.12,16);
const COL=[0xff5a7a,0xffd23f,0x4ad0ff,0x6aff8a,0xb07aff,0xff9a3a];
const h1=i=>{const x=Math.sin(i*127.1+311.7)*43758.5453;return x-Math.floor(x)};
function note(c){const g=new THREE.Group(),m=glow(c,0.6);const hd=mesh(new THREE.SphereGeometry(0.26,12,10),m,0,0,0);hd.scale.set(1.25,0.9,0.9);g.add(hd);
  const st=mesh(new THREE.CylinderGeometry(0.05,0.05,0.9,6),m,0.27,0.45,0);const fl=mesh(new THREE.BoxGeometry(0.34,0.14,0.05),m,0.43,0.82,0);fl.rotation.z=-0.5;g.add(st,fl);return g}
const KINDS={
  hearts:{n:10,build:i=>mesh(HEART,glow(0xff4d79,0.6),0,0,0),size:0.9,mode:'rise'},
  stars:{n:12,build:i=>mesh(STAR,glow(0xffd23f,0.8),0,0,0),size:0.9,mode:'rise',spin:1},
  sparkles:{n:18,build:i=>mesh(OCT,glow(i%2?0xffffff:0xfff2a0,1.1),0,0,0),size:1.1,mode:'rise',spin:1},
  notes:{n:8,build:i=>note(COL[i%6]),size:1.1,mode:'rise',sway:1},
  bubbles:{n:14,build:i=>mesh(new THREE.SphereGeometry(0.5,16,12),new THREE.MeshStandardMaterial({color:0xbfeaff,transparent:true,opacity:0.5,roughness:0.1,emissive:0x7ac8ff,emissiveIntensity:0.35}),0,0,0),size:0.9,mode:'rise',slow:1},
  coins:{n:16,build:i=>mesh(CYL,glow(0xffc83a,0.55,{metalness:0.6,roughness:0.3}),0,0,0),size:1.0,mode:'fall',spin:1},
  leaves:{n:18,build:i=>{const m=mesh(new THREE.SphereGeometry(0.3,8,6),glow(i%3?0xffa6c9:0xff7aa8,0.35),0,0,0);m.scale.set(1,0.25,0.6);return m},size:1.0,mode:'fall',slow:1,swirl:1},
  snow:{n:46,build:i=>mesh(new THREE.SphereGeometry(0.11,6,5),glow(0xffffff,0.8),0,0,0),size:1,mode:'fall',slow:1,wide:1},
  marbles:{n:14,build:i=>mesh(new THREE.SphereGeometry(0.34,14,12),glow(COL[i%6],0.45,{roughness:0.15,metalness:0.2}),0,0,0),size:1,mode:'bounce'},
};
export function makeFx(scene){
  const pools={};for(const k in KINDS){const K=KINDS[k];pools[k]=[];for(let i=0;i<K.n;i++){const o=K.build(i);o.visible=false;o.frustumCulled=false;scene.add(o);pools[k].push(o)}}
  const rb=new THREE.Group(),RC=[0xff3b3b,0xff8a2a,0xffe03a,0x4ad85a,0x3aa8ff,0x4a4ae0,0x9a4ae0];
  RC.forEach((c,i)=>{const t=new THREE.Mesh(new THREE.TorusGeometry(2.7-i*0.24,0.13,10,40,Math.PI),glow(c,0.55));rb.add(t)});rb.visible=false;scene.add(rb);
  const all=[...Object.values(pools).flat(),rb];
  return function update(tb,sp,A,set,camera,actorWorld){
    all.forEach(o=>o.visible=false);
    for(const f of (sp.fx||[])){
      const age=tb-(f.at||0);if(age<0)continue;
      f=Object.assign({},f,{kind:normTellKind(f.kind)});if(!f.kind)continue;
      const who=f.on==='scene'?'kai':(A[f.on]?f.on:{A:'kai',B:'mom'}[normWho(f.on)]||'kai');const st=A[who];if(!st)continue;
      const wp=actorWorld(set,st);const hb=wp.y+4.9;const fadein=clamp(age*2.5);
      if(f.kind==='rainbow'){
        rb.visible=true;rb.position.set(wp.x,hb-0.6,wp.z);rb.rotation.y=Math.atan2(camera.position.x-wp.x,camera.position.z-wp.z);
        rb.scale.setScalar(Math.max(0.001,backOut(age/0.8))*0.95);continue}
      const K=KINDS[f.kind];if(!K)continue;const P=pools[f.kind];
      const span=f.on==='scene'?16:(K.wide?9:2.6);
      P.forEach((o,i)=>{
        const n=K.n,r1=h1(i+1),r2=h1(i+50),sz=K.size*0.55*(0.75+0.5*r1)*fadein;let x,y,z;let vis=true;
        if(K.mode==='rise'){const sp_=K.slow?0.22:0.4,fr=((age*sp_+i/n)%1),ang=i*2.399+age*(K.slow?0.6:1.1),r=1.0+0.9*r1;
          x=Math.cos(ang)*r;z=Math.sin(ang)*r*0.7;y=hb-0.4+fr*4.4;o.scale.setScalar(sz*Math.sin(Math.PI*fr)+0.001);if(K.sway)x+=Math.sin(age*3+i)*0.4}
        else if(K.mode==='fall'){const fr=((age*(K.slow?0.28:0.5)+i/n)%1),top=hb+3.5;x=(r1-0.5)*span*2;z=(r2-0.5)*span*1.4;if(K.swirl){x+=Math.sin(age*1.6+i)*0.9;z+=Math.cos(age*1.3+i)*0.6}
          y=top*(1-fr)+0.15;o.scale.setScalar(sz);if(K.spin)o.rotation.set(age*3+i,0,age*2)}
        else{const t0=i*0.1,a=age-t0;if(a<0){vis=false;x=y=z=0}else{const ang=i*2.1,H=hb-0.5,dist=Math.min(a*1.3,1.4+r1*3.2);
          x=Math.cos(ang)*dist;z=Math.sin(ang)*dist*0.8;y=0.34+Math.abs(Math.cos(a*3.4))*H*0.55*Math.exp(-a*0.55);o.scale.setScalar(sz)}}
        if(K.spin&&K.mode==='rise')o.rotation.y=age*2+i;
        if(!vis){return}
        o.visible=true;o.position.set(wp.x+x,y,wp.z+z)});
    }
  }
}
