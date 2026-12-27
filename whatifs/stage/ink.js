// INK: flat two-tone material + ink outline (inverted hull, width in screen pixels).
// One shadow map (the key light); moon window and fridge light are worked out in the shader.
import * as THREE from 'three';
THREE.ColorManagement.enabled = false;

const C = h => new THREE.Color(h);
const V4 = () => Array.from({ length: 5 }, () => new THREE.Vector4());
export const U = { // shared by every material: change once a frame
  uKeyDir: { value: new THREE.Vector3(-0.35, 0.8, 0.55).normalize() },
  uKeyFig: { value: C('#fff6e6') }, uShFig: { value: C('#b3a6c4') },   // figures: lit / shade tint
  uKeyRoom: { value: C('#ffffff') }, uShRoom: { value: C('#7d86b8') }, // room: lit / shade tint
  uMoonOn: { value: 1 }, uMoonDir: { value: new THREE.Vector3(0.18, 0.72, -0.62).normalize() },
  uMoonCol: { value: C('#9fe6ff') }, uWin: { value: new THREE.Vector4(-0.95, 1.2, 0.75, 2.3) }, // window rect at z=0
  uFrOn: { value: 0 }, uFrAng: { value: 0 }, uFrCol: { value: C('#ffeab2') },
  uLamp: { value: new THREE.Vector4(0.2, 2.1, 1.0, 1.6) }, uLampCol: { value: C('#ffb84d') }, uLampOn: { value: 1 },
  uRim: { value: C('#8fe3ff') }, uRimDir: { value: new THREE.Vector3(0.8, 0.35, -0.5).normalize() }, uRimOn: { value: 1 },
  uRes: { value: new THREE.Vector2(1920, 1080) }, uInk: { value: C('#170f1c') },
  uPx: { value: 5 }, uPxRoom: { value: 2.6 }, uVig: { value: 0.28 },
  uSat: { value: 1.6 },      // how strong the colours of the ROOMS stand (1 = as they are typed); figures keep theirs
  uLead: { value: 0 },       // LEADS: how much everything that does not keep its colour steps back this shot (0, or 1 fully, 0.5 by day); set where a shot begins
  uLeadOn: { value: 0 },     // the LIGHT_LEADS_ON switch as the paper handed it; 0 unless a film's paper turns it on, so the place checks draw places as they are
  uHairC: { value: new THREE.Vector3(0, 0.2, 0) }, // the middle of the head in a hair mesh's own metres: hair shades by the direction from there to the point
  // POOLS of light (law.js pools): at most five hard-edged shapes of light or shade that a place's light state lays on its room. uPN = how many are on
  uPN: { value: 0 }, uPA: { value: V4() }, uPB: { value: V4() }, uPC: { value: V4() }, uPD: { value: V4() }, uPE: { value: V4() },
  uOnlyGlow: { value: 0 }, uMirrorOn: { value: 0 }, uMirrorMap: { value: null }, uMirrorMat: { value: new THREE.Matrix4() }, uGrade: { value: new THREE.Vector4(1, 0, 0, 0) },
  uVeilOn: { value: 0 }, uVeilCol: { value: C('#9db8cc') }, uVeilFar: { value: 0 },   // EFFECTS depth veil (effects.js): far room things under the sky's colour, people and ink hulls never
  uPlain: { value: 0 },       // the plain grey drawing (proof.py): 1 = flat grey from the colour alone, no ink line, no light, no grade; the paid road never sets it, so a finished picture is unchanged
};

const VS = /* glsl */`
#include <common>
#include <shadowmap_pars_vertex>
varying vec3 vN; varying vec3 vW; varying vec3 vL; varying vec2 vUv2; varying vec3 vV; varying vec3 vO; varying vec3 vHD;
uniform vec3 uHairC;
void main(){ vO=normal;
  vec3 objectNormal = normal; vec3 transformedNormal = normalMatrix * objectNormal;
  vec4 worldPosition = modelMatrix * vec4(position,1.0);
  vec4 mvPosition = viewMatrix * worldPosition;
  vN = normalize(transformedNormal); vW = worldPosition.xyz; vL = position; vUv2 = uv; vV = -mvPosition.xyz; vHD = normalMatrix * (position - uHairC);
  gl_Position = projectionMatrix * mvPosition;
  #include <shadowmap_vertex>
}`;
const FS = /* glsl */`
#include <common>
#include <packing>
#include <lights_pars_begin>
#include <shadowmap_pars_fragment>
#include <shadowmask_pars_fragment>
uniform vec3 uColor,uShade; uniform float uHasShade,uFig,uFlat,uGlow,uStripe,uTh,uRimK,uRibX,uKeep,uHair; uniform vec3 uStripeCol;
uniform sampler2D uMap; uniform float uMapMode; uniform vec4 uMapBox; uniform vec2 uTile;
uniform vec3 uKeyDir,uKeyFig,uShFig,uKeyRoom,uShRoom,uMoonDir,uMoonCol,uFrCol,uLampCol,uRim,uRimDir,uHairC;
uniform float uMoonOn,uFrOn,uFrAng,uLampOn,uRimOn,uVig,uSat,uLead,uLeadOn; uniform vec4 uWin,uLamp; uniform vec2 uRes;
uniform float uOnlyGlow,uMirrorOn,uMirrorK,uPlain; uniform sampler2D uMirrorMap; uniform mat4 uMirrorMat; uniform vec4 uGrade;
uniform vec3 uVeilCol; uniform float uVeilOn,uVeilFar;
varying vec3 vN; varying vec3 vW; varying vec3 vL; varying vec2 vUv2; varying vec3 vV; varying vec3 vO; varying vec3 vHD;
uniform float uSkin; uniform float uB[8]; uniform vec4 uSk; uniform vec3 uTone1,uTone2;
float st(float a,float x){ float w=fwidth(x)*0.8+1e-4; return smoothstep(a-w,a+w,x); }
uniform vec4 uPA[5],uPB[5],uPC[5],uPD[5],uPE[5];
// a cone from a lamp; a shaft of parallel light through a window (with its cross bars); a shape on the ground that widens from its source
float coneAt(vec4 a,vec4 b){ vec3 q=vW-a.xyz; return smoothstep(b.w-0.006,b.w+0.006,dot(q,b.xyz)/max(length(q),1e-4)); }
float shaftAt(vec4 a,vec4 b,vec4 u,vec4 v){ vec3 q=vW-a.xyz, n=cross(u.xyz,v.xyz); float t=dot(q,n)/dot(b.xyz,n); vec3 r=q-b.xyz*t; vec2 s=abs(vec2(dot(r,u.xyz)/b.w,dot(r,v.xyz)/u.w));
  return step(0.0,t)*(1.0-smoothstep(0.985,1.015,s.x))*(1.0-smoothstep(0.985,1.015,s.y))*(v.w>0.0?step(v.w,s.x)*step(v.w,s.y):1.0); }
float groundAt(vec4 a,vec4 b,vec4 u,vec4 v){ vec3 q=vW-a.xyz; float k=dot(q,b.xyz)/b.w; return step(0.0,k)*step(k,1.0)*step(vW.y,a.y+0.07)*(1.0-smoothstep(0.97,1.03,abs(q.z*b.x-q.x*b.z)/mix(u.w,v.w,clamp(k,0.0,1.0)))); }
void main(){
  vec3 N = normalize(vN); if(!gl_FrontFacing) N=-N;
  vec3 V = normalize(vV);
  vec3 kd = normalize((viewMatrix*vec4(uKeyDir,0.0)).xyz);
  vec3 base=uColor; vec3 shc = uHasShade>0.5 ? uShade : uColor;
  float a=1.0;
  if(uMapMode>1.5){ // flat drawing laid on the front of the head
    vec2 q=(vL.xy-uMapBox.xy)/uMapBox.zw; if(vL.z>0.0 && q.x>0.0&&q.x<1.0&&q.y>0.0&&q.y<1.0){ vec3 t=texture2D(uMap,q).rgb; base=t; shc=t*uShade/max(uColor,vec3(0.01));} }
  else if(uMapMode>0.5){ vec4 t=texture2D(uMap,uMapMode>1.2 && !gl_FrontFacing ? vec2(0.5,0.985) : vUv2*uTile);      // 1.4 = paper: its back is blank, never the writing the wrong way round
    base*=t.rgb; shc*=t.rgb; a=t.a; }
  if(uStripe>0.0){ float s=abs(fract(vUv2.y*uStripe)-0.5)*2.0; float k=smoothstep(0.72,0.84,s); base=mix(base,uStripeCol,k); shc=mix(shc,uStripeCol,k); }
  if(uRibX>0.0){ float s=abs(fract(vUv2.x*uRibX)-0.5)*2.0, w=fwidth(vUv2.x*uRibX)*2.0; float k=smoothstep(0.80-w,0.80+w,s)*0.75; base=mix(base,uStripeCol,k); shc=mix(shc,uStripeCol,k); }
  float sh = getShadowMask();
  vec3 NL = N; if(uHair>0.5 && uLeadOn>0.5){ NL = normalize(mix(N,normalize(vHD),0.8)); }   // hair: the light step uses one smooth direction from the head's middle, so it runs as one long curve
  float lit = mix(st(uTh,dot(NL,kd))*st(0.5,sh),1.0,uFlat);
  vec3 lc = mix(uKeyRoom,uKeyFig,uFig), sc = mix(uShRoom,uShFig,uFig);
  vec3 cl = base*lc, cs = shc*sc;
  vec3 c = mix(cs,cl,lit);
  if(uPlain>0.5) c = vec3(0.30+0.60*clamp(dot(base,vec3(0.299,0.587,0.114)),0.0,1.0));   // plain grey: the colour's own worth as grey, flat, before any light pool, lamp, moon or rim is laid on it
  if(uSkin>0.5 && uPlain<0.5){ // THE SECOND SKIN TONE: a shape that belongs to the head, one hard edge, no eye ever inside it. uSk = shadow side, how far seen from the side, lower edge of the hair's shadow, side seen
    float q=clamp((vL.y+0.02)/0.06,0.0,6.999), f=fract(q); int i=int(q); float p0=uB[max(i-1,0)],p1=uB[i],p2=uB[min(i+1,7)],p3=uB[min(i+2,7)];
    float b=0.5*(2.0*p1+(p2-p0)*f+(2.0*p0-5.0*p1+4.0*p2-p3)*f*f+(3.0*p1-p0-3.0*p2+p3)*f*f*f);
    float x=vL.x*uSk.x, m=st(b,x+max(0.02-vL.z,0.0)*1.5);
    float zb=0.055-0.34*vL.y+0.9*pow(max(0.09-vL.y,0.0),1.0)*0.5; m=max(m,st(0.03,vL.x*uSk.w)*st(vL.z,zb-(1.0-uSk.y)*0.22)*step(0.01,uSk.y));
    m=max(m,st(0.50,-normalize(vO).y)); float hc=(1.0-st(0.5,sh))*st(uSk.z-0.16*vL.x*vL.x*8.0,vL.y);
    c=cl*mix(mix(vec3(1.0),uTone1,m),uTone2,hc); }
#ifdef POOL0
  // pools of light, only as many as the place's light state lays (wearPools): a place without them pays nothing
  vec3 shp=shc*mix(uShRoom,vec3(1.0),0.55); float on=(1.0-0.8*uFig)*step(uGlow,0.5);
#endif
#ifdef POOL0
  c=mix(c,mix(shp,base,lit)*uPE[0].rgb,POOL0*uPE[0].a*on*(1.0-uPlain));
#endif
#ifdef POOL1
  c=mix(c,mix(shp,base,lit)*uPE[1].rgb,POOL1*uPE[1].a*on*(1.0-uPlain));
#endif
#ifdef POOL2
  c=mix(c,mix(shp,base,lit)*uPE[2].rgb,POOL2*uPE[2].a*on*(1.0-uPlain));
#endif
#ifdef POOL3
  c=mix(c,mix(shp,base,lit)*uPE[3].rgb,POOL3*uPE[3].a*on*(1.0-uPlain));
#endif
#ifdef POOL4
  c=mix(c,mix(shp,base,lit)*uPE[4].rgb,POOL4*uPE[4].a*on*(1.0-uPlain));
#endif
  // warm lamp: three flat pools on the room, figures only get a lift
  if(uLampOn>0.0 && uPlain<0.5){ float d=distance(vW*vec3(1.0,0.8,1.0),uLamp.xyz*vec3(1.0,0.8,1.0))/uLamp.w;
    float p=1.0-smoothstep(0.25,1.15,d); p*=1.0-uGlow;
    c=mix(c,(base*0.75+0.25*base.brg*0.0+0.12)*uLampCol*1.25,p*uLampOn*mix(0.55,0.12,uFig)*(0.45+0.55*lit)); }
  // moon through the window panes: trace back along the moon to the wall plane z=0
  if(uMoonOn>0.0 && uPlain<0.5 && vW.z>0.02){ float k=vW.z/(-uMoonDir.z); vec2 w=vW.xy+uMoonDir.xy*k; vec2 g=(w-uWin.xy)/(uWin.zw-uWin.xy);
    float in1=step(0.0,g.x)*step(g.x,1.0)*step(0.0,g.y)*step(g.y,1.0);
    vec2 b=abs(fract(g*vec2(2.0,2.0))-0.5); float bar=step(b.x,0.46)*step(b.y,0.455);
    float nd=st(0.05,dot(N,normalize((viewMatrix*vec4(uMoonDir,0.0)).xyz)));
    c=mix(c,base*uMoonCol*1.25+0.06,in1*bar*nd*uMoonOn*mix(0.75,0.55,uFig)); }
  // fridge light: a wedge that opens with the door (hinge right at x=2.9, mouth at z=0.8)
  if(uPlain<0.5 && uFrOn>0.0 && vW.z<0.8 && vW.x>2.0 && vW.x<2.9 && vW.y<1.92){ float nd=st(-0.05,dot(N,normalize((viewMatrix*vec4(vec3(2.40,1.75,0.72)-vW,0.0)).xyz))); c=mix(c,base*uFrCol*1.12+vec3(0.05,0.04,0.0),(0.25+0.65*nd*(0.4+0.6*st(0.5,sh)))*uFrOn); }
  else if(uPlain<0.5 && uFrOn>0.0 && vW.z>0.8){ vec2 s=vec2(2.4,0.30); float an=atan(vW.x-s.x,vW.z-s.y); float aL=atan(1.98-s.x,0.5);
    vec2 dt=vec2(2.9-0.92*cos(uFrAng),0.8+0.92*sin(uFrAng)); float aR=min(atan(dt.x-s.x,dt.y-s.y),atan(2.9-s.x,0.5));
    float w=smoothstep(aL-0.01,aL+0.01,an)*(1.0-smoothstep(aR-0.012,aR+0.012,an));
    vec3 toL=normalize((viewMatrix*vec4(vec3(2.45,1.35,0.5)-vW,0.0)).xyz); float nd=st(0.02,dot(N,toL));
    float d=distance(vW,vec3(2.45,1.0,0.5)); float f=1.0-0.35*st(1.7,d)-0.35*st(2.5,d);
    vec3 fc=mix(uFrCol,vec3(1.0,0.97,0.90),0.75*smoothstep(0.62,0.80,min(base.r,min(base.g,base.b)))); c=mix(c,min(base*fc*1.18+vec3(0.04,0.03,0.0),vec3(1.0,0.985,0.94)),w*nd*f*uFrOn*0.85); }
  if(uPlain<0.5 && uRimK>0.5 && uRimOn>0.0 && !(uSkin>0.5 && (vL.y<0.02 || vO.y<-0.35))){ float r=st(0.80,1.0-max(dot(N,V),0.0))*st(0.25,dot(N,normalize((viewMatrix*vec4(uRimDir,0.0)).xyz))); c=mix(c,base*0.35+uRim*0.62,r*0.75*uRimOn); }
  c=mix(c,uColor*1.0,uGlow);
  if(uPlain<0.5 && uMirrorK>0.0 && uMirrorOn>0.5){ vec4 mp=uMirrorMat*vec4(vW,1.0); vec2 mu=mp.xy/max(mp.w,1e-4); if(mu.x>0.0 && mu.x<1.0 && mu.y>0.0 && mu.y<1.0){ vec2 rp=vec2(sin(vW.z*23.0+vW.x*19.0)+0.5*sin(vW.x*31.0-vW.z*13.0+1.7),cos(vW.x*29.0-vW.z*17.0)+0.5*cos(vW.z*37.0+vW.x*11.0+0.6))*0.0012; vec2 bl=vec2(0.0018,0.0012); vec3 rf=texture2D(uMirrorMap,mu+rp).rgb*0.4; rf+=texture2D(uMirrorMap,mu+rp+bl).rgb*0.15+texture2D(uMirrorMap,mu+rp-bl).rgb*0.15+texture2D(uMirrorMap,mu+rp+vec2(-bl.x,bl.y)).rgb*0.15+texture2D(uMirrorMap,mu+rp+vec2(bl.x,-bl.y)).rgb*0.15;
    float fr=pow(clamp(1.0-abs(dot(N,V)),0.0,1.0),1.5); float mk=min(uMirrorK,0.4)*0.5*(0.25+0.75*fr);   // laid ON the lit floor: at most a fifth, less towards the camera
    float lum=dot(c,vec3(0.299,0.587,0.114)); float warm=smoothstep(0.5,0.68,lum)*smoothstep(0.32,0.62,c.r-c.b); mk*=1.0-0.8*warm;   // a bright warm pool keeps its warmth
    vec3 refl=vec3(1.0)-(vec3(1.0)-c)*(vec3(1.0)-clamp(rf,0.0,1.0)); c=mix(c,refl,mk); } }
  if(uFig<0.5){ float y=dot(c,vec3(0.299,0.587,0.114)); c=clamp(y+(c-y)*uSat,0.0,1.0); }
  vec2 v=gl_FragCoord.xy/uRes-0.5; c*=1.0-uVig*smoothstep(0.25,0.75,dot(v,v)*1.9)*(1.0-0.5*uFig)*(1.0-uPlain);
  if(uGrade.w>0.5 && uPlain<0.5){ float l=dot(c,vec3(0.299,0.587,0.114)); c=(c-0.5)*uGrade.x+0.5; c+=vec3(-0.008,0.002,0.016)*(uGrade.y*(1.0-smoothstep(0.12,0.62,l))); c+=vec3(0.014,0.006,-0.008)*(uGrade.z*smoothstep(0.58,0.92,l)); c=clamp(c,0.0,1.0); }
  if(uVeilOn>0.5 && uPlain<0.5 && uFig<0.5 && uOnlyGlow<0.5 && uVeilFar>6.0){ float vd=length(vW-cameraPosition); c=mix(c,uVeilCol,0.22*clamp((vd-6.0)/(uVeilFar-6.0),0.0,1.0)); }   // EFFECTS veil: 0 at 6 m to at most 22 % at the far wall, by the material's own colour; figures and the glow pass are untouched, and the ink hull (another shader) never veils
  c*=1.0-0.15*(1.0-uKeep)*uLead;   // LEADS: what is not the one looked at stands at 0.85 of its brightness, its colour kept (asked blind on five scenes, 27 Dec 2026: the person is found first, 5 of 5); the ink hull is another material and is untouched
  c*=mix(1.0,step(0.5,uGlow)*(1.0-step(0.93,uGlow)*step(uGlow,0.97)),uOnlyGlow);   // 0.95 = lit from inside, no lamp: a room seen through a door throws no halo on what stands in it
  gl_FragColor=vec4(c,a);
}`;
const OVS = /* glsl */`
uniform vec2 uRes; uniform float uPxM,uPx,uPxRoom,uFig,uBias; attribute vec3 onormal;
uniform float uPlain;
void main(){ vec3 n=normalize(normalMatrix*onormal); vec4 p=projectionMatrix*modelViewMatrix*vec4(position,1.0);
  vec2 d=(projectionMatrix*vec4(n,0.0)).xy; d.x*=uRes.x/uRes.y; float l=length(d); d= l>1e-5? d/l : vec2(0.0);
  float w=mix(uPxRoom,uPx,uFig)*uPxM*(uRes.y/1080.0)*(1.0-uPlain); p.xy+=d*vec2(uRes.y/uRes.x,1.0)*w*2.0/uRes.y*p.w; vec4 q=projectionMatrix*(modelViewMatrix*vec4(position,1.0)+vec4(0.0,0.0,-uBias,0.0)); p.z=q.z/q.w*p.w; gl_Position=p; }`;
const OFS = `uniform vec3 uInkM; uniform float uVig,uOnlyGlow; uniform vec2 uRes; void main(){ gl_FragColor=vec4(uInkM*(1.0-step(0.5,uOnlyGlow)),1.0); }`;

// SKIN: every skin colour gets its three darker tones by the same ratios: main shadow, narrow contact shadow, inner ear. On the screen: base x ratio
export const RATIO = { main: [0.850, 0.748, 0.870], contact: [0.635, 0.545, 0.701], ear: [0.811, 0.671, 0.805] };
export const tone = (skin, n) => { const c = C(skin), r = RATIO[n], k = U.uKeyFig.value, s = U.uShFig.value; return new THREE.Color(c.r * r[0] * k.r / s.r, c.g * r[1] * k.g / s.g, c.b * r[2] * k.b / s.b); }; // as the shade of a figure's material
export const toneLit = (skin, n) => { const c = C(skin), r = RATIO[n]; return '#' + new THREE.Color(c.r * r[0], c.g * r[1], c.b * r[2]).getHexString(THREE.LinearSRGBColorSpace); };
let blank = null;
// (userData.far: a painted distance outside a window takes no lamp's shape) the shader of a material carries only the pools that are on, each written out for its kind (a loop over five cost half as much time again)
export function wearPools(root) {
  const d = {}; for (let i = 0; i < U.uPN.value; i++) { const k = U.uPA.value[i].w, a = `uPA[${i}],uPB[${i}]`; d['POOL' + i] = k < 0.5 ? `coneAt(${a})` : `${k < 1.5 ? 'shaftAt' : 'groundAt'}(${a},uPC[${i}],uPD[${i}])`; }
  const key = JSON.stringify(d);
  root.traverse(o => { for (const m of [].concat(o.material || [])) { if (m.userData.far || !m.fragmentShader?.includes('POOL0') || (m.userData.pools || '{}') === key) continue; const n = { ...m.defines }; for (let i = 0; i < 5; i++) delete n['POOL' + i]; m.defines = Object.assign(n, d); m.userData.pools = key; m.needsUpdate = true; } });
}
// PAPER HAS A BLANK BACK (27 Dec 2026), for a plain material with a map: from behind it shows the colour at its upper edge
export const paperBack = m => { m.onBeforeCompile = sh => { sh.fragmentShader = sh.fragmentShader.replace('#include <map_fragment>', '#ifdef USE_MAP\n diffuseColor *= texture2D(map, gl_FrontFacing ? vMapUv : vec2(0.5, 0.985));\n#endif'); }; return m; };
export function mat(color, o = {}) {
  if (!blank) { blank = new THREE.DataTexture(new Uint8Array([255, 255, 255, 255]), 1, 1); blank.needsUpdate = true; }
  const lights = THREE.UniformsUtils.clone(THREE.UniformsLib.lights);
  const m = new THREE.ShaderMaterial({
    vertexShader: VS, fragmentShader: FS, lights: true, transparent: !!o.transparent, side: o.side ?? THREE.FrontSide,
    uniforms: { ...lights, ...U,
      uColor: { value: C(color) }, uShade: { value: C(o.shade || color) }, uHasShade: { value: o.shade ? 1 : 0 },
      uFig: { value: o.fig ? 1 : 0 }, uFlat: { value: o.flat ? 1 : 0 }, uGlow: { value: o.glow || 0 }, uMirrorK: { value: 0 }, uTh: { value: o.th ?? 0.08 }, uRimK: { value: o.rim ?? (o.fig ? 1 : 0) },
      uKeep: { value: o.keep !== undefined ? (o.keep ? 1 : 0) : (o.fig ? 1 : 0) }, uHair: { value: o.hair ? 1 : 0 },
      uMap: { value: o.map || blank }, uMapMode: { value: o.map ? (o.box ? 2 : o.paper ? 1.4 : 1) : 0 }, uMapBox: { value: o.box || new THREE.Vector4() },
      uSkin: { value: o.tones ? 1 : 0 }, uB: { value: o.tones ? Array(8).fill(1) : Array(8).fill(1) }, uSk: { value: new THREE.Vector4(1, 0, 1, 1) }, uTone1: { value: o.tones ? C(o.tones[0]) : C('#fff') }, uTone2: { value: o.tones ? C(o.tones[1]) : C('#fff') },
      uTile: { value: o.tile || new THREE.Vector2(1, 1) }, uStripe: { value: o.stripe || 0 }, uRibX: { value: o.ribx || 0 }, uStripeCol: { value: C(o.stripeCol || '#222') } },
  });
  m.userData.o = o; return m;
}
export function inkMat(o = {}) {
  return new THREE.ShaderMaterial({ vertexShader: OVS, fragmentShader: OFS, side: THREE.BackSide,
    uniforms: { ...U, uPxM: { value: o.px ?? 1 }, uFig: { value: o.fig ? 1 : 0 }, uBias: { value: o.bias ?? 0.002 }, uInkM: { value: C(o.ink || (o.fig ? '#170f1c' : '#14203a')) } } });
}
// mesh + its ink hull in one object
export function inked(geo, material, o = {}) {
  const g = new THREE.Group(), fig = material.userData.o.fig;
  if (!geo.getAttribute('onormal')) geo.setAttribute('onormal', o.smooth ? smoothNormals(geo) : geo.getAttribute('normal'));
  const m = new THREE.Mesh(geo, material); m.castShadow = o.cast ?? true; m.receiveShadow = o.receive ?? true; m.frustumCulled = false; g.add(m); g.main = m;
  if (o.line !== 0) { const h = new THREE.Mesh(geo, inkMat({ px: o.line ?? 1, fig, bias: o.bias, ink: o.ink })); h.frustumCulled = false; g.add(h); g.hull = h; }
  return g;
}
function smoothNormals(geo) {
  const p = geo.getAttribute('position'), n = geo.getAttribute('normal'), map = new Map(), out = new Float32Array(p.count * 3);
  const key = i => [p.getX(i), p.getY(i), p.getZ(i)].map(v => Math.round(v * 1e4)).join();
  for (let i = 0; i < p.count; i++) { const k = key(i), a = map.get(k) || [0, 0, 0]; a[0] += n.getX(i); a[1] += n.getY(i); a[2] += n.getZ(i); map.set(k, a); }
  for (let i = 0; i < p.count; i++) { const a = map.get(key(i)), l = Math.hypot(...a) || 1; out.set(a.map(v => v / l), i * 3); }
  return new THREE.BufferAttribute(out, 3);
}
