// Row 66 in park lasts 4 s. Rows 67-74 in street last 22.3 s (written for 23.8: brisk).
// Street starts 0, 3.8, 7.8, 11.4, 12.72, 14.96, 16.28, 18.8.
// Use hero and nina throughout, plus driver on the street. Dry ground.
import * as T from 'three';
import {clamp, lerp, seg, K, ring} from './motion.js';
import {Kit} from './stock.js';
import {bus as cityBus, cup, suitcase, plane, note, wristphone_case, stopsign, sheetline} from './things.js';
import {rope} from './rope.js';
import {U, paperBack} from './ink.js';
const PI=Math.PI;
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
const SIGN=[9.03,0,8.495], LX=11.66, LZ=7.63;
const fast=[[0,-17.3,1.54],[3.6,-11.28,1.92],[5.6,-5.30,3.6],[8.4,4.54,3.31],
 [10.36,8.61,1.36],[11.72,10.15,1.34],[13,11.65,1.56],[15.14,14.275,1.82]];
const accel=(t)=>seg(t,2.88,4.3)*(1-seg(t,8.7,10.32));
const finish=t=>seg(t,17.8,18.73);
function line(t,n,park){
 const k=n?1:-1;
 const lead=.54+.13*sin(3.19*t+.3)+.093*sin(1.29*t-.16);
 const z=(park?2.42:LZ)-.423*k;
 const x=park?-2.55+bez(t,[[-4,0,0],[-2.8,.38,.88],[-1,3.01,1.64],[0,4.58,1.54]]):bez(t,fast);
 const X=x+(n?lead:0);
 if(park||t<=15.14)return [X,z,HPI];
 // The outside runner takes the longer arc. Both clear the near T-foot.
 const a=n?1:0,dx=14.275+(n?lead:0);
 const b=seg(t,18.05,18.72);
 return [bez(t,[[15.14,dx,1.82],[15.81,14.91+.87*a,-.56],[16.8,12.33+.94*a,-3.28],
  [17.96,9.16+1.04*a,-1.65],[18.69,8.488+1.084*a,0]]),
  bez(t,[[15.14,z,0],[15.94,9.16+.28*a,1.72],[16.77,9.76+.68*a,0],[17.46,9.81+.29*a,-.15],[18.05,9.408+.035*a,-.998],[18.67,8.923,0]]),
  K(t,[[15.14,HPI],[15.84,-.24],[16.42,-1.52],[17.36,-1.94],[18.01,-2.45],[18.65,n?-1.32:1.32-2*PI]])];
}
function cadence(n,park){
 const ticks=[];
 let t=park?-3.32:(n?-.452:-.56);
 for(let j=0;t<(park?.8:18.55);j++){
   ticks.push(t);
   t+=park?.32:n?.306-.074*accel(t)-.066*seg(t,14.98,15.68)*(1-seg(t,17.72,18.38)):
     .32-.078*accel(t)-.064*seg(t,15.48,16.28)*(1-seg(t,17.09,18.3));
 }
 return ticks;
}
const beats=[cadence(false,false),cadence(true,false),cadence(false,true),cadence(true,true)];
function track(n,park,s){
 const times=beats[(park?2:0)+Number(n)],side=s==='L'?1:-1,off=side===1?0:1;
 const out=[];
 function plant(t,from,to,hi,fold){
  const [x,z,yaw]=line(t,n,park),k=n?.955:1;
  const p=plus([x,n||side===1?0:-.00367,z],turn([side*.099,0,.109*k],yaw));
  out.push([from,p,yaw+side*.064,to,hi,fold]);
 }
 if(park)plant(-4,-5,-3.694+.314*off,0,0);
 for(let j=off;j<times.length;j+=2){
  const t=times[j],u=t<15?accel(t):.82,hold=.083-.027*u;
  plant(t,t-hold,t+hold,.112+.093*u,.47+.48*u);
 }
 if(!park)plant(19,18.72+off*.177,26,.084,.18);
 return out;
}
const tracks=beats.map((_,i)=>['L','R'].map(s=>track(!!(i%2),i>1,s)));
function phase(t,n,park){
 const ts=beats[2*Number(park)+Number(n)];
 let j=0;while(j<ts.length-2&&t>=ts[j+1])j++;
 return PI*(j+(t-ts[j])/(ts[j+1]-ts[j]));
}
function runner(c,t,n,park){
 const [x,z,yaw]=line(t,n,park),a=phase(t,n,park),u=accel(t),r=seg(t,-3.55,-2.64)*(1-finish(t));
 const f=cos(2*a),g=sin(a),pull=seg(t,9.86,11.47)*(1-seg(t,11.73,12.22));
 const pop=seg(t,4.04,4.44)*(1-seg(t,8,9.13)),bend=seg(t,20.02,21.69)*(1-seg(t,22.08,22.41));
 const P=body(c,n?'nina':c.base.hero?'hero':'you',[x,0,z],yaw);
 const feet=tracks[2*Number(park)+Number(n)];
 P.fL=steps(t,feet[0]);P.fR=steps(t,feet[1]);
 P.dy=-.034-r*(.017+(.049+.017*u)*f)-.044*pull-.09*bend-.017*ring(t,18.51,3,5);
 P.lean=.026+r*(.175+.14*u+.05*sin(2*a-.55))+.27*bend+.21*pull-.18*seg(t,16.57,17.43)*(1-seg(t,18.22,18.8));
 P.roll=.058*g*r;P.hipYaw=.19*cos(a)*r;P.tw=-.16*cos(a-.25)*r+(n?.045:-.095)*pop;
 P.side=.064*g*r+(n?-.08:.09)*pop+(n?.16:-.16)*bend;
 P.hy=(n?-.36:.06)+.045*sin(a-.5)*r;
 if(n)P.hy+=.95*seg(t,9.81,11.12)*(1-seg(t,15.67,16.31));
 P.hr=(n?.16:-.12)*pop+.032*sin(2*a-.62)*r;
 P.hp=-.11*r-.21*pop+.026*sin(2*a-.74)*r+.19*bend;
 P.shrug=.118*r*(1+sin(2*a-.57))+.57*seg(t,22.04,22.25)*(1-seg(t,22.62,23.47));
 P.blink=Math.max(0,1-Math.abs(t-(n?5.77:6.48))/.11,1-Math.abs(t-(n?12.4:12.77))/.11,
   1-Math.abs(t-(n?22.21:22.15))/.09);
 P.face=t<3.68?'grin':t<8.74?'laugh':t<10.97?'happy':t<15.19?(n?'angry':'surprised'):t<18?'wide':t<21.88?'doubt':'scared';
 P.eyes=t<3.36?[x+.26,1.02,7.61]:t<6.42?[x+.15,2.06,5.13]:
   t<10.35?[9.03,1.27,8.49]:t<15.43?[x+(n?-.54:.52),1.46,n?8:7.21]:
   t<20.31?[9.03,2.19,8.48]:t<22.09?[9.03,1.344,8.61]:[9.03+(n?-.55:.55),1.47,8.94];
 return P;
}
// The two ends of the same pull. The sign's actual three transforms also give the grip.
function bend(t){
 const u=seg(t,10.36,11.72,'lin'),v=Math.max(0,t-11.72);
 const spring=t<=11.72?u:Math.exp(-3.66*v)*(cos(9.2*v)+.475*sin(9.2*v));
 return [.74*spring,.71*spring,.122*spring];
}
function shaft(t){
 const [a,b]=bend(t),axis=q=>[sin(q),cos(q),0];
 return plus(plus([SIGN[0],.09,SIGN[2]],axis(a),.72),axis(a+b),.49);
}
function busMark(){
 const b=stopsign(),g0=b.root.children.find(g=>Math.abs(g.position.y-.09)<.0001);
 const a=g0.children[0],next=g=>g.children.find(v=>Math.abs(v.position.y-.72)<.001);
 const joints=[a,next(a),next(next(a))],disc=joints[2].children.find(g=>Math.abs(g.position.y-.66)<.001);
 const k=new Kit({line:0,nosolid:true,cast:false}),ivory='#fff7d8',ink='#19304e';
 k.box(.285,.253,.007,ivory,0,.01,.029).box(.312,.096,.007,ivory,0,-.074,.031)
  .box(.223,.078,.006,ink,0,.051,.039).box(.209,.015,.007,ink,0,-.072,.041);
 for(const d of [-1,1]){
  k.cyl(.037,.037,.013,ink,d*.102,-.130,.034,{rx:HPI,s:16});
  k.cyl(.021,.021,.009,'#ffd45c',d*.106,-.037,.041,{rx:HPI,s:10});
 }
 k.build(disc);
 return {root:b.root,set(r){joints.forEach((o,i)=>o.rotation.set(0,0,-r[i]));}};
}
// Keep the stock pegs, line, cloth print and poles. The hem is free from the first frame.
// Every vertex follows one path from the line over the runners to the sign.
function linen(){
 const obj=sheetline(),old=obj.root.children.find(x=>x.isMesh&&x.geometry.type==='PlaneGeometry');
 const rack=new T.Group();rack.add(obj.root);obj.root.rotation.y=-HPI;
 obj.root.position.set(LX,0,LZ);obj.root.scale.set(1.07,1.24,1);
 // Bed linen with broad stripes, a patch and a hem: plain white and shining it was taken for a film screen.
 const art=document.createElement('canvas');art.width=1024;art.height=768;
 {const g=art.getContext('2d');g.fillStyle='#f1ead9';g.fillRect(0,0,1024,768);
  g.fillStyle='#a9c6de';for(let i=0;i<8;i++)g.fillRect(24+i*128,0,58,768);
  g.fillStyle='#d9785f';for(let i=0;i<8;i++)for(let k=0;k<6;k++){g.beginPath();g.arc(117+i*128,70+k*122+(i%2)*56,11,0,7);g.fill();}
  g.fillStyle='#4f7fae';g.fillRect(0,672,1024,34);g.fillStyle='#e8a58f';g.fillRect(700,430,128,108);
  g.strokeStyle='#8a4c3c';g.lineWidth=7;g.setLineDash([18,13]);g.strokeRect(700,430,128,108);}
 const tex=new T.CanvasTexture(art);tex.colorSpace=T.SRGBColorSpace;tex.anisotropy=8;
 // One odd sock at each end of the line: washing, before anything happens to it.
 {const k=new Kit({line:.8});
  for(const [x,a,b] of [[-1.245,'#d8452f','#f3e6c8'],[1.245,'#e8a12c','#2f6f8f']]){const y=1.83-.13*Math.cos(x/1.35*HPI);
   k.box(.085,.19,.022,a,x,y-.10,.004).box(.087,.042,.024,b,x,y-.075,.004).box(.15,.075,.024,a,x+.032,y-.215,.004).box(.028,.07,.022,'#c9a878',x,y+.004,.006);}
  k.build(obj.root);}
 obj.root.remove(old);
 const grid=new T.PlaneGeometry(1,1,52,44),p=grid.attributes.position,uv=grid.attributes.uv;
 const mat=new T.MeshBasicMaterial({color:0xd3d5e2,map:tex,transparent:true,side:T.DoubleSide,
   depthWrite:false,vertexColors:true});
 const mesh=new T.Mesh(grid,mat);mesh.onBeforeRender=(r,s,c,b,M)=>M.color.setHex(U.uOnlyGlow?.value>.5?0:0xd3d5e2);mesh.frustumCulled=false;mesh.renderOrder=2;mesh.receiveShadow=true;
 rack.add(mesh);
 const C=new T.BufferAttribute(new Float32Array(p.count*4),4);grid.setAttribute('color',C);
 return {root:rack,set(t){
   const fold=ease(t,11.909,12.99),free=ease(t,13.04,14.74),land=ease(t,14.3,16.64),wet=ease(t,18.79,19.96);
   const A=fold*1.565,ang=HPI*free;
   const lit=.98-.17*seg(t,11.76,12.27)*(1-seg(t,12.97,13.54));      // cloth, not glass: wet, it lets only the sign and its pole through
   for(let i=0;i<p.count;i++){
    const u=2*uv.getX(i)-1,q=1-uv.getY(i),len=2.015*q;
    const ripple=(.044*sin(8*u+t*3.5+3*q)+.029*sin(13*u-6*t))*(.13+.87*q);
    const edge=.08*u*u;
    const x=LX+len*sin(A)+ripple-.017,y=2.126+edge-len*cos(A)+.061*sin(4*q+3*t)*q;
    const z=LZ+1.208*u;
    const dx=1.13*u,dy=2.555-1.94*q;
    const dist=Math.hypot(dx,dy-2.19);
    const skirt=.093+.134*(1-wet)+(.102+.066*cos(4*u))*q*(1-wet);
    const sheetZ=SIGN[2]+skirt-.037*wet*seg(q,.378,.56)+ripple*(1-.79*wet)+.05*wet*seg(dist,.28,.57)-(.20-.105*wet)*seg(Math.abs(u),.11,.41);
    const flat=ease(t-.29*q,13.67,15.91);
    const sx=lerp(x,SIGN[0]+dx,free)+.51*sin(PI*free)*q;
    const sy=lerp(y,dy,flat)+sin(free*PI)*(.96+.17*sin(u*5+t*7))+
        .08*ring(t,15.92,2.6,4)*q;
    const sz=lerp(z,sheetZ,free)+sin(ang*2)*(.35*q+.14*sin(5*u))+.14*free*(1-land);
    p.setXYZ(i,sx,sy,sz);
    const c=1-.10*wet-.24*(.5+.5*sin(17*u+q*4))*(1-.7*wet);
    C.setXYZW(i,c,c+.016,c+.035,lit-.40*wet*(1-seg(dist,.35,.43))-.13*wet*(dy<1.84?1-seg(Math.abs(dx),.03,.075):0));
   }
   p.needsUpdate=true;C.needsUpdate=true;grid.computeVertexNormals();
 }};
}
function action(c,t,park){
 const H=runner(c,t,false,park),N=runner(c,t,true,park);
 const close=seg(t,3.15,3.39),toss=seg(t,15.02,15.24),open=seg(t,15.24,15.47);
 const j=[(H.x+N.x)/2+.107+.062*sin(t*6.5),1.01+.083*sin(7.38*t-.51)-.135*seg(t,10.1,11.46)*(1-seg(t,11.95,12.5)),(H.z+N.z)/2];
 const approach=ease(t,-1.71,-.78),join=approach*(1-open);
 const d=unit([.77,.17*sin(7*t),-.72]), normal=[-.1,.96,.33];
 const reach=ease(t,20.16,21.71),snatch=ease(t,22.07,22.28),board=reach*(1-snatch);
 const G=[],tip=[];
 for(const n of [false,true]){
  const P=n?N:H, k=n?.955:1,a=phase(t,n,park),s=n?'R':'L',r=n?-1:1;
  const move=1-finish(t),side=turn([r*(.29+.044*sin(a)),.887+.099*move*sin(a),.143+.25*move*cos(a)],P.yaw);
  const away=plus([P.x,0,P.z+.204*seg(t,18,18.37)],side);
  const atRest=plus([P.x,0,P.z],turn([.074*r,.886,-.226],P.yaw));
  const before=plus(j,[r*-.157,.056*r,.105*r]);
  const start=mix(t<0?before:away,j,join);
  const e=mix(start,atRest,snatch);
  const finger=plus([SIGN[0],1.317,8.692],[-r*(n?.03519702:.00253),n?.004:0,0]);
  const fd=unit([r,.1,-.16]);
  const D=unit(mix(mix(mix(turn([.02*r,-.87,.51],P.yaw),d.map(x=>x*r),join),fd,board),turn([.05*r,-.92,.25],P.yaw),snatch));
  const U=mix(mix([0,.38,-.86],normal.map(x=>x*r),join),[0,-.85,-.4],board);
  const wr=plus(finger,fd,-.165*k);
  const curl=mix(mix(spread,closed,close*(1-(n?toss:open))),[.16,0,.97,1.19,1.26],board);
  palm(P,s,e,D,U,k,curl,[.52-1.56*seg(t,17.93,18.37),-.95,-.28]);
  const m=P['h'+s][0];m.p=mix(m.p,wr,board);
  G.push(e);tip.push(finger);
 }
 // Outside hand winds the pole from the bottom. Release on the first vowel.
 const q=phase(t,false,park),lift=seg(t,9.83,10.36)*(1-seg(t,11.72,11.96));
 const down=seg(t,21.92,22.24),scrawl=seg(t,-.06,.33)*(1-seg(t,2.94,3.3));
 const swing=plus([H.x,.962+.076*cos(q),H.z],turn([-.302,0,.174-.27*cos(q)],H.yaw));
 const cross=plus(j,[-.098+.038*sin(17*t),.107+.018*cos(27*t)-.065*seg(t,2.69,3.04),.17]);
 const right=mix(mix(mix(swing,cross,scrawl),shaft(t),lift),plus([H.x,.882,H.z],turn([-.097,0,-.255],H.yaw)),down);
 const handDir=mix(mix(turn([0,-.65,.83],H.yaw),[.4,-.31,-.8],scrawl),[1-1.68*seg(t,11.05,11.63),-.11-.71*seg(t,11.03,11.61),0],lift);
 palm(H,'R',right,handDir,mix([0,.55,-.83],[0,0,-1],lift),1,
  mix(spread,closed,Math.max(lift,scrawl)));
 const soar=seg(t,4.38,5.96)*(1-seg(t,8.84,9.63));
 const left=plus([N.x,1.013,N.z],turn([.314+.248*soar,.076*sin(6*t)+.246*soar,.045-.173*soar],N.yaw));
 const planeHand=mix(left,plus([N.x,.96,N.z],turn([.17,0,-.23],N.yaw)),down);
 palm(N,'L',planeHand,turn([.74,.14,.54],N.yaw),Y,.955,closed);
 const pop=ease(t,-2.82,-2.07);
 const model=plus(mix([H.x+.135,1.01,H.z-.225],planeHand,pop),Y,.61*sin(PI*pop));
 if(park){
  const find=seg(t,-3.02,-2.82),hands=seg(t,-1.84,-1.69),go=seg(t,-.64,-.48);
  for(const [p,other] of [[H,N],[N,H]])p.eyes=mix(mix(mix([other.x,1.47,other.z],model,find),j,hands),[p.x+3,1.45,p.z],go);
 }
 return {H,N,G,tip,right,planeHand,model,pop,scrawl};
}
function express(c,t){
 // The rear clears the post before the still beat.
 const x=-10.78+1.075*t+.152*Math.max(0,t-10.55)**2,z=4.55;
 const P=body(c,'driver',[x-.657,.676,z+.643],HPI);
 P.sit={k:1,h:.462};P.lean=.14;P.hp=.17;P.hy=-.86*seg(t,4.28,5.45)*(1-seg(t,7.44,8.32));P.face='wide';
 P.eyes=[x+1.34,1.42,z+2.58];
 for(let s of 'LR'){
  const a=s==='L'?-1:1;
  grip(P,s,[x-.153,1.561,z+.643+a*.19],[0,-1,0],X,.945,[.67,-.83,-.3]);
  P['f'+s]=foot([x-.23,.684,z+.655+a*.12],HPI);
 }
 return {P,bus:{...at([x-5.2,0,z]),set:[0,0]}};
}
function propsRun(){
 const nib=new Kit({line:.35,nosolid:true});
 nib.rod([-.04,.105,.018],[.02,-.054,-.033],.0075,'#ed972b').ball(.009,.01,.009,'#27213b',.02,-.054,-.033);
 return {coach:openCoach(),marker:busMark(),cloth:linen(),model:plane(),casework:suitcase({col:'#325376'}),
  link:rope({r:.008,col:'#4a2e24'}),law:card(law6,.644,.13),badge:card([[48,54]],.108,.074),pencil:{root:nib.build()}};
}
export const make=propsRun;
function raceLens(t,H,N,park){
 const x=(H.x+N.x)/2,z=(H.z+N.z)/2;
 const side=(a,b,d,p,q,r,f)=>aim([x+a,b,z+d],[x+p,q,z+r],f);
 if(park)return t< -1.86?side(1.85,1.26,2.91,0,1.27,0,25):side(2.16,1.06,3.54,.12,1.07,0,33);
 if(t<2.25)return side(2.16,1.04,3.06,.03,1.112,0,31);
 if(t<3.8)return side(.887,1.2,1.26,.016,1.018,.018,26);
 if(t<7.8)return side(1.67,1.994,3.94,.07,1.28,-.19,38);
 if(t<9.84)return side(1.23,1.19,3.89,.685,1.237,.055,43);
 if(t<11.4){
   const r=shaft(t);
   return aim(plus(r,[.31,.942,1.023]),plus(r,[0,-.018,0]),18);
 }
 if(t<11.72)return side(.78,2.48,2.813,.041,1.278,.00,33);
 if(t<12.08)return aim([10.97,1.24,10.92],[9.794,1.399,8.42],52);
 if(t<13.31)return aim([15.21,1.24,7.82],[11.61,1.03,7.616],39);
 if(t<14.97)return side(2.32,1.187,2.64,-.38,1.27,.03,32);
 if(t<15.48)return side(.5,1.12,1.48,.041,1.047,.031,26);
 if(t<18.8){
   const a=seg(t,15.53,18.56);
   return aim([x+.28,1.79,14.51],[x-.2,1.02,z],lerp(31,36,a));
 }
 if(t<20.01)return aim([9.07,1.75,11.026],[9.03,2.12,8.55],25);
 if(t<21.08)return aim([9.03,1.48,11.52],[9.03,1.37,8.79],31);
 if(t<22.16)return aim([9.03,1.421,9.817],[9.03,1.319,8.701],16.8);
 return aim([9.03,1.374,11.64],[9.03,1.293,8.838],31.5);
}
// At the curtain the sign is read within a second and the hands are caught within three: 0.31 s and 0.2 s fall out on the two hard cuts there (19.7 and 20.88 of the street), no movement jumps in a picture.
const brisk=t=>t<19.7?t:t<20.57?t+.31:t+.51;
export function scene(c){
 // Place changes normally create a fresh clock. Also accept one continuous preview.
 const park=c.dur<=4.01||c.dur>26&&c.t<4,t=clamp(brisk(c.t-((park||c.dur>26)?4:0)),-4,23.8);
 const {H,N,G,right,planeHand,model,pop,scrawl}=action(c,t,park);
 const camera=raceLens(t,H,N,park),upright={...camera,fov:Math.min(79,camera.fov*(t>=15.48&&t<18.8?2.05:2.13))};
 const D=express(c,t),who=c.base.hero?'hero':'you',people={[who]:H,nina:N};
 if(!park)people.driver=D.P;
 const roll=1-finish(t),kick=sin(phase(t,true,park)),behind=turn([.137,.038*roll+.061*Math.max(0,-kick)*roll+.003,-.72],N.yaw);
 const box=plus([N.x,0,N.z],behind),rot=[-.32*roll,N.yaw,.085*kick*roll];
 const end=plus(box,new T.Vector3(0,.685,0).applyEuler(new T.Euler(...rot)).toArray());
 const things={
  model:{at:model,turn:[.16*sin(t*4),N.yaw+PI*2*pop,.24*sin(6*t)]},
  casework:{at:box,turn:rot},link:tether(N.hL[0].p,end,.065),
  marker:{...at(SIGN),show:!park,set:bend(t)},
  cloth:{...at(zero),set:t,show:!park},
  coach:{...D.bus,show:!park},badge:{...at(plus(H.hL[0].p,[0,.025,.039])),show:t>=3.14},
  pencil:{...at(right),show:t>=0&&t<3.22},
  law:insert(c.upright?upright:camera,!!c.upright,t>=2.29&&t<3.24,.644,.13)
 };
 if(!park)things.bus={...at([10.9,0,4.4],PI),show:false};
 return {people,things,camera,upright,key:[.5,.84,.59]};
}
