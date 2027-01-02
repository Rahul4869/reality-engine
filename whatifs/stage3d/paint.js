// PAINT: the textures (all calculated), the painted light, the ink line, the shadow, and what the lens does (motion blur, depth blur, grade).
import * as THREE from 'three';
import { rng, clamp } from './sdf.js';
THREE.ColorManagement.enabled = false;
export const hex = h => { const n = parseInt(h.slice(1), 16); return [(n >> 16) / 255, ((n >> 8) & 255) / 255, (n & 255) / 255]; };
const V3 = h => new THREE.Vector3(...hex(h));
// ---------- textures
const tex = (data, n, mip = true) => { const t = new THREE.DataTexture(data, n, n, THREE.RGBAFormat); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = mip ? THREE.LinearMipmapLinearFilter : THREE.LinearFilter; t.generateMipmaps = mip; t.anisotropy = 4; t.needsUpdate = true; return t; };
const noiseTile = (n, cells, seed) => { const r = rng(seed), L = Array.from({ length: cells * cells }, r), out = new Float32Array(n * n), s = k => k * k * (3 - 2 * k); for (let y = 0; y < n; y++) { const fy = y / n * cells, j = fy | 0, v = s(fy - j), j1 = (j + 1) % cells; for (let x = 0; x < n; x++) { const fx = x / n * cells, i = fx | 0, u = s(fx - i), i1 = (i + 1) % cells; out[y * n + x] = (L[j * cells + i] * (1 - u) + L[j * cells + i1] * u) * (1 - v) + (L[j1 * cells + i] * (1 - u) + L[j1 * cells + i1] * u) * v; } } return out; };
const fbm = (n, c, seed, oct = 5) => { const o = new Float32Array(n * n); let a = 0.5, t = 0; for (let k = 0; k < oct; k++) { const q = noiseTile(n, c << k, seed + k * 17); for (let i = 0; i < o.length; i++) o[i] += q[i] * a; t += a; a *= 0.55; } for (let i = 0; i < o.length; i++) o[i] /= t; return o; };
export function paintTex() { // R brush strokes, G thin dry strokes, B soft blotches, A fine grain
  const n = 512, cv = document.createElement('canvas'); cv.width = cv.height = n; const g = cv.getContext('2d', { willReadFrequently: true }), r = rng(7), D = new Uint8Array(n * n * 4);
  const strokes = (cnt, l0, l1, w0, w1, al, dir) => { g.globalAlpha = 1; g.fillStyle = '#808080'; g.fillRect(0, 0, n, n); g.lineCap = 'round'; for (let i = 0; i < cnt; i++) { const x = r() * n, y = r() * n, a = dir + (r() - 0.5) * 0.9, l = l0 + r() * (l1 - l0), c = Math.round(40 + r() * 175); g.strokeStyle = `rgb(${c},${c},${c})`; g.globalAlpha = al * (0.5 + r() * 0.5); g.lineWidth = w0 + r() * (w1 - w0); for (const ox of [-n, 0, n]) for (const oy of [-n, 0, n]) { if (x + ox < -l1 || x + ox > n + l1 || y + oy < -l1 || y + oy > n + l1) continue; g.beginPath(); g.moveTo(x + ox, y + oy); g.quadraticCurveTo(x + ox + Math.cos(a) * l * 0.5 + 6, y + oy + Math.sin(a) * l * 0.5, x + ox + Math.cos(a) * l, y + oy + Math.sin(a) * l); g.stroke(); } } return g.getImageData(0, 0, n, n).data; };
  const A = strokes(2600, 30, 120, 6, 20, 0.5, 0.9), B = strokes(5200, 14, 60, 1, 3, 0.7, 0.9), C = fbm(n, 4, 3, 4), G = fbm(n, 64, 9, 2); for (let i = 0; i < n * n; i++) { D[i * 4] = A[i * 4]; D[i * 4 + 1] = B[i * 4]; D[i * 4 + 2] = clamp((C[i] - 0.5) * 2 + 0.5) * 255; D[i * 4 + 3] = G[i] * 255; } return tex(D, n); }
export function groundTex() { // R drifts, G cracks, B streaks of wind, A fine
  const n = 1024, D = new Uint8Array(n * n * 4), a = fbm(n, 5, 21, 6), b = fbm(n, 24, 33, 3), c = fbm(n, 90, 41, 2), cells = 9, r = rng(5), px = Array.from({ length: cells * cells }, () => [r(), r()]), w1 = fbm(n, 8, 55, 3), w2 = fbm(n, 8, 66, 3);
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { const i = y * n + x, fx = ((x / n + (w1[i] - 0.5) * 0.07) * cells + cells) % cells, fy = ((y / n + (w2[i] - 0.5) * 0.07) * cells + cells) % cells, cx = fx | 0, cy = fy | 0; let d1 = 9, d2 = 9; for (let q = -1; q <= 1; q++) for (let p = -1; p <= 1; p++) { const o = px[((cy + q + cells) % cells) * cells + (cx + p + cells) % cells], dx = cx + p + o[0] - fx, dy = cy + q + o[1] - fy, d = Math.sqrt(dx * dx + dy * dy); if (d < d1) { d2 = d1; d1 = d; } else if (d < d2) d2 = d; }
    D[i * 4] = clamp((a[i] - 0.5) * 2.2 + 0.5) * 255; D[i * 4 + 1] = clamp(1 - (d2 - d1) / (0.012 + 0.02 * b[i])) * 255 * (b[i] > 0.42 ? 1 : 0.25); D[i * 4 + 2] = b[i] * 255; D[i * 4 + 3] = c[i] * 255; } return tex(D, n); }
export function wallTex() { // R brick joints, G brick tone, B stone joints, A stone tone; the tile is 2.56 m of brick, 4.8 m of stone
  const n = 1024, D = new Uint8Array(n * n * 4), w1 = fbm(n, 16, 71, 4), w2 = fbm(n, 16, 72, 4), g = fbm(n, 40, 73, 3); const lay = (bw, bh, jo, seed) => { const r = rng(seed), rows = n / bh, L = Array.from({ length: rows }, () => Array.from({ length: n / bw + 1 }, r)); return (x, y, i) => { const X = x + (w1[i] - 0.5) * 9, Y = ((y + (w2[i] - 0.5) * 9) % n + n) % n, j = Math.floor(Y / bh), s = ((X + (j % 2) * bw / 2) % n + n) % n, k = Math.floor(s / bw), dx = Math.min(s - k * bw, bw - (s - k * bw)), dy = Math.min(Y - j * bh, bh - (Y - j * bh)); return [clamp((jo + 1.5 - Math.min(dx, dy)) / 2), L[j][k]]; }; };
  const B = lay(128, 64, 2.5, 3), S = lay(256, 128, 2, 4); for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { const i = y * n + x, p = B(x, y, i), q = S(x, y, i); D[i * 4] = p[0] * 255; D[i * 4 + 1] = clamp(p[1] * 0.7 + g[i] * 0.3) * 255; D[i * 4 + 2] = q[0] * 255; D[i * 4 + 3] = clamp(q[1] * 0.55 + g[i] * 0.45) * 255; } return tex(D, n); }
// ---------- what all materials share
export const U = { uKey: { value: new THREE.Vector3(0.52, 0.45, 0.72).normalize() }, uKeyC: { value: V3('#ffe7c6') }, uShC: { value: V3('#56688c') }, uSkyC: { value: V3('#a9bccd') }, uHor: { value: V3('#c9d2d6') }, uZen: { value: V3('#5d7896') }, uBnc: { value: V3('#8fa4c0') }, uRim: { value: V3('#dfeaf5') }, uRimD: { value: new THREE.Vector3(-0.6, 0.25, -0.75).normalize() }, uRimK: { value: 0.55 },
  uFog: { value: 0.0085 }, uVP: { value: new THREE.Matrix4() }, uVP0: { value: new THREE.Matrix4() }, uEye: { value: new THREE.Vector3() }, uRes: { value: new THREE.Vector2(1280, 720) }, uShM: { value: new THREE.Matrix4() }, tSh: { value: null }, uShT: { value: 1 / 2048 }, uShOn: { value: 1 }, tP: { value: null }, tG: { value: null }, tW: { value: null }, uInk: { value: 2.4 }, uFoc: { value: 1 }, uShut: { value: 0.5 }, uTime: { value: 0 }, uFl: { value: new THREE.Vector4(0, 0, 0, 0) }, uL: { value: Array.from({ length: 6 }, () => new THREE.Vector4(0, 0, 0, 0)) }, uLC: { value: Array.from({ length: 6 }, () => new THREE.Vector3(0, 0, 0)) }, uFlC: { value: V3('#ffb45a') }, uPool: { value: new THREE.Vector4(0, 0, 0, 0) } };
export const faceU = () => ({ uF0: { value: new THREE.Vector4(1, 1, 0, 0) }, uF1: { value: new THREE.Vector4(0, 0, 0, 0) }, uF2: { value: new THREE.Vector4(1, 0, 0, 0) }, uStub: { value: 0.5 }, uBrowC: { value: V3('#1c1715') }, uEyeC: { value: V3('#4a5a5c') }, uAge: { value: 0 }, uBlood: { value: new THREE.Vector4(0, 0, 0, 0) }, uBlood2: { value: new THREE.Vector4(0, 0, 0, 0) },
  uGarb: { value: 0 }, uF3: { value: new THREE.Vector4(1, 1, 0, 0) }, uF4: { value: new THREE.Vector4(0, 0, 0, 0) }, uF5: { value: new THREE.Vector4(0, 0, 0, 0) }, uF6: { value: new THREE.Vector4(0, 1, 0, 0) }, uLipC: { value: new THREE.Vector4(0, 0, 0, 0) }, uTop: { value: new THREE.Vector4(0, 0, 1, 0.3) }, uTopC: { value: new THREE.Vector3(1, 1, 1) }, uLow: { value: new THREE.Vector4(0, 0, 1, 0.3) }, uLowC: { value: new THREE.Vector3(1, 1, 1) }, uSh: { value: new THREE.Vector4(0.19, 0.53, 1, 0) }, uArm: { value: new THREE.Vector4(0, 0, 0, 0) } });
// uF3 eye size, lips, lashes, lines beside the mouth | uF4 inner brow up, lower lid up, nose wrinkled, lips pressed | uF5 mouth round, one-sided, tears, face in the dark of a hood | uF6 soft shadow on the face, brow width, teeth, rosy
// uTop / uLow: kind of garment, pattern, its size, wear | uSh shoulder, sleeve end, hem, number | uArm: left and right upper arm: raised 0..1, forward -1..1
const HEADY = '1.615';
const VERT = /* glsl */`
precision highp float; precision highp int;
#ifdef SKIN
uniform highp sampler2D uBones; in vec4 aSi; in vec4 aSw;
mat4 bone(float i,int r){ int x=int(i+.5)*4; return mat4(texelFetch(uBones,ivec2(x,r),0),texelFetch(uBones,ivec2(x+1,r),0),texelFetch(uBones,ivec2(x+2,r),0),texelFetch(uBones,ivec2(x+3,r),0)); }
float headW(){ vec4 h=step(3.5,aSi)*step(aSi,vec4(4.5)),n=step(2.5,aSi)*step(aSi,vec4(3.5)); return dot(h+n*.5,aSw); }
mat4 skin(int r){ return bone(aSi.x,r)*aSw.x+bone(aSi.y,r)*aSw.y+bone(aSi.z,r)*aSw.z+bone(aSi.w,r)*aSw.w; }
#endif
#ifdef CLOTH
in vec3 aPrev;
#endif
#ifdef REST
in vec3 aRest;
#endif
#ifdef CROWD
in vec4 aRow,iPos,iC0,iC1,iC2; in float aSlot;
#endif
out float vHd;
#ifdef INST
in mat4 instM;
#endif
in vec4 aCol; in vec4 aInk; in vec3 aUv; uniform mat4 uM0,uVP,uVP0,uShM; uniform vec4 uF2; uniform vec2 uRes; uniform float uInk,uFoc;
out vec3 vW,vN,vL,vLN,vUv; out vec4 vCol,vC,vC0;
uniform float uTime,uLift; uniform vec4 uBig;
vec3 jaw(vec3 p){
#ifdef SKIN
 if(aUv.z>.5&&aUv.z<1.5){ vec3 h=p-vec3(0.,${HEADY},0.); float w=(1.-smoothstep(.0025,.0115,h.y))*smoothstep(-.03,.05,h.z)*step(-.07,h.y)*uF2.z; float a=w*.42; vec2 q=h.yz-vec2(.04,.0); h.yz=vec2(.04,.0)+vec2(q.x*cos(a)-q.y*sin(a),q.x*sin(a)+q.y*cos(a)); p=h+vec3(0.,${HEADY},0.); }
#endif
#ifdef RAIN
 p.y=mod(aInk.x-uTime*aInk.y,aInk.z)+(position.y-aInk.x); p.x+=sin(uTime*1.7+aInk.w*6.)*aInk.w*.12;
#endif
#ifdef FLAME
 float hh=max(p.y-aInk.x,0.); p.x+=sin(uTime*11.+aInk.z+p.y*21.)*hh*.16; p.z+=cos(uTime*8.+aInk.z+p.y*17.)*hh*.12; p.y=aInk.x+(p.y-aInk.x)*(1.+.14*sin(uTime*13.+aInk.z));
#endif
#ifdef WAVE
 p.y+=.018*sin(p.x*5.+uTime*2.3)+.012*sin(p.z*7.-uTime*3.1);
#endif
 return p; }
void world(out vec3 w,out vec3 w0,out vec3 n,out vec3 k){ vec3 p=jaw(position);
vHd=0.;
#ifdef CROWD
 float ys=sin(iPos.w)*aRow.z,yc=cos(iPos.w)*aRow.z; mat4 instQ=modelMatrix*mat4(yc,0.,-ys,0., 0.,aRow.z,0.,0., ys,0.,yc,0., iPos.xyz,1.); int cr=int(aRow.x+.5),c0=int(aRow.y+.5); mat4 m=instQ*skin(cr),m0=instQ*skin(c0); w=(m*vec4(p,1.)).xyz; w0=(m0*vec4(p,1.)).xyz; n=mat3(m)*normal; k=mat3(m)*aInk.xyz; vHd=headW();
#elif defined(SKIN)
 vHd=headW(); mat4 m=skin(0),m0=skin(1); w=(m*vec4(p,1.)).xyz; w0=(m0*vec4(p,1.)).xyz; n=mat3(m)*normal; k=mat3(m)*aInk.xyz;
#else
 mat4 m=modelMatrix;
 #ifdef INST
 m=m*instM;
 #endif
 w=(m*vec4(p,1.)).xyz; n=mat3(m)*normal; k=mat3(m)*aInk.xyz;
 #ifdef CLOTH
 w0=aPrev;
 #elif defined(INST)
 w0=w;
 #else
 w0=(uM0*vec4(p,1.)).xyz;
 #endif
#endif
#ifdef RAIN
 w0=w+vec3(0.,aInk.y/30.,0.); k=vec3(0.,1.,0.);
#endif
 w=uBig.xyz+(w-uBig.xyz)*uBig.w; w0=uBig.xyz+(w0-uBig.xyz)*uBig.w; w.y+=uLift; w0.y+=uLift;
 n=normalize(n); k=normalize(k); }
`;
const mainV = VERT + /* glsl */`void main(){ vec3 w,w0,n,k; world(w,w0,n,k); vW=w; vN=n; vL=position;
#ifdef REST
 vL=aRest;
#endif
 vLN=normal; vUv=aUv; vCol=aCol;
#ifdef CROWD
 vCol.rgb*=aSlot<.5?iC0.rgb:aSlot<1.5?iC1.rgb:aSlot<2.5?iC2.rgb:aSlot<3.5?vec3(iC0.a,iC1.a,iC2.a):vec3(1.);
#endif
 vC=uVP*vec4(w,1.); vC0=uVP0*vec4(w0,1.); gl_Position=vC; }`;
const inkV = VERT + /* glsl */`void main(){ vec3 w,w0,n,k; world(w,w0,n,k); vW=w; vN=n; vL=position; vLN=normal; vUv=aUv; vCol=aCol; vC=uVP*vec4(w,1.); vC0=uVP0*vec4(w0,1.); vec4 c=vC; vec2 d=(uVP*vec4(k,0.)).xy*uRes; d/=max(length(d),1e-4); float px=clamp(uInk*uFoc*2.6/max(c.w,.3),.0,uInk*1.25); px=max(px,.9*smoothstep(70.,25.,c.w))*aInk.w*(.8+.35*sin(position.x*31.+position.y*23.+position.z*37.)); c.xy+=d*px*2./uRes*c.w; c.z+=.00002*c.w; gl_Position=c; }`;
const shV = VERT + /* glsl */`void main(){ vec3 w,w0,n,k; world(w,w0,n,k); gl_Position=uShM*vec4(w,1.); }`;
const OUT = /* glsl */`layout(location=0) out vec4 oC; layout(location=1) out vec4 oV; uniform float uShut; uniform vec2 uRes; in vec4 vC,vC0; in float vHd;
// a head smears less than arms and legs and never further than a few points: there is always one face, not two
void give(vec3 c,float a){ oC=vec4(c,a); vec2 v=(vC.xy/vC.w-vC0.xy/max(vC0.w,.01))*.5*uShut; if(vHd>.01){ v*=mix(1.,.30,vHd); float vl=length(v*uRes),mx=mix(30.,5.*uRes.y/720.,vHd); if(vl>mx) v*=mx/vl; } oV=vec4(v,vC.w,1.); }`;
const mainF = /* glsl */`precision highp float; precision highp int; precision highp sampler2D;
${OUT}
in vec3 vW,vN,vL,vLN,vUv; in vec4 vCol;
uniform vec3 uKey,uKeyC,uShC,uSkyC,uHor,uZen,uBnc,uRim,uRimD,uEye,uBrowC,uEyeC; uniform float uRimK,uFog,uShT,uShOn,uStub,uAge,uTime; uniform mat4 uShM; uniform sampler2D tSh,tP,tG,tW; uniform float uGarb; uniform vec4 uF3,uF4,uF5,uF6,uLipC,uTop,uLow,uSh,uArm; uniform vec3 uTopC,uLowC; uniform vec4 uF0,uF1,uF2,uBlood,uBlood2,uFl,uPool; uniform vec3 uFlC; uniform vec4 uL[6]; uniform vec3 uLC[6];
float st(float a,float x){ float w=fwidth(x)*.8+1e-5; return smoothstep(a-w,a+w,x); }
float seg(vec2 p,vec2 a,vec2 b,float ra,float rb){ vec2 q=b-a; float h=clamp(dot(p-a,q)/dot(q,q),0.,1.); return length(p-a-q*h)-mix(ra,rb,h); }
float arc(vec2 p,vec2 a,vec2 m,vec2 b,float ra,float rm,float rb){ float d=1e3; vec2 q=a; float r=ra; for(int i=1;i<=6;i++){ float t=float(i)/6.; vec2 n=mix(mix(a,m,t),mix(m,b,t),t); float s=mix(mix(ra,rm,t),mix(rm,rb,t),t); d=min(d,seg(p,q,n,r,s)); q=n; r=s; } return d; }
float ink(float d){ float w=fwidth(d)*.75+1e-6; return 1.-smoothstep(-w,w,d); }
float shade(){ if(uShOn<.5) return 1.; vec4 q=uShM*vec4(vW+vN*.012+uKey*.006,1.); vec3 s=q.xyz*.5+.5; if(s.x<0.||s.y<0.||s.x>1.||s.y>1.||s.z>1.) return 1.; float a=0.; for(int i=0;i<4;i++){ vec2 o=vec2(float(i&1)-.5,float(i>>1)-.5)*uShT*1.5; a+=step(s.z-.0006,texture(tSh,s.xy+o).r); } return smoothstep(.3,.7,a*.25); }
// the face: drawn with few strokes on the sculpted planes. p = place on the head in metres, x to his left
void face(vec3 h,float br,inout vec3 alb,inout float dark,inout float nolight){ float front=smoothstep(.02,.045,h.z); float s=sign(h.x); vec2 p=vec2(abs(h.x),h.y); vec3 in1=alb*vec3(.20,.13,.12);
 float cold=exp(-pow(length(vec2(p.x-.040,p.y-.045))/.020,2.))*.55+exp(-pow(length(vec2(p.x,p.y-.042))/.014,2.))*.6; alb=mix(alb,alb*vec3(1.08,.80,.76),cold*front);
 float jawz=smoothstep(.040,.020,h.y-.25*p.x+.0)*smoothstep(-.02,.03,h.z); float lip=1.-smoothstep(.0,.008/uF3.y,length(vec2(p.x/3.4,h.y-.011))-.0035*(1.-.45*uF4.w)*(.55+.45*uF3.y)); alb=mix(alb,alb*vec3(.66,.66,.70),clamp(jawz*uStub*(1.-lip*.8)*(.75+br*1.4),0.,1.));
 alb=mix(alb,alb*vec3(.86,.58,.56),lip*.75*front);
 if(uLipC.w>0.){ float lw=.0205*uF2.x*(1.-.42*uF5.x),lx=p.x/lw,ty=.0112+(.0052*uF3.y*(1.-.5*uF4.w))*sqrt(max(1.-lx*lx,0.))*(1.-.28*exp(-p.x*p.x/.000012)),by=.0112-(.0068*uF3.y*(1.-.5*uF4.w))*sqrt(max(1.-lx*lx,0.)); float li=st(0.,min(ty-h.y,h.y-by))*step(lx,1.)*front; alb=mix(alb,mix(alb*vec3(.90,.62,.60),uLipC.rgb,uLipC.w),li*.85); }
 alb=mix(alb,alb*vec3(1.05,.78,.74),min(uF6.w,1.)*front*exp(-pow(length(vec2(p.x-.044,(p.y-.050)*1.15))/mix(.017,.023,clamp(uF6.w,0.,1.)),2.)));
 // eyes
 float lid=s>0.?uF0.x:uF0.y; float es=uF3.x; vec2 e=(p-vec2(.0318,.0775))/(.0158*es); e.y-=e.x*.10; float q=1.-e.x*e.x; float up=mix(-.22,.66,lid)*pow(max(q,0.),.62)-.02, lo=(-.30+.36*uF4.y)*max(q,0.)-.02; float inE=min(up-e.y,e.y-lo); float f=st(0.,inE)*step(abs(e.x),1.)*front;
 vec3 w=vec3(.84,.83,.80)*(.72+.28*smoothstep(0.,.35,up-e.y)); vec2 g=vec2(e.x*s,e.y)-vec2(uF0.z,uF0.w-.0)*vec2(.46,.30)-vec2(0.,.12); float ir=length(g); w=mix(w,uEyeC*(.75+.5*smoothstep(.1,-.4,g.y)),1.-st(.44,ir)); w=mix(w,uEyeC*.35,st(.37,ir)*(1.-st(.45,ir))); w=mix(w,vec3(.03),1.-st(.20,ir)); w=mix(w,vec3(.95),1.-st(.085,length(g-vec2(.14,.18))));
 alb=mix(alb,w,f); nolight=max(nolight,f*.55);
 { float ps=uF4.y*max(1.-smoothstep(.06,.22,lid),.55*clamp(uF2.y-.3,0.,1.))*front; if(ps>.01){ for(int i=0;i<3;i++){ float fi2=float(i)-1.; dark=max(dark,ink(arc(p,vec2(.0505,.0765+fi2*.0022),vec2(.0555,.0772+fi2*.0050),vec2(.0610,.0770+fi2*.0085),.0005,.0007,.0001))*ps); } } } if(uF4.y>.01) dark=max(dark,ink(arc((p-vec2(.0318,.0775))/es+vec2(.0318,.0775),vec2(.0190,.0705),vec2(.0330,.0665),vec2(.0480,.0720),.0002,.0008,.0003))*uF4.y*.8*front);
 float eo=front; p=(p-vec2(.0318,.0775))/es+vec2(.0318,.0775); vec2 P=vec2(p.x,p.y-(p.x-.0318)*.10); float ly=.0775+mix(-.22,.66,lid)*.0158;
 float l1=arc(P,vec2(.0166,.0766),vec2(.0318,ly+(ly-.0770)*.95+.0004),vec2(.0492,.0778),.0008+.0003*uF3.z,.0017+.0009*uF3.z,.0013+.0006*uF3.z); if(uF3.z>.01) l1=min(l1,arc(P,vec2(.0478,.0782),vec2(.0512,.0793),vec2(.0538,.0822),.0012*uF3.z,.0009*uF3.z,.0001)); float l2=arc(P,vec2(.0215,.0738),vec2(.034,.0700),vec2(.0465,.0752),.0002,.0006,.0004); float l3=arc(P,vec2(.0195,.0845+.003*lid),vec2(.0330,.0895+.003*lid),vec2(.0490,.0830),.0001,.0006,.0003);
 dark=max(dark,ink(l1)*eo); dark=max(dark,ink(l2)*.65*eo); dark=max(dark,ink(l3)*.55*eo); p=vec2(abs(h.x),h.y);
 // brows
 float ra=uF1.x*.007,an=uF1.y*.006,pi=uF1.z*.004; float b=arc(p,vec2(.0125-pi,.0935+ra-an+uF4.x*.0055),vec2(.033,.1015+ra+an*.3+uF4.x*.0006-uF5.y*s*.0016),vec2(.0545,.0935+ra*.6+an*.7-uF4.x*.0030),.0026*uF6.y,.0032*uF6.y,.0008)+br*.0016; float bm=ink(b)*front; alb=mix(alb,uBrowC,bm);
 float fr=arc(p,vec2(.0045,.0985),vec2(.0062,.092),vec2(.0050,.0865),.0001,.0005,.0001); dark=max(dark,ink(fr)*clamp(uF1.z+uAge*.5,0.,1.)*front);
 if(uF4.x>.01){ dark=max(dark,ink(arc(p,vec2(.0,.1185),vec2(.010,.1180),vec2(.0210,.1215),.0003,.0007,.0001))*uF4.x*.6*front); dark=max(dark,ink(arc(p,vec2(.0,.1255),vec2(.010,.1250),vec2(.0190,.1280),.0002,.0005,.0001))*uF4.x*.45*front); }
 if(uF4.z>.01){ dark=max(dark,ink(arc(p,vec2(.0060,.0760),vec2(.0098,.0720),vec2(.0092,.0655),.0002,.0007,.0001))*uF4.z*front); dark=max(dark,ink(arc(p,vec2(.0050,.0690),vec2(.0085,.0655),vec2(.0080,.0600),.0002,.0006,.0001))*uF4.z*.8*front); }
 // nose: wing and nostril
 dark=max(dark,ink(arc(p,vec2(.0020,.0315),vec2(.0075,.0295),vec2(.0120,.0335),.0004,.0013,.0006))*.9*front); dark=max(dark,ink(arc(p,vec2(.0140,.0345),vec2(.0172,.0385),vec2(.0146,.0440),.0003,.0008,.0002))*.65*front);
 // mouth
 float mw=.0215*uF2.x*(1.-.42*uF5.x), mc=uF2.y*.006+uF5.y*s*.0042; float op=uF2.z; float c=arc(p,vec2(0.,.0112),vec2(mw*.5,.0118+uF4.z*.0022-uF4.w*.0006),vec2(mw,.0100+mc),.0009+.0003*uF4.w,.0008+.0002*uF4.w,.0014); vec2 mo=vec2(p.x/(mw*.92),0.); float mt=.0112,mb=mix(.0112,.0035,smoothstep(0.,.15,op)); float mm=min(mo.x,1.); float mt1=mix(mt,.0100+mc,mm*mm); mb=mix(mb,mt1-.0003,mm*mm*mm); mt=mt1; float ins=min(mt-h.y,h.y-mb); float hole=st(0.,ins)*step(mo.x,1.)*front*step(.01,op); alb=mix(alb,vec3(.10,.03,.035),hole); float cz=clamp(uF6.z-1.,0.,1.), t1=min(uF6.z,1.); float te=hole*step(mix(mt-.0014-.0034*t1,mb+.0006,cz),h.y)*step(mo.x,.8+.12*t1+.05*cz)*max(cz,step(.19,op)); alb=mix(alb,vec3(.78,.76,.70),te); if(cz>0.){ float my=mix(mt,mb,.5)-.0006*mo.x; float gl=max(st(0.,.00045-abs(h.y-my)),.45*st(0.,.00022-abs(mod(p.x+.0021,.0042)-.0021))); alb=mix(alb,vec3(.24,.17,.15),gl*te*cz); } nolight=max(nolight,hole*.5); dark=max(dark,ink(c)*front);
 dark=max(dark,ink(arc(p,vec2(0.,-.0015),vec2(.006,-.0015),vec2(.0115,.0005),.0006,.0005,.0001))*.5*front);
 // folds: cheek to mouth, under the cheekbone
 dark=max(dark,ink(arc(p,vec2(.0190,.0350),vec2(.0265,.0265),vec2(.0285,.0120),.0001,.0006+uAge*.0004,.0001))*clamp(.45+.5*uAge-uF3.w*.45+uF4.z*.5+.45*clamp(uF2.y,0.,1.),0.,1.)*front);
 dark=max(dark,ink(arc(vec2(p.x,h.y),vec2(.0560,.0420),vec2(.0480,.0300),vec2(.0440,.0120),.0001,.0008,.0001))*clamp(.30+.55*uAge-uF3.w*.30,0.,1.)*smoothstep(.01,.03,h.z));
 if(uF5.z>.01){ float td=arc(p,vec2(.0335,.0690),vec2(.0385,.0480),vec2(.0345,.0210),.0018,.0014,.0021); float tk=ink(td)*uF5.z*front; alb=mix(alb,min(alb*1.25+vec3(.16,.19,.22),vec3(1.)),tk*.75); dark=max(dark,ink(abs(td)-.0003)*uF5.z*.35*front); float dy=.0665-fract(uTime*.42+s*.23+.3)*.050, dr=length(vec2(p.x-.0362+abs(h.y-.046)*.10,(h.y-dy)*.72))-.0021; alb=mix(alb,vec3(.93,.96,.98),ink(dr)*uF5.z*front); dark=max(dark,ink(abs(dr)-.0002)*uF5.z*.45*front); } /* a tear runs */
 if(uAge>.1){ dark=max(dark,ink(arc(p,vec2(.0,.1220),vec2(.018,.1250),vec2(.040,.1200),.0002,.0006,.0001))*uAge*.6*front); dark=max(dark,ink(arc(p,vec2(.0,.1120),vec2(.014,.1145),vec2(.030,.1115),.0002,.0005,.0001))*uAge*.5*front); dark=max(dark,ink(arc(P,vec2(.022,.0690),vec2(.033,.0630),vec2(.046,.0680),.0001,.0006,.0001))*uAge*.7*front); }
 if(uAge>1.05){ float o=clamp(uAge-1.,0.,1.); dark=max(dark,ink(arc(p,vec2(.0505,.0790),vec2(.0555,.0800),vec2(.0590,.0840),.0006,.0005,.0001))*o*.8*front); dark=max(dark,ink(arc(p,vec2(.0505,.0745),vec2(.0560,.0735),vec2(.0595,.0705),.0006,.0005,.0001))*o*.8*front); dark=max(dark,ink(arc(p,vec2(.0235,.0060),vec2(.0262,.0000),vec2(.0250,-.0090),.0005,.0008,.0001))*o*front); dark=max(dark,ink(arc(p,vec2(.0430,.0500),vec2(.0500,.0350),vec2(.0470,.0180),.0002,.0006,.0001))*o*.6*front); for(int i=0;i<3;i++){ float u=(float(i)-1.)*.0052; dark=max(dark,ink(seg(vec2(p.x,h.y),vec2(.0035+float(i)*.004,.0195),vec2(.0035+float(i)*.0042,.0235),.0004,.0001))*o*.5*front); } }
 if(uF5.w>0.){ alb*=1.-.86*uF5.w; } }

float ln(vec2 p,float ax,float ay,float bx,float by,float r){ return ink(seg(p,vec2(ax,ay),vec2(bx,by),r,r)); }
vec3 bump(vec3 N,float h){ vec3 dx=dFdx(vW),dy=dFdy(vW); vec3 r1=cross(dy,N),r2=cross(N,dx); float det=dot(dx,r1); vec3 g=sign(det)*(dFdx(h)*r1+dFdy(h)*r2); vec3 o=abs(det)*N-g; float l=length(o); return l>1e-12?o/l:N; }
// folds: where the cloth is pulled from the armpit (arm forward: over the back; arm back: over the chest; arm up: both), hanging folds over the small of the back, gathers at the belt
float folds(vec3 p,float bk){ float a=abs(p.x); vec2 A=p.x>0.?uArm.xy:uArm.zw; vec2 q=vec2(a-uSh.x+.022,p.y-1.385); float r=length(q),th=atan(q.y,-q.x); float pull=max(A.y,0.)*mix(.25,1.,bk)+max(-A.y,0.)*mix(1.,.3,bk)+A.x*.5; float h=sin(th*9.+r*26.+1.2)*exp(-r*r/.016)*smoothstep(.015,.05,r)*(.22+pull); h+=sin(a*58.+sin(p.y*15.+p.x*7.)*1.3)*.42*smoothstep(1.01,1.10,p.y)*smoothstep(1.33,1.18,p.y); h+=sin(p.y*88.+a*34.+sin(p.x*40.))*.30*smoothstep(.075,.0,abs(p.y-1.10)); return h; }
vec3 pattern(vec3 c,vec3 c2,float k,float z,vec3 p,float ang){ float u=ang*.17/max(z,.05),v=p.y/max(z,.05); if(k<.5) return c; if(k<1.5) return mix(c,c2,st(.55,abs(sin(u*95.)))); if(k<2.5){ float a=st(.0,sin(u*62.)),b=st(.0,sin(v*62.)); return mix(c,c2,(a+b)*.5); } if(k<3.5){ vec2 g=fract(vec2(u*17.+floor(v*17.)*.5,v*17.))-.5; return mix(c,c2,1.-st(.20,length(g))); } if(k<4.5){ float n=texture(tP,vec2(u*1.3,v*1.3)).b; return mix(mix(c,c2,st(.60,n)),c*.7,st(.68,n)*.6); } if(k<5.5) return mix(c,c2,st(.0,sin(v*52.))); if(k<6.5){ float a=st(.55,sin(u*48.)),b=st(.55,sin(v*48.)),d=st(.97,sin(u*48.+2.1)),e=st(.97,sin(v*48.+2.1)); return mix(mix(c,c2,(a+b)*.42),vec3(.9,.85,.7),max(d,e)*.5); } return mix(c,c2,st(.97,sin(u*120.))); }
float dig(vec2 p,int n){ int m=n==0?63:n==1?6:n==2?91:n==3?79:n==4?102:n==5?109:n==6?125:n==7?7:n==8?127:111; if(n==1) return min(min(seg(p,vec2(.004,.055),vec2(.004,-.055),.0,.0),seg(p,vec2(-.024,.030),vec2(.004,.055),.0,.0)),seg(p,vec2(-.022,-.055),vec2(.028,-.055),.0,.0))-.0115; float d=1e3; vec2 a=vec2(.030,.055),b=vec2(.030,0.),c=vec2(.030,-.055); 
 if((m&1)!=0) d=min(d,seg(p,vec2(-a.x,a.y),a,.0,.0)); if((m&2)!=0) d=min(d,seg(p,a,b,.0,.0)); if((m&4)!=0) d=min(d,seg(p,b,c,.0,.0)); if((m&8)!=0) d=min(d,seg(p,vec2(-c.x,c.y),c,.0,.0)); if((m&16)!=0) d=min(d,seg(p,vec2(-c.x,c.y),vec2(-b.x,0.),.0,.0)); if((m&32)!=0) d=min(d,seg(p,vec2(-b.x,0.),vec2(-a.x,a.y),.0,.0)); if((m&64)!=0) d=min(d,seg(p,vec2(-b.x,0.),b,.0,.0)); return d-.0115; }
// what is drawn on a garment: seams, pockets, buttons, patterns, wear and the folds. tag 1 top or coat, 2 trousers or skirt, 3 hair
void garb(vec3 p,float tag,float br,float near,float ao,inout vec3 alb,inout float dark,inout vec3 N){ float a=abs(p.x),bk=step(p.z,0.); float fa=near; vec2 f=p.xy;
 if(tag<1.5){ float ty=uTop.x,sw=uSh.x; float al=(a-sw)*.64-(p.y-1.462)*.768; float body=1.-smoothstep(.0,.03,al); float ang=atan(p.x,p.z*1.35);
  if(ty<1.5){ // his coat as it was; only the back is new
   float m=bk*body*smoothstep(.0,-.03,p.z); float h=folds(p,1.)*m; N=bump(N,h*.0042); alb*=1.-.10*m*uTop.w*smoothstep(.1,.35,br); dark=max(dark,smoothstep(-.62,-1.05,h)*.55*fa*m);
   dark=max(dark,m*fa*max(ln(f,0.,1.50,0.,1.118,.0011),max(ln(vec2(a,p.y),0.,1.418,.150,1.432,.0010),max(ln(f,0.,1.074,0.,.90,.0018),ln(vec2(a,p.y),.150,1.432,.163,1.36,.0010))))*.85); dark=max(dark,m*fa*ln(vec2(a,p.y),.150,1.35,.128,1.12,.0008)*.55); return; }
  alb=pattern(alb,uTopC,uTop.y,uTop.z,p,al>.0&&a>sw?al*5.:ang);
  float h=folds(p,bk)*body*(ty>11.5?.0:1.); N=bump(N,h*.0036*(ty>3.5&&ty<4.5?.6:1.)); dark=max(dark,smoothstep(-.66,-1.1,h)*.45*fa); alb*=1.-.12*uTop.w*smoothstep(.05,.4,br);
  float k=0.,fr=1.-bk; vec2 q=vec2(a,p.y);
  k=max(k,ln(q,sw-.004,1.505,sw-.022,1.355,.0009)*.8); // the sleeve's seam
  k=max(k,ink(abs(al-uSh.y+.012)-.0008)*step(.05,al)*.8);
  if(ty<2.5){ k=max(k,fr*ink(abs(abs(p.x-.002)-.0135)-.0007)*step(p.y,1.50)*.75); k=max(k,bk*ln(q,0.,1.425,sw-.03,1.43,.0009)); k=max(k,ink(abs(al-uSh.y+.055)-.0008)*step(.05,al)); k=max(k,fr*max(ln(f,.055,1.335,.108,1.335,.0009),max(ln(f,.055,1.335,.057,1.275,.0009),max(ln(f,.108,1.335,.106,1.275,.0009),ln(f,.057,1.275,.106,1.275,.0009))))*.7*step(.25,uTop.w+.01*uTop.y)); }
  else if(ty<3.5){ k=max(k,ink(abs(p.y-uSh.z-.016)-.0008)*body*.8); }
  else if(ty<4.5){ float rb=sin((al>.05?atan(p.z,p.y-1.1)*9.:ang*17.)*9.); alb*=1.-.05*near*rb; float e=max(step(uSh.y-.055,al),step(p.y,uSh.z+.055)*body); k=max(k,e*.45*smoothstep(.2,.8,rb)*fa); k=max(k,ink(abs(al-uSh.y+.055)-.0008)*step(.05,al)); k=max(k,ink(abs(p.y-uSh.z-.055)-.0008)*body); }
  else if(ty<5.5){ k=max(k,bk*ln(f,0.,1.50,0.,.84,.0010)); k=max(k,fr*ln(q,.075,1.005,.140,1.015,.0016)); k=max(k,fr*ln(q,.075,.985,.140,.995,.0009)*.7); k=max(k,fr*ln(f,.070,1.318,.118,1.330,.0016)); k=max(k,ln(q,.098,1.30,.108,.99,.0006)*.5); k=max(k,ink(abs(al-uSh.y+.045)-.0007)*step(.05,al)*.0); }
  else if(ty<6.5){ k=max(k,ink(abs(p.x)-.0012)*fr); k=max(k,bk*ln(q,0.,1.425,sw-.03,1.43,.0010)); vec2 w=q-vec2(.082,1.305); k=max(k,fr*ink(abs(max(abs(w.x)-.036,abs(w.y)-.040))-.0009)); k=max(k,fr*ln(w,-.036,.018,.036,.018,.0009)); k=max(k,ink(abs(al-uSh.y+.045)-.0009)*step(.05,al)); w=q-vec2(.100,1.02); k=max(k,fr*ink(abs(max(abs(w.x)-.050,abs(w.y)-.050))-.0009)); }
  else if(ty<7.5){ k=max(k,fr*ink(abs(abs(p.x-.002)-.0135)-.0008)); vec2 w=q-vec2(.084,1.310); k=max(k,fr*ink(abs(max(abs(w.x)-.034,abs(w.y)-.038))-.0009)); k=max(k,fr*max(ln(w,-.034,.022,.0,.010,.0009),ln(w,.0,.010,.034,.022,.0009))); k=max(k,bk*max(ln(f,.055,1.43,.045,1.10,.0008),ln(f,-.055,1.43,-.045,1.10,.0008))*.6); k=max(k,ink(abs(al-uSh.y+.060)-.0009)*step(.05,al)); k=max(k,max(ln(q,.095,1.515,sw,1.475,.0010),0.)); }
  else if(ty<8.5){ k=max(k,fr*ink(abs(p.x-.030)-.0008)*.8); }
  else if(ty<9.5){ if(uSh.w>=0.){ int n=int(uSh.w+.5); vec2 w=vec2(bk>.5?-p.x:p.x,p.y); float d; if(bk>.5){ w=(w-vec2(0.,1.290))*.46; d=n>9?min(dig(w+vec2(.052,0.),n/10),dig(w-vec2(.052,0.),n%10)):dig(w,n); } else { w=(w-vec2(-.070,1.330))*1.25; d=n>9?min(dig(w+vec2(.052,0.),n/10),dig(w-vec2(.052,0.),n%10)):dig(w,n); } alb=mix(alb,uTopC,ink(d)*body); } alb=mix(alb,uTopC,st(0.,.012-abs(al-uSh.y+.014))*step(.05,al)*(1.-body)); k=max(k,ink(abs(p.y-uSh.z-.016)-.0008)*body*.7); }
  else if(ty<10.5){ k=max(k,bk*ln(f,0.,1.50,0.,1.05,.0009)); k=max(k,ln(q,.060,1.42,.072,1.08,.0008)*.7); k=max(k,ink(abs(al-uSh.y+.030)-.0012)*step(.05,al)); }
  if(ty<2.5||(ty>6.5&&ty<8.5)){ for(int i=0;i<6;i++){ float d=length(f-vec2(ty>7.5?.030:.002,1.475-float(i)*.082)); alb=mix(alb,vec3(.86,.84,.78),fr*ink(d-.0046)); k=max(k,fr*ink(abs(d-.0050)-.0005)); } }
  dark=max(dark,k*fa*.85); }
 else if(tag<2.5){ float ty=uLow.x; float ang=atan(a-.1,p.z*1.1); alb=pattern(alb,uLowC,uLow.y,uLow.z,p,ty>3.5?atan(p.x,p.z):ang); float k=0.; vec2 q=vec2(a,p.y);
  if(ty<3.5){ float kn=exp(-pow((p.y-.505)/.075,2.)); float h=sin(p.y*95.+a*30.+p.z*40.)*kn*.7+sin(p.y*62.+(a-.1)*44.)*.5*exp(-pow((p.y-.17)/.09,2.))+sin((a*1.2+p.y)*70.)*.55*exp(-pow((p.y-.90)/.05,2.)); N=bump(N,h*.0034); dark=max(dark,smoothstep(-.5,-.85,h)*.4*fa);
   if(ty<1.5){ k=max(k,ink(abs(a-.100)-.0007)*step(0.,p.z)*step(p.y,.86)*.7); k=max(k,ln(q,.125,1.03,.165,.90,.0010)); }
   else if(ty<2.5){ float jn=smoothstep(.10,.0,abs(p.y-.52))*step(0.,p.z)+.7*smoothstep(.12,.0,abs(p.y-.80))*step(0.,p.z); alb=mix(alb,alb*1.28+.03,jn*.45*(.4+uLow.w)); k=max(k,step(0.,p.z)*ink(arc(q,vec2(.085,1.035),vec2(.095,.985),vec2(.172,.985),.0009,.0009,.0009))); k=max(k,step(0.,p.z)*ln(vec2(p.x,p.y),.004,1.03,.004,.885,.0009)); vec2 w=q-vec2(.085,.935); k=max(k,step(p.z,0.)*ink(abs(max(abs(w.x)-.042,abs(w.y)-.045+abs(w.x)*.25))-.0010)); k=max(k,ink(abs(p.z+.004)-.0008)*step(.13,a)*.8); }
   else { vec2 w=q-vec2(.145,.66); k=max(k,ink(abs(max(abs(p.z)-.045,abs(w.y)-.060))-.0010)*step(.12,a)); k=max(k,step(0.,p.z)*ln(q,.110,1.03,.160,.93,.0010)); }
   alb*=1.-.14*uLow.w*smoothstep(.0,.4,br+.25*smoothstep(.35,.05,p.y)); }
  dark=max(dark,k*fa*.85); }
 else { // hair: strands along the way it is combed. tag 3 from the crown, 4 sideways from the parting, 5 to the back, 6 curls
  vec3 h=p-vec3(0.,1.615,0.); float u=tag<3.5?atan(h.x,h.z+.02)*11.:tag<4.5?h.z*150.+h.y*26.:tag<5.5?atan(h.x,h.y-.055)*15.:0.; float n=texture(tP,vec2(u*.11,h.y*1.6)).g+texture(tP,vec2(u*.31,h.y*.7+.4)).g*.6; if(tag>5.5) n=texture(tP,h.xy*9.+h.z*6.).b*1.5; float s=sin(u*2.6+n*11.)*.6+sin(u*5.7-n*7.)*.4; float w=smoothstep(.35,.95,s); alb*=mix(1.,.80,w*.7*fa); alb*=1.+.45*(1.-.85*smoothstep(.35,.65,dot(alb,vec3(.33))))*smoothstep(.85,1.30,n)*(1.-w)*fa; dark=max(dark,smoothstep(.90,.99,s)*.16*fa); } }
void main(){ vec3 N=normalize(vN),V=normalize(uEye-vW); if(!gl_FrontFacing) N=-N; float kd=floor(vUv.z+.5),dist=length(uEye-vW); vec3 alb=vCol.rgb; float ao=vCol.a; if(kd==14.){ float b14=texture(tP,vL.xy*1.3+vL.z*.7).r-.5; vec3 c14=alb*(1.05+b14*.16); give(mix(c14,uHor*.96,(1.-exp(-pow(dist*uFog,1.35)))*.3),1.); return; } bool soft=kd<4.5||kd==10.;
 vec3 an=pow(abs(vLN),vec3(4.)); an/=an.x+an.y+an.z; vec3 q=vL*(soft?2.1:.55); vec4 P=texture(tP,q.zy)*an.x+texture(tP,q.xz+.37)*an.y+texture(tP,q.xy+.71)*an.z; float br=P.r-.5,fi=P.g-.5; float dark=0.,nolight=0.,gl=0.,near=1.-smoothstep(3.,14.,dist);
 alb*=1.+br*.34+fi*.16*near; alb=mix(alb,alb*vec3(.90,.97,1.12),smoothstep(.45,.75,P.b)*.6);
 if(kd==6.){ vec4 t=texture(tW,vUv.xy/2.56); alb*=.72+.5*t.g; alb=mix(alb,alb*vec3(.55,.52,.55),t.r*.85); } else if(kd==7.){ vec4 t=texture(tW,vUv.xy/4.8); alb*=.78+.42*t.a; alb=mix(alb,alb*vec3(.42,.42,.47),t.b*.9); }
 else if(kd==4.){ float g=texture(tP,vec2(vL.y*.35+vL.x*.35,(vL.z+vL.x*.3)*5.)).g; alb*=.72+.56*g; }
 else if(kd==11.){ vec2 g=vW.xz; vec4 a=texture(tG,g/13.),b=texture(tG,vec2(g.y,-g.x)/47.+.3),c=texture(tG,g/3.1+.5); float sn=a.r*.5+b.r*.62+(c.b-.5)*.10; float s=smoothstep(.575,.60,sn),s2=smoothstep(.50,.515,sn)*(1.-s); vec3 ice=mix(vec3(.38,.50,.60),vec3(.56,.67,.74),a.b); ice=mix(ice,vec3(.27,.36,.45),smoothstep(.45,.2,b.r)*.5); ice=mix(ice,vec3(.80,.87,.90),a.g*.55); ice=mix(ice,ice*1.16,step(.56,c.b)*.7);
   float fz=pow(1.-max(V.y,0.),5.); ice=mix(ice,uHor*.97,fz*.62); vec3 H=normalize(V+uKey); float sp=pow(max(dot(normalize(vec3((a.b-.5)*.10,1.,(c.b-.5)*.10)),H),0.),240.); gl=sp*.8*(1.-s); alb=mix(ice,vec3(.80,.85,.89),s2*.55); alb=mix(alb,vec3(.90,.93,.95)*(1.+(c.a-.5)*.10),s); ao=1.-s2*.12; N=normalize(vec3(-(texture(tG,g/13.+vec2(.004,0.)).r-a.r)*2.2*s,1.,-(texture(tG,g/13.+vec2(0.,.004)).r-a.r)*2.2*s)); }
 else if(kd==3.&&dot(alb,vec3(.333))<.34){ alb*=1.06+br*.30+fi*.10; } /* steel of armour: dull, brushed, no black mirror; gold and brass keep their shine */ else if(kd==8.){ alb*=1.+br*.10; }
 if(kd==11.&&uPool.w>0.){ vec2 pd=vW.xz-uPool.xy; float pn=(texture(tP,vW.xz*.55).b-.5)*1.3+(texture(tP,vW.xz*1.9).b-.5)*.5; float pq=length(pd*vec2(1.,.8))/uPool.z+pn; alb=mix(alb,alb*vec3(.62,.30,.30)+vec3(.05,.0,.0),smoothstep(1.35,.75,pq)*.75*uPool.w); alb=mix(alb,vec3(.17,.028,.034),smoothstep(.95,.50,pq)*.92*uPool.w); }
 if(kd==1.) face(vL-vec3(0.,${HEADY},0.),br,alb,dark,nolight);
 if(uBlood.w>0.&&kd!=1.){ float d=length((vL-uBlood.xyz)*vec3(1.,.8,1.))+br*.055+fi*.02; float m=1.-st(uBlood.w,d); alb=mix(alb,vec3(.34,.035,.04)*(1.-.35*st(uBlood.w*.55,uBlood.w*1.1-d)),m); }
 if(uBlood2.w>0.&&kd!=1.){ float d=length(vL-uBlood2.xyz)+br*.05; alb=mix(alb,vec3(.30,.035,.04),1.-st(uBlood2.w,d)); }
 if(kd==12.){ float d=length(vUv.xy)+(texture(tP,vW.xz*.21).b-.5)*.9+(texture(tP,vW.xz*.9).b-.5)*.28; if(d>.80) discard; alb=mix(vec3(.17,.024,.032),vec3(.27,.042,.048),st(.60,d)); alb=mix(alb,vCol.rgb,1.-vCol.a); ao=1.; gl=.10*pow(max(dot(N,normalize(V+uKey)),0.),90.); }
 if(uGarb>.5&&vUv.x>.5&&kd<10.5) garb(vL,vUv.x,br,1.-smoothstep(5.,13.,dist),ao,alb,dark,N);
 float sk=kd==1.?1.:0.; float n=dot(N,uKey)+br*mix(.20,.07,sk)+fi*.06*near*(1.-sk*.6), sh=shade(); /* sk: a face turns into its shadow softly */ if(kd==11.||kd==12.) n=max(n,.5); float l1=smoothstep(mix(.01,-.06,sk),mix(.06,.24,sk),n)*sh,l2=smoothstep(mix(.44,.30,sk),mix(.50,.72,sk),n)*sh; if(kd==11.) l2=l1;
 float at=smoothstep(.30,.80,ao+br*.25),sf=kd==1.?uF6.x:0.; at=mix(at,1.,.45*sf);
 vec3 amb=mix(uShC,uSkyC,.28+.30*N.y+.0)+uBnc*.20*max(-N.y*.8+.2,0.); amb*=mix(mix(.50,.78,sk),1.,at)*(1.+.22*sk); amb=mix(amb,amb+vec3(.050,.030,.018),sf);
 vec3 li=mix(amb,uKeyC*mix(.84,1.,l2)*mix(.80,1.,at),l1); vec3 c=alb*mix(li,vec3(.80),nolight);
 if(soft&&near>.01){ float hb=(1.-l1)*smoothstep(-.34,-.06,n)*sh*(1.-.75*sf); float ht=sin((vL.x*.9+vL.y*1.25+vL.z*.8)*mix(520.,430.,sk)+br*mix(5.,15.,sk)+fi*9.*sk); c*=1.-.30*near*hb*mix(1.,.40*smoothstep(-.16,.20,fi+br*.5),sk)*smoothstep(.25,.6,ht); }
 float fr=1.-max(dot(N,V),0.); float rb=kd==2.?.42:kd<.5||(kd==3.&&dot(vCol.rgb,vec3(.333))<.34)?.62:1.; float rm=smoothstep(.60,mix(.84,.68,step(.9,rb)),fr+br*mix(.34,.10,step(.9,rb)))*smoothstep(.05,.35,dot(N,uRimD))*uRimK*rb*(1.-.75*sk); // leather and cloth: a broken soft edge of light, no white stripe
 if(kd<10.5) c=mix(c,uRim*(.35+.65*alb+.12),rm*(kd==8.?.3:1.)*(1.-nolight));
 if(kd==2.||kd==3.||kd==9.){ vec3 R=reflect(-V,N); float sp=max(dot(R,uKey),0.); c+=uKeyC*(kd==2.?.08*smoothstep(.72,.80,sp+br*.2)*sh:kd==3.?(dot(vCol.rgb,vec3(.333))<.34?.10*smoothstep(.90,.99,sp+br*.22):.36*smoothstep(.925,.975,sp+br*.22))*sh:0.); c+=uSkyC*(kd==9.?.34*smoothstep(-.1,.5,R.y+br*.3):kd==3.?(dot(vCol.rgb,vec3(.333))<.34?.07*smoothstep(.0,.8,R.y+br*.5):.16*smoothstep(.1,.4,R.y)):.05*smoothstep(.2,.7,R.y+br*.4)); }
 if(uFl.w>0.){ vec3 fd=uFl.xyz-vW; float f2=dot(fd,fd); c+=alb*uFlC*uFl.w*(.35+.65*smoothstep(-.1,.25,dot(N,fd/sqrt(f2))))/(1.+f2); }
 for(int i=0;i<6;i++){ if(uL[i].w<=0.) continue; vec3 ld=uL[i].xyz-vW; float l6=length(ld); float f6=clamp(1.-l6/uL[i].w,0.,1.); if(f6>0.){ float nd=.25+.75*smoothstep(-.05,.2,dot(N,ld/max(l6,1e-3))+br*.2); c+=alb*uLC[i]*nd*f6*f6*(1.+br*.6)*mix(.6,1.,at); } }
 c+=uKeyC*gl*sh; c=mix(c,alb*vec3(.13,.10,.12)*.6+vec3(.02,.015,.02),dark);
 float fg=1.-exp(-pow(dist*uFog,1.35)); c=mix(c,uHor*.96,fg*(kd==13.?0.:1.)); give(c,1.); }`;
const inkF = /* glsl */`precision highp float; ${OUT}
in vec3 vW,vN,vL,vLN,vUv; in vec4 vCol; uniform vec3 uEye,uHor; uniform float uFog; void main(){ float d=length(uEye-vW); vec3 c=vCol.rgb*vec3(.16,.13,.17)+vec3(.018,.014,.022); if(vUv.z>11.5) discard; float fg=1.-exp(-pow(d*uFog,1.35)); give(mix(c,uHor*.96,fg),1.); }`;
const shF = `precision highp float; out vec4 o; void main(){ o=vec4(1.); }`;
const skyF = /* glsl */`precision highp float; ${OUT}
in vec3 vW; uniform vec3 uEye,uHor,uZen,uKey,uKeyC; uniform sampler2D tP; void main(){ vec3 d=normalize(vW-uEye); float y=max(d.y,0.); vec3 c=mix(uHor*.97,uZen,pow(y,.55)); vec2 s=d.xz/(y+.16); float a=texture(tP,s*.11).b*.6+texture(tP,s*.27+.3).b*.4+(texture(tP,s*.5).r-.5)*.25; float m=smoothstep(.50,.56,a),m2=smoothstep(.62,.66,a); float f=smoothstep(.02,.22,y); c=mix(c,mix(uHor*1.02,uZen,.30),m*.65*f); c=mix(c,mix(uHor,uKeyC,.35)*1.04,m2*.5*f); c+=uKeyC*.16*pow(max(dot(d,uKey),0.),9.); give(c,1.); oV.b=900.; }`;
const mk = (v, f, u, def, o = {}) => new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: v, fragmentShader: f, uniforms: u, defines: def, ...o });
// one set of three materials (colour, ink, shadow) for a thing; own = its own uniforms
export function mats(own = {}, def = {}, o = {}) { const u = { ...U, ...faceU(), uM0: { value: new THREE.Matrix4() }, uBones: { value: null }, uBig: { value: new THREE.Vector4(0, 0, 0, 1) }, uLift: { value: 0 }, ...own }; return { u, main: mk(mainV, mainF, u, def, { side: o.two ? THREE.DoubleSide : THREE.FrontSide, ...(o.decal ? { polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 } : {}) }), ink: o.decal || o.noink ? null : mk(inkV, inkF, u, def, { side: THREE.BackSide }), sh: o.decal || o.nosh ? null : mk(shV, shF, u, def, { side: THREE.DoubleSide, colorWrite: false }) }; }
export function geo(list) { // several pieces -> one
  const g = new THREE.BufferGeometry(); let nv = 0, ni = 0; for (const m of list) { nv += m.P.length / 3; ni += m.I.length; } const P = new Float32Array(nv * 3), N = new Float32Array(nv * 3), C = new Float32Array(nv * 4), K = new Float32Array(nv * 4), T = new Float32Array(nv * 3), I = new Uint32Array(ni), sk = list.some(m => m.W), W = sk && new Float32Array(nv * 4), B = sk && new Float32Array(nv * 4); let v = 0, i = 0;
  for (const m of list) { const n = m.P.length / 3; P.set(m.P, v * 3); N.set(m.N, v * 3); C.set(m.C, v * 4); if (m.K) K.set(m.K, v * 4); else for (let k = 0; k < n; k++) { K[(v + k) * 4] = m.N[k * 3]; K[(v + k) * 4 + 1] = m.N[k * 3 + 1]; K[(v + k) * 4 + 2] = m.N[k * 3 + 2]; K[(v + k) * 4 + 3] = m.line; } if (m.U) T.set(m.U, v * 3); else for (let k = 0; k < n; k++) { T[(v + k) * 3 + 2] = m.kind; T[(v + k) * 3] = m.tag || 0; } if (sk) { if (m.W) { W.set(m.W, v * 4); B.set(m.B, v * 4); } else for (let k = 0; k < n; k++) W[(v + k) * 4] = 1; } for (let k = 0; k < m.I.length; k++) I[i + k] = m.I[k] + v; v += n; i += m.I.length; }
  const a = (n, d, s) => g.setAttribute(n, new THREE.BufferAttribute(d, s)); a('position', P, 3); a('normal', N, 3); a('aCol', C, 4); a('aInk', K, 4); a('aUv', T, 3); if (sk) { a('aSw', W, 4); a('aSi', B, 4); } g.setIndex(new THREE.BufferAttribute(I, 1)); return g; }
export const thing = (g, m) => { const o = new THREE.Mesh(g, m.main); o.frustumCulled = false; o.userData.m = m; o.matrixAutoUpdate = true; return o; };
// puffs: smoke, breath, snow dust. Each is a soft-edged painted patch that faces the lens; list = [x,y,z,size,alpha,grey,seed]
const puffV = /* glsl */`precision highp float; out float vHd; in vec4 aA; in vec3 aB; uniform mat4 uVP,uVP0; uniform vec3 uRi,uUp; out vec2 vQ; out vec3 vB; out vec4 vC,vC0; void main(){ vHd=0.; vQ=position.xy; vB=aB; vec3 w=aA.xyz+(uRi*position.x+uUp*position.y)*aA.w; vC=uVP*vec4(w,1.); vC0=uVP0*vec4(w,1.); gl_Position=vC; }`;
const puffF = /* glsl */`precision highp float; ${OUT} in vec2 vQ; in vec3 vB; uniform sampler2D tP; uniform vec3 uHor; void main(){ float n=texture(tP,vQ*.16+vB.z).b,m=texture(tP,vQ*.33+vB.z*1.7).r; float d=length(vQ)+(n-.5)*.9+(m-.5)*.35; float a=smoothstep(.72,.30,d)*vB.x; if(a<.004) discard; give(mix(vec3(.30,.33,.38),vec3(.93,.95,.97),vB.y+(n-.5)*.35),a); oV=vec4(0.); }`;
export class Puffs { constructor(n = 90) { this.n = n; const g = this.g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0]), 3)); g.setIndex([0, 1, 2, 0, 2, 3]); this.a = new THREE.InstancedBufferAttribute(new Float32Array(n * 4), 4); this.b = new THREE.InstancedBufferAttribute(new Float32Array(n * 3), 3); g.setAttribute('aA', this.a); g.setAttribute('aB', this.b); this.u = { ...U, uRi: { value: new THREE.Vector3() }, uUp: { value: new THREE.Vector3() } }; this.o = new THREE.Mesh(g, mk(puffV, puffF, this.u, {}, { transparent: true, depthWrite: false, side: THREE.DoubleSide })); this.o.frustumCulled = false; this.o.userData.late = 1; }
  set(list, cam) { list = list.slice(0, this.n); list.forEach((p, i) => { this.a.array.set(p.slice(0, 4), i * 4); this.b.array.set(p.slice(4, 7), i * 3); }); this.a.needsUpdate = this.b.needsUpdate = true; this.g.instanceCount = list.length; this.o.visible = list.length > 0; this.u.uRi.value.setFromMatrixColumn(cam.matrixWorld, 0); this.u.uUp.value.setFromMatrixColumn(cam.matrixWorld, 1); } }
// ---------- the lens
const fsV = `precision highp float; out vec2 v; void main(){ v=position.xy*.5+.5; gl_Position=vec4(position.xy,0.,1.); }`, H = `precision highp float; precision highp sampler2D; in vec2 v; out vec4 o; uniform sampler2D tC,tV,tM; uniform vec2 uR,uD; `;
const fmax = H + `uniform vec2 uS; void main(){ vec2 m=vec2(0.); float l=0.; for(int i=0;i<16;i++){ vec2 q=texture(tV,v+uD*(float(i)-7.5)).xy*uS; float k=dot(q,q); if(k>l){ l=k; m=q; } } o=vec4(m,0.,1.); }`;
const fnb = H + `void main(){ vec2 m=vec2(0.); float l=0.; for(int y=-1;y<=1;y++) for(int x=-1;x<=1;x++){ vec2 q=texture(tV,v+vec2(float(x),float(y))*uD).xy; float k=dot(q,q); if(k>l){ l=k; m=q; } } o=vec4(m,0.,1.); }`;
// motion blur after McGuire: every point gathers along the strongest movement near it, near things over far ones
const fmb = H + `uniform float uMx; float h(vec2 p){ return fract(52.9829189*fract(dot(p,vec2(.06711056,.00583715)))); } void main(){ vec4 c=texture(tC,v); vec2 n=texture(tM,v).xy; float L=length(n); if(L<.75){ o=c; return; } if(L>uMx) n*=uMx/L; L=min(L,uMx); vec3 me=texture(tV,v).xyz; float lm=max(length(me.xy*uR),.5),w=1.6/lm; vec4 s=vec4(c.rgb,1.)*w; float j=h(gl_FragCoord.xy)-.5; vec2 own=me.xy*uR; float lo=length(own); if(lo>uMx) own*=uMx/lo; if(lo<.5) own=n/L*.5; for(int i=0;i<16;i++){ float t=mix(-1.,1.,(float(i)+j+1.)/17.); bool od=(i&1)==1; vec2 q=v+(od?own:n)*t/uR; vec3 y=texture(tV,q).xyz; float d=abs(t)*(od?length(own):L),ly=max(length(y.xy*uR),.5); float fr=clamp(1.-(y.z-me.z)/(.03*me.z),0.,1.),bk=clamp(1.-(me.z-y.z)/(.03*me.z),0.,1.); float a=fr*clamp(1.-d/ly,0.,1.)+bk*clamp(1.-d/lm,0.,1.)+2.*(1.-smoothstep(.95*ly,1.05*ly,d))*(1.-smoothstep(.95*lm,1.05*lm,d)); s+=vec4(texture(tC,q).rgb,1.)*a; } o=vec4(s.rgb/s.w,c.a); }`;
const fdof = H + `uniform vec2 uDof; uniform float uMaxC; float coc(float z){ return clamp(abs(1./uDof.x-1./max(z,.05))*uDof.y-.35,0.,uMaxC); } void main(){ vec3 c=texture(tC,v).rgb; float z=texture(tV,v).z,k=coc(z); float mx=k; for(int i=0;i<4;i++){ vec2 q=vec2(float(i&1)*2.-1.,float(i>>1)*2.-1.)*uMaxC*.6; float zz=texture(tV,v+q/uR).z; if(zz<z) mx=max(mx,coc(zz)); } if(mx<.6){ o=vec4(c,1.); return; } vec4 s=vec4(c,1.); for(int i=1;i<22;i++){ float r=sqrt(float(i)/21.)*mx,a=float(i)*2.39996; vec2 q=v+vec2(cos(a),sin(a))*r/uR; float zz=texture(tV,q).z,kk=zz>z+.02*z?min(coc(zz),k+.5):coc(zz); float w=smoothstep(r-1.,r+1.,kk+.5); s+=vec4(texture(tC,q).rgb,1.)*w; } o=vec4(s.rgb/s.w,1.); }`;
const ffin = H + `uniform vec4 uG; uniform sampler2D tP; void main(){ vec3 c=texture(tC,v).rgb; vec2 q=v-.5; c=mix(c,c*vec3(.80,.84,.94),smoothstep(.30,.95,dot(q,q)*2.1)*uG.x); float l=dot(c,vec3(.3,.59,.11)); c=mix(vec3(l),c,uG.y); c=(c-.5)*uG.z+.5; c=mix(c*vec3(.94,.98,1.07),c*vec3(1.04,1.0,.95),smoothstep(.15,.75,l)); c*=uG.w; c+=(fract(sin(dot(gl_FragCoord.xy,vec2(12.9898,78.233)))*43758.5453)-.5)/255.; o=vec4(clamp(c,0.,1.),1.); }`;
// a grown place carries its own hour (userData.mood), lamps and moving things (tick): worn while it is seen, then put back
const MOODS = ['uKey', 'uKeyC', 'uShC', 'uSkyC', 'uHor', 'uZen', 'uBnc', 'uRim', 'uFog'];
function wearMood(scene, cam) { let M = null; const ticks = [], lamps = []; scene.updateMatrixWorld(); scene.traverseVisible(o => { if (o.userData.mood && !M) M = o.userData; if (o.userData.tick) ticks.push(o); if (o.userData.lamps) lamps.push(o); });
  for (const o of ticks) o.userData.tick(U.uTime.value, cam);
  for (let i = 0; i < 6; i++) U.uL.value[i].w = 0;
  const ls = lamps.flatMap(o => o.userData.lamps(U.uTime.value)); ls.sort((a, b) => b.reach * (b.c[0] + b.c[1]) - a.reach * (a.c[0] + a.c[1])); ls.slice(0, 6).forEach((l, i) => { U.uL.value[i].set(l.p[0], l.p[1], l.p[2], l.reach); U.uLC.value[i].set(...l.c); });
  if (!M) return () => { for (let i = 0; i < 6; i++) U.uL.value[i].w = 0; };
  const was = MOODS.map(k => U[k].value.clone ? U[k].value.clone() : U[k].value);
  for (const k of MOODS) { const v = M.mood[k]; if (v === undefined) continue; if (k === 'uFog') U[k].value = v; else if (k === 'uKey') U[k].value.set(...v).normalize(); else U[k].value.set(...v); }
  return () => { MOODS.forEach((k, i) => { if (k === 'uFog') U[k].value = was[i]; else U[k].value.copy(was[i]); }); for (let i = 0; i < 6; i++) U.uL.value[i].w = 0; }; }
export class Lens { constructor(R, W, H2, o = {}) { this.R = R; this.W = W; this.H = H2; const n = THREE.NearestFilter, l = THREE.LinearFilter, rt = (w, h, t = THREE.UnsignedByteType, f = l) => new THREE.WebGLRenderTarget(w, h, { type: t, minFilter: f, magFilter: f, depthBuffer: false });
    this.g = new THREE.WebGLRenderTarget(W, H2, { count: 2, samples: o.aa ?? 4, minFilter: l, magFilter: l, depthBuffer: true }); this.g.textures[1].type = THREE.HalfFloatType; this.g.textures[1].minFilter = this.g.textures[1].magFilter = n;
    const sz = this.sz = o.shadow ?? 2048; this.s = new THREE.WebGLRenderTarget(sz, sz, { depthBuffer: true, minFilter: n, magFilter: n }); this.s.depthTexture = new THREE.DepthTexture(sz, sz, THREE.UnsignedIntType); U.tSh.value = this.s.depthTexture; U.uShT.value = 1 / sz;
    this.tw = Math.ceil(W / 16); this.th = Math.ceil(H2 / 16); this.m1 = rt(this.tw, H2, THREE.HalfFloatType, n); this.m2 = rt(this.tw, this.th, THREE.HalfFloatType, n); this.m3 = rt(this.tw, this.th, THREE.HalfFloatType, n); this.a = rt(W, H2); this.b = rt(W, H2);
    this.q = new THREE.Mesh(new THREE.PlaneGeometry(2, 2)); this.q.frustumCulled = false; this.qs = new THREE.Scene(); this.qs.add(this.q); this.qc = new THREE.Camera(); const u = e => ({ tC: { value: null }, tV: { value: null }, tM: { value: null }, tP: U.tP, uR: { value: new THREE.Vector2(W, H2) }, uD: { value: new THREE.Vector2() }, ...e }), f = (F, e = {}) => mk(fsV, F, u(e), {}, { depthTest: false, depthWrite: false });
    this.f = { max: f(fmax, { uS: { value: new THREE.Vector2(1, 1) } }), nb: f(fnb), mb: f(fmb, { uMx: { value: 30 } }), dof: f(fdof, { uDof: { value: new THREE.Vector2(5, 0) }, uMaxC: { value: 9 } }), fin: f(ffin, { uG: { value: new THREE.Vector4(0.8, 1.06, 1.08, 1) } }) }; this.sky = new THREE.Mesh(new THREE.SphereGeometry(900, 24, 16), mk(`precision highp float; uniform mat4 uVP,uVP0; uniform vec3 uEye; out vec3 vW; out vec4 vC,vC0; out float vHd; void main(){ vHd=0.; vW=position+uEye; vC=uVP*vec4(vW,1.); vC0=uVP0*vec4(vW,1.); gl_Position=vC; }`, skyF, U, {}, { side: THREE.BackSide, depthWrite: false })); this.sky.frustumCulled = false; this.sky.renderOrder = -9; this.lc = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1); }
  pass(m, to, set) { for (const k in set) { const t = m.uniforms[k].value; t && t.isVector2 ? t.set(...set[k]) : t && t.isVector4 ? t.set(...set[k]) : m.uniforms[k].value = set[k]; } this.q.material = m; this.R.setRenderTarget(to); this.R.render(this.qs, this.qc); }
  // one picture. sh = { at:[x,y,z], r: half size of the shadowed piece of the place }, dof = { z, k }
  draw(scene, cam, { sh, dof, grade, mb = 1, blur = 30, noink = 0 } = {}) { const back = wearMood(scene, cam); const R = this.R, L = this.lc, all = []; scene.traverse(o => { if (o.isMesh && o.userData.m) all.push(o); }); const late = []; scene.traverse(o => { if (o.userData.late) late.push([o, o.visible]); });
    const r = sh.r, k = U.uKey.value, c = new THREE.Vector3(...sh.at); L.left = -r; L.right = r; L.top = r; L.bottom = -r; L.near = 0; L.far = r * 6 + 40; L.position.copy(c).addScaledVector(k, r * 3 + 20); L.up.set(0, 1, 0); L.lookAt(c); // the edge of the map stays on whole points, so shadows do not crawl
    L.updateMatrixWorld(true); const inv = L.matrixWorld.clone().invert(), o0 = new THREE.Vector3(0, 0, 0).applyMatrix4(inv), px = 2 * r / this.sz; L.position.addScaledVector(new THREE.Vector3().setFromMatrixColumn(L.matrixWorld, 0), (o0.x - Math.round(o0.x / px) * px)).addScaledVector(new THREE.Vector3().setFromMatrixColumn(L.matrixWorld, 1), (o0.y - Math.round(o0.y / px) * px)); L.updateMatrixWorld(true); L.updateProjectionMatrix(); U.uShM.value.multiplyMatrices(L.projectionMatrix, L.matrixWorldInverse.copy(L.matrixWorld).invert());
    const put = n => { for (const o of all) { const m = o.userData.m[n]; o.userData.vis ??= o.visible; if (n === 'sh' && o.userData.nosh) o.visible = false; else if (m) { o.material = m; o.visible = o.userData.vis; } else o.visible = false; } }; for (const o of all) o.userData.vis = o.visible; for (const [o] of late) o.visible = false;
    R.autoClear = true; this.sky.visible = false; U.tSh.value = null; put('sh'); R.setRenderTarget(this.s); R.setClearColor(0xffffff, 1); R.render(scene, L); U.tSh.value = this.s.depthTexture;
    U.uEye.value.setFromMatrixPosition(cam.matrixWorld); U.uFoc.value = 0.5 / Math.tan(cam.fov * Math.PI / 360) * 1.0; put('main'); if (!this.sky.parent) scene.add(this.sky); R.setClearColor(0x000000, 0); this.sky.visible = true; R.setRenderTarget(this.g); R.render(scene, cam); R.autoClear = false; this.sky.visible = false; if (!noink) { put('ink'); R.render(scene, cam); } for (const o of all) { o.visible = false; } for (const [o, v] of late) o.visible = v; R.render(scene, cam); R.autoClear = true; for (const o of all) { o.visible = o.userData.vis; } this.sky.visible = true;
    const C = this.g.textures[0], V = this.g.textures[1]; let now = C; if (mb) { this.pass(this.f.max, this.m1, { tV: V, uD: [1 / this.W, 0], uS: [this.W, this.H] }); this.pass(this.f.max, this.m2, { tV: this.m1.texture, uD: [0, 1 / this.H], uS: [1, 1] }); this.pass(this.f.nb, this.m3, { tV: this.m2.texture, uD: [1 / this.tw, 1 / this.th] }); this.pass(this.f.mb, this.a, { tC: now, tV: V, tM: this.m3.texture, uMx: blur }); now = this.a.texture; }
    if (dof && dof.k > 0) { this.pass(this.f.dof, this.b, { tC: now, tV: V, uDof: [dof.z, dof.k], uMaxC: dof.max || 9 }); now = this.b.texture; } this.pass(this.f.fin, null, { tC: now, uG: grade || [0.8, 1.06, 1.08, 1] }); back(); } }
