// Street, dry night. 18.4 s. hero, nina and driver. Row starts 0, 3.40, 5.84, 11.28, 13.40.
// The cab, post, two notes, frozen cup, dog, toy and ball carry the opening's survey.
// One rigid transform carries both shoulders, both wrists, both elbow poles and the head.
import * as T from 'three';
import {clamp, lerp, seg, K, ring} from './motion.js';
import {Kit} from './stock.js';
import {bus as cityBus, cup, suitcase, plane, note, wristphone_case, chair} from './things.js';
import {rope} from './rope.js';
import {animals} from './animals.js';
import {U, paperBack} from './ink.js';
const PI=Math.PI, POST=[-1.95,2.72], F=-2.146714195, Z=4.393, SLAP=3/25;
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
const Y=[0,1,0], X=[1,0,0], Zed=[0,0,1], HPI=PI/2;
const sin=Math.sin,cos=Math.cos,turn=(d,a)=>[cos(a)*d[0]+sin(a)*d[2],d[1],cos(a)*d[2]-sin(a)*d[0]];
const add3=(a,b,c)=>plus(plus(a,b),c), delta=(a,b)=>plus(a,b,-1);
const aim=(p,look,fov)=>({p,look,fov}), ease=(t,a,b)=>seg(t,a,b,'io5');
const spread=[.14,.11,.15,.24,.29],closed=[.87,1.14,1.24,1.31,1.33];
// The contact point is Figure.grip. Put the wrist back along its own orthogonal axes.
function palm(P,s,p,dir,nor,k,g=closed,pole=[.52,-.95,-.28]){
 const d=unit(dir),n=unit(plus(nor,d,-nor.reduce((r,x,i)=>r+d[i]*x,0)));
 grip(P,s,p,d,n,k,pole,g);
}
function bez(t,keys){
 let i=1;while(i<keys.length-1 && t>keys[i][0])i++;
 const [a,x,u]=keys[i-1],[b,y,w]=keys[i],h=b-a,f=clamp((t-a)/h);
 return lerp(x,y,f*f*(3-2*f))+h*f*(1-f)*((1-f)*u-f*w);
}
// A foot moves between lift and landing only. Horizontal progress has zero endpoint speed.
// Flight can fold back past the hip. Contact, including yaw, comes from one fixed sample.
function step(a,b,t,high,fold=0){
 const k=seg(t,a[0],b[0],'lin'),s=k*k*(3-2*k),w=sin(PI*k),d=a[2]+s*Math.atan2(sin(b[2]-a[2]),cos(b[2]-a[2]));
 const p=mix(a[1],b[1],s),ang=fold*w*w*(1.25-.8*k);
 p[1]+=high*w*w+.08*ang;
 const q=plus(p,turn(Zed,d),-fold*.19*w*w*(1.4-1.7*k));
 return foot(q,d,ang,.19*ang);
}
function steps(t,keys,high=.127,fold=.21){
 let i=0;
 while(i<keys.length-1&&t>=keys[i+1][0])i++;
 const a=keys[i],b=keys[i+1];
 if(!b||t<=a[3])return foot(a[1].slice(),a[2]);
 return step([a[3],a[1],a[2]],b,t,b[4]??high,b[5]??fold);
}
function point(p,d,r){return plus(p,d,r);}
function coords(x,y,z){return {at:[x,y,z],turn:[0,0,0]};}
// Typeset only the small pieces of on-set paper. Data are glyph indices.
function card(rows,w,h,col='#ffdf39',ink='#201925'){
 const root=new T.Group(), canvas=document.createElement('canvas');canvas.width=1024;canvas.height=Math.round(1024*h/w);
 const g=canvas.getContext('2d'),H=canvas.height;
 g.fillStyle=col;g.fillRect(0,0,1024,H);g.fillStyle=ink;g.textAlign='center';g.textBaseline='middle';
 rows.forEach((r,i)=>{
   g.font='900 '+Math.floor(H*.81/rows.length)+'px Arial, sans-serif';
   g.fillText(String.fromCharCode(...r),512,H*(i+.53)/rows.length,945);
 });
 const tex=new T.CanvasTexture(canvas);tex.colorSpace=T.NoColorSpace;tex.anisotropy=8;
 const m=new T.Mesh(new T.PlaneGeometry(w,h),paperBack(new T.MeshBasicMaterial({map:tex,side:T.DoubleSide,toneMapped:false})));
 m.onBeforeRender=(r,s,c,b,M)=>M.color.setScalar(U.uOnlyGlow?.value>.5?0:1);
 root.add(m);return {root,set(k){root.scale.setScalar(k)}};
}
const law6=[[48,54,32,87,72,69,78,32,87,69,32,72,79,76,68,32,72,65,78,68,83,44],
 [78,79,84,72,73,78,71,32,67,65,78,32,83,84,79,80,32,85,83,46]];
function insert(o,tall,visible,w,h,side=0){
 const d=1.02,Q=new T.Quaternion().setFromRotationMatrix(new T.Matrix4().lookAt(new T.Vector3(...o.p),new T.Vector3(...o.look),new T.Vector3(0,1,0)));
 const H=d*2*Math.tan(o.fov*PI/360),W=H*(tall?9/16:16/9),s=Math.min(W*(tall?.85:.49)/w,H*.165/h);
 const p=new T.Vector3(side*(W-s*w)*.39,-H*(tall?.182:.195),-d).applyQuaternion(Q);
 return {at:plus(o.p,p.toArray()),turn:new T.Euler().setFromQuaternion(Q).toArray().slice(0,3),show:visible,set:s};
}
function tether(a,b,belly){
 return {set:[a,plus(mix(a,b,.38),Y,-belly),plus(mix(a,b,.69),Y,-belly*.84),b]};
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
    row([['00304142230646'],['003041423313','13334445361605'],[],four,['022026','0646']],244,64,94,81);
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
const baseHip=[-2.333,.692,3.17],nip=[-1.529094,1.53265,2.88721];
const catchAt=plus(nip,[-.0254,0,0]), wing0=[-1.65333579,1.529435,2.8992732];
const swipe=9.52,lock=12.48;
const quat=(yaw,p,b)=>new T.Quaternion().setFromEuler(new T.Euler(p,yaw,b,'YXZ'));
function rotate(v,q){return new T.Vector3(...v).applyQuaternion(q).toArray();}
function rigAngle(y,p,b){
 return quat(y,p,b).multiply(quat(-2.15,0,0));
}
const initialWrist=[-2.055,1.055,2.6165];
const initialGrip=[-1.980,1.058321,2.646316];
const angle1=[5.36,-.624,.23],angle2=[5.973,-.595,.174];
const cuff=[-1.724,1.495586,2.934];
function anchor(q,point,target){return delta(target,rotate(delta(point,baseHip),rigAngle(...q)));}
const snapHip=anchor(angle2,initialGrip,catchAt),brushHip=anchor(angle1,initialWrist,cuff);
// A beat begins with a bent supporting knee. The chest is last to turn.
// Each entry is seconds, pelvis XYZ, then yaw, pitch and roll of the whole board.
const bodyPath=[
 [0,[...baseHip,2.15,0,0]],[3.37,[...baseHip,2.15,0,0]],
 [3.65,[-2.389,.748,3.174,2.19,.015,.014]],
 [3.94,[-2.403,.773,3.081,2.64,.029,-.045]],
 [4.24,[-2.388,.667,2.856,3.03,.081,-.04]],
 [4.6,[-2.333,.738,2.589,3.21,.042,.04]],
 [4.98,[-2.325,.68,2.291,3.28,.088,-.062]],
 [5.4,[-2.267,.756,2.034,3.35,.02,.033]],
 [5.78,[-2.097,.672,1.872,3.75,.03,-.042]],
 [6.19,[-1.919,.731,1.779,4.23,-.027,.028]],
 [6.61,[-1.77,.692,1.782,4.54,-.017,.015]],
 [7.08,[-1.58,.744,1.799,4.91,-.082,.064]],
 [7.45,[-1.49,.681,1.92,5.13,-.101,.067]],
 [7.92,[-1.437,.743,2.042,5.37,-.16,.044]],
 [8.31,[-1.47,.686,2.156,5.42,-.178,.12]],
 [8.82,[-1.52,.729,2.346,5.48,-.275,.125]],
 [9.12,[-1.557,.664,2.463,5.5,-.368,.102]],
 [swipe,[...brushHip,...angle1]],
 [9.84,[-1.49,.715,2.399,5.261,-.401,.125]],
 [10.14,[-1.418,.682,2.186,4.968,-.207,.105]],
 [10.57,[-1.43,.731,2.108,4.83,-.075,.046]],
 [10.94,[-1.415,.669,2.02,4.753,.008,-.042]],
 [11.28,[-1.466,.732,2.001,4.794,-.06,.053]],
 [11.72,[-1.416,.677,2.04,5.11,-.173,.062]],
 [12.04,[-1.474,.703,2.221,5.55,-.303,.123]],
 [12.24,[-1.58,.745,2.435,5.605,-.409,.107]],
 [lock,[...snapHip,...angle2]],[13.43,[...snapHip,...angle2]],
 [13.70,[-1.648,.679,2.396,5.87,-.293,.049]],
 [14.03,[-1.636,.737,2.189,5.945,-.167,-.07]],
 [14.37,[-1.629,.662,1.997,6.007,-.144,.036]],
 [14.79,[-1.578,.74,1.777,6.073,-.085,-.078]],
 [15.14,[-1.527,.682,1.592,6.103,-.125,.049]],
 [15.52,[-1.432,.744,1.425,6.046,-.052,-.066]],
 [15.89,[-1.378,.675,1.235,6.108,-.082,.033]],
 [16.3,[-1.29,.728,1.059,6.155,-.116,-.051]],
 [16.67,[-1.213,.664,.846,6.01,-.086,.043]],
 [17.05,[-1.163,.738,.697,5.971,-.053,-.077]],
 [17.42,[-1.156,.669,.496,5.993,-.104,.031]],
 [17.8,[-1.108,.725,.36,5.966,-.073,-.05]],
 [18.13,[-1.067,.672,.208,5.926,-.111,.032]],
 [18.4,[-1.028,.726,.13,5.958,-.07,-.05]]];
// Smooth monotone Hermite through the passing marks. No pause at a planted foot.
function flow(t,keys){
 let i=0;while(i<keys.length-2&&t>=keys[i+1][0])i++;
 const a=keys[i],b=keys[i+1];
 return a[1].map((x,j)=>{
   const slope=l=>(keys[l+1][1][j]-keys[l][1][j])/(keys[l+1][0]-keys[l][0]);
   const rate=l=>{if(l<=0||l>=keys.length-1)return 0;
     const u=slope(l-1),v=slope(l);return u*v<=0?0:2*u*v/(u+v);};
   return bez(t,[[a[0],x,rate(i)],[b[0],b[1][j],rate(i+1)]]);
 });
}
function stance(t,side){
 const [x,,z,yaw]=flow(t,bodyPath),q=side==='L'?1:-1;
 const u=t<6?0:t<9?-.35:t<13?.22:0;
 const p=plus([x,q>0?0:-.00367,z],turn([q*.101,0,.111],yaw+u));
 return [p,yaw+u+.084*q];
}
const L0=[-2.508,.141,3.32],R0=[-2.268,.12633,3.118];
function marks(side,ts){
 const out=[];
 for(const [t,dur,h,f] of ts){
  const [p,y]=stance(t,side);
  out.push([t-.5*dur,p,y,t+.5*dur,h,f]);
 }
 return out;
}
const leftFoot=[[0,L0,-1.36,3.32],
 [3.77,[-2.503,.13,3.115],2.775,4.108,.106,.38],
 ...marks('L',[[4.66,.375],[5.63,.47],[6.6,.44],[7.58,.494],[8.58,.51],
 [9.06,.25],[9.92,.41],[10.91,.46],[11.88,.48],[12.85,1.30,.128,.26],[14.06,.56],
 [15.03,.44],[15.94,.448],[16.91,.487],[17.87,.51],[18.64,.31]])];
const rightFoot=[[0,R0,.81,3.885],
 ...marks('R',[[4.238,.434,.165,.26],[5.157,.442],[6.081,.464],[7.11,.481],[8.07,.446],
 [8.985,.41],[9.745,.397],[10.39,.48],[11.39,.453],[12.07,.34],[12.932,1.14,.114,.28],
 [13.73,.29],[14.54,.495],[15.481,.443],[16.462,.434],[17.39,.44],[18.282,.42]])];
function board(c,id,t){
 const raw=brace(c,id,1,0,true).P,pose=flow(t,bodyPath);
 const dodge=ease(t,14.66,15.73)*(1-ease(t,16.95,17.78));
 pose[3]-=.303*dodge;
 const [x,h,z,yaw,pitch,bank]=pose,q=rigAngle(yaw,pitch,bank);
 const at=[x,h,z],world=p=>plus(at,rotate(delta(p,baseHip),q));
 const P={...raw,x,y:0,z,yaw,pitch,bank,dy:h-.745};
 for(const name of ['L','R']){
   const A=raw['h'+name][0],s=name==='L'?1:-1;
   const pole=rotate([s*A.pole[0],A.pole[1],A.pole[2]],quat(0,pitch,bank));pole[0]*=s;
   P['h'+name]=[{...A,p:world(A.p),dir:rotate(A.dir,q),nor:rotate(A.nor,q),pole}];
 }
 P.fL=steps(t,leftFoot,.101,.29);P.fR=steps(t,rightFoot,.107,.31);
 const pre=1-seg(t,3.32,3.77);
 P.fL.pitch+=pre*.22;P.fL.knee=-.76*pre;P.fR.knee=.857*(1-seg(t,3.89,4.44));
 const tip=seg(t,9.13,9.51)*(1-seg(t,9.54,9.84))+seg(t,12.17,12.45)*(1-seg(t,13.444,13.698));
 for(const s of 'LR'){
  const F=P['f'+s];F.pitch+=.702*tip;F.maxStretch=1.145+.13*tip;
 }
 const joint=world(initialGrip);
 P.gL={curl:mix(raw.gL.curl,closed,seg(t,12.46,12.63)),spread:.115};
 P.face=t<4.11?'scared':t<6.04?'wide':t<9.72?'doubt':t<12.53?'stunned':'surprised';
 P.eyes=K(t,[[0,[-.91,1.54,3.018]],[3.79,[-.91,1.54,3.018]],[3.91,[-2.25,.1,2.7]],
  [6.08,[-2.21,.11,2.1]],[6.22,[-.985,1.6,3.09]],[8.67,[-.985,1.6,3.09]],[8.78,wing0],
  [9.8,wing0],[10.02,world(initialWrist)],[11.26,world(initialWrist)],[11.42,nip],
  [12.66,nip],[12.82,joint],[13.95,joint],[14.12,P.fL.p],[15.78,P.fR.p],[15.91,joint]]);
 P.blink=Math.max(0,1-Math.abs(t-10.17)/.09,1-Math.abs(t-13.67)/.083);
 return {P,joint,q};
}
const travel=[
 [13.46,[-.911414,.318,3.100114,3.735593]],[13.77,[-.941,.237,2.94,3.69]],
 [14.09,[-.948,.126,2.742,3.628]],[14.49,[-.912,.012,2.594,3.589]],
 [14.93,[-.87,0,2.302,3.493]],[15.35,[-.815,0,2.03,3.525]],[15.82,[-.787,0,1.827,3.55]],
 [16.34,[-.724,0,1.553,3.617]],[16.92,[-.617,0,1.308,3.569]],[17.49,[-.576,0,1.051,3.613]],
 [18.4,[-.576,0,.786,3.788]]];
function nina(c,t,B,H,J){
 const P=sister(c,B,1,0,true,H.fL.p).P,hip=flow(t,travel);
 const [x,y,z,yaw]=hip,m=seg(t,13.43,14.42),a=sin((t-13.42)*PI/.444)*m;
 P.x=x;P.z=z;P.y=y;P.yaw=yaw;
 const duck=ease(t,14.77,15.69)*(1-ease(t,16.91,17.77));
 P.x+=.038*duck;P.z+=.104*duck;
 P.dy+=m*(.024-.034*cos((t-13.44)*PI*2/.445));
 P.lean-=m*.20;P.hp-=m*.133;P.hr+=.086*m;P.side+=.1*m;P.roll=.054*a;
 const footfalls=(L,ts)=>{
  const u=L?'L':'R',A=P['f'+u],list=[[0,A.p,A.yaw,L?13.39:13.877]];
  for(const s of ts){
    const [x,,z,q]=flow(s,travel),pt=plus([x,0,z],turn([L?.094:-.094,0,.095],q));
    list.push([s-.207,pt,q,s+.21,s<14.5?.103:.122,.254]);
  }
  return steps(t,list);
 };
 P.fL=footfalls(true,[14.24,14.95,15.88,16.793,17.68,18.63]);
 P.fR=footfalls(false,[14.68,15.416,16.34,17.23,18.14]);
 const G=t<lock?mix(nip,catchAt,seg(t,12.38,lock)):J;
 const alpha=seg(t,12.38,12.555);
 palm(P,'L',G,unit(mix(B.axis(-1,0,0),[-.93,.025,.352],m)),[0,1,0],.955,
   mix([.21,.13,.13,.19,.3],closed,alpha),[.62,-.81,-.04]);
 const hand0=B.point(1.475,1.393,1.325),hand1=plus([x,1.02+y,z],turn([-.279,.043*a,-.132],yaw));
 palm(P,'R',mix(hand0,hand1,seg(t,13.45,14.16)),mix(B.axis(1,0,0),[.015,-.61,1],m),mix(B.axis(0,0,-1),[.97,.02,.03],m),.955,closed);
 P.face=t<12.5?'wide':'scared';
 P.eyes=t<9.57?[H.x,1.4,H.z]:t<12.5?J:[H.x,1.38,H.z];
 return P;
}
function models(t,H,J,Q){
 if(t<swipe)return at(wing0,PI-.056);
 // Preserve the actual cuff contact in the moving arm's coordinates. Keep one
 // tip planted during the roll, then give the plane a separate ballistic arc.
 const ref=rigAngle(...angle1),diff=Q.clone().multiply(ref.invert());
 const target=new T.Quaternion().setFromEuler(new T.Euler(0,PI-.056,0));
 const flight=ease(t,11.92,12.47);
 const ride=diff.clone().multiply(target);
 const tip=[.049,0,.008];
 const contact=plus(H.hL[0].p,rotate(delta(plus(wing0,rotate(tip,target)),cuff),diff));
 const roll=-.24*seg(t,9.52,9.93)+.12*ring(t,9.83,2.4,4);
 ride.multiply(new T.Quaternion().setFromAxisAngle(new T.Vector3(0,0,1),roll));
 const from=delta(contact,rotate(tip,ride));
 const pos=plus(mix(from,t<lock?catchAt:J,flight),Y,.15*sin(PI*flight));
 ride.slerp(new T.Quaternion().setFromEuler(new T.Euler(0,PI-.16,-.1)),flight);
 const rot=new T.Euler().setFromQuaternion(ride);
 return {at:pos,turn:[rot.x,rot.y,rot.z]};
}
function floorNine(){
 const K=new Kit({line:0,nosolid:true,cast:false});
 for(let i=0;i<9;i++)K.box(.763,.003,.299,i%2?'#617d98':'#7691aa',0,.003,.179+i*.315);
 return {root:K.build()};
}
// Fold the free end of the large note back along the post before the second pass.
// The lit side and the attached corner stay on their old marks.
function foldedPage(){
 const f=rule(),mesh=f.root.children[0],geo=new T.PlaneGeometry(.646,.314,54,3),p=geo.attributes.position;
 mesh.geometry=geo;
 for(let i=0;i<p.count;i++){
   const a=p.getX(i),d=Math.max(0,.247-a),phi=Math.min(1.52,d/.085),tail=Math.max(0,d-.1292);
   if(d>0){
    p.setX(i,.247-.085*sin(phi)-tail*cos(phi));
    p.setZ(i,-(.085*(1-cos(phi))+tail*sin(phi)));
   }
 }
 geo.computeVertexNormals();return {root:f.root};
}
export const make=()=>({coach:openCoach(),page:foldedPage(),earlier:rule(true),china:spill(),terrier:chase(),fetch:ball(),
 wing:plane(),casework:luggage(),lead:rope({r:.009,col:'#443137'}),chair:chair(),floor:floorNine(),
 five:card([[48,53,32,78,73,78,65,32,67,65,84,67,72,69,83],[72,69,82,32,80,76,65,78,69,46]],.47,.122),
 six:card(law6,.644,.13)});
function feetCam(t,H,N,G,B){
 const p=B.point(-.221,1.15,.82);
 if(t<.85)return aim([-2.921,1.175,3.562],B.point(-.023,1.15,.82),24);
 if(t<2.29){
  const b=ease(t,.86,2.16);
  return aim([-.85,3.11-1.78*b,2.79-.91*b],[-.85,.18+.29*b,.93-1.22*b],67-32*b);
 }
 if(t<3.4)return aim([-.329,.844,2.329],[-.353,.764,2.793],21);
 if(t<5.84)return aim([H.x+.044,3.59,H.z+.06],[H.x,.735,H.z-.129],41);
 if(t<6.5)return aim([-1.952,1.818,2.124],[-1.95,1.777,2.638],22);
 if(t<7.21)return aim([-3.402,1.259,1.78],[H.x,1.342,H.z+.15],27);
 if(t<8.76)return aim([-3.66,1.35,2.49],[H.x,1.347,H.z+.083],26);
 if(t<10.92)return aim([-2.328,2.197,1.711],mix(wing0,H.hL[0].p,seg(t,9.53,10.66)),23);
 if(t<11.92)return aim([-3.128,1.296,1.861],[-1.484,1.357,2.307],32);
 if(t<13.4)return aim([-2.549,2.157,1.742],mix(H.hL[0].p,G,seg(t,12.12,12.45)),21);
 if(t<14.85)return aim([.154,1.506,1.43],[-1.312,1.154,2.54],42);
 if(t<15.76)return aim([-.462,2.048,2.953],[-1.125,.549,2.252],58);
 if(t<16.98)return aim([-2.83,.654,3.215],[-1.14,1.345,1.41],50);
 return aim([-2.824,1.146,1.507],[-.961,1.136,H.z+.49],38);
}
export function scene(c){
 const t=clamp(c.t,0,18.4),id=c.base.hero?'hero':'you',B=coach(1);
 const {P:H,joint:J,q}=board(c,id,t),N=nina(c,t,B,H,J),D=driver(c,B,1);
 const camera=feetCam(t,H,N,J,B),upright={...camera,fov:Math.min(79,camera.fov*1.89)};
 const casestart=B.point(1.699,.318,1.552),drag=seg(t,13.59,14.95);
 const box=mix(casestart,[N.x+.403,.003+.017*Math.abs(sin(t*8)),N.z+.411],drag);
 const turn=[-.225*drag,B.yaw+.214*drag,0],hook=plus(box,new T.Vector3(0,.685,0).applyEuler(new T.Euler(...turn)).toArray());
 const cardCam=c.upright?upright:camera;
 return {people:{[id]:H,nina:N,driver:D.D},camera,upright,key:[.5,.8,-.4],things:{
  bus:{...at([10.9,0,4.4],PI),show:false},
  coach:{...at(B.point(5.2,0,0),B.yaw),set:[D.turn,1]},
  page:at([-1.694,1.254,2.64],PI),earlier:at([POST[0],1.777,POST[1]-.081],PI),
  // Keep the cup fixed. Angle the frozen stream into depth to clear his turning sleeve.
  china:{at:[-1.313,.783,2.694],turn:[0,0,.96],set:Array.from({length:6},(_,i)=>{
   const k=i/5;return [.016+.055*sin(PI*k)-.101*k*k+.05*k,.087+k*.065,-.016-.017*sin(PI*k)+.165*k];
  })},
  chair:at([-.85,.004,-.337],0),floor:at([-.85,0,0]),
  terrier:{...at(zero),set:.815},fetch:{at:[-2.675,.889,2.91],turn:[0,.87,1.68]},
  wing:models(t,H,J,q),casework:{at:box,turn},lead:tether(N.hR[0].p,hook,.062),
  five:insert(cardCam,!!c.upright,t>=11.28&&t<12.28,.47,.122),
  six:insert(cardCam,!!c.upright,t>=13.4&&t<14.58,.644,.13)
 }};
}
