// Three adjoining night rows. Both hero and driver in who. Seconds from the first row.
// Uses the installed independent footwear channel and the optional hem lift.
// Work in (s, h, b): metres down the strip, height, offset towards the tracking camera.
import * as T from 'three';
import { K, seg, clamp, lerp, ring } from './motion.js';
import { cityBus } from './props.js';
import { Kit } from './stock.js';
import { rope } from './rope.js';

const X = 3.19, POST = 100.45, SIDE = X - 4.75, GAP = .0254;
// Near vertex of the bent trouser leg in the last pose, less the bumper lip and the air gap.
const FLOOR = .016, STOP = 100.26374054 - .04 - GAP, PI = Math.PI;
const pos = (s,h,b) => [X-b,h,s], vec = (s,h,b) => [-b,h,s];
const blend = (a,b,k) => a.map((x,i)=>lerp(x,b[i],k));
const add = (a,b,k=1) => a.map((x,i)=>x+k*b[i]);
const ease = (t,a,b) => seg(t,a,b,'io5');
const world = q => pos(...q);
const ball = (p,yaw,pitch=0) => ({p:world(p),yaw:yaw-PI/2,pitch,toe:pitch});
const normal = p => { const l=Math.hypot(...p); return p.map(x=>x/l); };
function hand(P,key,p,dir,nor,curl,pole) {
  const d=normal(dir), n=normal(add(nor,d,-d.reduce((s,v,i)=>s+v*nor[i],0)));
  P['h'+key]=[{w:1,p:world(p),dir:vec(...d),nor:vec(...n),pole}];
  P['g'+key]={curl:[.72,.91,1,1.04,1.08].map(v=>v*curl),spread:.14*(1-curl*.65)};
}
// Cubic Hermite. The third column is approach speed, never zero at a passing key.
const brake = [[0,88,16],[2,58,14],[5,23.6,8.8],[6.6,11.7,5.9],[8,5.1,3.25],
  [9,2.55,1.93],[9.8,1.1,1.3],[10.5,.34,.56],[11.2,.126,.10],
  [11.52,.09,.108],[12,.045,.072],[12.58,.011,.036],[13,0,0]];
function remaining(t) {
  for(let i=1;i<brake.length;i++) {
    const [a,p,v]=brake[i-1], [b,q,w]=brake[i];
    if(t<=b) {
      const u=clamp((t-a)/(b-a)), r=1-u;
      return lerp(p,q,u*u*(3-2*u))+(b-a)*r*u*(w*u-v*r);
    }
  }
  return 0;
}
function body(c,name,point,yaw) {
  const [x,y,z]=world(point);
  const P=c.carry(c.base[name],{x,y,z,yaw:yaw-PI/2});
  // Do not let transitions or local walk targets survive a change of row.
  return Object.assign(P,{lean:0,side:0,tw:0,pitch:0,bank:0,dy:0,headUp:0,trail:0,
    sx:0,roll:0,hipP:0,hipYaw:0,hipY:.745,upL:0,upR:0,sfL:0,sfR:0,shrug:0,squash:0,breath:0,neck:0,jut:0,
    hp:0,hy:0,hr:0,blink:0,gaze:false,eyesK:1,still:1,shake:false,was:false,
    sit:{k:0,h:0},aL:{sw:1,el:.6,out:.25},aR:{sw:1,el:.6,out:.25}});
}
const HUB = [-.16,1.755,.68], RIM=.215;
function pilot(c,t,B,y,angle,H) {
  const D=body(c,'driver',[B-.45,y+1,.68],PI/2);
  const hit=ring(t,.24,3.2,6), press=seg(t,.32,.47,'in'), recoil=ring(t,.48,2,4);
  D.sit={k:1,h:.354};
  D.lean=.055+.06*hit+.14*press+.083*recoil-.07*seg(t,2,3)+.05*seg(t,10,12);
  D.hp=K(t,[[0,.25],[.24,.025],[.46,.19],[.78,.02],[2.8,.14],[5,.26],[8,.07],[12.9,.33]]);
  D.hy=K(t,[[0,-.13],[1.36,-.44],[2.56,-.22],[5,-.39],[7.5,-.21],[9.8,.19],[12.5,.38]]);
  D.face=t<.23?'wide':t<1.8?'effort':t<4.5?'scared':t<12.95?'effort':'stunned';
  D.eyes=world(blend([B+2,1.18,.68],H,seg(t,.6,1.4)*(1-seg(t,4.4,5))));
  for(const s of ['L','R']) {
    const k=s==='L'?-1:1, a=.36-k*angle, land=seg(t,s==='L'?.04:.10,s==='L'?.23:.29,'in');
    const n=[1,0,0], d=[0,-Math.cos(a),k*Math.sin(a)];
    const rim=[B+HUB[0],y+HUB[1]+RIM*Math.sin(a),HUB[2]+k*RIM*Math.cos(a)];
    // h is a wrist. Figure.grip is .075 along fingers and .030 through palm.
    const wr=add(add(rim,d,-.075*.945),n,-.030*.945);
    hand(D,s,add(wr,[-.126,.114,k*.05],1-land),d,n,.16+1.15*land,[.53,-.9,-.18]);
  }
  D.fL=ball([B-.196,y+1,.554],PI/2);
  D.fR=ball([B-.196,y+1.034+.136*(1-press),.80],PI/2);
  return D;
}

// The pole tapers from 70 to 55 mm. Put the palm surface, not the wrist, on it.
function grip(s) {
  const top=s==='R', h=top?1.076:.7712, r=.07-.015*(h-.005)/1.15;
  // Aim along the two sides of the ten-sided shaft, with the thumbs lifted clear.
  const k=top?1:-1, a=.26, b=.135, d=[k*Math.cos(a),0,-Math.sin(a)];
  const n=[-k*Math.sin(a)*Math.cos(b),Math.sin(b),-Math.cos(a)*Math.cos(b)];
  return {p:add([POST,h,SIDE+r+(top?.024075:.02401)],d,-.067),d,n};
}
function slide(c,t,B,y) {
  const jerk=ring(t,1.72,2.6,3.8), catchK=ring(t,9.76,2.1,4);
  const dive=seg(t,2.95,3.66)*(1-seg(t,3.92,4.64));
  const land=seg(t,4.15,4.99,'in'), roll=ring(t,5,3.1,5);
  const tremor=.004*Math.sin(2*PI*5*(t-13))*seg(t,13,13.13)*(1-seg(t,13.32,13.5));
  const [lead,offset,yaw]=K(t,[
    [0,[.37,.66,1.16]],[.4,[.48,.75,1.16]],[.86,[.54,.70,1.07]],
    [1.48,[.86,1.38,.24],'in'],[1.72,[.89,1.44,.04],'out'],
    [2.22,[.461,.942,-1.23],'out'],[2.55,[.443,.956,-1.15]],
    [3.12,[.499,.96,-1.19]],[3.78,[.572,1,-1.13]],[4.38,[.54,1.01,-.88]],
    [5,[.56,.98,-.53]],[5.56,[.65,.98,-.5]],[6.1,[.77,.92,-.34]],
    [7.26,[.76,.86,-.26]],[7.83,[.78,.78,-.13]],[8.35,[.9,.55,.18]],
    [9,[1.07,-.06,.66],'lin'],[9.52,[1.21,-.71,.56],'lin'],
    [9.76,[1.26,-.84,.14]],[10.02,[1.32,-.876,-.72]],[10.47,[1.21,-.96,-1.54]]]);
  const b=offset-.27*ease(t,8.28,9.68);
  const settle=ease(t,9.77,10.48);
  const s=lerp(B+lead+.226*dive,POST+.14,settle);
  const towHeight=y+K(t,[[0,.24],[.68,.41],[1.5,.485],[2.2,.45],[4.12,.45]]);
  const h=lerp(towHeight,lerp(.01,FLOOR,seg(s,96.9,97.15)),land);
  const P=body(c,c.base.hero?'hero':'you',[s,h,b],yaw);
  P.dy=K(t,[[0,-.04],[1,-.08],[1.66,-.03],[2.22,-.045],[4.4,-.06],[5,-.152],
    [5.36,-.104],[5.92,-.147],[7.7,-.095],[9.48,-.11],[9.83,-.177],[10.4,-.108],
    [10.7,-.126],[11.15,-.116]])-.14*dive+tremor;
  P.lean=K(t,[[0,.08],[.6,.24],[1.6,.32],[2.16,.265],[2.57,.14],[3.05,.18],
    [3.7,.38],[4.53,-.055],[5.1,-.245],[6.7,-.156],[7.75,-.21],[8.28,-.06],
    [9.65,.15],[10.1,-.21],[10.48,.065],[10.9,-.184]])+.088*jerk-.105*roll+.07*catchK;
  P.side=K(t,[[0,0],[1.45,-.33],[2.42,.025],[3.9,.16],[5,.23],[7.8,.2],[8.35,-.12],
    [9.57,.20],[10.45,.15],[11.15,.11]]);
  P.tw=K(t,[[0,-.28],[1.5,-.4],[2.54,-.08],[4.2,.11],[6,.3],[8.1,.07],[9.82,-.68],[10.55,-.28]]);
  P.shrug=.18+.5*dive+.19*jerk+.18*catchK;
  P.hp=K(t,[[0,.21],[.63,-.05],[1.6,.2],[2.23,-.18],[2.8,-.12],[3.67,.84],[4.51,.25],
    [5.36,.46],[6.65,.5],[7.45,.24],[8.21,.045],[9.72,.3],[10.12,-.19],[10.54,.025],
    [11.58,.03],[12.48,.44],[13,.38],[13.19,.47]])+.09*jerk;
  P.hy=K(t,[[0,-.67],[1.43,-.68],[2.29,-.24],[3.04,-.25],[3.88,.36],[5,.23],
    [6.53,.23],[7.63,-.28],[8.55,.84],[9.7,.73],[10.52,.95],[11.35,.78],[12.42,.57]]);
  P.hr=.1*jerk+.16*dive-.07*roll+.10*catchK;
  P.face=t<.32?'stunned':t<1.72?'effort':t<2.13?'surprised':t<3.16?'wide':
    t<4.3?'squint':t<5.58?'effort':t<7.5?'scared':t<8.2?'effort':
    t<9.74?'wide':t<10.24?'squint':t<12.76?'scared':t<13.04?'blink':'stunned';
  P.eyes=world(K(t,[[0,[s+.5,1,b+1]],[1.4,[s,1.42,b+.55]],[1.82,[B-.36,2.02,.68]],
    [3.06,[B-.36,2.02,.68]],[3.3,[s-.22,h+.97,b+.37]],[4.7,[s-.22,h+.97,b+.37]],
    [5,[s-.18,.04,1.17]],[6.65,[s-.18,.04,1.17]],[6.93,[s-.33,.94,b+.3]],
    [7.86,[s-.33,.94,b+.3]],[8.08,[POST,1.07,SIDE]],[10,[POST,1.07,SIDE]],
    [10.24,[B,1.15,.08]],[11.94,[B,1.15,.08]],[12.1,[B,.45,b]]]));
  for (const key of ['L','R']) {
    const L=key==='L', side=L?1:-1, k=seg(t,L?10.03:9.60,L?10.44:9.76,'out');
    const g=grip(key);
    const wind=L?K(t,[[0,[.21,.87,.30]],[.72,[.32,1.16,.26]],[1.63,[.29,1.21,.39]],
      [2.36,[-.18,1.11,.32]],[3.24,[-.20,1.32,.34]],[3.88,[-.19,1.20,.37]],
      [4.65,[-.29,1.07,.29]],[5.35,[-.33,.94,.28]],[7.24,[-.35,.98,.26]],
      [7.91,[-.366,1.04,.24]],[8.27,[-.154,1.22,.403]],[8.89,[.35,1.12,.31]],
      [9.75,[.32,.78,.22]],[10.35,[.09,.84,-.1]]]):
      K(t,[[0,[-.17,1,-.32]],[.93,[.04,1.12,-.43]],[1.68,[-.29,1.21,-.29]],
        [2.36,[-.25,1.11,-.17]],[3.68,[-.26,.82,-.20]],[4.61,[-.09,.94,-.38]],
        [5.64,[.25,.74,-.28]],[7.9,[.08,.86,-.47]],[8.4,[.05,1.11,-.50]],
        [9.4,[.21,1.05,-.231]],[9.75,[.23,1.04,-.22]]]);
    const aim=blend(add([s,h,b],wind),g.p,k);
    const dir=blend(L?[-.66,-.3,.5]:[.44,-.41,-.65],g.d,k);
    const nor=blend(L?[0,-1,-.35]:[-1,-.5,0],g.n,k);
    const pole=L?[1.08,-.16,-.78]:
      blend([.68,-.72,-.32],blend([-.12,-1,.7],[-1,-1,.10],seg(t,10,10.36)),k);
    hand(P,key,aim,dir,nor,lerp(.19+.47*dive,.15,k),pole);
    P['g'+key].curl=blend(P['g'+key].curl,[0,.24,.24,.19,.15],k);
    const how=L?seg(t,5.56,5.78,'out')*(1-seg(t,6.1,6.75)):0;
    const fa=K(t,[[0,1.18],[1.7,.08],[2.38,-1.14],[4.6,-1.13],[5,-.98],[5.56,-.98],
      [6.45,-.35],[7.8,-.14],[8.5,.5],[9.7,.24],[10.6,L?-1.42:-1.15]]);
    // Place the ankles across the current hip axis, including during the half turn.
    const open=.132*side, fly=seg(t,4.32,4.95)*(1-seg(t,5.56,6.5));
    const stance=[.115*Math.sin(fa)+open*Math.cos(yaw),.115*Math.cos(fa)-open*Math.sin(yaw)];
    stance[0]+=.061*seg(t,6.3,8);
    const skidStep=L?[-.13,.16]:[-.011,-.177];
    let f=blend(stance,skidStep,fly);
    f[1]+=.124*seg(t,9.33,9.92)*(1-seg(t,10.03,10.58));
    f=blend(f,L?[-.245,.115]:[-.032,-.086],seg(t,10.03,10.6));
    const plant=seg(t,10.25,10.6), lift=how*.178;
    const step=ball([s+f[0],h+lift+(L?0:-.003),b+f[1]],fa);
    if(L) { step.pitch=.80*plant; step.knee=tremor*9; }
    P['f'+key]=step;
  }
  return P;
}

// cityBus is an exterior. Recess this instance's opaque top and windscreen,
// retaining its lower nose, door, axles, mirrors, bumper and destination panels.
function cab() {
  const bus=cityBus(), root=bus.root, seen=new Set(), cream='#f3e5cb', dark='#192d42';
  const red=new T.Color('#b63b32'), arch=new T.Color('#2a1c1e');
  const is=(c,i,color)=>Math.abs(c.getX(i)-color.r)+Math.abs(c.getY(i)-color.g)+
    Math.abs(c.getZ(i)-color.b)<.0001;
  for(const group of root.children) if(group.userData.solids) {
    for(const box of group.userData.solids) box.max.x=Math.min(box.max.x,4.39);
    for(const m of group.children) {
      const g=m.geometry;
      if(!g||seen.has(g))continue;
      seen.add(g);
      const {position:p,aCol:c}=g.attributes;
      for(let i=0;i<p.count;i++) {
        const x=p.getX(i), y=p.getY(i);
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
   .box(.36,.06,.48,dark,4.747,1.325,.68)
   .box(.07,.68,.44,'#354b66',4.536,1.634,.68);
  // Continuous corner glass. A small highlight stops just above the two eyelines.
  K.rod([5.194,2.61,.8],[5.194,2.42,1.10],.016,'#b6deeb')
   .rod([5.194,2.61,.65],[5.194,2.49,.84],.007,'#b6deeb');
  const pane=new T.Mesh(new T.PlaneGeometry(2.38,1.17),new T.MeshBasicMaterial({
    color:0x9cdaff,transparent:true,opacity:.095,depthWrite:false,side:T.DoubleSide}));
  pane.rotation.y=PI/2;pane.position.set(5.19,2.085,0);root.add(pane);
  const wheel=new T.Group(), W=new Kit({line:.6,nosolid:true});
  wheel.position.set(5.2+HUB[0],HUB[1],HUB[2]);root.add(wheel);
  W.add(new T.TorusGeometry(RIM,.021,8,40),dark,0,0,0,{ry:PI/2})
   .cyl(.059,.055,.055,dark,0,0,0,{rz:PI/2});
  for(const a of [0,PI,1.5*PI]) W.rod([0,0,0],[0,RIM*Math.sin(a),RIM*Math.cos(a)],.014,dark);
  W.build(wheel);
  // Pedal carriage, brass mounting stud, five-pointed escutcheon.
  const pedal=new Kit({line:.45,nosolid:true}).box(.133,.022,.115,dark,5.004,1.023,.8).build(root);
  const star=Array.from({length:10},(_,i)=>{
    const a=i*PI/5,r=i%2?.05:.095;return [r*Math.sin(a),r*Math.cos(a)];
  });
  K.shape(star,.05,'#f5b748',5.225,1.15,.82,{ry:PI/2})
   .cyl(.026,.026,.095,'#ffe9a0',5.274,1.15,.82,{rz:PI/2});
  K.build(root);
  const caps=[];
  for(const x of [3.1,-3.3]) {
    const trim=new Kit({line:0,nosolid:true});
    for(let i=0;i<6;i++)trim.cyl(.023,.023,.014,'#55515d',.153*Math.cos(i*PI/3),
      .153*Math.sin(i*PI/3),0,{rx:PI/2,s:7});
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
function tag(){
  const K=new Kit({nosolid:true,line:.5}), ink='#392734';
  K.box(.009,.21,.221,'#ffd74f',0,0,0);
  for(const [a,b] of [[[-.094,-.05],[-.094,.05]],[[-.094,.05],[-.03,.05]],
    [[-.03,.05],[-.03,-.05]],[[-.03,-.05],[-.094,-.05]],
    [[.069,.054],[.015,-.012]],[[.015,-.012],[.092,-.012]],[[.069,.054],[.069,-.055]]])
    K.rod([.006,a[1],-a[0]],[.006,b[1],-b[0]],.008,ink,{line:0});
  return {root:K.build()};
}
function speed(){
  const K=new Kit({glow:1,line:0,nosolid:true,cast:false});
  for(const x of [-8.4,8.4])for(let i=0;i<18;i++)K.box(.048,.055,5.8,'#fff0af',x,.56,i*6-49.5);
  const root=new T.Group(), beams=K.build(root), sparks=[];
  for(let i=0;i<14;i++){
    const g=new Kit({line:0,glow:1,nosolid:true,cast:false});
    g.rod([0,0,0],[0,.008,-.046-.009*(i%5)],.006,i%2?'#ffab37':'#fff499');
    sparks.push(g.build(root));
  }
  return {root,set([now,z,l,road]){
    beams.position.z=51;
    beams.scale.y=l;beams.position.y=.56*(1-l);beams.visible=l>.015;
    sparks.forEach((g,i)=>{
      const dt=clamp(now-i*.011,0,.51);
      g.visible=dt>0 && dt<.51;
      g.position.set(X-1.28-dt*(.22+i%3*.23),road+.025+dt*(.9+.3*(i%5)-1.7*dt),z-dt*(.62+i%4*.38));
      g.rotation.x=.22+.19*(i%5)-dt;g.scale.setScalar(.94-.8*dt);
    });
  }};
}
// Below a pixel of thickness, the upper needs a stable albedo. Fit a brown
// surface to the same forefoot, waist and heel rings. Keep the original sole.
// Its vertices are in shoe coordinates. It cannot drift away from the foot track.
function leather(){
  const root=new T.Group(), points=[], indices=[], N=24;
  const profile=[[-.18,.108,.046],[-.115,.120,.049],[-.055,.104,.050],
    [0,.082,.057],[.05,.072,.056],[.11,.060,.048]];
  const sp=x=>Math.sign(x)*Math.pow(Math.abs(x),2/2.6);
  for(let i=0;i<=20;i++){
    const a=Math.sin(PI*(i/20-.5)), z=-.035+.145*a;
    const k=Math.max(1,profile.findIndex(q=>q[0]>=z-1e-8));
    const l=profile[k-1],r=profile[k],u=(z-l[0])/(r[0]-l[0]);
    const f=Math.max(.024,(1-Math.abs(a)**4.5)**(1/3.4));
    const w=lerp(l[2],r[2],u), h=lerp(l[1],r[1],u);
    for(let j=0;j<N;j++){
      const b=2*PI*j/N;
      points.push((w+.0025)*f*sp(Math.cos(b)),
        .003+h*((1-f)*.12+f*(.52+.52*sp(Math.sin(b)))),z);
      if(i){const m=i*N+j,n=i*N+(j+1)%N;indices.push(m-N,n-N,n,n,m,m-N);}
    }
  }
  const geo=new T.BufferGeometry();
  geo.setAttribute('position',new T.Float32BufferAttribute(points,3));geo.setIndex(indices);
  const hide=new T.Mesh(geo,new T.MeshBasicMaterial({color:0x8a4e2b,side:T.DoubleSide,
    toneMapped:false,polygonOffset:true,polygonOffsetFactor:-1,polygonOffsetUnits:-1}));
  root.add(hide);
  return {root,set(k){hide.scale.y=k;}};
}
// A narrow pool of headlight spill behind the two silhouettes. Both occlude it.
function spill(){
  const a=new Uint8Array(64*64*4);
  for(let i=0;i<4096;i++){
    const x=(i%64-31.5)/32,y=((i>>6)-31.5)/32;
    a.set([255,241,182,Math.round(255*clamp(1-x*x-y*y)**1.35)],4*i);
  }
  const tex=new T.DataTexture(a,64,64);tex.needsUpdate=true;
  const m=new T.MeshBasicMaterial({map:tex,transparent:true,depthWrite:false,
    side:T.DoubleSide,toneMapped:false,blending:T.AdditiveBlending});
  const root=new T.Mesh(new T.PlaneGeometry(.144,.284),m);
  return {root,set(k){m.opacity=k;}};
}
export const make=()=>({leather:leather(),spill:spill(),bus:cab(),strap:rope({r:.019,col:'#dd3328',sh:'#8e1624',n:54}),
  satchel:satchel(),tag:tag(),streaks:speed()});

// The near side clears the hair first, then runs down the trapped sleeve.
// Keep point count fixed for the Loft, including the short loop after release.
function loop(t,B,y,P) {
  const s=P.z-B, v=X-P.x, h=P.y, W=P.hL[0].p;
  const x=W[2]-B, a=X-W[0], j=W[1], u=ease(t,3.68,4.39);
  const lift=seg(t,2.93,3.38)*(1-seg(t,3.62,4.25));
  const slip=ease(t,7.4,7.98), free=seg(t,7.98,8.36,'out'), swing=ring(t,8.3,1.95,3.7);
  const top=h+1.16+.268*lift, l=s+.204-.076*lift;
  const across=[[.11,y+1.15,.84],[.146,h+.907,v-.27],[l,h+1.058,v-.28],
    [l+.09,top,v-.07],[l+.1,top+.012,v+.14],[l+.06,top-.04,v+.31],
    [s+.18,h+1.14,v+.33],[s+.07,h+.96,v+.32],[.17,y+1.002,.99],[.114,y+1.124,.80]];
  const f=x+.18*(1-slip)-.142*slip, b=a-.038*(1-slip)+.089*slip, m=j-.05*slip;
  const caught=[across[0],[f-.057,m+.095,b-.052],[f+.012,m+.088,b],
    [f+.03,m+.061,b+.065],[f+.039,m,b+.09],[f+.033,m-.071,b+.065],
    [f+.025,m-.096,b],[f-.019,m-.082,b-.055],across[8],across[9]];
  const rest=across.map((p,i)=>{
    const k=i/9, d=Math.sin(k*PI);
    return [.11+.044*d+.04*d*swing,y+1.15-.45*d,.82-.122*Math.sin(2*k*PI)+.19*d*swing];
  });
  return across.map((p,i)=>{const q=blend(blend(p,caught[i],u),rest[i],free);
    if(i>1&&i<8)q[2]+=.57*seg(t,3.26,3.73)*(1-seg(t,3.87,4.43));
    if(i===1)q[2]+=.61*seg(t,3.26,3.73)*(1-seg(t,3.90,4.5));
    const over=seg(t,2.94,3.26)*(1-seg(t,3.77,4.085));
    if(i===2){ q[0]=lerp(q[0],.053,over);q[1]=lerp(q[1],2.15,over); }
    if(i===1) q[0]=lerp(q[0],.055,over);
    if(i===3) q[1]+=.29*over;
    q[0]+=B;return world(q)});
}
const lose=5.56, skid=STOP-remaining(lose)+.52, flat=skid+.39;
function shoe(t,B,P) {
  if(t<lose)return;
  const z=lerp(skid,flat,seg(t,lose,5.82,'out'));
  const squash=seg(B-2.1-z,-.49,-.255);
  // If the figure has no independent footwear channel, the ordinary shoe stays
  // on the foot. No loose duplicate is drawn by this module.
  P.fL.loose={p:pos(z,.01,lerp(1.14,1.219,seg(t,lose,5.82))),
    yaw:lerp(-.98,-1.31,seg(t,lose,5.92))-PI/2, height:1-.945*squash};
}
function lens(t,B) {
  // Each shot has one axis. Hard changes of lens only at the two row boundaries.
  const shot=(p,q,fov)=>({p:world(p),look:world(q),fov});
  if(t<5) {
    const [s,h,b,x,y,v,f]=K(t,[
      [0,[1.85,1.62,3.4,.04,1.49,.79,39]],
      [.53,[1.74,1.71,3.27,.04,1.59,.79,38]],
      [1.55,[1.65,1.68,3.48,.33,1.70,.99,38]],
      [2.42,[1.03,1.93,2.66,.022,1.906,.9,29]],
      [3.25,[1.03,1.93,2.66,.022,1.906,.9,29]],
      [4.28,[1.22,1.78,2.82,.045,1.69,.92,37]],
      [5,[1.4,1.4,3.07,.15,1.46,.94,43]]]);
    return shot([B+s,h,b],[B+x,y,v],f);
  }
  if(t<9) {
    const [s,h,b,x,y,v,f]=K(t,[
      [5,[.34,.217,2.78,.37,.285,1,30]],[5.55,[.32,.18,2.59,.41,.222,1.01,28]],
      [5.81,[-.93,.187,2.82,-.98,.22,1.07,31]],[6.02,[-2.33,.218,2.98,-2.38,.29,1.06,32]],
      [6.15,[-3.18,.285,3.26,-3.3,.355,.96,34]],
      [6.94,[1.56,1.05,4.32,.05,1.18,.74,40]],
      [7.96,[1.41,1.24,3.35,.25,1.31,.73,39]],
      [8.63,[1.4,1.1,4,.51,1.22,.23,42]],[9,[1.25,.92,4.1,.59,1,.12,43]]]);
    return shot([B+s,h,b],[B+x,y,v],f);
  }
  // Match the eyes at 55 percent. Let him outrun the pan, then land on the old lock.
  const aim=lerp(98.19373,100.25,seg(t,9,10.62,"out"));
  const wide=shot([STOP+1.18,1.35,5.9],[aim,1.24,-1.09],22.6);
  if(t<=11.1)return wide;
  // The bus creeps on: how little is left between the bumper and his shin, on the same axis, so that no picture stands over 2.5 s.
  const near=shot([STOP+.62,.72,3.1],[STOP+.12,.73,-1.09],26);
  if(t<=12.4)return near;
  // Travel down the clear side of the bus, then hold the line of the slit.
  // Interpolate image scale instead of distance so the last six frames don't rush.
  const k=ease(t,12.4,13), w=k/(2.65-1.65*k);
  return {p:blend(near.p,[2.68,.42,100.275],w),
    look:blend(near.look,[4.32,.915,100.338],w), fov:lerp(26,42.2,w)};
}
export function scene(c) {
  const id=c.base.hero?'hero':'you';
  const t=clamp(c.t,0,13.5), B=STOP-remaining(t);
  const road=lerp(.01,FLOOR,seg(B,97,97.4));
  // Let the tyre ride up the last few millimetres of the flattened sole.
  const axle=B-2.1-flat;
  const bump=.0065*seg(axle,-.27,-.12)*(1-seg(axle,.15,.27));
  const y=road+bump+.132*(1-seg(t,.07,.24,'in'))+.018*Math.max(0,ring(t,.24,4,9));
  const steering=K(t,[[0,0],[.29,0],[.71,.32],[1.3,-.15],[2.4,.047],[4.6,0],[7.9,-.068],[9.4,0]]);
  const P=slide(c,t,B,y), D=pilot(c,t,B,y,steering,[P.z,P.y+1.38,X-P.x]);
  shoe(t,B,P);
  const leatherTrack=P.fL.loose;
  // The rib must clear the near lip as the gap shrinks. No joint or mark changes.
  if(t>12.4)P.hemLift=.19*seg(t,12.4,12.82);
  const flick=seg(t,.06,.95,'in'), r=ring(t,8.31,1.95,3.7), camera=lens(t,B);
  return {people:{[id]:P,driver:D},camera,upright:{...camera,fov:Math.min(79,camera.fov*1.85)},
    things:{
      spill:{at:[4.59,.466,B+.06],turn:[0,-PI/2,0],show:t>12.4,set:seg(t,12.4,12.93)},
      leather:leatherTrack && leatherTrack.height<.42 ?
        {show:true,at:leatherTrack.p,turn:[0,leatherTrack.yaw,0],set:leatherTrack.height} :
        {show:false,at:[0,0,0],turn:[0,0,0],set:1},
      bus:{at:pos(B-5.2,y,0),turn:[0,-PI/2,0],set:[steering,seg(t,.32,.47,'in'),(B-12)/.49]},
      tag:{at:pos(B+.16+.47*flick,y+1.31+1.28*flick,1.093+1.14*flick),
        turn:[-flick*5,-PI/2+flick*3,flick*4],show:t<.95},
      strap:{set:loop(t,B,y,P)},
      satchel:{at:pos(B+.157,y+1.11,.819+.048*r),turn:[.31*r,-PI/2,-.08+.14*r]},
      streaks:{set:[t-5.93,flat,1-seg(t,6.24,7.47),.01]}
    }};
}
