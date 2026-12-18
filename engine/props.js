// Story props (3D objects that match what the script talks about) + emoji sticker above the scene
import {THREE,rb,cyl,mat,mesh,sph,bx,clamp,ease,backOut} from './lib.js';
import {normPropKind,normWho,normWhere} from './enums.js';
const M=(c,o={})=>mat(c,Object.assign({r:0.5},o));
const B={
  cake(){const g=new THREE.Group();g.add(mesh(cyl(0.9,0.9,0.5,20),M(0xf6d7a7),0,0.25,0,true));g.add(mesh(cyl(0.9,0.9,0.12,20),M(0xff7aa8),0,0.54,0));
    g.add(mesh(cyl(0.55,0.55,0.4,20),M(0xfff0f5),0,0.8,0,true));g.add(mesh(cyl(0.05,0.05,0.4,6),M(0x4ad0ff),0,1.2,0));g.add(sph(0.09,M(0xffb020,{e:0xff8a00,ei:1.2}),0,1.46,0,1,1.4,1));
    for(let i=0;i<8;i++){const a=i/8*6.283;g.add(sph(0.09,M(0xd8223c),Math.cos(a)*0.8,0.62,Math.sin(a)*0.8))}return g},
  book(){const g=new THREE.Group();g.add(mesh(rb(1.1,0.2,1.5,0.05),M(0x2a5fd8),0,0,0,true));g.add(mesh(rb(1.0,0.14,1.4,0.03),M(0xfff4dc),0.03,0,0.02));g.add(mesh(rb(0.5,0.22,0.05,0.02),M(0xffd23f),0,0.02,0.2));return g},
  phone(){const g=new THREE.Group();g.add(mesh(rb(0.7,1.3,0.12,0.12),M(0x18181f,{r:0.3}),0,0,0,true));g.add(mesh(rb(0.6,1.15,0.02,0.08),M(0x6ad0ff,{e:0x3aa8ff,ei:0.9}),0,0,0.07));return g},
  ball(){const g=new THREE.Group();g.add(sph(0.6,M(0xffffff,{r:0.4}),0,0,0,1,1,1,true));for(const [x,y,z] of[[0,0.55,0.2],[0.5,-0.2,0.3],[-0.5,-0.2,0.3],[0,-0.1,-0.58]])g.add(sph(0.2,M(0x15151a),x,y,z));return g},
  gift(){const g=new THREE.Group();g.add(mesh(rb(1.0,0.9,1.0,0.06),M(0xff4a6a),0,0,0,true));g.add(mesh(rb(1.04,0.18,1.04,0.04),M(0xffd23f),0,0.2,0));g.add(mesh(rb(0.18,0.94,1.04,0.03),M(0xffd23f),0,0,0));
    for(const s of[-1,1]){const b=sph(0.22,M(0xffd23f),s*0.2,0.62,0,1,0.8,0.6);g.add(b)}return g},
  trophy(){const g=new THREE.Group();const au=M(0xffc83a,{r:0.25,m:0.85});g.add(mesh(cyl(0.5,0.3,0.7,16),au,0,0.9,0,true));g.add(mesh(cyl(0.12,0.12,0.5,8),au,0,0.35,0));g.add(mesh(rb(0.8,0.2,0.8,0.05),M(0x5a3a1a),0,0,0));
    for(const s of[-1,1]){const t=new THREE.Mesh(new THREE.TorusGeometry(0.22,0.05,6,12),au);t.position.set(s*0.55,0.95,0);g.add(t)}return g},
  laddoo(){const g=new THREE.Group();g.add(mesh(cyl(1.0,0.85,0.12,20),M(0xdfe6ee,{r:0.3,m:0.6}),0,0,0));
    [[0,0.45,0],[0.45,0.35,0.2],[-0.45,0.35,0.2],[0.2,0.35,-0.45],[-0.2,0.35,-0.45]].forEach(([x,y,z])=>g.add(sph(0.3,M(0xf0a020,{r:0.8}),x,y,z,1,1,1,true)));return g},
  pizza(){const g=new THREE.Group();g.add(mesh(cyl(0.9,0.9,0.14,24),M(0xf0c070),0,0,0,true));g.add(mesh(cyl(0.78,0.78,0.05,24),M(0xd8402a),0,0.1,0));
    [[0.3,0.2],[-0.35,0.1],[0,-0.45],[0.4,-0.3],[-0.2,0.5]].forEach(([x,z])=>g.add(mesh(cyl(0.12,0.12,0.04,10),M(0xa81e1e),x,0.14,z)));return g},
  paper(){const g=new THREE.Group();g.add(mesh(rb(1.1,1.5,0.05,0.02),M(0xffffff),0,0,0,true));for(let i=0;i<5;i++)g.add(mesh(rb(0.8,0.05,0.02,0.01),M(0x7a8aa8),0,0.5-i*0.22,0.04));g.add(mesh(rb(0.4,0.2,0.02,0.01),M(0xe02020),0.25,-0.55,0.045));return g},
  bat(){const g=new THREE.Group();g.add(mesh(rb(0.5,1.5,0.18,0.08),M(0xe0b070,{r:0.7}),0,0,0,true));g.add(mesh(cyl(0.09,0.09,0.8,8),M(0x2a2a30),0,1.1,0));g.rotation.z=0.4;return g},
  kite(){const g=new THREE.Group();const m=mesh(rb(0.9,0.9,0.05,0.02),M(0xff4a4a),0,0,0,true);m.rotation.z=Math.PI/4;g.add(m);const m2=mesh(rb(0.45,0.45,0.06,0.02),M(0xffd23f),0,0,0.01);m2.rotation.z=Math.PI/4;g.add(m2);g.add(mesh(bx(0.03,1.4,0.03),M(0x3a3a3a),0,-1.1,0));return g},
  balloon(){const g=new THREE.Group();[[0,0,0xff4a6a],[0.55,0.15,0x4ad0ff],[-0.55,0.1,0xffd23f]].forEach(([x,y,c])=>{g.add(sph(0.38,M(c,{r:0.2}),x,1.2+y,0,0.9,1.1,0.9));g.add(mesh(bx(0.02,1.1,0.02),M(0xdddddd),x*0.4,0.55+y*0.5,0))});return g},
  dog(){const g=new THREE.Group();const fur=M(0xc98a4a,{r:0.8}),dk=M(0x6a4020);g.add(mesh(rb(1.3,0.7,0.7,0.2),fur,0,0.8,0,true));g.add(mesh(rb(0.7,0.6,0.6,0.2),fur,0.8,1.1,0,true));g.add(mesh(rb(0.3,0.2,0.3,0.08),dk,1.2,1.05,0));
    for(const s of[-1,1])g.add(mesh(rb(0.18,0.4,0.18,0.06),dk,0.8,1.4,s*0.28));
    for(const [x,z] of[[-0.45,-0.22],[-0.45,0.22],[0.45,-0.22],[0.45,0.22]])g.add(mesh(rb(0.2,0.55,0.2,0.07),fur,x,0.28,z,true));
    const t=mesh(rb(0.15,0.6,0.15,0.06),fur,-0.75,1.0,0,true);t.rotation.z=0.7;g.add(t);for(const s of[-1,1])g.add(sph(0.06,M(0x15151a),1.0,1.25,s*0.17));g.scale.setScalar(1.1);return g},
  cat(){const g=new THREE.Group();const fur=M(0x555560,{r:0.8});g.add(mesh(rb(1.0,0.6,0.6,0.2),fur,0,0.7,0,true));g.add(mesh(rb(0.6,0.55,0.55,0.2),fur,0.65,1.0,0,true));
    for(const s of[-1,1]){const e=new THREE.Mesh(new THREE.ConeGeometry(0.12,0.28,4),fur);e.position.set(0.65,1.4,s*0.2);g.add(e);g.add(sph(0.06,M(0x6aff8a,{e:0x6aff8a,ei:0.8}),0.93,1.05,s*0.15))}
    for(const [x,z] of[[-0.35,-0.2],[-0.35,0.2],[0.3,-0.2],[0.3,0.2]])g.add(mesh(rb(0.18,0.45,0.18,0.06),fur,x,0.22,z));
    const t=mesh(rb(0.12,0.8,0.12,0.05),fur,-0.65,0.95,0);t.rotation.z=0.5;g.add(t);return g},
  chest(){const g=new THREE.Group();g.add(mesh(rb(1.5,0.8,1.0,0.1),M(0x8a5a2a),0,0.4,0,true));g.add(mesh(rb(1.52,0.4,1.02,0.18),M(0x9a6a32),0,0.95,0,true));g.add(mesh(rb(1.56,0.12,1.04,0.03),M(0xffc83a,{m:0.8,r:0.3}),0,0.78,0));g.add(mesh(rb(0.2,0.3,0.1,0.03),M(0xffc83a,{m:0.8,r:0.3}),0,0.8,0.52));return g},
  money(){const g=new THREE.Group();for(let i=0;i<3;i++){const n=mesh(rb(1.3,0.06,0.65,0.02),M(i%2?0x7ad88a:0x5ac86a),0.05*i,0.07*i,0.04*i,true);n.rotation.y=i*0.25;g.add(n)}g.add(mesh(rb(0.3,0.12,0.7,0.02),M(0xffd23f),0,0.1,0));return g},
  umbrella(){const g=new THREE.Group();g.add(mesh(cyl(0.04,0.04,1.8,6),M(0x4a3a2a),0,0.9,0));g.add(mesh(new THREE.SphereGeometry(1,16,8,0,6.283,0,1.57),M(0xd83a4a,{side:THREE.DoubleSide}),0,1.7,0,true));return g},
  camera(){const g=new THREE.Group();g.add(mesh(rb(1.1,0.7,0.5,0.1),M(0x26262e),0,0,0,true));g.add(mesh(cyl(0.25,0.25,0.3,14),M(0x9aa0b0,{m:0.7,r:0.3}),0,0,0.35)).rotation;g.children[1].rotation.x=Math.PI/2;g.add(mesh(rb(0.25,0.15,0.1,0.03),M(0xff4a4a),0.4,0.42,0));return g},
};
const KEYS=Object.keys(B);export const PROP_KINDS=KEYS;
function emojiTex(ch){const c=document.createElement('canvas');c.width=c.height=256;const g=c.getContext('2d');
  g.fillStyle='rgba(255,255,255,0.94)';g.beginPath();g.roundRect(14,14,228,228,52);g.fill();g.lineWidth=10;g.strokeStyle='#14102a';g.stroke();
  g.font='150px "Noto Color Emoji","Apple Color Emoji","Segoe UI Emoji",sans-serif';g.textAlign='center';g.textBaseline='middle';g.fillText(ch,128,138);
  const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;return t}
export function makeProps(scene){
  const pool={};for(const k of KEYS){const o=B[k]();o.visible=false;o.traverse(m=>{m.frustumCulled=false});scene.add(o);pool[k]=o}
  const texCache={};let spr=null;
  return function update(tb,sp,A,set,camera,actorWorld){
    Object.values(pool).forEach(o=>o.visible=false);if(spr)spr.visible=false;
    const p=sp.prop&&normPropKind(sp.prop.kind)?Object.assign({},sp.prop,{kind:normPropKind(sp.prop.kind),who:normWho(sp.prop.who),where:normWhere(sp.prop.where)}):null;
    if(p&&pool[p.kind]){
      const o=pool[p.kind],at=p.at??0.25,k=clamp((tb-at)/0.4);if(k>0){
        const who=p.who==='B'?'mom':'kai',st=A[who]||A.kai;if(st){
          const w=actorWorld(set,st),ry=st.ry||0;const sc=(p.size||1)*backOut(k)*1.15;
          const held=p.where!=='ground';
          const fw=held?1.5:2.2,dx=held?0.5:-0.6;
          o.position.set(w.x+Math.sin(ry)*fw+Math.cos(ry)*dx,held?(w.y||0)+2.9+Math.sin(tb*2.2)*0.1:(w.y||0)+0.0,w.z+Math.cos(ry)*fw-Math.sin(ry)*dx);
          o.rotation.y=ry+Math.sin(tb*1.4)*0.35;o.scale.setScalar(sc);o.visible=true}}
    }
    if(sp.icon){
      if(!texCache[sp.icon])texCache[sp.icon]=emojiTex(sp.icon);
      if(!spr){spr=new THREE.Sprite(new THREE.SpriteMaterial({transparent:true,depthTest:false,fog:false,toneMapped:false}));spr.renderOrder=20;spr.frustumCulled=false;scene.add(spr)}
      spr.material.map=texCache[sp.icon];spr.material.needsUpdate=true;
      const k=clamp((tb-0.15)/0.35),st=A.kai;
      if(k>0&&st){camera.updateMatrixWorld();camera.updateProjectionMatrix();
        const v=new THREE.Vector3(0,0.58,0.5).unproject(camera);const dir=v.sub(camera.position).normalize();const dist=9;
        spr.position.copy(camera.position).addScaledVector(dir,dist);spr.position.y+=Math.sin(tb*3)*0.1;
        const s=dist*0.22*backOut(k)*(camera.fov/48);spr.scale.set(s,s,1);spr.visible=true}
    }
  };
}
