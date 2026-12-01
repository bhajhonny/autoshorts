import {THREE,rb,bx,cyl,mat,mesh,sph,BLACK,WHITE,clamp,lerp,mulberry,cobbleTex,woodTex,boardTex,clockTex,canvasTex} from './lib.js';
import {makeAvatar} from './avatar.js';

const WALLS=[0xf3e3c3,0xf0b9a0,0xb9d6ef,0xf6e3a1,0xe4c8e8,0xcfe8c0];
const ROOFS=[0xb5413b,0x3a5fa8,0x7a4a35,0x2f7d6a,0x8a3a5a];
export function house(w,d,h,wallC,roofC,rnd,lit=false){
  const g=new THREE.Group();const wall=mat(wallC,{r:0.85}),beam=mat(0x5a3a28,{r:0.8});
  const h1=h*0.55,h2=h*0.45;
  g.add(mesh(bx(w,h1,d),wall,0,h1/2,0,false));
  g.add(mesh(bx(w+0.9,h2,d+0.9),wall,0,h1+h2/2,0,false));
  for(const x of[-1,1])for(const z of[-1,1]){g.add(mesh(bx(0.35,h1,0.35),beam,x*w/2,h1/2,z*d/2));g.add(mesh(bx(0.35,h2,0.35),beam,x*(w+0.9)/2,h1+h2/2,z*(d+0.9)/2))}
  g.add(mesh(bx(w+1.0,0.4,d+1.0),beam,0,h1,0));g.add(mesh(bx(w+1.0,0.4,d+1.0),beam,0,h,0));
  const diag=mesh(bx(0.25,h2*1.1,0.25),beam,w*0.2,h1+h2/2,(d+0.9)/2+0.02);diag.rotation.z=0.6;g.add(diag);
  const rh=h*0.62;const roof=mesh(new THREE.ConeGeometry(0.72,1,4),mat(roofC,{r:0.7}),0,h+rh/2,0,true);roof.scale.set((w+2.2),rh,(d+2.2));roof.rotation.y=Math.PI/4;g.add(roof);
  g.add(mesh(bx(1.2,3,1.2),mat(0x8a6a5a),w*0.25,h+rh*0.3,-d*0.2));
  const gl=lit?mat(0xffd98a,{e:0xffb85a,ei:1.3,r:0.3}):mat(0x9ecbe8,{r:0.15,m:0.2,e:0x3a6a9a,ei:0.25});
  const nwin=Math.max(2,Math.floor(w/3));
  for(let i=0;i<nwin;i++){const x=(i-(nwin-1)/2)*(w/nwin)*0.95;
    for(const [y,zz] of[[h1+h2*0.5,(d+0.9)/2],[h1*0.62,d/2]]){
      g.add(mesh(bx(1.5,1.7,0.25),mat(0xffffff),x,y,zz+0.05));g.add(mesh(bx(1.2,1.4,0.3),gl,x,y,zz+0.08));
      g.add(mesh(bx(0.5,1.5,0.2),mat(rnd()<0.5?0x3a8f6a:0x2f5f9a),x-0.95,y,zz+0.1));g.add(mesh(bx(0.5,1.5,0.2),mat(rnd()<0.5?0x3a8f6a:0x2f5f9a),x+0.95,y,zz+0.1))}}
  g.add(mesh(rb(1.9,3.4,0.3,0.15),mat(0x5a3a22),-w*0.25,1.7,d/2+0.05));
  return g;
}
function castle(){
  const g=new THREE.Group();const st=mat(0xefe9dc,{r:0.8}),blue=mat(0x3a5fb8,{r:0.55});
  g.add(mesh(bx(26,22,14),st,0,11,0));
  for(let i=-6;i<=6;i++)g.add(mesh(bx(1.4,1.6,1.4),st,i*2,22.8,7));
  for(const x of[-17,17]){g.add(mesh(cyl(4.5,4.8,30,14),st,x,15,0));const c=mesh(new THREE.ConeGeometry(6,12,14),blue,x,36,0);g.add(c);for(let i=0;i<6;i++){const a=i/6*6.28;g.add(mesh(bx(1.6,2,1.6),st,x+Math.cos(a)*4.5,31,Math.sin(a)*4.5))}}
  for(const x of[-6,6]){g.add(mesh(cyl(3,3.2,26,12),st,x,13,-1));g.add(mesh(new THREE.ConeGeometry(4.2,10,12),blue,x,31,-1))}
  g.add(mesh(rb(7,10,1,0.4),mat(0x5a3a22),0,5,7.2));
  for(const x of[-9,9])for(const y of[12,17])g.add(mesh(bx(1.6,3,0.3),mat(0x9ecbe8,{e:0x3a6a9a,ei:0.3}),x,y,7.1));
  for(const x of[-17,17]){g.add(mesh(bx(0.2,6,0.2),mat(0x5a3a28),x,42,0));g.add(mesh(bx(3.4,2.2,0.12),mat(0xffffff),x+1.8,44,0))}
  return g;
}
export function lamp(){const g=new THREE.Group();g.add(mesh(cyl(0.18,0.25,7,8),mat(0x2a2a30,{r:0.4}),0,3.5,0,true));g.add(mesh(rb(0.9,1.2,0.9,0.2),mat(0xffe9a0,{e:0xffc060,ei:1.2}),0,7.5,0));g.add(mesh(new THREE.ConeGeometry(0.8,0.7,4),mat(0x2a2a30),0,8.4,0));return g}
export function tree(rnd){const g=new THREE.Group();const hh=3+rnd()*2;g.add(mesh(rb(0.9,hh,0.9,0.25),mat(0x8a5a35,{r:0.8}),0,hh/2,0,true));
  const m=mat([0x3ecf5a,0x55e06b,0x2fbf68,0x7be35a,0xffd94d][Math.floor(rnd()*5)],{r:0.7});const s=2.2+rnd()*1.4;
  g.add(mesh(rb(s*1.6,s*1.2,s*1.6,0.55),m,0,hh+s*0.4,0,true));g.add(mesh(rb(s*1.1,s,s*1.1,0.4),m,0,hh+s*1.2,0,true));return g}

const SKINS=[0xf1c49b,0xe0ac80,0xc68a62,0x8d5a3a,0xf6d4b4];
const HAIRC=[0x2a2230,0x5a3a22,0x8a4a22,0xc9a24a,0x9a2a2a,0x2a3a5a,0x111111];
const CLOTH=[0x3a8f6a,0x8a4a9a,0xc9602a,0x2f6fa8,0x9a3a4a,0x6a6a3a];
const UMBC=[0xd83a4a,0x2f6fd8,0x2fae6a,0xe0a020,0x8a4ad8,0xd8582f];
export function crowdMember(i,o={}){return makeAvatar(Object.assign({skin:SKINS[i%5],hair:['spiky','cap','long','tuft','ponytail','bun'][i%6],hc:HAIRC[(i*3+1)%7],torso:CLOTH[i%6],tie:null,legs:[0x454b5c,0x5a4a3a,0x2a3a5a][i%3],umb:UMBC[i%6]},o))}

export function buildSets(scene){
  const rnd=mulberry(21);const S={};
  const mk=(name,x)=>{const g=new THREE.Group();g.position.set(x,0,0);g.visible=false;scene.add(g);S[name]={g,x,extras:[],lights:[],name};return S[name]};
  // ============ SQUARE (day) ============
  {const s=mk('square',0);const g=s.g;
   const ground=mesh(new THREE.PlaneGeometry(260,260),mat(0xffffff,{map:cobbleTex(46),r:0.9}),0,0,0);ground.rotation.x=-Math.PI/2;g.add(ground);
   for(let i=0;i<20;i++){const a=i/20*Math.PI*2+0.1,r=34+(i%3)*5;const x=Math.cos(a)*r,z=Math.sin(a)*r-10;
     if(z>16)continue;const h=house(9+rnd()*5,9+rnd()*4,10+rnd()*5,WALLS[i%6],ROOFS[i%5],rnd);h.position.set(x,0,z);h.rotation.y=Math.atan2(-x,-(z+10))+Math.PI;g.add(h)}
   const c=castle();c.position.set(0,0,-120);c.scale.setScalar(1.5);g.add(c);
   // fountain + statue
   const f=new THREE.Group();f.position.set(0,0,-14);g.add(f);
   f.add(mesh(cyl(6.4,6.8,1.3,28),mat(0xb8b8c0,{r:0.8}),0,0.65,0,true));f.add(mesh(cyl(5.6,5.6,0.2,28),mat(0x59b8f0,{r:0.1,e:0x2a88d0,ei:0.5}),0,1.3,0));
   f.add(mesh(cyl(2.2,2.6,1,18),mat(0xc8c8d0),0,1.8,0,true));f.add(mesh(cyl(0.9,1.2,3.5,12),mat(0xc8c8d0),0,3.2,0,true));
   const stat=makeAvatar({stone:true,hair:'spiky',tie:null,scale:1.2});stat.root.position.set(0,5,0);stat.arms[0].rotation.z=-1.4;stat.arms[1].rotation.z=1.4;f.add(stat.root);
   // stall
   const st=new THREE.Group();st.position.set(-16,0,-2);st.rotation.y=0.5;g.add(st);
   for(const x of[-3,3])st.add(mesh(cyl(0.2,0.2,7,6),mat(0x5a3a28),x,3.5,-2));
   for(let i=0;i<8;i++)st.add(mesh(bx(1.5,0.3,5),mat(i%2?0xffffff:0xd83a3a),-5.25+i*1.5+0.75,7,-0.5));
   st.add(mesh(bx(7,2.2,2.5),mat(0xa87a4a),0,1.1,-2.5,true));for(let i=0;i<7;i++)st.add(sph(0.4,mat(0xd83030,{r:0.4}),-2.4+i*0.8,2.5,-2.5));
   // lamps, trees
   for(const [x,z] of[[-12,-4],[12,-4],[-10,12],[10,12]]){const l=lamp();l.position.set(x,0,z);g.add(l)}
   for(let i=0;i<10;i++){const a=rnd()*6.28,r=18+rnd()*6;const x=Math.cos(a)*r,z=Math.sin(a)*r-6;if(z>14)continue;const t=tree(rnd);t.position.set(x,0,z);g.add(t)}
   // sun + clouds
   s.sun=new THREE.Mesh(new THREE.SphereGeometry(10,24,16),new THREE.MeshBasicMaterial({color:0xfff2a0,fog:false}));s.sun.position.set(-60,70,-160);g.add(s.sun);
   s.clouds=[];for(let i=0;i<9;i++){const c=new THREE.Group();const m=mat(0xffffff,{r:1,e:0xffffff,ei:0.5});for(let k=0;k<5;k++)c.add(sph(3+rnd()*2.4,m,k*3.6-7,rnd()*1.4,rnd()*2,1,0.7,1));c.position.set((i-4)*30,48+rnd()*14,-90+rnd()*40);c.userData.x0=c.position.x;g.add(c);s.clouds.push(c)}
   // extras: townsfolk with umbrellas
   const P=[[-9,-2],[-6,6],[7,4],[10,-3],[-12,3],[13,2],[4,-6],[-4,-8],[2,9],[-2,12],[9,10],[-8,10]];
   P.forEach(([x,z],i)=>{const a=crowdMember(i);a.root.position.set(x,0,z);a.root.rotation.y=Math.atan2(-x*0.3,10-z)+(i%2?0.4:-0.4);a.home=[x,z];a.ry=a.root.rotation.y;g.add(a.root);s.extras.push(a)});
  }
  // ============ CLASSROOM ============
  {const s=mk('class',300);const g=s.g;
   const floor=mesh(new THREE.PlaneGeometry(26,28),mat(0xffffff,{map:woodTex([5,6]),r:0.7}),0,0,0);floor.rotation.x=-Math.PI/2;g.add(floor);
   const wallM=mat(0xf0e4cc,{r:0.9}),ceil=mat(0xfff6e6,{r:0.9});
   g.add(mesh(bx(26,10,0.5),wallM,0,5,-13.8));g.add(mesh(bx(26,10,0.5),wallM,0,5,13.8));g.add(mesh(bx(0.5,10,28),wallM,-13,5,0));g.add(mesh(bx(0.5,10,28),wallM,13,5,0));g.add(mesh(bx(26,0.5,28),ceil,0,10,0));
   g.add(mesh(bx(26,1.4,0.6),mat(0x7a5a3a),0,0.7,-13.6));g.add(mesh(bx(0.6,1.4,28),mat(0x7a5a3a),-12.8,0.7,0));g.add(mesh(bx(0.6,1.4,28),mat(0x7a5a3a),12.8,0.7,0));
   // board
   g.add(mesh(rb(15,6.2,0.4,0.15),mat(0x8a5a2a),0,5.2,-13.3,true));g.add(mesh(bx(14.2,5.4,0.1),mat(0xffffff,{map:boardTex(),r:0.9}),0,5.2,-13.05));
   // windows left wall
   s.win=[];for(const z of[-8,0,8]){g.add(mesh(bx(0.3,5.4,4.4),mat(0xffffff),-12.7,5.4,z));const w=mesh(bx(0.2,4.8,3.8),new THREE.MeshBasicMaterial({color:0xcfeaff}),-12.6,5.4,z);g.add(w);s.win.push(w)}
   // bookshelf right wall + frame
   g.add(mesh(bx(1.4,8,9),mat(0x6a4a2a),12,4,-4));for(let r=0;r<4;r++)for(let i=0;i<14;i++)g.add(mesh(bx(0.9,1.6,0.45),mat([0xd83a4a,0x2f6fd8,0x2fae6a,0xe0a020,0x8a4ad8][(i+r)%5]),11.6,1.2+r*1.9,-8+i*0.64));
   g.add(mesh(rb(3.2,3.8,0.3,0.1),mat(0xe0b020,{m:0.6}),6,6.5,-13.3));g.add(mesh(bx(2.6,3.2,0.1),mat(0x6a4a3a),6,6.5,-13.12));
   // chandeliers (emissive)
   for(const z of[-6,3,10]){g.add(mesh(cyl(0.06,0.06,2,6),mat(0xb08a50),0,9.6,z));g.add(mesh(cyl(0.9,0.9,0.2,12),mat(0xb08a50),0,8.6,z));for(let i=0;i<5;i++){const a=i/5*6.28;g.add(sph(0.3,mat(0xffe9a0,{e:0xffc060,ei:1.4}),Math.cos(a)*0.9,8.5,z+Math.sin(a)*0.9))}}
   const pl=new THREE.PointLight(0xffe2b0,90,40,1.4);pl.position.set(0,8,-2);g.add(pl);s.lights.push(pl);
   // teacher desk
   g.add(mesh(rb(5,2.6,2.4,0.15),mat(0x7a4a2a),0,1.3,-10.5,true));
   // student desks
   const names=[];for(const z of[-4,-0.5,3,6.5])for(const x of[-7,-2.5,2.5,7]){
     g.add(mesh(rb(3.4,0.25,2.2,0.08),mat(0xa8743a),x,2.5,z,true));g.add(mesh(bx(0.2,2.4,0.2),mat(0x4a3a2a),x-1.5,1.2,z+0.8));g.add(mesh(bx(0.2,2.4,0.2),mat(0x4a3a2a),x+1.5,1.2,z+0.8));g.add(mesh(bx(0.2,2.4,0.2),mat(0x4a3a2a),x-1.5,1.2,z-0.8));g.add(mesh(bx(0.2,2.4,0.2),mat(0x4a3a2a),x+1.5,1.2,z-0.8));
     g.add(mesh(rb(1.8,0.22,1.8,0.06),mat(0x8a5a2a),x,1.55,z+2.0));g.add(mesh(rb(1.8,1.8,0.2,0.06),mat(0x8a5a2a),x,2.5,z+2.9));names.push([x,z])}
   s.desks=names;
   // seated students (not Kai's seat: [-2.5,6.5])
   names.forEach(([x,z],i)=>{if(x===-2.5&&z===6.5)return;const a=crowdMember(i+3,{torso:0x1f3d8f,tie:0xc0202a,legs:0x454b5c,hair:['spiky','tuft','long','cap','ponytail','bun'][i%6],hc:i===0?0xb02a2a:HAIRC[i%7]});
     a.root.position.set(x,0.08,z+1.9);a.root.rotation.y=Math.PI;a.home=[x,z+1.9];a.ry=Math.PI;a.seated=true;a.legs[0].rotation.x=a.legs[1].rotation.x=-1.57;a.arms[0].rotation.x=a.arms[1].rotation.x=-0.9;g.add(a.root);s.extras.push(a)});
  }
  // ============ BEDROOM ============
  {const s=mk('bed',600);const g=s.g;
   const floor=mesh(new THREE.PlaneGeometry(22,22),mat(0xffffff,{map:woodTex([4,4]),r:0.6}),0,0,0);floor.rotation.x=-Math.PI/2;g.add(floor);
   const wm=mat(0x5a6aa8,{r:0.9});
   g.add(mesh(bx(22,11,0.4),wm,0,5.5,-11));g.add(mesh(bx(22,11,0.4),wm,0,5.5,11));g.add(mesh(bx(0.4,11,22),wm,-11,5.5,0));g.add(mesh(bx(0.4,11,22),wm,11,5.5,0));g.add(mesh(bx(22,0.4,22),mat(0x4a5a98),0,11,0));
   // window w/ night sky
   g.add(mesh(bx(6.4,6.4,0.4),mat(0xeeeeee),0,6.5,-10.7));g.add(mesh(bx(5.6,5.6,0.2),new THREE.MeshBasicMaterial({color:0x0f1c4a}),0,6.5,-10.5));
   g.add(mesh(new THREE.CircleGeometry(0.9,20),new THREE.MeshBasicMaterial({color:0xfff2c0}),1.2,7.6,-10.38));
   for(let i=0;i<14;i++)g.add(mesh(bx(0.18,0.18,0.05),new THREE.MeshBasicMaterial({color:0xffffff}),-2.4+rnd()*4.8,4.3+rnd()*4.4,-10.38));
   g.add(mesh(bx(0.25,5.6,0.3),mat(0xeeeeee),0,6.5,-10.4));g.add(mesh(bx(5.6,0.25,0.3),mat(0xeeeeee),0,6.5,-10.4));
   // bed
   g.add(mesh(rb(5.6,1.2,9.4,0.15),mat(0x7a4a2a),0,0.6,0,true));g.add(mesh(rb(5.2,0.7,9,0.2),mat(0xf4f0ea),0,1.5,0.1,true));
   g.add(mesh(rb(5.6,3.6,0.5,0.15),mat(0x7a4a2a),0,2.4,-4.8,true));
   g.add(mesh(rb(3.2,0.6,1.8,0.25),mat(0xffffff),0,2.0,-3.4,true));
   g.add(mesh(rb(5.3,0.55,5.6,0.22),mat(0x2f6fd8,{r:0.8}),0,2.55,1.7,true));
   for(let i=0;i<8;i++)g.add(sph(0.18,mat(0xffd23f,{e:0xffb000,ei:0.4}),-2+rnd()*4,2.9,0.2+rnd()*4.5));
   // nightstand + lamp
   g.add(mesh(rb(2,2.2,2,0.1),mat(0x7a4a2a),4.4,1.1,-3.6,true));g.add(mesh(cyl(0.3,0.5,0.8,10),mat(0xe0b020,{m:0.5}),4.4,2.6,-3.6));
   const sh=mesh(cyl(0.8,1.2,1.3,12),mat(0xffe9b0,{e:0xffc060,ei:1.2}),4.4,3.5,-3.6);g.add(sh);
   const lp=new THREE.PointLight(0xffc880,200,40,1.4);lp.position.set(4.2,4.0,-3.2);g.add(lp);s.lights.push(lp);
   // rug, wardrobe, shelf, toy
   const rug=mesh(cyl(4.5,4.5,0.08,24),mat(0x9a3a5a),-6,0.05,3);g.add(rug);
   g.add(mesh(rb(3.4,8,2,0.15),mat(0x6a4a2a),-9,4,-7,true));g.add(mesh(rb(5,0.3,1.4,0.05),mat(0x7a4a2a),-8,5.6,-10.2));
   for(let i=0;i<5;i++)g.add(mesh(rb(0.8,1.2,0.8,0.15),mat([0xd83a4a,0x2fae6a,0xe0a020,0x2f6fd8,0x8a4ad8][i]),-10+i*1.0,6.3,-10.2));
   g.add(sph(1,mat(0xd8a0a0,{r:0.9}),-6.5,1,3,1,1,1,true));
   const ml=new THREE.PointLight(0xa0b0ff,140,50,1.2);ml.position.set(0,8,-8);g.add(ml);s.lights.push(ml);
  }
  // ============ STREET (rain night) ============
  {const s=mk('street',900);const g=s.g;
   const ground=mesh(new THREE.PlaneGeometry(160,160),mat(0xffffff,{map:cobbleTex(34,[0.6,0.7,0.85]),r:0.35,m:0.1}),0,0,-20);ground.rotation.x=-Math.PI/2;g.add(ground);
   const lights=[];
   for(let i=0;i<9;i++)for(const side of[-1,1]){const z=-44+i*10.5;const h=house(11,9.5,11+rnd()*6,WALLS[(i+(side>0?2:0))%6],ROOFS[i%5],rnd,rnd()<0.7);
     h.position.set(side*(12.5+5),0,z);h.rotation.y=side>0?-Math.PI/2:Math.PI/2;g.add(h)}
   for(let i=0;i<5;i++)for(const side of[-1,1]){const z=-42+i*20+(side>0?9:0);const l=lamp();l.scale.setScalar(0.9);l.position.set(side*7,0,z);g.add(l);
     const pl=new THREE.PointLight(0xffb060,i%2?36:44,30,1.5);pl.position.set(side*7,7.3,z);if(i>0&&i<4){g.add(pl);s.lights.push(pl)}}
   // hanging lantern strings
   for(let i=0;i<7;i++){const z=-40+i*11;for(let k=0;k<7;k++){const x=-9+k*3;g.add(sph(0.35,mat(0xffc060,{e:0xffa030,ei:2}),x,9.2-Math.sin(k/6*3.14)*0.8,z))}}
   // puddles
   for(let i=0;i<14;i++){const p=mesh(cyl(0.9+rnd()*1.4,0.9+rnd()*1.4,0.04,18),mat(0x4a7aa8,{r:0.05,m:0.4,e:0x2a5a88,ei:0.4}),(rnd()-0.5)*11,0.03,-34+rnd()*34,false,false);g.add(p)}
   // adults along both sides
   const spots=[[-5.3,-8,1],[5.5,-9,-1],[-4.8,-14,1],[5.2,-17,-1],[-5.5,-22,1],[4.9,-4,-1],[-5,-2,1],[5.4,-26,-1],[-5.2,-29,1],[5.2,-12,-1]];
   spots.forEach(([x,z,sd],i)=>{const a=crowdMember(i+5,{scale:1.1});a.root.position.set(x,0,z);a.root.rotation.y=sd>0?Math.PI/2:-Math.PI/2;a.home=[x,z];a.ry=a.root.rotation.y;a.pid=i;g.add(a.root);s.extras.push(a)});
  }
  // ============ TOWER PLAZA (dusk/storm) ============
  {const s=mk('tower',1200);const g=s.g;
   const ground=mesh(new THREE.PlaneGeometry(260,260),mat(0xffffff,{map:cobbleTex(46,[1,0.9,0.95]),r:0.85}),0,0,0);ground.rotation.x=-Math.PI/2;g.add(ground);
   for(let i=0;i<18;i++){const a=i/18*Math.PI*2,r=40+(i%3)*4;const x=Math.cos(a)*r,z=Math.sin(a)*r-12;if(z>20)continue;const h=house(10+rnd()*5,9+rnd()*4,11+rnd()*5,WALLS[i%6],ROOFS[i%5],rnd,rnd()<0.5);h.position.set(x,0,z);h.rotation.y=Math.atan2(-x,-(z+12))+Math.PI;g.add(h)}
   // clock tower
   const T=new THREE.Group();T.position.set(0,0,-22);g.add(T);const stone=mat(0xcfc3ae,{r:0.85});
   T.add(mesh(bx(11,3,11),stone,0,1.5,0,true));T.add(mesh(bx(8.6,30,8.6),stone,0,17,0,true));
   for(let i=0;i<5;i++)T.add(mesh(bx(9.2,0.5,9.2),mat(0x8a7a64),0,6+i*5.5,0));
   T.add(mesh(bx(9.6,6.5,9.6),stone,0,35,0,true));
   const face=mesh(new THREE.CircleGeometry(3.4,32),mat(0xffffff,{map:clockTex(),e:0xffe9b0,ei:0.35}),0,35,4.9);T.add(face);
   T.add(mesh(new THREE.ConeGeometry(7.2,13,4),mat(0x3a5fb8,{r:0.55}),0,45.5,0,true)).rotation.y=Math.PI/4;
   T.add(mesh(rb(3.2,5.4,0.5,0.3),mat(0x5a3a22),0,4.4,4.4));
   s.glow=new THREE.PointLight(0xffd090,60,60,1.4);s.glow.position.set(0,12,-12);g.add(s.glow);s.lights.push(s.glow);
   for(const [x,z] of[[-14,-8],[14,-8],[-20,8],[20,8]]){const l=lamp();l.position.set(x,0,z);g.add(l)}
   // clouds for storm / threads
   s.clouds=[];const cm=mat(0x7a8296,{r:1,e:0x4a5570,ei:0.7});
   for(let i=0;i<22;i++){const c=new THREE.Group();for(let k=0;k<6;k++)c.add(sph(3.2+rnd()*2.6,cm,k*3.4-8,rnd()*1.8,rnd()*3,1,0.65,1));
     const a=i/22*Math.PI*2+rnd()*0.3,r=10+rnd()*34;c.position.set(Math.cos(a)*r,32+rnd()*20,Math.sin(a)*r-4);c.userData={a,r,h:c.position.y};g.add(c);s.clouds.push(c)}
   s.threads=[];for(let i=0;i<22;i++){const m=mesh(cyl(0.2,0.2,1,6),new THREE.MeshBasicMaterial({color:0x9ff4ff,transparent:true,opacity:0.9,fog:false}));m.visible=false;g.add(m);s.threads.push(m)}
   s.beads=[];for(let i=0;i<22*3;i++){const b=sph(0.22,new THREE.MeshBasicMaterial({color:0xffffff,fog:false}));b.visible=false;g.add(b);s.beads.push(b)}
   // crowd (appears late)
   const P=[];for(let i=0;i<16;i++){const a=i/16*Math.PI*2+0.2,r=13+(i%3)*3.5;P.push([Math.cos(a)*r,Math.sin(a)*r*0.8+2,a])}
   P.forEach(([x,z],i)=>{const a=crowdMember(i+2,{scale:1.05});a.root.position.set(x,0,z);a.root.rotation.y=Math.atan2(-x,-z);a.home=[x,z];a.ry=a.root.rotation.y;a.crowd=true;g.add(a.root);s.extras.push(a)});
  }
  return S;
}
