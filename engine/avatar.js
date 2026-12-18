import {THREE,rb,bx,cyl,mat,mesh,sph,BLACK,WHITE,clamp,lerp,ease} from './lib.js';
import {normHair,normCharStyle,normPose,normExpr} from './enums.js';


// ---- "Golu Bhaiyaa": original desi hero (cream kurta, green Nehru jacket, checked gamchha, mustache, wavy quiff)
function addGolu(A,o,torso,head,root){
  const cream=mat(0xf3ead6,{r:0.85}),creamD=mat(0xd9ccb0,{r:0.9}),jac=mat(0x1f6b4a,{r:0.55}),jacD=mat(0x144a33,{r:0.6}),gold=mat(0xe6b422,{r:0.3,m:0.7}),
    hairM=mat(0x15121a,{r:0.4}),steel=mat(0xc8ccd4,{r:0.25,m:0.9}),red=mat(0xd0262c,{r:0.7}),whiteC=mat(0xfafafa,{r:0.8}),brown=mat(0x6a3f22,{r:0.6});
  // long kurta skirt over the pyjama + hem band
  torso.add(mesh(rb(1.8,1.05,1.0,0.22),cream,0,-0.28,0,true));
  torso.add(mesh(rb(1.82,0.1,1.02,0.05),gold,0,-0.78,0));
  for(const x of[-0.55,0.55])torso.add(mesh(rb(0.05,0.9,0.03,0.015),creamD,x,-0.28,0.51));      // fabric folds
  // side slits
  for(const s of[-1,1])torso.add(mesh(rb(0.05,0.5,0.9,0.02),creamD,s*0.9,-0.5,0));
  // Nehru jacket: front panels, back, lapels, edge trim
  for(const s of[-1,1]){
    torso.add(mesh(rb(0.78,1.62,0.12,0.08),jac,s*0.44,0.86,0.5,true));
    torso.add(mesh(rb(0.12,1.62,0.14,0.04),jacD,s*0.08,0.86,0.52));
    torso.add(mesh(rb(0.11,1.55,0.13,0.04),gold,s*0.78,0.9,0.5));
  }
  torso.add(mesh(rb(1.74,1.62,0.1,0.1),jac,0,0.86,-0.47));
  // kurta placket, buttons, collar
  torso.add(mesh(rb(0.2,0.7,0.05,0.02),cream,0,1.5,0.5));
  for(let i=0;i<3;i++)torso.add(sph(0.05,gold,0,1.72-i*0.22,0.54));
  torso.add(mesh(rb(0.62,0.2,0.62,0.08),cream,0,1.72,0.0));
  // pocket + pocket square
  torso.add(mesh(rb(0.3,0.26,0.05,0.03),jacD,0.5,1.25,0.57));
  torso.add(mesh(rb(0.16,0.12,0.05,0.02),red,0.52,1.42,0.57));
  // gamchha: red and white checked scarf draped over the neck with a hanging tail
  const chk=document.createElement('canvas');chk.width=chk.height=64;const g=chk.getContext('2d');g.fillStyle='#d0262c';g.fillRect(0,0,64,64);g.fillStyle='#fafafa';
  for(let i=0;i<4;i++)for(let j=0;j<4;j++)if((i+j)%2==0)g.fillRect(i*16,j*16,16,16);
  const tex=new THREE.CanvasTexture(chk);tex.colorSpace=THREE.SRGBColorSpace;tex.wrapS=tex.wrapT=THREE.RepeatWrapping;tex.repeat.set(2,1);
  const gm=mat(0xffffff,{r:0.8,map:tex});
  const neck=mesh(rb(1.3,0.3,1.0,0.12),gm,0,1.78,0.02,true);torso.add(neck);
  const tail=mesh(rb(0.34,1.2,0.07,0.04),gm,-0.42,1.1,0.56,true);tail.rotation.z=0.06;torso.add(tail);
  // sleeve cuffs + kada (steel bangle) + rolled sleeve band
  A.arms.forEach((a,i)=>{
    a.add(mesh(rb(0.64,0.22,0.64,0.08),creamD,0,-0.86,0));
    const k=new THREE.Mesh(new THREE.TorusGeometry(0.28,0.05,8,16),steel);k.rotation.x=Math.PI/2;k.position.y=-1.08;a.add(k);
    a.add(mesh(rb(0.62,0.12,0.62,0.05),jacD,0,-0.12,0));
  });
  // wavy black hair: base, big swept quiff, side curls
  head.add(mesh(rb(1.3,0.5,1.22,0.24),hairM,0,1.2,-0.02,true));
  head.add(mesh(rb(1.3,1.0,0.4,0.2),hairM,0,0.72,-0.5));
  const q=mesh(rb(1.0,0.5,0.8,0.25),hairM,0.12,1.5,0.18,true);q.rotation.z=-0.22;head.add(q);
  const q2=mesh(rb(0.7,0.4,0.6,0.2),hairM,0.4,1.62,0.22,true);q2.rotation.z=-0.5;head.add(q2);
  for(const [x,y,z] of [[-0.62,0.98,0.1],[0.62,0.98,0.1],[-0.64,0.7,-0.05],[0.64,0.7,-0.05]])head.add(sph(0.2,hairM,x,y,z,0.8,1.3,1,true));
  head.add(mesh(rb(1.0,0.14,0.14,0.06),hairM,0,1.05,0.56)); // fringe
  // thick mustache, bushy brows, nose, sideburns
  for(const s of[-1,1]){const m=mesh(rb(0.36,0.12,0.12,0.05),hairM,s*0.17,0.43,0.6);m.rotation.z=s*-0.18;head.add(m);
    head.add(sph(0.06,hairM,s*0.38,0.4,0.58,1,1.6,1));}
  head.add(sph(0.09,mat(0xc9855a,{r:0.7}),0,0.5,0.62,1,1.1,1));
  A.brows.forEach(b=>{b.scale.set(1.25,2.2,1)});
  // caps of the shoes -> brown leather chappals with strap
  A.legs.forEach(l=>{l.add(mesh(rb(0.72,0.1,0.34,0.04),brown,0,-1.12,0.38));});
}

export function makeAvatar(o={}){o=Object.assign({},o);o.hair=normHair(o.hair,'3d','cap');o.style=normCharStyle(o.style);
  o=Object.assign({skin:0xf1c49b,hair:'cap',hc:0x2a2230,torso:0x1f3d8f,legs:0x454b5c,tie:0xc0202a,badge:true,robe:null,trim:0xffd23f,glasses:false,shoes:0x24242c,scale:1,stone:false},o);
  const root=new THREE.Group();const A={root};
  const skinM=mat(o.skin,{r:0.75});const torsoM=mat(o.torso,{r:0.6});
  A.legs=[];
  for(const s of[-1,1]){
    const g=new THREE.Group();g.position.set(s*0.4,1.5,0);
    g.add(mesh(rb(0.74,1.3,0.74,0.16),mat(o.legs,{r:0.7}),0,-0.65,0,true));
    g.add(mesh(rb(0.8,0.34,1.0,0.12),mat(o.shoes,{r:0.5}),0,-1.33,0.1,true));
    root.add(g);A.legs.push(g);
  }
  const torso=new THREE.Group();torso.position.y=1.5;root.add(torso);A.torso=torso;
  torso.add(mesh(rb(1.72,1.7,0.92,0.22),torsoM,0,0.85,0,true));
  if(o.tie!=null){
    torso.add(mesh(rb(0.55,1.0,0.05,0.02),mat(0xffffff),0,1.12,0.47));
    torso.add(mesh(rb(0.2,0.85,0.05,0.02),mat(o.tie),0,1.02,0.5));
    if(o.badge)torso.add(mesh(rb(0.34,0.38,0.05,0.04),mat(o.trim,{r:0.35,e:0xffa000,ei:0.3}),0.55,1.28,0.48));
  }
  if(o.robe){
    const rm=mat(o.robe,{r:0.65});
    root.add(mesh(rb(2.05,2.95,1.2,0.38),rm,0,1.62,0,true));
    for(const x of[-0.14,0.14])root.add(mesh(rb(0.08,2.5,0.05,0.02),mat(o.trim,{r:0.4}),x,1.55,0.62));
    A.legs.forEach(l=>l.visible=false);
  }
  A.arms=[];
  for(const s of[-1,1]){
    const g=new THREE.Group();g.position.set(s*1.12,1.55,0);
    g.add(mesh(rb(0.58,1.0,0.58,0.18),o.robe?mat(o.robe):torsoM,0,-0.5,0,true));
    g.add(mesh(rb(0.62,0.1,0.62,0.04),mat(0xffffff),0,-1.0,0));
    g.add(mesh(rb(0.52,0.62,0.52,0.16),skinM,0,-1.3,0,true));
    torso.add(g);A.arms.push(g);
  }
  const head=new THREE.Group();head.position.y=1.7;torso.add(head);A.head=head;
  head.add(mesh(rb(1.24,1.18,1.12,0.44,4),skinM,0,0.6,0,true));
  A.eyes=[];A.brows=[];
  const hairM=mat(o.hc,{r:0.55});
  for(const s of[-1,1]){
    const e=new THREE.Group();e.position.set(s*0.28,0.66,0.56);
    e.add(sph(1,BLACK,0,0,0,0.075,0.14,0.05));e.add(sph(0.03,WHITE,0.02,0.06,0.04));
    head.add(e);A.eyes.push(e);
    const b=mesh(bx(0.27,0.05,0.04),hairM,s*0.28,0.92,0.57,false,false);head.add(b);A.brows.push(b);
    head.add(sph(1,mat(0xf0a09a,{r:0.8,tr:true,op:0.55}),s*0.44,0.42,0.53,0.13,0.08,0.03));
  }
  const mouth=new THREE.Group();mouth.position.set(0,0.3,0.57);head.add(mouth);A.mouth=mouth;
  A.arc=mesh(new THREE.TorusGeometry(0.15,0.028,6,14,Math.PI),BLACK,0,0.04,0,false,false);mouth.add(A.arc);
  A.open=sph(1,mat(0x5a1a24,{r:0.4}),0,-0.02,-0.005,0.13,0.03,0.04);mouth.add(A.open);
  // hair
  const hair=new THREE.Group();head.add(hair);
  if(o.hair==='spiky'||o.hair==='cap'||o.hair==='ponytail'||o.hair==='long'||o.hair==='bun'){
    hair.add(mesh(rb(1.3,0.42,1.2,0.2),hairM,0,1.24,-0.02,true));
    hair.add(mesh(rb(1.3,0.95,0.4,0.2),hairM,0,0.75,-0.5));
  }
  if(o.hair==='spiky'){
    const r=[[0,1.45,0.1,0],[-0.45,1.4,0.2,0.5],[0.45,1.4,0.2,-0.5],[-0.3,1.4,-0.3,0.4],[0.3,1.4,-0.3,-0.4],[0,1.38,-0.45,0],[-0.62,1.2,-0.1,0.9],[0.62,1.2,-0.1,-0.9],[0.1,1.5,0.35,0]];
    for(const [x,y,z,rz] of r){const c=mesh(new THREE.ConeGeometry(0.2,0.75,5),hairM,x,y,z,true);c.rotation.z=rz;c.rotation.x=z*0.6;hair.add(c)}
    hair.add(mesh(rb(1.0,0.12,0.1,0.05),hairM,0,1.06,0.58));
  }
  if(o.hair==='long'){hair.add(mesh(rb(1.35,1.9,0.35,0.2),hairM,0,0.1,-0.58,true));for(const s of[-1,1])hair.add(mesh(rb(0.2,1.0,0.5,0.1),hairM,s*0.62,0.55,-0.1))}
  if(o.hair==='ponytail'){hair.add(mesh(rb(0.32,1.2,0.32,0.14),hairM,0,0.35,-0.78,true));hair.add(mesh(rb(0.42,0.14,0.42,0.05),mat(0xff5a7a),0,0.95,-0.62))}
  if(o.hair==='bun'){hair.add(sph(0.38,hairM,0,1.5,-0.1,1,1,1,true))}
  if(o.hair==='cap'){hair.add(mesh(rb(1.32,0.16,0.18,0.07),hairM,0,1.08,0.52))}
  if(o.hair==='tuft'){hair.add(mesh(rb(1.3,0.42,1.2,0.2),hairM,0,1.1,0,true));hair.add(mesh(rb(0.6,0.3,0.5,0.15),hairM,0.1,1.4,0.25,true))}
  if(o.glasses){for(const s of[-1,1]){const g=new THREE.Mesh(new THREE.TorusGeometry(0.17,0.022,6,16),mat(0x8a7a30,{m:0.6,r:0.3}));g.position.set(s*0.28,0.66,0.58);head.add(g)}head.add(mesh(bx(0.18,0.03,0.03),mat(0x8a7a30),0,0.68,0.58,false,false))}
  if(o.style==='golu')addGolu(A,o,torso,head,root);
  // umbrella
  const um=new THREE.Group();um.visible=false;root.add(um);A.um=um;
  um.add(mesh(cyl(0.05,0.05,3.2,6),mat(0x4a3a2a,{r:0.5}),0,1.6,0));
  const can=new THREE.Group();can.position.y=3.0;um.add(can);A.can=can;
  A.canMesh=mesh(new THREE.SphereGeometry(1,20,10,0,Math.PI*2,0,Math.PI/2),mat(o.umb??0xd83a4a,{r:0.55,side:THREE.DoubleSide}),0,0,0,true);can.add(A.canMesh);
  um.position.set(1.5,1.4,0.35);
  root.scale.setScalar(o.scale);
  if(o.stone){root.traverse(m=>{if(m.isMesh)m.material=mat(0x9a9aa2,{r:0.9})})}
  A.baseScale=o.scale;A.mouthOpen=0;
  return A;
}

export const EXPR={
  neutral:{ba:0,mc:0.15,mo:0,ex:1,ey:1,bh:0},
  smile:{ba:0,mc:1,mo:0,ex:1,ey:1,bh:0.01},
  grin:{ba:0,mc:1,mo:0.5,ex:1.05,ey:0.8,bh:0.02},
  nervous:{ba:-0.4,mc:0.35,mo:0.1,ex:0.95,ey:1.2,bh:0.04},
  worry:{ba:-0.55,mc:-0.7,mo:0.05,ex:1.1,ey:1.25,bh:0.05},
  sad:{ba:-0.65,mc:-0.9,mo:0,ex:1,ey:0.78,bh:0.01},
  shock:{ba:-0.35,mc:0,mo:0.9,ex:1.3,ey:1.55,bh:0.1},
  smug:{ba:0.35,mc:0.8,mo:0,ex:1,ey:0.6,bh:0.01},
  angry:{ba:0.75,mc:-0.5,mo:0.1,ex:1,ey:0.8,bh:-0.02},
  determined:{ba:0.45,mc:0.1,mo:0,ex:1,ey:0.85,bh:-0.01},
  stiff:{ba:-0.15,mc:0.55,mo:0.05,ex:1,ey:1,bh:0.02},
  deadpan:{ba:0.05,mc:0,mo:0,ex:1,ey:0.7,bh:0},
  soft:{ba:-0.35,mc:0.6,mo:0,ex:1,ey:0.95,bh:0.02},
  stare:{ba:0,mc:-0.05,mo:0,ex:1.1,ey:1.2,bh:0.02},
};

// pose: returns joint targets. ph = seconds of animation, lr = left/right
export function applyAvatar(A,st,t,env,uBeat,ph){
  const P=normPose(st.pose,'3d','idle');const sw=Math.sin(ph*2.0);
  let aR=[0.08,0.1],aL=[0.08,0.1],lR=0,lL=0,lean=0,bob=0,sit=false,ry=st.ry||0,rx=0,rootY=st.y||0;
  const s7=Math.sin(ph*8.5);
  switch(P){
    case 'idle':bob=0.03*sw;break;
    case 'talk':aR=[-0.55*(0.5+0.5*Math.sin(ph*3.3)),0.45];aL=[-0.2*(0.5+0.5*Math.sin(ph*2.7+1)),0.2];bob=0.02*sw;break;
    case 'walk':lR=s7*0.75;lL=-s7*0.75;aR=[-s7*0.55,0.1];aL=[s7*0.55,0.1];bob=Math.abs(Math.cos(ph*8.5))*0.12;break;
    case 'sit':sit=true;lR=-1.57;lL=-1.57;aR=[-0.35,0.12];aL=[-0.35,0.12];bob=0.02*sw;break;
    case 'sit_talk':sit=true;lR=-1.57;lL=-1.57;aR=[-0.9,0.1];aL=[-0.5,0.1];break;
    case 'shrug':aR=[-0.2,0.85];aL=[-0.2,0.85];lean=0;break;
    case 'point':aR=[-1.5,0.1];break;
    case 'up':aR=[-2.9,0.15];aL=[-2.9,0.15];break;
    case 'arms_out':aR=[0,1.5];aL=[0,1.5];break;
    case 'cover':aR=[-2.3,-0.25];aL=[-2.3,-0.25];break;
    case 'cross':aR=[-1.1,-0.7];aL=[-1.1,-0.7];break;
    case 'wipe':aR=[-2.1+0.25*Math.sin(ph*13),-0.3];aL=[0.1,0.1];break;
    case 'wave':aR=[0,2.5+0.35*Math.sin(ph*10)];break;
    case 'hold':aR=[-0.4,0.9];aL=[0.05,0.1];bob=0.02*sw;break;
    case 'palm':aR=[-1.35,0.25];aL=[0.1,0.1];break;
    case 'think':aR=[-2.0,-0.1];aL=[-0.3,0.15];break;
    case 'lie':rx=-Math.PI/2;aR=[0,0.15];aL=[0,0.15];break;
    case 'bedsit':sit=true;lR=-1.57;lL=-1.57;aR=[-0.5,0.15];aL=[-0.5,0.15];break;
    case 'run':lR=Math.sin(ph*13)*1.0;lL=-lR;aR=[-lR*0.9,0.1];aL=[lR*0.9,0.1];bob=Math.abs(Math.cos(ph*13))*0.2;break;
  }
  if(st.arms){if(st.arms.R)aR=st.arms.R;if(st.arms.L)aL=st.arms.L}
  A.arms[1].rotation.set(aR[0],0,aR[1]);A.arms[0].rotation.set(aL[0],0,-aL[1]);
  A.legs[1].rotation.x=lR;A.legs[0].rotation.x=lL;
  if(sit)rootY+=0.08;
  A.root.position.y=rootY+bob;A.root.rotation.set(rx,ry,0);
  A.root.scale.setScalar(A.baseScale*(st.sc||1));
  A.torso.rotation.x=lean+(st.lean||0);
  A.head.rotation.set(st.hx||0,st.hy||0,st.hz||0);
  const E=EXPR[normExpr(st.e,'neutral')]||EXPR.neutral;
  // blink
  const bl=((t*1.0+(st.seed||0)*0.37)%3.1)>3.0?0.08:1;
  A.eyes.forEach(e=>e.scale.set(E.ex,Math.max(0.06,E.ey*bl*(st.eo??1)),1));
  A.brows.forEach((b,i)=>{b.rotation.z=i?E.ba:-E.ba;b.position.y=0.92+E.bh+(E.ba<0?0.03:0)});
  const mo=Math.max(E.mo,st.speak?env*0.95:0,st.mo||0);
  const mc=E.mc;
  A.arc.scale.set(1,Math.max(0.001,Math.abs(mc)),1);A.arc.rotation.z=mc>0?Math.PI:0;A.arc.position.y=mc>0?0.05:-0.02;A.arc.visible=mo<0.5||Math.abs(mc)>0.05;
  A.open.scale.set(0.13*(1+0.4*mo),0.012+0.15*mo,0.04);A.open.visible=mo>0.04;
  // umbrella
  if(st.um!==undefined&&st.um!==null){
    A.um.visible=true;const o=st.um; // 0 closed .. 1 open
    A.can.scale.set(lerp(0.13,1.9,o),lerp(1.5,1.0,o),lerp(0.13,1.9,o));
    A.can.position.y=lerp(1.6,3.0,o)+(1-o)*0.0;
    A.um.rotation.z=lerp(2.2,0,o);A.um.position.set(lerp(1.3,1.45,o),lerp(1.2,1.4,o),0.35);
    if(o<0.5&&P!=='hold'){}
  }else A.um.visible=false;
}
