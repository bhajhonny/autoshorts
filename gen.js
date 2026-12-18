// Compiles a high-level script (script.json beats) into engine specs.
import {normSet,normCam,normMood,normPose,normExpr,normSpeak,normTellKind,normWho,normAmbient,normFx,sanitizeBeat} from './engine/enums.js';
const R=(p,l,fov=50,x={})=>Object.assign({p,l,fov},x);
const CU=(id,d=3.8,a=0,h=4.3,o={})=>A=>{const s=A[id];if(!s)return R([0,4,10],[0,3,0]);const ry=(s.ry||0)+a;const y=s.y||0;
  return R([s.p[0]+Math.sin(ry)*d,y+h,s.p[1]+Math.cos(ry)*d],[s.p[0],y+(o.ly??3.9),s.p[1]],o.fov??42,{dolly:o.dolly})};
const P=Math.PI;
const K=(p,ry=0,pose='idle',e='neutral',x={})=>Object.assign({p,ry,pose,e},x);
// stage slots per set: hero A (kai) and partner B (mom)
const SLOT={
  square:{A:[[0,5],0],B:[[-2.5,2.5],0.2]},
  class:{A:[[0.5,-8],0],B:[[-3.8,-8.6],0.25]},
  bed:{A:[[0,-1.2],0],B:[[3.9,0.8],-P/2]},
  street:{A:[[0,-12],0],B:[[0,-18],P]},
  tower:{A:[[0,0],P],B:[[0,-6],0]},
  forest:{A:[[0,4],0],B:[[-2.8,2.4],0.3]},
  rooftop:{A:[[0,3],0],B:[[-3,1.2],0.3]},
  beach:{A:[[0,3],0],B:[[-3,2],0.3]},
};
const WIDE={square:R([0,5,24],[0,6,-6],60,{dolly:0.12}),class:R([0,6.8,13],[0,3.6,-6],52,{p2:[0,6,10],dolly:0}),
  bed:R([-9.5,7,10],[1,2.6,0],56,{p2:[-7,6,8],dolly:0}),street:R([0,3.8,3],[0,3.6,-30],56,{dolly:0.02}),tower:R([0,6,15],[0,3.5,2],56,{dolly:0.06}),
  forest:R([0,5.5,20],[0,5,-6],58,{dolly:0.1}),rooftop:R([0,5.5,17],[0,9,-10],64,{dolly:0.08}),beach:R([0,5,21],[0,6,-12],60,{dolly:0.1})};
const HIGH={square:R([0,22,14],[0,2,0],60),class:R([0,12,8],[0,2,-6],60),bed:R([0,12,5],[0,1,0],58),street:R([0,14,2],[0,1,-14],58),tower:R([0,24,16],[0,2,0],60,{p2:[16,24,0],dolly:0}),
  forest:R([0,22,14],[0,2,0],60),rooftop:R([0,20,12],[0,1,0],60),beach:R([0,22,14],[0,2,0],60)};
const SIDE={square:R([-14,5,14],[0,4,0],54,{p2:[14,5,14],dolly:0}),class:R([8,4.6,-6.5],[0,3.4,-6.5],52),bed:R([-5,4,5],[1,2.6,0],50),street:R([4.5,3.8,-7],[-3,3.6,-9],54),tower:R([-16,5,10],[0,4,0],54,{p2:[16,5,10],dolly:0}),
  forest:R([-14,5,12],[0,4.5,2],54,{p2:[14,5,12],dolly:0}),rooftop:R([-13,4.5,10],[0,5,0],56,{p2:[13,4.5,10],dolly:0}),beach:R([-14,4.5,12],[0,4.5,2],54,{p2:[14,4.5,12],dolly:0})};
function cam(name,set){name=normCam(name);set=normSet(set);
  switch(name){
    case 'wide':return WIDE[set];case 'high':return HIGH[set];case 'side':return SIDE[set];
    case 'cuA':return CU('kai',3.8,0,4.3,{fov:38});case 'cuB':return CU('mom',3.8,0,4.5,{fov:40,ly:4.0});
    case 'pushA':return CU('kai',4.6,0,4.3,{fov:40,dolly:0.12});case 'pushB':return CU('mom',4.6,0,4.5,{fov:42,ly:4.0,dolly:0.12});
    case 'medA':return CU('kai',7,0.25,3.6,{fov:50,ly:3.8});case 'medB':return CU('mom',7,0.25,3.6,{fov:50,ly:3.8});
    case 'lowA':return CU('kai',4.2,0.3,1.8,{fov:62,ly:5.4});case 'lowB':return CU('mom',4.2,0.3,1.8,{fov:62,ly:5.4});
    case 'sideA':return CU('kai',4.2,-0.8,4.3,{fov:42});case 'sideB':return CU('mom',4.4,0.7,4.6,{fov:44,ly:4.2});
    case 'up':return R([0,1.5,6],[0,12,-1],72);
    default:return WIDE[set];
  }
}
const FIN={mood:'storm',skyc:1,cdark:true,rain:0.7,threads:1,glow:0.7,crowd:true,shake:0.1};
export function buildSpec(script){
  return script.beats.map(b=>{
    sanitizeBeat(b,'3d');const set=b.set,sl=SLOT[set]||SLOT.square,act={};
    const mk=(w,def)=>{const o=Object.assign({},def||{}),s=sl[w];const pose=normPose(o.pose,'3d','idle'),e=normExpr(o.e,'neutral');
      const ex={};if(o.to)ex.to=o.to;if(o.arms)ex.arms=o.arms;if(o.hx!=null)ex.hx=o.hx;
      let p=o.p||s[0],ry=o.ry??s[1];
      if(set==='bed'&&w==='A'){if(pose==='lie'){p=[0,1.0];ex.y=2.3}else ex.y=0.8}
      return K(p,ry,pose,e,ex)};
    act.kai=mk('A',b.A);if(b.B)act.mom=mk('B',b.B===true?{}:b.B);
    const nm={A:'kai',B:'mom',extras:'extras',all:'extras'};
    const sp={set,act,cams:cam(b.cam||'wide',set)};
    if(b.speak)sp.speak=nm[normSpeak(b.speak)]||'kai';
    const cl=[],fxl=[];(b.tell?[].concat(b.tell):[]).forEach(t=>{const kind=normTellKind(t.kind,'rain'),who=normWho(t.who);if(kind!=='rain'){fxl.push({kind,on:nm[who]||'kai',at:t.at??0.6});return}cl.push({on:nm[who]||'kai',at:t.at??0.8,a:t.a??1,rain:t.rain!==false,dark:t.dark?1:undefined,fl:t.dark?0.5:undefined,only:t.only})});
    if(normAmbient(b.ambient))fxl.push({kind:normAmbient(b.ambient),on:'scene',at:0});
    if(fxl.length)sp.fx=fxl;
    if(normMood(b.mood))sp.mood=normMood(b.mood);
    if(cl.length)sp.cl=cl;
    if(set==='square'||set==='street'||set==='class')sp.cu=b.cu||[1,1];
    if(set==='street')sp.rain=1;
    if(b.fx&&typeof b.fx==='string'){if(normFx(b.fx)==='finale')Object.assign(sp,FIN)}else if(b.fx&&typeof b.fx==='object'){const f=Object.assign({},b.fx);if(normMood(f.mood))f.mood=normMood(f.mood);else delete f.mood;Object.assign(sp,f)}
    if(b.flash)sp.flash=b.flash;
    return sp});
}
