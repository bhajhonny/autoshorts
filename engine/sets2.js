// Extra locations: forest, rooftop, beach
import {THREE,rb,bx,cyl,mat,mesh,sph,canvasTex,mulberry} from './lib.js';
import {tree,lamp} from './sets.js';
const flat=(w,d,c,x,y,z,o={})=>{const m=mesh(new THREE.PlaneGeometry(w,d),mat(c,o),x,y,z);m.rotation.x=-Math.PI/2;return m};
export function addSets(S,scene){
  const mk=(name,x)=>{const g=new THREE.Group();g.position.set(x,0,0);g.visible=false;scene.add(g);S[name]={g,x,extras:[],lights:[],name};return S[name]};
  // ================= FOREST =================
  {const s=mk('forest',1500),g=s.g,rnd=mulberry(77);
   g.add(flat(300,300,0x57c05a,0,0,0,{r:0.95}));
   g.add(flat(5.5,200,0xc9a272,0,0.03,-20,{r:0.95}));
   for(let i=0;i<70;i++){const a=rnd()*Math.PI*2,r=9+rnd()*70;const x=Math.cos(a)*r,z=Math.sin(a)*r-14;if(Math.abs(x)<5||z>14)continue;
     const t=tree(rnd);t.scale.setScalar(1.3+rnd()*1.4);t.position.set(x,0,z);t.rotation.y=rnd()*6;g.add(t)}
   for(let i=0;i<22;i++){const a=rnd()*Math.PI*2,r=10+rnd()*60,x=Math.cos(a)*r,z=Math.sin(a)*r-10;if(Math.abs(x)<4||z>14)continue;
     const p=new THREE.Group();p.add(mesh(cyl(0.4,0.6,3,7),mat(0x6a4a2a),0,1.5,0,true));for(let k=0;k<4;k++)p.add(mesh(new THREE.ConeGeometry(3.2-k*0.6,3.4,8),mat(0x1f7a4a),0,3.5+k*2,0,true));p.scale.setScalar(1.2+rnd()*0.8);p.position.set(x,0,z);g.add(p)}
   g.add(mesh(cyl(6,6,0.1,28),mat(0x4ab8e8,{r:0.1,e:0x2a88c8,ei:0.5}),-13,0.06,-8));
   for(let i=0;i<9;i++){const a=i/9*6.28;g.add(mesh(rb(1.3+rnd(),0.9+rnd()*0.6,1.2+rnd(),0.3),mat(0x8a8f98,{r:0.9}),-13+Math.cos(a)*6.4,0.4,-8+Math.sin(a)*6.4,true))}
   for(let i=0;i<110;i++){const x=(rnd()-0.5)*60,z=(rnd()-0.5)*50-8;if(Math.abs(x)<3)continue;g.add(sph(0.3,mat([0xff5a8a,0xffd23f,0xffffff,0xb07aff][i%4],{e:0x442244,ei:0.15}),x,0.35,z,1,1,1));g.add(mesh(cyl(0.04,0.04,0.35,4),mat(0x3a8a3a),x,0.15,z))}
   for(const [x,z,c] of [[6,2,0xe84a4a],[7.2,3,0xe84a4a],[5.4,3.4,0xffb84a],[-7,5,0xe84a4a]]){g.add(mesh(cyl(0.12,0.16,0.7,8),mat(0xf4ead4),x,0.35,z));g.add(mesh(new THREE.SphereGeometry(0.6,12,8,0,6.28,0,1.6),mat(c),x,0.7,z))}
   for(let i=0;i<28;i++){const x=(rnd()-0.5)*50,z=(rnd()-0.5)*40-6,y=1.2+rnd()*3;g.add(sph(0.12,new THREE.MeshBasicMaterial({color:0xfff6a0,fog:false}),x,y,z))}
   const log=mesh(cyl(0.7,0.7,5,10),mat(0x7a5232),5,0.7,-3);log.rotation.z=Math.PI/2;log.rotation.y=0.5;g.add(log);
   s.sun=mesh(new THREE.SphereGeometry(7,20,14),new THREE.MeshBasicMaterial({color:0xfff2a0,fog:false}),-70,75,-170);g.add(s.sun);
  }
  // ================= ROOFTOP =================
  {const s=mk('rooftop',1800),g=s.g,rnd=mulberry(31);
   g.add(mesh(bx(44,2,44),mat(0x6a6e7a,{r:0.9}),0,-1,-4));
   for(const [w,d,x,z] of [[44,1,0,-26],[44,1,0,18],[1,44,-22,-4],[1,44,22,-4]])g.add(mesh(bx(w,1.8,d),mat(0x8a8e9a,{r:0.8}),x,0.9,z,true));
   const wt=canvasTex(128,256,(c,w,h)=>{c.fillStyle='#1a1d2e';c.fillRect(0,0,w,h);for(let y=8;y<h;y+=18)for(let x=8;x<w;x+=18){if(Math.random()<0.55){c.fillStyle=Math.random()<0.7?'#ffd98a':'#9fd8ff';c.fillRect(x,y,10,10)}}});
   const wm=new THREE.MeshStandardMaterial({map:wt,emissiveMap:wt,emissive:0xffffff,emissiveIntensity:0.85,roughness:0.8});
   for(let i=0;i<46;i++){const a=i/46*Math.PI*2+rnd()*0.1,r=60+rnd()*140,h=22+rnd()*80,w=10+rnd()*14;const m=mesh(bx(w,h,w),wm,Math.cos(a)*r,h/2-6,Math.sin(a)*r-10);m.rotation.y=rnd();g.add(m)}
   const tk=new THREE.Group();tk.add(mesh(cyl(3,3,4.5,16),mat(0x7a5a3a),0,6.5,0,true));tk.add(mesh(new THREE.ConeGeometry(3.4,1.8,16),mat(0x5a3f28),0,9.6,0));for(const [x,z] of [[-2,-2],[2,-2],[-2,2],[2,2]])tk.add(mesh(cyl(0.18,0.18,4.4,6),mat(0x3a3a44),x,2.2,z));tk.position.set(-14,0,-18);g.add(tk);
   for(const [x,z] of [[12,-16],[16,-12],[-8,10]])g.add(mesh(rb(3.4,2.2,2.6,0.25),mat(0xb8bcc8,{r:0.6}),x,1.1,z,true));
   const door=new THREE.Group();door.add(mesh(rb(6,4.6,5,0.3),mat(0x9a9eaa),0,2.3,0,true));door.add(mesh(rb(1.8,3.2,0.2,0.1),mat(0x3a3f55),0,1.6,2.55));door.position.set(14,0,8);door.rotation.y=-0.4;g.add(door);
   const an=mesh(cyl(0.12,0.2,18,6),mat(0x3a3a44),-18,9,8);g.add(an);g.add(sph(0.35,new THREE.MeshBasicMaterial({color:0xff3a3a,fog:false}),-18,18.2,8));
   for(const [x,z] of [[-12,-22],[12,-22],[-12,14],[12,14]]){const l=lamp();l.scale.setScalar(0.7);l.position.set(x,0,z);g.add(l)}
   s.glow=new THREE.PointLight(0xffd8a0,120,50,1.4);s.glow.position.set(0,7,4);g.add(s.glow);s.lights.push(s.glow);
  }
  // ================= BEACH =================
  {const s=mk('beach',2100),g=s.g,rnd=mulberry(91);
   g.add(flat(320,170,0xf3d99c,0,0,-5,{r:1}));
   const sea=flat(500,300,0x28b0e0,0,0.02,-210,{r:0.2,e:0x1a78b8,ei:0.45});g.add(sea);
   g.add(flat(500,10,0xffffff,0,0.04,-82,{r:0.5,e:0xffffff,ei:0.25,tr:true,op:0.55}));
   const palm=(x,z,sc)=>{const p=new THREE.Group();for(let i=0;i<7;i++){const s_=mesh(cyl(0.45-i*0.02,0.5-i*0.02,1.5,8),mat(0x9a6a3a),Math.sin(i*0.18)*i*0.22,0.75+i*1.4,0,true);s_.rotation.z=-i*0.05;p.add(s_)}
     for(let k=0;k<8;k++){const l=mesh(bx(0.5,0.12,4.6),mat(0x2f9a3a,{r:0.7}),0,10.2,0,true);const a=k/8*6.28;l.position.set(Math.cos(a)*1.8+1,10.2-0.4,Math.sin(a)*1.8);l.rotation.y=-a+Math.PI/2;l.rotation.x=-0.45;p.add(l)}
     p.scale.setScalar(sc);p.position.set(x,0,z);p.rotation.y=rnd()*6;return p};
   for(const [x,z,sc] of [[-16,-10,1.1],[18,-14,1.3],[-30,-26,1],[30,-6,1.2],[-40,4,1.2],[42,-30,1]])g.add(palm(x,z,sc));
   for(const [x,z,c] of [[10,6,0xe84a4a],[-9,8,0x3aa8ff],[-18,-2,0xffc83a]]){g.add(mesh(cyl(0.1,0.1,5,6),mat(0xeeeeee),x,2.5,z));const u=mesh(new THREE.SphereGeometry(3.2,16,8,0,6.28,0,1.35),mat(c,{side:THREE.DoubleSide}),x,5,z);g.add(u);g.add(flat(3.2,6,[0xffffff,0xff7aa8,0x7ae0ff][(x|0)%3],x+1.2,0.06,z+4.2))}
   const bc=new THREE.Group();bc.add(mesh(rb(5,2,5,0.3),mat(0xe8c888),0,1,0,true));bc.add(mesh(rb(3,2,3,0.3),mat(0xe8c888),0,3,0,true));for(const x of[-1.8,1.8])bc.add(mesh(cyl(0.6,0.9,2.6,8),mat(0xe8c888),x,1.3,2.8));bc.add(mesh(cyl(0.05,0.05,2,5),mat(0x6a4a2a),0,5,0));bc.add(mesh(bx(1.2,0.8,0.05),mat(0xff4a4a),0.6,5.6,0));bc.position.set(6,0,-8);g.add(bc);
   const ball=sph(0.9,mat(0xff5a5a,{r:0.3}),-5,0.9,6);g.add(ball);
   for(let i=0;i<30;i++){const x=(rnd()-0.5)*90,z=(rnd()-0.5)*50-15;g.add(mesh(rb(0.8+rnd(),0.5,0.7+rnd(),0.25),mat(0x9a9aa0,{r:0.9}),x,0.25,z))}
   for(let i=0;i<14;i++){const x=(rnd()-0.5)*70,z=(rnd()-0.5)*40-6;g.add(mesh(new THREE.ConeGeometry(0.4,0.7,8),mat(0xffb8d0,{r:0.4}),x,0.35,z))}
   g.add(mesh(new THREE.ConeGeometry(18,16,10),mat(0x3a8a5a),90,8,-150));
   s.sun=mesh(new THREE.SphereGeometry(8,20,14),new THREE.MeshBasicMaterial({color:0xfff2a0,fog:false}),-60,70,-200);g.add(s.sun);
  }
}
