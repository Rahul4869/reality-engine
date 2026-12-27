// Use own=stop for the 10 s street scene and again for a separate 4 s scene.
// Same physical instant at F3 of the first and F50 of the second. Dry night.
// Put hero, nina and driver in who on every row.
// The only writing is the lettering on the two props. No dialogue or captions.
import * as T from 'three';
import {clamp, lerp, seg} from './motion.js';
import {Kit} from './stock.js';
import {bus as cityBus, cup, suitcase, plane, note, wristphone_case} from './things.js';
import {animals} from './animals.js';
import {U, paperBack} from './ink.js';

const PI=Math.PI, POST=[-1.95,2.72], F=-2.146714195, Z=4.393, SLAP=8/25;
const mix=(a,b,k)=>a.map((v,i)=>lerp(v,b[i],k));
const plus=(a,b,k=1)=>a.map((v,i)=>v+k*b[i]);
const unit=d=>d.map(x=>x/Math.hypot(...d));
const zero=[0,0,0];
const at=(p,yaw=0)=>({at:p,turn:[0,yaw,0]});
const foot=(p,yaw,pitch=0,toe=0)=>({p,yaw,pitch,toe});
function body(c,id,p,yaw){
  const [x,y,z]=p;
  const base=c.base[id] || {x:0,y:0,z:0,yaw:0};
  const carried=c.carry(base,{x,y,z,yaw});
  const P={x:carried.x,y:carried.y,z:carried.z,yaw:carried.yaw};
  return Object.assign(P,{still:1,gaze:false,eyesK:1,was:false,shake:false,
    breath:0,dy:0,shrug:0,hipP:0,hipYaw:0,roll:0,pitch:0,bank:0,side:0,tw:0,
    lean:0,hp:0,hy:0,hr:0,neck:0,jut:0,squash:0,sx:0,trail:0,headUp:0,
    upL:0,upR:0,sfL:0,sfR:0,blink:0,open:0,hemB:0,sit:{k:0,h:0},
    aL:{sw:1,el:.54,out:.15},aR:{sw:1,el:.54,out:.15}});
}
function hand(P,s,p,d,n,curl,pole){
  const dir=unit(d), nor=unit(plus(n,dir,-n.reduce((a,b,i)=>a+b*dir[i],0)));
  P['h'+s]=[{p,dir,nor,pole,w:1}];
  P['g'+s]={curl,spread:.12};
}
function grip(P,s,g,d,n,k,pole,curl=[.94,1.18,1.28,1.34,1.37]){
  hand(P,s,plus(plus(g,d,-.075*k),n,-.03*k),d,n,curl,pole);
}
// The origin is the middle of the nose. s is aft and b is toward the open door.
function coach(u){
  const a=.056+.039*(1-u), c=Math.cos(a), r=Math.sin(a);
  const x=F+.355*(1-u), z=Z+.067*(1-u);
  const axis=(s,h,b)=>[s*c+b*r,h,s*r-b*c];
  const point=(s,h,b)=>plus([x,0,z],axis(s,h,b));
  return {point,axis,yaw:PI-a};
}
function brace(c,id,u,t,again){
  const hit=seg(u,.08,1,'in'), f=1-hit;
  // First non-zero displacement on frame 100. Two planted frames on the road.
  const walk=again?0:seg(t,3.96,4.60), pull=again?0:seg(t,4.68,5.78,'io5');
  const P=body(c,id,[-2.333-.018*f-.04*pull,0,3.17-.06*f],2.15);
  P.hemLift=.18;P.upR=-.02;P.sfR=.038;P.hipY=.745;P.dy=-.053+.018*f-.041*pull;
  P.lean=.215-.095*f+.074*pull;P.tw=.37;P.side=-.25+.14*f;
  P.squash=-.14*pull;P.shrug=.59-.42*f;P.hp=.067+.17*f;
  P.hy=.41-.33*f;P.hr=-.08;P.face='scared';
  P.fR=foot([-2.268,.12633,3.118],.81);P.fR.knee=.857;
  const lift=4*walk*(1-walk);
  const dest=[-2.706-.354*pull,.128*lift+.088*4*pull*(1-pull),3.485+.088*pull];
  const shoe=mix([-2.508+.083*(1-u),.205-.064*u,3.238+.082*u],dest,walk);
  if(walk===1)shoe[1]=.088*4*pull*(1-pull);
  P.fL={...foot(shoe,-1.36-.15*pull,.22*(1-walk)+.32*lift+.19*Math.sin(PI*pull)),knee:-.76*(1-walk),maxStretch:1.4};
  const slap=[-2.055,1.055,2.6165];
  const wr=plus(slap,[-.066*f,.083*f,-.092*f]);
  hand(P,'L',wr,[1,0,0],[0,.1114,1],[0,.04+.37*f,.05+.34*f,.07+.35*f,.09+.36*f],[.34,-.84,-.4]);
  hand(P,'R',[-2.05185,.7502,2.80],[0,0,-1],[1,-.16,0],[0,.19,.22,.24,.24],[-.3,-.88,.24]);
  const stare=again?0:seg(t,1.08,1.20);
  P.eyes=mix(mix([-.89,1.64,3.07],[-2.129,1.073,.188],stare),shoe,again?0:seg(t,4.16,4.29));
  return {P,paper:plus(wr,[.361,.199,.0235])};
}
function sister(c,B,u,t,again,shoe){
  const {point:q,axis:v,yaw}=B, f=1-u;
  const P=body(c,'nina',q(1.161,.318,1.36),yaw+.65);
  P.hipY=.775;P.dy=-.10+.054*f;P.tw=.14;P.lean=.38-.24*f;
  P.side=-.16+.1*f;P.hp=.28-.10*f;P.hy=.33+.15*f;P.hr=-.13;
  P.face='wide';P.shrug=.44;
  P.eyes=mix([-2.28,1.38,3.01],shoe,again?0:seg(t,6.22,6.34));
  P.fL=foot(q(.995,.318,1.371),yaw+.49);P.fR=foot(q(1.286,.318,1.379),yaw+.24);
  grip(P,'R',q(1.475,1.393,1.325),v(1,0,0),v(0,0,-1),.955,[.58,-.78,.15]);
  const wr=q(.604+.029*f,1.504-.021*f,1.538+.018*f);
  const dir=v(-1,0,0),nor=[0,1,0];
  hand(P,'L',wr,dir,nor,[.21,.13,.13,.19,.30],[.62,-.81,-.04]);
  // Support one wing on the pad of the long finger.
  const tip=plus(plus(wr,dir,.152),nor,.025435);
  return {P,model:{at:plus(tip,v(-.043,0,-.019)),turn:[0,yaw,0]}};
}
function driver(c,B,u) {
  const {point:q,axis:v,yaw}=B;
  const D=body(c,'driver',q(.657,.676,.643),yaw+PI/2);
  D.sit={k:1,h:.462};D.lean=.11+.095*u;D.hp=.18;D.hy=-.42;D.face='stunned';
  D.eyes=[-2.11,1.15,3.08];
  D.fL=foot(q(.24,.676,.515),D.yaw);
  D.fR=foot(q(.187,.702+.094*seg(u,.1,.92),.776),D.yaw);
  const turn=-.41*seg(u,.02,.86);
  for(const s of 'LR'){
    const k=s==='L'?-1:1, a=.32-k*turn;
    const p=q(.153,1.561+.19*Math.sin(a),.643+k*.19*Math.cos(a));
    grip(D,s,plus(p,v(.049,0,0),seg(u,.56,1)),v(0,-Math.cos(a),k*Math.sin(a)),
      v(-1,0,0),.945,[.6,-.8,-.25]);
  }
  return {D,turn};
}

// Only this instance of the exterior gets an open stair and cab. Leave the street
// bus in the room, hidden by its own show switch. No second set of passengers.
function openCoach(){
  const {root}=cityBus(), seen=new Set(), red='#b63b32', cream='#f3e5cb', navy='#152743';
  const paint=[red,cream,'#224257','#d9a441','#f2c673','#b0683a','#6a6c74','#3a3d46'].map(h=>new T.Color(h));
  for(const g of root.children){
    if(!g.userData.solids){
      if(g.isGroup && Math.abs(g.position.z-1.275)<.01)g.visible=false;
      continue;
    }
    for(const box of g.userData.solids)box.max.x=Math.min(3.57,box.max.x);
    for(const m of g.children){
      const G=m.geometry;if(!G||seen.has(G))continue;
      seen.add(G);
      const {position:p,aCol:a}=G.attributes;
      for(let i=0;i<p.count;i++){
        const x=p.getX(i),y=p.getY(i),z=p.getZ(i);
        if(x<3.56)continue;
        const k=paint.findIndex(c=>Math.abs(c.r-a.getX(i))+Math.abs(c.g-a.getY(i))+Math.abs(c.b-a.getZ(i))<.0001);
        if(k<0)continue;
        if(k===7 && !(x<4.7 && z>1.22))continue; // keep bumper and mirrors
        if(k===2 && z<0 && x<4.4)continue;
        if(k===1 && y>3.16)continue;
        p.setX(i,3.56);
      }
      p.needsUpdate=true;G.computeBoundingBox();G.computeBoundingSphere();
    }
  }
  const K=new Kit({line:.82,nosolid:true});
  K.box(1.64,.36,2.48,cream,4.38,2.82,0)
   .box(1.64,.12,2.46,cream,4.38,3.075,0)
   .box(.045,2.36,2.43,navy,3.59,1.47,0)
   .box(1.62,2.28,.04,navy,4.38,1.49,-1.21)
   .box(.036,.99,2.48,red,5.182,.855,0)
   .box(.59,.99,.045,red,4.905,.855,1.217)
   .box(.59,.085,2.43,red,4.905,.4025,0)
   .box(.49,.05,.32,navy,3.505,.293,1.53)
   .box(.074,.16,2.48,cream,5.158,1.409,0)
   .box(.565,.16,.054,cream,4.9,1.409,1.218)
   .box(.044,1.19,.05,cream,5.166,2.056,1.185)
   .box(.04,1.21,.038,cream,5.167,2.055,-.15)
   .box(1.025,.11,2.29,navy,4.09,.382,-.093)
   .box(1.05,.066,.75,'#464964',4.076,.285,1.157)
   .box(1.04,.047,.047,'#efb94c',4.076,.294,1.532)
   .box(.089,2.33,.104,navy,3.624,1.476,1.218)
   .box(.054,2.28,.06,cream,4.574,1.49,1.21)
   .cyl(.017,.017,1.99,'#dfab57',3.725,1.316,1.325)
   .box(.026,.16,.1,navy,3.725,2.275,1.27);
  // The near side of the cab is open to the lens. Driver's seat and pedal.
  K.box(.695,.057,.64,navy,4.837,.6475,.641)
   .box(.345,.065,.405,'#334966',4.55,1.1055,.637)
   .box(.04,.53,.413,navy,4.353,1.354,.637)
   .box(.114,.026,.112,'#090f21',5.013,.689,.776)
   .rod([4.982,1.522,.643],[5.16,1.27,.643],.028,navy);
  // A blue wing on the open door and a small brass boss on the nose.
  K.box(.98,.287,.033,'#164693',4.114,2.492,1.253);
  for(let i=0;i<3;i++)K.box(.42-.07*i,.036,.015,'#b2ebff',4.114+.042*i,2.554-i*.054,1.28,{rz:.12,line:0});
  K.shape(Array.from({length:10},(_,i)=>{const r=i%2?.039:.087;return [r*Math.sin(i*PI/5),r*Math.cos(i*PI/5)];}),
    .037,'#ebaa3c',5.219,1.15,.82,{ry:PI/2});
  // Return the bumper round the corner. The side repeater and the low footboard
  // make the nose readable even with the windscreen mostly out of frame.
  K.box(.58,.113,.05,'#333c52',4.899,.483,1.232)
   .box(.58,.018,.053,'#9da6b7',4.899,.537,1.233,{line:0})
   .box(.571,.049,.035,'#d9a441',4.906,1.305,1.247,{line:0})
   .box(.046,.626,.044,cream,4.638,.929,1.237)
   .box(.426,.057,.026,'#843025',4.946,.72,1.242)
   .box(.426,.057,.026,'#843025',4.946,.811,1.242)
   .box(.29,.14,.021,navy,4.979,1.049,1.243)
   .box(.245,.098,.019,'#ffe4a4',4.979,1.049,1.259,{line:0,lit:true})
   .box(.046,.098,.023,'#ed9232',4.88,1.049,1.26,{line:0,lit:true});
  K.build(root);
  const bounce=new T.Mesh(new T.PlaneGeometry(.045,.072),
    new T.MeshBasicMaterial({color:0xffe9a9,side:T.DoubleSide,toneMapped:false}));
  bounce.position.set(5.258,.418,1.004);root.add(bounce);
  const wheel=new Kit({line:.56,nosolid:true});
  wheel.add(new T.TorusGeometry(.19,.0165,8,40),navy,0,0,0,{ry:PI/2});
  for(const a of [0,PI,PI*1.5])wheel.rod([0,0,0],[0,.19*Math.sin(a),.19*Math.cos(a)],.012,navy);
  const W=wheel.build(root);W.position.set(5.047,1.561,.643);
  return {root,set(a){W.rotation.x=a[0];bounce.visible=a[1]>0;bounce.scale.x=a[1];}};
}

// Sign painting in a four by six grid. Keep the lettering in the prop art.
// Each path is a pen stroke, alternating x and y. No dependency on installed fonts.
const p0=['103041453616050110'],p8=['103041423313020110','133344453616050413'];
const letters=[
  ['06004640'],['103041453616050110'],['0006','003041423303','033344453606'],
  ['103041453616050110'],['00063645413000'],['002340','2326'],
  ['0600234046'],['103041453616050110'],['002640'],['40000646','0333'],['401001021343453606']
];
function stroke(g,shapes,x,y,w,h,bold){
  g.save();g.translate(x,y);g.scale(w/4,h/6);
  g.lineCap='round';g.lineJoin='round';g.lineWidth=bold;
  for(const path of shapes){
    g.beginPath();g.moveTo(+path[0],+path[1]);
    for(let j=2;j<path.length;j+=2)g.lineTo(+path[j],+path[j+1]);
    g.stroke();
  }
  g.restore();
}
function rule(old=false){
  const w=old?.175:.646,h=old?.123:.314;
  const leaf=note({w,h,lines:[]});
  leaf.tex.redraw((g,W,H)=>{
    g.fillStyle=old?'#e9b844':'#ffdd37';g.fillRect(0,0,W,H);
    g.fillStyle=old?'#c59238':'#efb326';g.fillRect(0,H-14,W,14);
    g.strokeStyle='#201827';
    if(old){
      stroke(g,p0,35,85,130,204,.75);stroke(g,['004016'],258,85,120,204,.75);
      return;
    }
    g.strokeStyle='#9b4923';
    stroke(g,p0,16,32,26,54,.86);stroke(g,p8,54,32,26,54,.86);
    g.strokeStyle='#201827';
    letters.forEach((glyph,i)=>{
      const a=i<6,j=a?i:i-6;
      stroke(g,glyph,a?112+66*j:106+79*j,a?35:215,a?43:52,113,.96);
    });
  });
  // Paper carries its own colour even inside the bus shadow.
  leaf.tex.colorSpace=T.SRGBColorSpace;
  leaf.root.children[0].material=paperBack(new T.MeshBasicMaterial({map:leaf.tex,side:T.DoubleSide,toneMapped:false}));
  // It is no lamp: in the pass that gathers light for the halo it is black, else its yellow floods its own letters.
  leaf.root.children[0].onBeforeRender=(r,s,c,g,m)=>m.color.setScalar(U.uOnlyGlow.value>.5?0:1);
  if(!old){
    // Fold the top towards the lens about the long edge just above the thumb.
    // At contact every vertex is coplanar. The bottom strip stays in the hand.
    const plane=leaf.root.children[0].geometry, pos=plane.attributes.position;
    const rest=pos.array.slice(),hinge=-h/4;
    leaf.set=([angle])=>{
      for(let i=0;i<pos.count;i++){
        const y=rest[3*i+1],r=Math.max(y-hinge,0);
        pos.setY(i,y+r*(Math.cos(angle)-1));pos.setZ(i,r*Math.sin(angle));
      }
      pos.needsUpdate=true;plane.computeBoundingSphere();
    };
  }
  return leaf;
}
function counter(){
  const item=note({w:.064,h:.124,lines:[]});
  item.tex.redraw((g,W,H)=>{
    g.fillStyle='#124dbe';g.fillRect(0,0,W,H);
    g.fillStyle='#95efff';g.fillRect(40,26,429,8);
    const l=['000646'],a=['06103046','1333'],s=letters[10],t=['0040','2026'];
    const f=['060040','0333'],i=['0040','2026','0646'],g1=['401001051636454323'];
    const h=['0006','4046','0343'],four=['000444','4046'],five=['4000033344453606'];
    const row=(glyphs,y,w,step,height)=>{
      const x=(W-w-step*(glyphs.length-1))/2;
      glyphs.forEach((path,j)=>stroke(g,path,x+j*step,y,w,height,1.04));
    };
    g.strokeStyle='#fff';
    row([l,a,s,t],54,69,98,55);
    row([f,l,i,g1,h,t],141,48,79,55);
    g.strokeStyle='#ffeb9c';
    row([p0,p0,[],four,five],244,64,94,81);
    g.fillStyle=g.strokeStyle;
    for(const y of [265,294])g.fillRect(247,y,18,12);
  });
  item.tex.colorSpace=T.SRGBColorSpace;
  const screen=new T.Mesh(new T.PlaneGeometry(.064,.124),new T.MeshBasicMaterial({map:item.tex,toneMapped:false}));
  return screen;
}
function pocket(){
  const ph=wristphone_case().root;
  const screen=counter();screen.position.z=.008;ph.add(screen);
  return ph;
}
function zip(){
  const K=new Kit({line:.45,nosolid:true});
  K.box(.19,.015,.012,'#19263b',0,0,.002);
  for(let i=0;i<19;i++)K.box(.004,.008,.005,'#cdb290',i*.01-.09,0,.009,{line:0});
  K.box(.018,.019,.015,'#d5b26a',-.032,-.002,.012);
  const pts=[[-.028,0,.009],[-.016,-.016,.023],[.006,-.021,.025],[.018,-.035,.03],[.025,-.059,.03],[.045,-.071,.033]];
  for(let j=1;j<pts.length;j++)K.rod(pts[j-1],pts[j],j===5?.005:.004,j===5?'#ff751a':'#7d3e20',{s:8});
  return K.build();
}
function luggage(){
  const root=suitcase({col:'#325376'}).root;
  const ph=pocket();ph.position.set(0,.45,.133);root.add(ph);
  const lace=zip();lace.position.set(0,.336,.126);root.add(lace);
  return {root};
}
// A one-second cut-in at the left of frame uses the same physical phone face
// and zip artwork. It obscures the case, never the sign. No action clock advances.
function detail(){
  const root=new T.Group(),K=new Kit({line:.4,nosolid:true,cast:false});
  K.box(.20,.31,.021,'#203855',0,0,-.011)
   .box(.19,.30,.021,'#325376',0,0,-.009)
   .box(.008,.30,.007,'#7695b3',-.078,0,.003)
   .box(.008,.30,.007,'#7695b3',.078,0,.003);
  K.build(root);
  const phone=pocket(),lace=zip();
  phone.position.set(0,.044,.013);phone.scale.setScalar(1.206);
  lace.position.set(0,-.071,.006);
  root.add(phone,lace);
  root.traverse(m=>{m.castShadow=false;m.receiveShadow=false;});
  return {root,set(k){root.scale.setScalar(k);}};
}
function spill(){
  const root=cup().root;root.scale.setScalar(1.53);
  const dots=[];
  for(let i=0;i<6;i++){
    const k=new Kit({line:.5,nosolid:true}),w=.011+.002*(i%3);
    k.ball(w,w*1.64,w,'#884226',0,0,0,{sh:'#4a1c19'}).ball(.003,.006,.003,'#f6b966',0,.004,-w,{line:0});
    dots.push(k.build(root));
  }
  return {root,set(p){dots.forEach((d,i)=>{d.position.set(...p[i]);d.rotation.z=.3*i;});}};
}
function chase(){
  const dog=animals([{kind:'dog',breed:'terrier',x:-3.49,z:2.965,yaw:PI/2,
    deed:'jump_after',reach:.58,t0:.6,ball:false}]);
  return {root:dog.root,set(t){dog.at(t);}};
}
function ball(){
  const k=new Kit({line:.7,nosolid:true});
  k.ball(.06,.06,.06,'#dfff4d',0,0,0,{sh:'#86ab2f'});
  k.add(new T.TorusGeometry(.059,.004,5,24),'#fff7c4',0,0,0,{rx:.78,rz:-.6,line:0});
  return {root:k.build()};
}
export const make=()=>({coach:openCoach(),page:rule(),earlier:rule(true),
  china:spill(),terrier:chase(),fetch:ball(),wing:plane(),casework:luggage(),detail:detail()});

const wide={p:[-2.129,1.073,.188],look:[-1.859,1.033,3.06],fov:39.8};
const reverse={p:[-2.001,.966,.31],look:[-1.923,1.037,3.13],fov:39.6};
// own.eye accepts only camera and upright. Select this angle on the shorter visit.
function again(t,B){
  if(t<.76)return wide;
  if(t<1.21)return {p:B.point(.20,.794,1.178),look:B.point(.20,.791,.78),fov:40};
  return reverse;
}
// Real cuts of the same frozen instant (c.dur >= 6), each with its own slow push.
// Every neighbouring pair differs by >= 1/3 in size or >= 30 deg in angle.
const CUTS = [
  // 0: 0.00-1.90 wide as it is: the danger, the slap, the sheet readable whole
  { a: 0.00, b: 1.90,
    w: { p0: wide.p, p1: [-2.05, 1.06, 0.42], l0: wide.look, l1: [-1.86, 1.03, 3.06], f0: wide.fov, f1: 39.2 },
    u: { p0: [-1.72, 1.08, 0.14], p1: [-1.84, 1.08, 0.34], l0: [-1.52, 1.10, 3.02], l1: [-1.78, 1.10, 3.02], f0: 78, f1: 74 } },
  // 1: 1.90-2.90 low from the road, all of him: the bus's nose and its lamp a hand's breadth from his knee
  { a: 1.90, b: 2.90,
    w: { p0: [-3.62, 0.34, 5.30], p1: [-3.46, 0.36, 5.10], l0: [-2.02, 0.92, 3.10], l1: [-2.02, 0.92, 3.10], f0: 44, f1: 42 },
    u: { p0: [-3.50, 0.34, 5.20], p1: [-3.36, 0.36, 5.02], l0: [-2.10, 0.98, 3.10], l1: [-2.10, 0.98, 3.10], f0: 62, f1: 59 } },
  // 2: 2.90-3.90 cup and coffee drops hanging in the air, dog with ball behind in mid-leap
  { a: 2.90, b: 3.90,
    w: { p0: [-0.36, 0.66, 1.18], p1: [-0.48, 0.66, 1.32], l0: [-2.05, 0.58, 2.78], l1: [-2.10, 0.58, 2.78], f0: 28, f1: 26.5 },
    u: { p0: [0.14, 0.50, 1.00], p1: [0.04, 0.50, 1.12], l0: [-1.92, 0.18, 2.78], l1: [-1.94, 0.18, 2.78], f0: 41, f1: 39.5 } },
  // 3: 3.90-5.00 his face close: eyes slide down to his own shoe
  { a: 3.90, b: 5.00,
    w: { p0: [-2.54, 1.36, 1.88], p1: [-2.50, 1.35, 1.98], l0: [-2.32, 1.34, 3.06], l1: [-2.32, 1.33, 3.06], f0: 25.5, f1: 24 },
    u: { p0: [-2.50, 1.36, 1.84], p1: [-2.46, 1.35, 1.94], l0: [-2.30, 1.34, 3.06], l1: [-2.30, 1.33, 3.06], f0: 41, f1: 39 } },
  // 4: 5.00-6.15 low at the ground: shoe walks on by itself, leg stretches, he above it
  { a: 5.00, b: 6.15,
    w: { p0: [-2.82, 0.24, 1.05], p1: [-2.78, 0.26, 1.22], l0: [-2.34, 0.78, 3.16], l1: [-2.40, 0.76, 3.18], f0: 53, f1: 50.5 },
    u: { p0: [-2.02, 0.26, 0.20], p1: [-2.06, 0.28, 0.36], l0: [-1.96, 0.84, 3.10], l1: [-2.00, 0.82, 3.12], f0: 74, f1: 71 } },
  // 5: 6.15-7.30 sister close in the bus door: only her eyes move, down to the shoe
  { a: 6.15, b: 7.30,
    w: { p0: [-1.14, 1.62, 1.66], p1: [-1.11, 1.61, 1.78], l0: [-0.98, 1.60, 3.00], l1: [-0.98, 1.59, 3.00], f0: 25, f1: 23.5 },
    u: { p0: [-1.16, 1.60, 1.62], p1: [-1.13, 1.59, 1.74], l0: [-1.06, 1.58, 3.00], l1: [-1.06, 1.57, 3.00], f0: 40, f1: 38 } },
  // 6: 7.30-8.32 the two and the sheet, a new side
  { a: 7.30, b: 8.32,
    w: { p0: [-3.42, 1.30, 0.24], p1: [-3.28, 1.29, 0.38], l0: [-1.62, 1.20, 2.94], l1: [-1.60, 1.20, 2.94], f0: 38, f1: 36.5 },
    u: { p0: [-3.22, 1.30, 0.22], p1: [-3.08, 1.29, 0.36], l0: [-1.66, 1.20, 2.94], l1: [-1.64, 1.20, 2.94], f0: 62, f1: 59 } },
  // 7: 8.32-9.32 the insert as today (slow push so nothing stands dead)
  { a: 8.32, b: 9.32,
    w: { p0: [-1.52, 1.02, 0.62], p1: [-1.55, 1.02, 0.72], l0: [-1.70, 0.99, 3.06], l1: [-1.70, 0.99, 3.06], f0: wide.fov, f1: 39.0 },
    u: { p0: [-1.52, 1.02, 0.62], p1: [-1.55, 1.02, 0.72], l0: [-1.86, 1.05, 3.0], l1: [-1.86, 1.05, 3.0], f0: 78, f1: 76 } },
  // 8: 9.32-10.0+ wide from a higher side: everything hangs in the air at once
  { a: 9.32, b: 10.0,
    w: { p0: [-3.95, 2.65, 0.35], p1: [-3.75, 2.55, 0.50], l0: [-1.85, 0.95, 3.05], l1: [-1.82, 0.95, 3.05], f0: 48, f1: 46 },
    u: { p0: [-3.75, 2.65, 0.32], p1: [-3.55, 2.55, 0.48], l0: [-1.88, 0.96, 3.05], l1: [-1.85, 0.96, 3.05], f0: 68, f1: 65 } },
];
function cutCam(t, dur, tall){
  let c = CUTS[CUTS.length - 1];
  for (let i = 0; i < CUTS.length - 1; i++) { if (t < CUTS[i].b) { c = CUTS[i]; break; } }
  const end = c === CUTS[CUTS.length - 1] ? Math.max(c.b, dur || 10) : c.b;
  const k = clamp((t - c.a) / Math.max(end - c.a, 0.01));
  const s = tall ? c.u : c.w;
  return { p: mix(s.p0, s.p1, k), look: mix(s.l0, s.l1, k), fov: lerp(s.f0, s.f1, k) };
}
function magnify(o,tall){
  const c=new T.PerspectiveCamera(o.fov,tall?9/16:16/9,.01,30);
  c.position.set(...o.p);c.lookAt(...o.look);c.updateMatrixWorld();
  const d=.54,h=2*d*Math.tan(PI*o.fov/360);
  const xy=tall?[.146,.341]:[-.654,-.076];
  const p=new T.Vector3(xy[0]*h,xy[1]*h,-d).applyMatrix4(c.matrixWorld);
  const r=new T.Euler().setFromQuaternion(c.quaternion);
  return {at:p.toArray(),turn:[r.x,r.y,r.z],set:(tall?.254:.676)*h/.31};
}
export function scene(c){
  const replay=c.dur<6, span=Math.max(10,c.dur||10), t=clamp(c.t,0,replay?4:span),u=clamp(t/(replay?2:SLAP));
  const id=c.base.hero?'hero':'you', B=coach(u), a=brace(c,id,u,t,replay);
  const n=sister(c,B,u,t,replay,a.P.fL.p),d=driver(c,B,u);
  const camera=replay?again(t,B):cutCam(t,span,false);
  const upright=replay?(camera===wide||camera===reverse?
    {...camera,fov:78,look:[-1.939,1.05,3]}:{...camera,fov:58}):cutCam(t,span,true);
  const tall=!!c.upright, insert=!replay && t>=8.32 && t<9.32;
  const dt=1-u, cupPos=[-1.313+.224*dt,.783-.054*dt-.085*dt*dt,2.694+.053*dt];
  const spillAngle=.96-.65*dt;
  const drops=Array.from({length:6},(_,i)=>{
    const k=i/5, out=.087+k*(.025+.154*u), up=.016+.055*Math.sin(PI*k)-.101*k*k*u;
    return [up,out, -.016-.017*Math.sin(PI*k)];
  });
  const things={
    bus:{show:false,at:[10.9,0,4.4],turn:[0,PI,0]},
    coach:{...at(B.point(5.2,0,0),B.yaw),set:[d.turn,seg(u,.97,1)]},
    page:{...at(a.paper,PI),set:[1.486*(1-u*u*u)]},earlier:at([POST[0],1.777,POST[1]-.081],PI),
    china:{at:cupPos,turn:[0,0,spillAngle],set:drops},
    terrier:{...at(zero),set:.64+.175*u},
    fetch:{at:[-2.675-.161*dt,.889-.059*dt-.079*dt*dt,2.91],turn:[0,.87*u,1.68*u]},
    wing:n.model,casework:at(B.point(1.699,.318,1.552),B.yaw),
    detail:insert?{show:true,...magnify(tall?upright:camera,tall)}:
      {show:false,at:zero,turn:zero,set:1}
  };
  return {people:{[id]:a.P,nina:n.P,driver:d.D},camera,upright,things,hide:['kitchenDoor'],key:[.5,.8,-.4]}; // its open leaf stands before this lens
}
