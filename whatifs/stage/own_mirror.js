// Airport, night. 31 seconds. Use hero, nina, clerk, driver. Same cast as the lead-in.
// Row starts in seconds: 0, 3, 6, 8, 13, 15, 17, 20, 23, 26, 27, 30.
// Keep the counter upright. The reflected stage is real, with no duplicate actors.
import * as T from 'three';
import {clamp,lerp,seg,K} from './motion.js';
import {Kit,clock} from './stock.js';
import {bus as cityBus,chair,passport,plane,suitcase,ticketdesk} from './things.js';
import {rope} from './rope.js';
import {U} from './ink.js';

// A common survey for both takes. +X exits right, -Z faces the glass.
// The room counter stands at z=.95. Keep open=0, hence the mirror at z=.17.
const pi=Math.PI, half=pi/2, M=.17, AX=4.40, AZ=2.61, BX=4.08, BY=.094;
const BACK=.192, peg=BX+.82-AX, Y=BY+1.15, RR=.019;
const mix=(a,b,k)=>a.map((x,i)=>lerp(x,b[i],k));
const add=(a,b,k=1)=>a.map((x,i)=>x+k*b[i]);
const dot=(a,b)=>a.reduce((r,x,i)=>r+x*b[i],0);
const unit=a=>a.map(x=>x/Math.hypot(...a));
const glass=([x,y,z])=>[x,y,2*M-z];
const spot=(at,y=0,x=0,z=0)=>({at,turn:[x,y,z]});
const shot=(p,look,fov)=>({p,look,fov});
const ease=(t,a,b)=>seg(t,a,b,'io5');
const foot=(p,yaw,knee=0)=>({p,yaw,knee,pitch:0,toe:0});
function fixed(c,name,x,y,z,yaw){
  const a=c.carry(c.base[name]||{x:0,y:0,z:0,yaw:0},{x,y,z,yaw});
  return {x:a.x,y:a.y,z:a.z,yaw:a.yaw,gaze:false,eyesK:1,breath:0,still:1,
    dy:0,shrug:0,squash:0,tw:0,lean:0,side:0,headUp:0,hipP:0,hipYaw:0,roll:0,
    sx:0,pitch:0,bank:0,trail:0,blink:0,hp:0,hy:0,hr:0,jut:0,neck:0,hemB:0,
    upL:0,upR:0,sfL:0,sfR:0,open:0,was:false,shake:false,sit:{k:0,h:0},
    aL:{sw:1,out:.17,el:.6},aR:{sw:1,out:.17,el:.6},hL:[],hR:[],face:'calm'};
}
function hand(P,s,p,d,n,curl,pole){
  const dir=unit(d),nor=unit(add(n,dir,-dot(n,dir)));
  P['h'+s]=[{p,dir,nor,w:1,pole}];
  P['g'+s]={curl,spread:.16};
}
const loose=[.22,.24,.32,.38,.45], stiff=[.69,1.14,1.22,1.31,1.35];
// t=0 is the edit between the two files. All action is sampled, never stepped.
function marks(t){
  const time=t+11, pull=seg(time,.28,1,'in3'), crack=1-ease(time,1.04,1.52);
  const travel=1.22*(1-pull), go=seg(t,30.54,31,'in3');
  const dx=.338*go,dz=.237*go,dy=.073*go;
  const a=(x,y,z)=>[AX+x+dx,y+dy,AZ+z+dz];
  const b=(x,y,z)=>[BX+x+dx,BY+y+dy,AZ+BACK+travel+z+dz];
  return {a,b,go,travel,crack};
}
function cast(c,m){
  const {a,b}=m;
  const id=c.base.hero?'hero':'you';
  const desk=c.base.clerk?'clerk':Object.keys(c.base).find(k=>!['hero','you','driver','nina'].includes(k))||'clerk';
  const H=fixed(c,id,...a(0,.014,0),pi);
  H.lean=.108;H.tw=.04;H.hp=.104;H.hy=.166;H.hr=-.041;H.dy=-.015;
  H.face='sad';
  H.fL=foot(a(-.114,.014,-.073),pi+.17,.21);
  H.fR=foot(a(.104,.01033,.026),pi-.16,.18);
  hand(H,'L',a(-.29,1.137,-.394),[-.52,-.34,-.78],[.38,-.91,.1],loose,[.79,-.59,.35]);
  hand(H,'R',a(.17853048,1.092,-.202),[-.48,-.87,-.12],[.08,-.11,1],[.02,.49,.58,.72,.94],[.93,-.78,.3]);
  const N=fixed(c,'nina',3.68,0,1.923,pi);
  N.sit={k:1,h:.557};N.hy=-.232;N.hp=.012;N.hr=.05;N.lean=.058;N.face='sad';
  N.fL=foot([3.55,.122,1.501],pi+.15,.09);
  N.fR=foot([3.82,.085,1.52],pi-.28,.12);
  hand(N,'R',[3.957,.914,1.801],[.83,.46,.27],[0,1,-.42],[.27,.13,.24,.35,.48],[.72,-1,-.71]);
  hand(N,'L',[3.467,.955,1.584],[.15,.63,-.74],[.92,.08,.21],stiff,[.74,-1,.45]);
  const L=fixed(c,desk,2.991,0,1.767,pi-.19);
  L.lean=.065;L.hy=-.118;L.hp=.115;L.face='calm';
  L.fL=foot([2.89,0,1.723],pi+.04);
  L.fR=foot([3.09,0,1.815],pi-.31);
  hand(L,'R',[3.254,1.137,1.412],[.32,.11,-.93],[.89,-.12,.25],loose,[1,-1,.32]);
  hand(L,'L',[2.957,.963,1.497],[.93,.23,-.3],[.06,.8,.22],loose,[.62,-.96,0]);
  const D=fixed(c,'driver',...b(-.67,1,.47),pi);
  D.sit={k:1,h:.354};D.lean=.16;D.hy=-.08;D.hp=.34;D.face='stunned';
  D.fL=foot(b(-.794,1,.20),pi);D.fR=foot(b(-.55,1.17,.21),pi);
  for(const s of 'LR'){
    const k=s==='L'?-1:1;
    hand(D,s,b(-.67+.188*k,1.887,.291),[-.2*k,-.96,-.16],[0,.19,-1],stiff,[.63,-.92,-.18]);
  }
  return {H,N,L,D,people:{[id]:H,nina:N,[desk]:L,driver:D}};
}
// One continuous path, from the front ring of the bag over the shoulder,
// around the exposed spindle and back behind the coat to the second ring.
function web(m){
  const {a,crack:k}=m;
  const ps=[[-.145,.797,-.219],[-.109,.862,-.175-.037*k],
    [.103,1.202,-.139-.060*k],[.128,1.269,-.112],[.148,1.282,-.032],
    [.19,1.254,.054],[.318-.025*k,1.226-.123*k,.094]];
  const r=.0454+.118*k;
  for(let i=0;i<=20;i++){
    const q=pi*(.605+.195*k-i*(1.235+.195*k)/20);
    ps.push([peg+r*Math.cos(q),Y+r*Math.sin(q)-.012*k,BACK-.072]);
  }
  ps.push([.393,1.156-.11*k,.114],[.224,1.053-.079*k,.109],
    [.023,.955,.133],[-.172,.875,.142],[-.23,.83,.056],[-.23,.79,-.092],[-.203,.782,-.196]);
  return ps.map(p=>a(...p));
}
// World-space eye centres from the solved skeleton, including the cast scales.
const HIS=[4.36397,1.47289,2.39572], HERS=[3.71868,1.32186,1.76508];
const WINDOW=[3.04642,1.44447,1.57898], SEAT=[3.34,1.215,1.211];
const WATCH=[4.024,1.583,1.96], OLD=[4.263,1.152,1.292];
const LIGHT=[8.842,1.525,7.47], EXIT=[5.92,.44,7.19], BOW=[4.29,.02,2.52];
const PIN=[BX+.82,Y,AZ+BACK-.072], THUMB=[4.47070,1.07766,2.43794];
const HERHAND=[4.009,.97074,1.80619], CUFF=[4.083,1.084,2.161];
function look(t,start,keys){
  let q=start;
  for(const [s,p,d=.12] of keys){
    if(t<s)break;
    q=mix(q,p,seg(t,s,s+d));
  }
  return q;
}
// One intention at a time. Let the listener get there before a reply.
function eyes(t,{H,N,L,D}){
  const him=glass(HIS),her=glass(HERS),clerk=glass(WINDOW);
  // The top point clears the desk monitor on both legs of the ray.
  const loop=glass([BX+.82,Y+.081,AZ+BACK-.165]),line=[4.45129,1.08830,2.45039];
  H.eyes=look(t,glass(LIGHT),[[-9.56,loop],[-6.98,THUMB,.16],[-5.20,line],
    [3.05,her,.16],[6.36,BOW,.18],[8.34,loop],[9.32,BOW],
    [10.36,glass(EXIT),.27],[12.23,glass(LIGHT),.13],[12.86,her,.16],
    [15.24,line],[16.66,clerk],[18.29,her],[20.54,glass(HERHAND),.16],
    [22.74,glass(OLD),.14],[23.87,her,.2],[26.34,her],[30.41,glass(EXIT),.11]]);
  N.eyes=look(t,him,[[-10.12,clerk],[-9.05,him],[-6.52,loop,.14],[-1.02,him],
    [6.63,glass(CUFF)],[7.33,him],[15.94,loop],[17.41,BOW,.10],
    [17.68,glass(EXIT),.14],[17.96,glass(LIGHT),.13],[18.86,him,.12],[20.1,glass(CUFF),.11],
    [21.78,him,.15],[22.72,glass(OLD),.12],[23.92,him,.18],
    [26.12,glass([4.36347,1.33453,2.35947])],[27.55,him,.08]]);
  L.eyes=look(t,glass(SEAT),[[-9.83,him],[-1.42,glass(SEAT)],
    [2.19,him],[3.45,her],[5.91,him],[7.1,glass(OLD)],
    [12.94,her],[15.18,him],[15.53,glass(line),.13],[15.86,loop,.18],
    [17.04,glass(EXIT)],[18.4,her],[26.46,him]]);
  D.eyes=look(t,D.hR[0].p,[[-5.64,loop,.14],[11.1,glass(EXIT),.2]]);
  if(t>30.54)N.eyes=glass(add(HIS,[H.x-AX,H.y-.014,H.z-AZ]));
  N.blink=seg(t,26.48,26.6,'in')*(1-seg(t,27.91,28.12,'out'));
}
function cab() {
  const bus=cityBus(), root=bus.root, seen=new Set(), cream='#f3e5cb', dark='#192d42';
  const red=new T.Color('#b63b32'), arch=new T.Color('#2a1c1e');
  const is=(c,i,color)=>Math.abs(c.getX(i)-color.r)+Math.abs(c.getY(i)-color.g)+
    Math.abs(c.getZ(i)-color.b)<.0001;
  for(const group of root.children) if(group.userData.solids) {
    group.userData.solids=group.userData.solids.filter(q=>q.max.x>.39);
    for(const box of group.userData.solids){
      box.min.x=Math.max(.39,box.min.x);box.max.x=Math.min(box.max.x,4.39);
    }
    for(const m of group.children) {
      const g=m.geometry;
      if(!g||seen.has(g))continue;
      seen.add(g);
      const {position:p,aCol:c}=g.attributes;
      for(let i=0;i<p.count;i++) {
        const x=p.getX(i), y=p.getY(i);
        // This set takes the front module only. Terminate beyond the first axle.
        if(x<.39)p.setX(i,.39);
        // Stock wheel-well backing extends below the tread. Trim only its lower half.
        if(y<.5 && is(c,i,arch))p.setY(i,.5+(y-.5)*.75);
        if(y<1.339||x<4.4||x>5.25||Math.abs(p.getZ(i))>1.241)continue;
        if(is(c,i,red))
          p.setY(i,.989);
        else p.setX(i,4.4);
      }
      p.needsUpdate=true;
      g.computeBoundingBox();g.computeBoundingSphere();
    }
  }
  for(const o of root.children)if(o.position.x<0)o.visible=false;
  const K=new Kit({line:.7,nosolid:true});
  K.box(.815,2.15,.032,dark,4.792,2.05,-1.22)
   .box(.025,1.62,2.44,dark,4.43,1.82,0)
   .box(.812,.37,2.48,cream,4.794,2.86,0)
   .box(.77,.14,2.45,cream,4.78,3.10,0)
   .box(.81,.025,2.43,dark,4.79,.9875,0)
   .box(.05,.40,2.48,'#b63b32',5.175,1.16,0)
   .box(.81,.39,.026,'#b63b32',4.795,1.16,1.227)
   .box(.8,.09,.04,'#d9a441',4.8,1.345,1.238)
   .box(.06,.15,2.48,cream,5.17,1.425,0)
   .box(.81,.145,.028,cream,4.795,1.424,1.226)
   .box(.068,1.21,.052,cream,5.163,2.077,-1.19)
   .box(.031,1.21,.031,cream,5.168,2.077,0)
   .box(.36,.06,.48,dark,4.747,1.325,-.67)
   .box(.07,.68,.44,'#354b66',4.536,1.634,-.67);
  // Continuous corner glass. A small highlight stops just above the two eyelines.
  K.rod([5.194,2.61,.8],[5.194,2.42,1.10],.016,'#b6deeb')
   .rod([5.194,2.61,.65],[5.194,2.49,.84],.007,'#b6deeb');
  const pane=new T.Mesh(new T.PlaneGeometry(2.38,1.17),new T.MeshBasicMaterial({
    color:0x9cdaff,transparent:true,opacity:.095,depthWrite:false,side:T.DoubleSide}));
  pane.rotation.y=pi/2;pane.position.set(5.19,2.085,0);root.add(pane);
  const RIM=.215,wheel=new T.Group(), W=new Kit({line:.6,nosolid:true});
  wheel.position.set(5.04,1.703,-.67);root.add(wheel);
  W.add(new T.TorusGeometry(RIM,.021,8,40),dark,0,0,0,{ry:pi/2})
   .cyl(.059,.055,.055,dark,0,0,0,{rz:pi/2});
  for(const a of [0,pi,1.5*pi]) W.rod([0,0,0],[0,RIM*Math.sin(a),RIM*Math.cos(a)],.014,dark);
  W.build(wheel);
  // Pedal carriage, brass mounting stud, five-pointed escutcheon.
  const pedal=new Kit({line:.45,nosolid:true}).box(.133,.022,.115,dark,5.004,1.023,-.55).build(root);
  const star=Array.from({length:10},(_,i)=>{
    const a=i*pi/5,r=i%2?.05:.095;return [r*Math.sin(a),r*Math.cos(a)];
  });
  K.shape(star,.05,'#f5b748',5.34,1.15,.82,{ry:pi/2})
   .cyl(.026,.026,.118,'#ffe9a0',5.257,1.15,.82,{rz:pi/2,s:64});
  K.box(.035,2.69,2.47,dark,.4,1.71,0);
  K.build(root);
  const caps=[];
  for(const x of [3.1]) {
    const trim=new Kit({line:0,nosolid:true});
    for(let i=0;i<6;i++)trim.cyl(.023,.023,.014,'#55515d',.153*Math.cos(i*pi/3),
      .153*Math.sin(i*pi/3),0,{rx:pi/2,s:7});
    const hub=trim.build(root);hub.position.set(x,.49,1.32);caps.push(hub);
  }
  return {root,set([angle,press,rotation]) {
    wheel.rotation.x=angle;pedal.position.y=(1-press)*.136;
    for(const hub of caps)hub.rotation.z=-rotation;
  }};
}
function satchel(){
  const K=new Kit({nosolid:true,line:.9});
  K.box(.114,.235,.335,'#5e3428',0,-.12,0)
   .box(.128,.112,.35,'#88452c',.008,-.055,0)
   .box(.025,.048,.055,'#e3ae56',.081,-.11,0);
  return {root:K.build()};
}
// Art on objects. Strokes are in a 4 x 6 grid. The glass reads the reverse side.
function paint(w,h,fn){
  const c=document.createElement('canvas');c.width=w;c.height=h;
  fn(c.getContext('2d'),w,h);
  const tx=new T.CanvasTexture(c);tx.colorSpace=T.SRGBColorSpace;
  tx.anisotropy=8;return tx;
}
function print(group,tx,w,h,x=0,y=0,z=0){
  const mat=new T.MeshBasicMaterial({map:tx,transparent:true,side:T.DoubleSide,
    alphaTest:.03,toneMapped:false});
  const card=new T.Mesh(new T.PlaneGeometry(w,h),mat);
  // The ink is not a light source in the separate halo pass.
  card.onBeforeRender=(r,s,c,g,m)=>m.color.setScalar(U.uOnlyGlow?.value>.5?0:1);
  card.position.set(x,y,z);group.add(card);return card;
}
const alphabet=[
 '103041453616050110','003041423313 13334445361605','000444 4046',
 '0600234046','002340 2326','000646','0040 2026 0646','06004640','40000646 0333',
 '401001051636454323','4000 2026','0006 4046 0343','06103046 1333',
 '401001021343453606','0006234640','06003041423303 233446','00063645413000'
];
function type(g,ids,x,y,w,h){
  g.lineCap='round';g.lineJoin='round';g.lineWidth=w*.226;
  for(const i of ids){
    if(i===-1){x+=w*.7;continue;}
    for(const s of alphabet[i].split(' ')){
      g.beginPath();g.moveTo(x+w*(+s[0])/4,y+h*(+s[1])/6);
      for(let j=2;j<s.length;j+=2)g.lineTo(x+w*(+s[j])/4,y+h*(+s[j+1])/6);
      g.stroke();
    }
    x+=w*1.42;
  }
}
function law(n){
  const root=new T.Group(),long=n===3,width=long?1110:700;
  const tex=paint(width,128,(g,w,h)=>{
    g.fillStyle='#ffdf40';g.fillRect(0,0,w,h);g.fillStyle='#edaa31';g.fillRect(0,118,w,10);
    g.strokeStyle='#8b341c';type(g,[0,long?1:2],20,26,47,71);
    g.strokeStyle='#1e1824';
    type(g,long?[6,-1,9,8,10,-1,10,11,8,-1,5,12,13,10,-1,14,0,15,16]:
      [3,4,-1,5,6,7,8],159,23,long?36:56,77);
  });
  const card=print(root,tex,long?.325:.212,.030);
  card.material.side=T.FrontSide;
  return {root};
}
function tab(){
  const root=new T.Group();
  print(root,paint(400,208,g=>{
    g.fillStyle='#ffdc41';g.fillRect(0,0,400,208);
    g.strokeStyle='#33222b';type(g,[0,2],23,61,55,88);
    type(g,[3,4],193,22,48,68);type(g,[5,6,7,8],186,116,36,65);
  }),.294,.153);
  root.userData.readable=true;return {root};
}
// Two short strokes on the pane: the eye takes it for glass at once.
function glints(){
  const root=new T.Group();
  for(const [x,w,h] of [[0,.026,.19],[.058,.011,.15]]){
    const m=new T.Mesh(new T.PlaneGeometry(w,h),new T.MeshBasicMaterial({color:0xf2fbff,transparent:true,opacity:.62,depthWrite:false}));
    m.onBeforeRender=(r,s,c,g,q)=>q.color.setHex(U.uOnlyGlow?.value>.5?0:0xf2fbff);
    m.position.x=x;m.rotation.z=-.62;root.add(m);
  }
  return {root};
}
function wing(){
  const k=new Kit({line:.54,nosolid:true});
  k.box(.379,.304,.026,'#10428e',0,0,0);
  k.box(.379,.105,.028,'#165ab5',0,-.098,0);
  for(const x of [-.16,.16])k.rod([x,.14,0],[x,2.24,0],.005,'#284472');
  k.shape([[-.16,.017],[-.125,-.068],[-.064,-.074],[.024,-.046],[-.046,-.04],
    [.086,-.023],[.135,.005],[-.057,-.009],[.155,.035],[.163,.081],[.088,.061]],
    .007,'#ddf7ff',0,-.005,-.018,{line:0,lit:true});
  return {root:k.build()};
}
function seatMark(){
  const k=new Kit({line:.42,nosolid:true});
  k.rod([0,-.16,.004],[0,-.067,.004],.007,'#3b506d');
  k.box(.164,.167,.014,'#104591',0,0,0)
   .box(.081,.059,.004,'#e8f7ff',0,.027,-.009,{line:0})
   .box(.108,.023,.004,'#e8f7ff',0,-.023,-.009,{line:0});
  for(const a of [-1,1]) k.box(.012,.034,.005,'#e8f7ff',a*.037,-.048,-.009,{line:0});
  return {root:k.build()};
}
// The wall clocks are behind the reflector. Put a working stock clock on the queue side.
// Keep the other hands parked and thicken the sweep hand for phone size.
function dial(){
  const cd=clock({r:.119,rim:'#122d49',face:'#fff1d5',second:true,h:23,m:59});
  const k=new Kit({line:0,nosolid:true,cast:false});
  k.box(.008,.093,.002,'#cc251f',0,.035,.005,{lit:true})
   .cyl(.009,.009,.006,'#6f1d23',0,0,.005,{rx:half,s:14});
  k.build(cd.second);
  const post=new Kit({line:0,nosolid:true});
  post.rod([0,.113,-.012],[0,2.98,-.012],.005,'#2b5268').build(cd.root);
  cd.root.userData.readable=true;return {root:cd.root,set([s]){cd.second.rotation.z=-s*pi/30;}};
}
function child(){
  const root=new T.Group(),tex=paint(512,288,(g,w,h)=>{
    const rect=(x,y,a,b,c)=>{g.fillStyle=c;g.fillRect(x,y,a,b);};
    const disk=(x,y,r,c)=>{g.fillStyle=c;g.beginPath();g.arc(x,y,r,0,pi*2);g.fill();};
    const dark='#251d28',blue='#225dad';
    rect(0,0,w,h,'#fff0cb');rect(0,0,w,39,blue);
    for(let i=0;i<3;i++)rect(284,62+i*15,178-i*32,8,blue);
    for(let i=0;i<21;i++)rect(281+9*i,211,3+i%4,46,dark);
    rect(14,10,241,265,'#fcfaf3');rect(26,21,216,239,'#92cee0');
    disk(134,285,94,'#204672');rect(104,211,60,34,'#ffffff');
    // He himself at sixteen: his own skin, curls and round glasses, a whole small smile.
    const oval=(x,y,a,b,c)=>{g.fillStyle=c;g.beginPath();g.ellipse(x,y,a,b,0,0,pi*2);g.fill();};
    const line=(c,l,f)=>{g.strokeStyle=c;g.lineWidth=l;g.lineCap='round';g.beginPath();f();g.stroke();};
    disk(62,152,15,'#c98350');disk(206,152,15,'#c98350');
    oval(134,150,69,82,'#d08a56');oval(134,86,66,38,dark);
    for(let i=0;i<9;i++)disk(66+17*i,92-34*Math.sin(pi*i/8),18+(i%3)*4,dark);
    for(const [x,y,r] of [[92,112,11],[112,118,9],[131,113,10]])disk(x,y,r,dark);
    for(const x of [104,164]){
      oval(x,152,15,9,'#fbf6ea');disk(x+1,152,8,'#5b3820');disk(x+1,152,4,dark);
      line(dark,3,()=>g.ellipse(x,153,15,10,0,1.06*pi,1.94*pi));
      line(dark,5,()=>{g.moveTo(x-14,126);g.quadraticCurveTo(x,120,x+14,126);});
      line('#7a4a2c',4,()=>g.arc(x,152,25,0,pi*2));
    }
    line('#7a4a2c',4,()=>{g.moveTo(129,150);g.lineTo(139,150);});
    line('#a9683d',4,()=>{g.moveTo(136,162);g.lineTo(131,182);g.lineTo(138,184);});
    line(dark,4,()=>g.arc(134,178,27,.2*pi,.8*pi));
    rect(77,8,82,12,'#b5a58c');
  });
  tex.colorSpace=T.NoColorSpace;      // as every texture of the stage: read a second time, skin and paper came out dark
  new Kit({nosolid:true,line:.4}).box(.226,.01,.059,'#665040',0,-.097,0)
    .box(.214,.136,.006,'#ceab83',0,-.007,.0036).build(root);
  const sharp=print(root,tex,.216,.122);
  const soft=paint(512,288,g=>{g.filter='blur(10px)';g.drawImage(tex.image,0,0);});
  soft.colorSpace=T.NoColorSpace;
  const haze=print(root,soft,.216,.122,0,0,-.0007);
  haze.material.depthWrite=false;haze.renderOrder=4;
  return {root,set([k]){haze.material.opacity=k;haze.visible=k>0;sharp.visible=true;}};
}
function strip(){
  const k=new Kit({line:0,nosolid:true,cast:false});
  k.box(.526,.003,.531,'#ffecab',0,0,0,{lit:true})
    .box(.472,.002,.487,'#ffce68',0,.002,0,{lit:true});
  return {root:k.build()};
}
function lane(){
  // The fork comes off the printed route, turns round the corner and meets the door.
  const k=new Kit({line:0,nosolid:true,cast:false}),white='#fff9e7';
  k.box(1.368,.014,.86,'#226480',4.577,.007,2.399);
  const draw=(a,r)=>{for(let i=1;i<a.length;i++){
    const [x,z]=a[i-1],[X,Z]=a[i],y=Z>7.1?.031:.014;
    k.box(Math.hypot(X-x,Z-z)+r,.00065,2*r,white,(X+x)/2,y,(Z+z)/2,
      {ry:Math.atan2(z-Z,X-x),lit:true});
  }};
  draw([[3.99,2.39],[4.21,2.48],[4.78,2.48],[5.12,2.26],[4.78,2.32],[4.19,2.32],[3.99,2.39]],.012);
  draw([[4.29,2.31],[4.29,2.08],[4.62,2.31]],.011);
  draw([[5.13,2.39],[5.43,2.49],[5.55,2.73],[5.55,6.71],[5.64,7.1],[5.93,7.26]],.011);
  draw([[5.81,7.07],[5.93,7.26],[5.68,7.29]],.014);
  return {root:k.build()};
}
function boat(){
  const k=new Kit({line:.35,nosolid:true,cast:false});
  k.box(.274,.080,.012,'#14557a',0,0,0);
  k.shape([[-.119,-.003],[-.08,-.032],[.072,-.032],[.116,.013],[.059,-.004]],
    .004,'#fff9ea',0,0,-.009,{line:0,lit:true});
  k.shape([[-.027,0],[-.027,.037],[.012,.001]],.004,'#fff9ea',0,0,-.009,{line:0,lit:true});
  return {root:k.build()};
}
export const make=()=>({
  coach:cab(), webbing:rope({r:RR,col:'#ee3029',sh:'#af191b',n:192,S:12}),
  bag:satchel(),stub:tab(),seat:chair(),casework:suitcase({col:'#325376'}),
  finish:ticketdesk({striped:true}),model:plane(),pass:passport(),wing:wing(),single:seatMark(),timer:dial(),glint:glints(),
  photo:child(),hull:boat(),paint:lane(),one:strip(),two:strip(),
  three:law(3),four:law(4)
});
// A decal on the near surface of the glass. Keep clear of lips, clock and chin.
function legend(camera,tall,visible){
  const {p,look,fov}=camera;
  const z=M+.015,d=p[2]-z,tilt=Math.atan2(look[1]-p[1],p[2]-look[2]);
  const h=d*Math.tan(fov*pi/360);
  const y=p[1]+d*Math.tan(tilt-Math.atan((tall?.405:.451)*h/d));
  return {...spot([p[0]+(look[0]-p[0])*d/(p[2]-look[2]),y,z]),show:visible};
}
function stage(c,t,m,cast0,camera,upright){
  const {a,b,travel}=m, {people}=cast0;
  const tall=!!c.upright,lens=tall?upright:camera;
  // The two squares go dark when the bumper reaches their centres.
  const soft=1-seg(t,22.49,23.04)*(1-seg(t,24.22,25.18));
  return {people,camera,upright,key:[-.29,.79,-.56],things:{
    counter2:{at:[4.05,0,.95],turn:[0,0,0],open:0},
    finish:spot([9.262,.005,7.3]),
    coach:{...spot(b(0,0,5.2),half),set:[0,0,0]},
    bag:spot(a(-.149,.789,-.207),half),
    stub:spot(a(-.151,.682,-.304),pi),
    webbing:{set:web(m)},
    seat:spot([3.68,.06691,1.923],pi,-.28727),
    casework:spot([3.13,.009,2.214],pi),
    model:spot([3.514,1.003,1.531],-.5,.17,.35),
    pass:spot([3.673,1.09847,1.179],pi-.04,-.21),
    wing:spot([4.0,1.897,1.441]),single:spot(SEAT),
    timer:{...spot(WATCH,pi),set:[27+t]},
    glint:spot([3.475,1.655,M+.012]),
    photo:{...spot(OLD),set:[soft]}, hull:spot([4.166,1.094,1.222]),
    paint:spot([0,0,0]),
    one:{...spot([AX,.008,AZ+.49]),show:travel>.338},
    two:{...spot([AX,.008,AZ+1.06]),show:travel>.908},
    three:legend(lens,tall,t>=26&&t<27.65),four:legend(lens,tall,t>=30&&t<30.56)
  }};
}
function route(time){
  const t=8+(time-8)*5/4.2;
  if(t<9.36)return shot([5.608,1.907,1.882],PIN,22);
  const v=K(t,[[9.36,[5.526,1.747,1.53,4.441,.017,2.413,41]],
    [10.04,[5.565,1.721,1.99,5.49,.022,2.579,42]],
    [11.54,[5.718,1.547,5.692,5.67,.085,7.054,41]],
    [12.38,[5.747,1.243,7.049,8.76,.916,7.29,37]],
    [13,[5.747,1.243,7.049,8.842,1.18,7.47,30]]]);
  return shot(v.slice(0,3),v.slice(3,6),v[6]);
}
// The physical lens stays on the counter side of the sitters.
// Aim through the pane at a virtual mark. There is one trip out of the glass.
// Close shots taken from where the glass hangs, straight at them: each on the one who matters in that line.
const CLOSE=[
  [3.05,5.55,[4.18,1.44,.42],[HIS[0],HIS[1]-.035,HIS[2]],17],
  [15.25,17.05,[4.02,1.47,.46],[4.33,1.30,2.33],24],
  [18.35,19.75,[3.83,1.40,.44],[HERS[0],HERS[1]-.02,HERS[2]],22],
  [20.35,22.15,[3.93,1.47,.62],[4.055,1.065,1.97],21],
  [23.25,24.55,[4.20,1.33,.70],[OLD[0]-.05,OLD[1]-.004,OLD[2]],19],
  [24.55,25.95,[4.18,1.42,.42],[HIS[0],HIS[1]-.03,HIS[2]],15],
  [27.75,28.95,[4.18,1.42,.42],[HIS[0],HIS[1]-.03,HIS[2]],14],
  [28.95,29.95,[3.86,1.38,.44],[HERS[0],HERS[1]-.02,HERS[2]],18]];
function lens(t,tall){
  const near=CLOSE.find(q=>t>=q[0]&&t<q[1]);
  if(near){const [a,b,p,to,f]=near;return shot(p,tall?[to[0],to[1]-.04,to[2]]:to,(tall?2.05:1)*f*(1-.075*seg(t,a,b)));}
  if(t>=8&&t<12.2){
    const q=route(t);
    return tall?{...q,fov:Math.min(79,q.fov*1.72)}:q;
  }
  const close=ease(t,0,29.8),pair=ease(t,15.65,18.27),down=ease(t,19.46,20.38)*(1-ease(t,21.55,22.35));
  const pass=ease(t,22.23,23.26)*(1-ease(t,24.12,25.30));
  // Leave an unbroken beat after the lids open. Her mouth clears both cards.
  const gone=ease(t,30.53,30.96);
  const low=ease(t,24.56,25.96)*(1-gone);
  const x=3.824+.205*pair-.054*gone, y=1.503-.033*close;
  const p=[x,y,1.12-.351*close];
  const look=glass([3.83+.211*pair+.046*pass-.397*gone,1.394-.105*down-.094*pass-.073*gone-.117*low,2.106]);
  const f=30.7-3.1*close-4.32*pair-1.15*pass-10.05*gone;
  return shot(tall?[p[0]-.14*(1-pair),p[1],p[2]]:p,tall?[look[0]-.14*(1-pair),look[1]+.10*(1-pair),look[2]]:look,tall?Math.min(60,f*(1.88+.12*(1-pair))):f);
}
export function scene(c){
  const t=clamp(c.t,0,31),m=marks(t),P=cast(c,m);
  eyes(t,P);
  return stage(c,t,m,P,lens(t,false),lens(t,true));
}
