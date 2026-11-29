// helpers ---------------------------------------------------------------
const R=(p,l,fov=50,x={})=>Object.assign({p,l,fov},x);
const CU=(id,d=3.8,a=0,h=4.3,o={})=>A=>{const s=A[id];if(!s)return R([0,4,10],[0,3,0]);const ry=(s.ry||0)+a;const y=s.y||0;
  return R([s.p[0]+Math.sin(ry)*d,y+h,s.p[1]+Math.cos(ry)*d],[s.p[0],y+(o.ly??3.9),s.p[1]],o.fov??42,{dolly:o.dolly})};
const P=Math.PI;
const K=(p,ry=0,pose='idle',e='neutral',x={})=>Object.assign({p,ry,pose,e},x);
export const SPEC=[];
const B=s=>SPEC.push(s);

// ===================== SQUARE (0-8) =====================
B({set:'square',cu:[0,0],cams:R([0,5,24],[0,6,-6],60,{dolly:0.14})});
B({set:'square',cu:[0,0],act:{liar:K([-2,3],0.1,'talk','nervous',{mo:0.4})},cl:[{on:'liar',at:1.7,a:1,rain:true}],cams:CU('liar',9,0.2,4.6,{fov:46,ly:3.6})});
B({set:'square',cu:[0,0],act:{liar:K([-2,3],0.1,'idle','nervous')},cl:[{on:'liar',at:0.5,a:1,rain:true}],cams:R([-0.5,3.0,8.5],[-2,7.3,3],56,{dolly:0.06})});
B({set:'square',cu:[0,0],act:{liar:K([-2,3],0.1,'idle','shock',{mo:0.5})},cl:[{on:'liar',at:0,a:1,rain:true}],cams:CU('liar',3.8,0.15,4.2,{fov:44,ly:4.0})});
B({set:'square',cu:[0,1,0.4],cams:R([-14,5,14],[0,4,0],54,{p2:[14,5,14],dolly:0})});
B({set:'square',cu:[1,1],act:{honest:K([3,4],0,'idle','smile',{um:[0,0,0]})},cams:CU('honest',6.2,0.15,4.2,{fov:46,ly:3.6})});
B({set:'square',cu:[1,1],act:{kai:K([0,5],0,'idle','smile')},cams:CU('kai',8.5,0.1,2.6,{fov:52,ly:4.2})});
B({set:'square',cu:[1,1],act:{kai:K([0,5],0,'idle','deadpan')},cl:[{on:'extras',only:[0,2,5,7,9],at:0.2,a:1,rain:true}],cams:R([0,6,17],[0,3.5,2],55,{p2:[0,5,13],dolly:0})});
B({set:'square',cu:[1,1],act:{kai:K([0,5],0,'idle','deadpan')},cams:CU('kai',3.6,0,4.3,{fov:38})});

// ===================== CLASS (9-18) =====================
const KD=[-2.5,8.4];
B({set:'class',act:{kai:K([0,12.5],P,'walk','neutral',{to:[0,9.5]})},cams:R([0,8.5,3.5],[0,3.2,11.5],52)});
B({set:'class',stuE:'smug',cams:R([-4.8,4.4,-8.4],[-4.8,3.8,-2.1],48)});
B({set:'class',act:{kai:K(KD,P,'sit','sad')},stuE:'neutral',cams:R([1.2,4.6,4.0],[-2.5,3.8,8.4],50)});
B({set:'class',act:{kai:K([-2.5,7.1],P,'idle','determined')},cams:R([1.2,3.6,3.4],[-2.5,4.2,7.1],52)});
B({set:'class',act:{kai:K([0,-8.5],0,'idle','nervous')},cams:R([0,6.8,13],[0,3.6,-6],52,{p2:[0,6,10],dolly:0})});
B({set:'class',act:{kai:K([0,-8.5],0,'talk','smug')},speak:'kai',cams:CU('kai',4.2,0,4.4,{fov:40})});
B({set:'class',act:{kai:K([0,-8.5],0,'idle','nervous')},cams:CU('kai',3.4,0,4.3,{fov:34})});
B({set:'class',act:{kai:K([0,-8.5],0,'idle','stare',{hx:-0.5})},cams:R([0.5,1.6,-1.0],[0,5.8,-8.5],62)});
B({set:'class',cu:[1,0,1.0],stuE:'shock',cams:R([-1,5,-10.5],[0,3.8,-1],56)});
B({set:'class',act:{kai:K([0,-8.5],0,'shrug','sad')},stuE:'stare',cams:R([0,5.5,12],[0,3.2,-7],55)});

// ===================== BEDROOM (19-27) =====================
const KL=(e)=>K([0,1.0],0,'lie',e,{y:2.3});
const MOM=(pose,e,x={})=>K([3.9,0.8],-P/2,pose,e,x);
B({set:'bed',act:{kai:KL('neutral'),mom:MOM('bedsit','soft',{arms:{R:[-0.9,0.3]}})},cams:R([-9.5,7,10],[1,2.6,0],56,{p2:[-7,6,8],dolly:0})});
B({set:'bed',act:{kai:KL('neutral'),mom:MOM('bedsit','stiff',{y:0})},speak:'mom',cams:CU('mom',4.6,0,4.5,{fov:40,ly:4.0})});
B({set:'bed',act:{kai:KL('worry'),mom:MOM('bedsit','nervous')},cl:[{on:'mom',at:0.9,a:1,rain:false}],cams:R([0.2,3.6,1.8],[3.9,7.6,0.8],58)});
B({set:'bed',act:{kai:KL('worry'),mom:MOM('bedsit','nervous')},cl:[{on:'mom',at:0,a:1,rain:true,fl:2.8}],cams:R([-9.5,9,9.5],[1.5,4.5,0],60,{dolly:0.1})});
B({set:'bed',act:{kai:KL('worry'),mom:MOM('bedsit','nervous')},cl:[{on:'mom',at:0,a:1,ox:-2.6,rain:true,fl:2.8}],cams:R([-1.8,5.2,5.0],[0.5,2.9,0.8],50)});
B({set:'bed',act:{kai:KL('shock'),mom:MOM('bedsit','nervous')},cl:[{on:'mom',at:0,a:1,ox:-3.9,oz:-4.2,rain:true,fl:2.7}],cams:R([0.5,3.7,3],[0,2.9,-2.9],46)});
B({set:'bed',act:{kai:KL('worry'),mom:MOM('wipe','stiff')},cl:[{on:'mom',at:0,a:1,rain:true,fl:3.0}],cams:CU('mom',4.2,0,4.6,{fov:42,ly:4.0})});
B({set:'bed',act:{kai:K([0,-1.2],0,'bedsit','shock',{y:0.8}),mom:MOM('bedsit','nervous')},flash:[0],cams:CU('kai',5,0.3,3.8,{fov:42,ly:3.3})});
B({set:'bed',act:{kai:K([0,-1.2],0,'palm','sad',{y:0.8,hx:0.5,arms:{R:[-1.35,0.2],L:[-1.35,0.2]}})},cams:CU('kai',3.8,0.1,3.5,{fov:40,ly:3.0})});

// ===================== CLASS again (28-32) =====================
B({set:'class',act:{kai:K([0,-3],P,'walk','worry',{to:[0,-6.5]}),teacher:K([0,-9],0,'idle','stiff')},cams:R([8,4.6,-6.5],[0,3.4,-6.5],52)});
B({set:'class',act:{kai:K([0,-6.5],P,'idle','worry'),teacher:K([0,-9],0,'idle','stiff')},speak:'kai',cams:CU('kai',4.2,-0.9,4.3,{fov:42})});
B({set:'class',act:{kai:K([0,-6.5],P,'idle','worry'),teacher:K([0,-9],0,'idle','stiff')},speak:'teacher',cl:[{on:'teacher',at:1.3,a:1,rain:false}],cams:CU('teacher',4.6,0.7,5.0,{fov:44,ly:4.2})});
B({set:'class',act:{kai:K([0,-6.5],P,'idle','shock'),teacher:K([0,-9],0,'cover','shock')},cl:[{on:'teacher',at:0,a:1.2,dark:1,rain:true,fl:0.5}],cu:[0,1,0.25],flash:[0,0.5],shake:0.1,cams:R([4,5.2,-4.5],[0,4.2,-9],54)});
B({set:'class',act:{kai:K([0,-6.5],P,'idle','sad'),teacher:K([0,-9],0,'cover','shock')},cl:[{on:'teacher',at:0,a:1.2,dark:1,rain:true,fl:0.5}],cu:[1,1],stuE:'stare',cams:R([0,9.5,-11],[0,3.2,2],62)});

// ===================== STREET (33-36) =====================
B({set:'street',act:{kai:K([0,-22],0,'walk','sad',{to:[0,-12]})},rain:1,cu:[1,1],cams:R([0,3.8,3],[0,3.6,-30],56,{dolly:0.02})});
B({set:'street',act:{kai:K([0,-12],0,'walk','sad',{to:[0,-6]})},rain:1,cu:[1,1],xe:'stare',cams:R([4.5,3.8,-7],[-3,3.6,-9],54)});
B({set:'street',act:{kai:K([0,-14],0,'idle','sad')},rain:1,cu:[1,1],xe:'worry',cl:[{on:'extras',only:[0],at:0,a:1,dark:1,rain:true}],cams:R([-1.6,4.4,-8],[-5.3,4.2,-8],42)});
B({set:'street',act:{kai:K([0,-14],0,'walk','sad',{to:[0,-9]})},rain:1,cu:[1,1],xe:'stiff',cl:[{on:'extras',at:0,a:1,dark:1,rain:true}],cams:R([0,2.4,-1],[0,4.6,-26],60)});

// ===================== TOWER (37-47) =====================
const MM=(e,x={})=>K([0,-6],0,'idle',e,x);
B({set:'tower',act:{kai:K([0,12],P,'walk','worry',{to:[0,1]}),mom:MM('soft')},skyc:0.15,cams:R([3.5,6,20],[0,10,-14],58,{p2:[3,5,14],dolly:0})});
B({set:'tower',act:{kai:K([0,0],P,'talk','angry'),mom:MM('soft')},speak:'kai',skyc:0.15,cams:CU('kai',4.2,-0.5,4.4,{fov:40})});
B({set:'tower',act:{kai:K([0,0],P,'idle','angry'),mom:MM('soft')},speak:'mom',skyc:0.15,cams:CU('mom',4.4,0.5,4.6,{fov:40,ly:4.0})});
B({set:'tower',act:{kai:K([0,0],P,'idle','angry'),mom:MM('soft')},skyc:0.15,cams:R([0.8,2.2,-2.4],[0,6.5,-6],66)});
B({set:'tower',act:{kai:K([0,0],P,'idle','angry'),mom:MM('soft')},speak:'kai',skyc:0.15,cams:CU('kai',3.8,-0.4,4.3,{fov:38})});
B({set:'tower',act:{kai:K([0,0],P,'idle','angry'),mom:MM('worry')},cl:[{on:'mom',at:0.2,a:0.45,rain:false}],skyc:0.15,cams:CU('mom',3.8,0.5,4.5,{fov:40})});
B({set:'tower',act:{kai:K([0,0],P,'idle','angry'),mom:MM('nervous')},speak:'mom',cl:[{on:'mom',at:1.4,a:1.3,dark:1,rain:true,fl:0.5}],flash:[1.4],skyc:0.3,cams:CU('mom',5.2,0.4,4.9,{fov:56,ly:5.8})});
B({set:'tower',act:{kai:K([0,0],P,'idle','shock'),mom:MM('shock')},mood:'storm',skyc:1,cdark:true,rain:1,flash:[0,0.9,1.5],shake:0.18,cams:R([0,5,17],[0,13,-10],62,{p2:[0,4,12]})});
B({set:'tower',act:{kai:K([0,0],P,'idle','shock',{hx:-0.7}),mom:MM('shock')},mood:'storm',skyc:1,cdark:true,rain:0.8,flash:[0.6],cams:CU('kai',4,0.3,4.2,{fov:40})});
B({set:'tower',act:{kai:K([0,0],P,'idle','shock',{hx:-0.7}),mom:MM('shock')},mood:'storm',skyc:1,cdark:true,rain:0.6,thrRamp:[0,1],cams:R([0,2,7],[0,18,-4],74,{p2:[0,1.5,5],l2:[0,22,-6]})});
B({set:'tower',act:{kai:K([0,0],P,'idle','shock'),mom:MM('shock')},mood:'storm',skyc:1,cdark:true,rain:0.5,threads:1,glow:0.6,cams:R([2.4,4.6,-3.2],[0,3.6,0],44)});

// ===================== REVEAL (48-52) =====================
const KF=(pose,e,x={})=>K([0,0],0,pose,e,x);
B({set:'tower',act:{kai:KF('idle','determined'),mom:K([-3,-2.5],0,'idle','shock')},mood:'storm',skyc:1,cdark:true,rain:0.7,threads:1,glow:0.5,crowd:true,cu:[1,1],cams:R([-16,5,10],[0,4,0],54,{p2:[16,5,10],dolly:0})});
B({set:'tower',act:{kai:KF('idle','determined'),mom:K([-3,-2.5],0,'idle','shock')},mood:'storm',skyc:1,cdark:true,rain:0.3,threads:1,glow:0.9,cams:CU('kai',3.4,0,4.2,{fov:36,dolly:0.1})});
B({set:'tower',act:{kai:KF('up','determined')},mood:'storm',skyc:1,cdark:true,rain:0.6,threads:1,glow:1,vortex:0.5,cams:R([0,1.4,5],[0,7,0],64)});
B({set:'tower',act:{kai:KF('idle','sad')},mood:'storm',skyc:1,cdark:true,rain:1,threads:1,glow:0.8,crowd:true,cu:[1,1],cl:[{on:'extras',only:[0,3,6,9,12],at:0,a:1,dark:1,rain:true}],cams:[R([0,6,15],[0,3.5,2],56),CU('kai',3.6,0,4.3,{fov:38})]});
B({set:'tower',act:{kai:KF('idle','sad')},mood:'storm',skyc:1,cdark:true,rain:1,threads:1,glow:0.8,vortex:1,crowd:true,cu:[1,1],flash:[1.6],cams:R([0,24,16],[0,2,0],60,{p2:[16,24,0],dolly:0})});

// ===================== ENDING (53-58) =====================
const KE=(e,x={})=>K([0,0],P,'idle',e,x),ME=(e,x={})=>K([0,-3.4],0,'idle',e,x);
B({set:'tower',act:{kai:KE('worry'),mom:ME('sad',{arms:{R:[-1.2,-0.1]}})},mood:'stormdusk',skyc:1,cdark:true,rain:0.35,cams:R([-2.6,4.6,-0.5],[0,4.2,-3.4],42)});
B({set:'tower',act:{kai:KE('stiff',{speak:false}),mom:ME('sad')},mood:'stormdusk',skyc:1,cdark:true,rain:0.35,cams:R([2.3,4.4,-2.4],[0,4.1,0],40)});
B({set:'tower',act:{kai:KE('stiff'),mom:ME('worry')},mood:'stormdusk',skyc:1,cdark:true,rain:0.35,cl:[{on:'kai',at:1.5,a:1,dark:1,rain:true,fl:0.5}],cams:R([2.6,4.8,-3.2],[0,4.6,0],48),flash:[1.5]});
B({set:'tower',act:{kai:KE('shock',{arms:{R:[-1.3,0.2]}}),mom:ME('worry')},mood:'stormdusk',skyc:1,cdark:true,rain:0.2,cl:[{on:'kai',at:0,a:1,dark:1,rain:true,fl:0.5}],cams:R([-1.9,3.6,-3.4],[-1.1,2.9,-1.2],38)});
B({set:'tower',act:{kai:KE('shock'),mom:ME('worry')},mood:'stormdusk',skyc:1,cdark:true,rain:0.4,crowd:true,cu:[1,0,1.9],cl:[{on:'kai',at:0,a:1,dark:1,rain:true,fl:0.5}],cams:R([0,10,21],[0,3.5,-2],58)});
B({set:'tower',act:{kai:KE('shock'),mom:ME('shock')},mood:'storm',skyc:1,cdark:true,rain:0.6,threads:1,glow:1,turn:true,vortex:0.4,crowd:true,cu:[0,0],flash:[1.6],cl:[{on:'kai',at:0,a:1,dark:1,rain:true,fl:0.5}],cams:R([0,1.5,6],[0,12,-1],72,{p2:[0,3,8],l2:[0,14,-2]})});
