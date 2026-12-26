import * as THREE from 'three';
import { U } from './ink.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';

const STATES = {
  day: { grade: [1.035, 0, 0], glow: 0.4, beam: 0.04 },
  evening: { grade: [1.02, 1, 1], glow: 1.4, beam: 0.06 },
  night: { grade: [1.02, 1, 1], glow: 2.4, beam: 0.06 },
};
const UP = new THREE.Vector3(0, 1, 0), DOWN = new THREE.Vector3(0, -1, 0), ORIGIN = new THREE.Vector3(0, 0, 0);
const BIAS = new THREE.Matrix4().set(0.5, 0, 0, 0.5, 0, 0.5, 0, 0.5, 0, 0, 0.5, 0.5, 0, 0, 0, 1);
const clamp01 = v => Math.min(1, Math.max(0, v));
const smooth = (a, b, x) => { const t = clamp01((x - a) / (b - a)); return t * t * (3 - 2 * t); };

const QUAD_VS = `varying vec2 vUv; void main(){ vUv=uv; gl_Position=vec4(position.xy,0.0,1.0); }`;
const BLUR_FS = `uniform sampler2D tMap; uniform vec2 uStep; varying vec2 vUv;
void main(){ vec3 c=texture2D(tMap,vUv).rgb*0.2042;
 c+=(texture2D(tMap,vUv+uStep).rgb+texture2D(tMap,vUv-uStep).rgb)*0.1802;
 c+=(texture2D(tMap,vUv+uStep*2.0).rgb+texture2D(tMap,vUv-uStep*2.0).rgb)*0.1238;
 c+=(texture2D(tMap,vUv+uStep*3.0).rgb+texture2D(tMap,vUv-uStep*3.0).rgb)*0.0663;
 c+=(texture2D(tMap,vUv+uStep*4.0).rgb+texture2D(tMap,vUv-uStep*4.0).rgb)*0.0276;
 gl_FragColor=vec4(c,1.0); }`;
const DOWN_FS = `uniform sampler2D tMap; uniform vec2 uTex; varying vec2 vUv;
void main(){ vec3 c=texture2D(tMap,vUv+vec2(-uTex.x,-uTex.y)).rgb+texture2D(tMap,vUv+vec2(uTex.x,-uTex.y)).rgb+texture2D(tMap,vUv+vec2(-uTex.x,uTex.y)).rgb+texture2D(tMap,vUv+uTex).rgb; gl_FragColor=vec4(c*0.25,1.0); }`;
const SCREEN_FS = `uniform sampler2D tNear,tWide,tCore; uniform float uStr; varying vec2 vUv;
void main(){ vec2 px=1.5*vec2(dFdx(vUv.x),dFdy(vUv.y)); vec3 core=texture2D(tCore,vUv).rgb; core=max(core,max(max(texture2D(tCore,vUv+vec2(px.x,0.0)).rgb,texture2D(tCore,vUv-vec2(px.x,0.0)).rgb),max(texture2D(tCore,vUv+vec2(0.0,px.y)).rgb,texture2D(tCore,vUv-vec2(0.0,px.y)).rgb)));   // the ink line beside a lamp stays black
 vec3 halo=max(texture2D(tNear,vUv).rgb-core,vec3(0.0))*0.85+max(texture2D(tWide,vUv).rgb-core,vec3(0.0))*0.55; gl_FragColor=vec4(clamp(halo*uStr,0.0,1.0),1.0); }`;
const BEAM_VS = `attribute float aWeight; varying vec3 vW; varying float vWgt; varying vec3 vNv; varying vec3 vVv; varying vec3 vNo;
void main(){ vec4 wp=modelMatrix*vec4(position,1.0); vec4 mv=viewMatrix*wp; vW=wp.xyz; vWgt=aWeight; vNv=normalMatrix*normal; vVv=-mv.xyz; vNo=normal; gl_Position=projectionMatrix*mv; }`;
const BEAM_FS = `uniform vec3 uColor,uAt,uDir,uU,uV; uniform vec2 uHalf; uniform float uLen,uStrength,uKind; varying vec3 vW; varying float vWgt; varying vec3 vNv; varying vec3 vVv; varying vec3 vNo;
void main(){ vec3 q=vW-uAt; float along=clamp(dot(q,uDir)/max(uLen,0.001),0.0,1.0);
 float fade=smoothstep(0.0,0.12,along)*(1.0-smoothstep(0.45,0.85,along));
 float ndv=abs(dot(normalize(vNv),normalize(vVv))); float edge=pow(smoothstep(0.0,0.7,ndv),1.3);
 if(uKind>0.5){ vec2 s=vec2(dot(q,uU),dot(q,uV))/max(uHalf,vec2(0.001)); vec3 no=normalize(vNo); float ac=abs(no.y)>0.7?max(abs(s.x),abs(s.y)):(abs(no.x)>abs(no.z)?abs(s.y):abs(s.x)); edge*=pow(1.0-smoothstep(0.3,1.0,ac),1.2); }
 else { float sn=sqrt(max(0.0,1.0-ndv*ndv)); edge=pow(1.0-smoothstep(0.45,0.98,sn),1.3); }   // across the cone's width, not at its wall
 vec3 vd=normalize(vW-cameraPosition); fade*=1.0-smoothstep(0.72,0.96,abs(dot(vd,uDir)));
 gl_FragColor=vec4(uColor*vWgt*uStrength*fade*edge,1.0); }`;

function shellGeo(make) {
  const factors = [0.45, 0.72, 1.0], weights = [0.50, 0.32, 0.18];
  const gs = factors.map((f, i) => { const g = make(f), n = g.getAttribute('position').count; g.setAttribute('aWeight', new THREE.BufferAttribute(new Float32Array(n).fill(weights[i]), 1)); return g; });
  return mergeGeometries(gs, false);
}
const coneGeo = shellGeo(s => { const g = new THREE.ConeGeometry(s, 1, 48, 1, true); g.translate(0, -0.5, 0); return g; });
const boxGeo = shellGeo(s => { const g = new THREE.BoxGeometry(2 * s, 1, 2 * s); g.translate(0, 0.5, 0); return g; });

const beamGroup = new THREE.Group();
const beamSlots = [0, 1].map(() => {
  const material = new THREE.ShaderMaterial({
    vertexShader: BEAM_VS, fragmentShader: BEAM_FS, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.FrontSide, toneMapped: false,
    uniforms: { uColor: { value: new THREE.Color(1, 1, 1) }, uAt: { value: new THREE.Vector3() }, uDir: { value: new THREE.Vector3(0, -1, 0) }, uU: { value: new THREE.Vector3(1, 0, 0) }, uV: { value: new THREE.Vector3(0, 1, 0) }, uHalf: { value: new THREE.Vector2(1, 1) }, uKind: { value: 0 }, uLen: { value: 1 }, uStrength: { value: 0 } },
  });
  const mesh = new THREE.Mesh(coneGeo, material); mesh.frustumCulled = false; mesh.visible = false; beamGroup.add(mesh);
  return { mesh, material };
});

const quadScene = new THREE.Scene(), quadCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), null); quad.frustumCulled = false; quadScene.add(quad);
const makeQuad = (fragmentShader, uniforms, blending) => new THREE.ShaderMaterial({ vertexShader: QUAD_VS, fragmentShader, uniforms, depthTest: false, depthTest: false, depthWrite: false, transparent: !!blending, blending: blending ? THREE.CustomBlending : THREE.NoBlending, blendEquation: THREE.AddEquation, blendSrc: THREE.OneMinusDstColorFactor, blendDst: THREE.OneFactor, blendSrcAlpha: THREE.OneFactor, blendDstAlpha: THREE.ZeroFactor, toneMapped: false });
const blurMat = makeQuad(BLUR_FS, { tMap: { value: null }, uStep: { value: new THREE.Vector2() } });
const downMat = makeQuad(DOWN_FS, { tMap: { value: null }, uTex: { value: new THREE.Vector2() } });
const screenMat = makeQuad(SCREEN_FS, { tNear: { value: null }, tWide: { value: null }, tCore: { value: null }, uStr: { value: 0 } }, true);

let RT = null;
function targets(R) {
  const v = new THREE.Vector2(); R.getDrawingBufferSize(v); const W = Math.max(2, Math.floor(v.x)), H = Math.max(2, Math.floor(v.y));
  if (RT && RT.W === W && RT.H === H) return RT;
  if (RT) for (const t of RT.all) t.dispose();
  const hw = Math.max(2, Math.floor(W / 2)), hh = Math.max(2, Math.floor(H / 2)), qw = Math.max(2, Math.floor(W / 4)), qh = Math.max(2, Math.floor(H / 4));
  const mk = (w, h) => { const t = new THREE.WebGLRenderTarget(w, h, { minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, format: THREE.RGBAFormat, type: THREE.UnsignedByteType, depthBuffer: true, stencilBuffer: false, generateMipmaps: false }); return t; };
  const mirror = mk(hw, hh), core = mk(hw, hh), ga = mk(hw, hh), gb = mk(hw, hh), wa = mk(qw, qh), wb = mk(qw, qh);
  RT = { W, H, hw, hh, qw, qh, mirror, core, ga, gb, wa, wb, all: [mirror, core, ga, gb, wa, wb] };
  return RT;
}

function gradeColor(c, g) {
  const l = 0.299 * c.r + 0.587 * c.g + 0.114 * c.b, d = g[1] * (1 - smooth(0.12, 0.62, l)), w = g[2] * smooth(0.58, 0.92, l);
  const r = (c.r - 0.5) * g[0] + 0.5 - 0.008 * d + 0.014 * w;
  const gg = (c.g - 0.5) * g[0] + 0.5 + 0.002 * d + 0.006 * w;
  const b = (c.b - 0.5) * g[0] + 0.5 + 0.016 * d - 0.008 * w;
  c.setRGB(clamp01(r), clamp01(gg), clamp01(b));
}

function mirrorCamera(cam) {
  const cp = new THREE.Vector3().setFromMatrixPosition(cam.matrixWorld), view = ORIGIN.clone().sub(cp);
  if (view.dot(UP) > 0) return null;
  view.reflect(UP).negate().add(ORIGIN);
  const rot = new THREE.Matrix4().extractRotation(cam.matrixWorld), lookAt = new THREE.Vector3(0, 0, -1).applyMatrix4(rot).add(cp), target = ORIGIN.clone().sub(lookAt);
  target.reflect(UP).negate().add(ORIGIN);
  const mc = cam.clone(); mc.position.copy(view); mc.up.set(0, 1, 0).applyMatrix4(rot).reflect(UP); mc.lookAt(target);
  mc.projectionMatrix.copy(cam.projectionMatrix); mc.projectionMatrixInverse.copy(cam.projectionMatrixInverse); mc.updateMatrixWorld(true); mc.matrixWorldInverse.copy(mc.matrixWorld).invert();
  const mat = BIAS.clone().multiply(mc.projectionMatrix).multiply(mc.matrixWorldInverse);
  return { camera: mc, mat };
}

function buildBeams(state) {
  while (beamGroup.children.length && beamGroup.parent) beamGroup.parent.remove(beamGroup);
  const cfg = STATES[state], n = Math.min(2, Math.max(0, Math.floor(U.uPN.value))); let any = false;
  for (let i = 0; i < 2; i++) {
    const slot = beamSlots[i], mesh = slot.mesh, material = slot.material; mesh.visible = false;
    if (i >= n) continue;
    const pa = U.uPA.value[i], pb = U.uPB.value[i], pc = U.uPC.value[i], pd = U.uPD.value[i], pe = U.uPE.value[i], kind = pa.w;
    if (kind > 1.5 || pe.w <= 0.001 || (state === 'day' && kind < 0.5)) continue;   // no lamp cone by day; a window shaft may still show
    const at = new THREE.Vector3(pa.x, pa.y, pa.z), dir = new THREE.Vector3(pb.x, pb.y, pb.z).normalize();
    let len = dir.y < -1e-3 ? -at.y / dir.y : 5; if (!(len > 0.05)) len = 5;
    const col = new THREE.Color().setRGB(pe.x, pe.y, pe.z), mx = Math.max(col.r, col.g, col.b); if (mx > 1e-4) col.multiplyScalar(1 / mx); else col.setRGB(1, 1, 1);
    if (kind < 0.5) {
      const cosA = Math.min(0.999, Math.max(0.05, pb.w)), rad = len * Math.tan(Math.acos(cosA));
      material.uniforms.uKind.value = 0;
      mesh.geometry = coneGeo; mesh.matrixAutoUpdate = true; mesh.position.copy(at); mesh.quaternion.setFromUnitVectors(DOWN, dir); mesh.scale.set(rad, len, rad); mesh.updateMatrix();
    } else {
      const u0 = new THREE.Vector3(pc.x, pc.y, pc.z).normalize(), v0 = new THREE.Vector3(pd.x, pd.y, pd.z).normalize();
      const u = u0.clone().addScaledVector(dir, -u0.dot(dir)); if (u.lengthSq() < 1e-6) u.copy(new THREE.Vector3(1, 0, 0).addScaledVector(dir, -dir.x)); u.normalize();
      const v = v0.clone().addScaledVector(dir, -v0.dot(dir)); v.addScaledVector(u, -v.dot(u)); if (v.lengthSq() < 1e-6) v.crossVectors(dir, u); v.normalize();
      material.uniforms.uU.value.copy(u); material.uniforms.uV.value.copy(v); material.uniforms.uHalf.value.set(Math.max(0.01, pb.w), Math.max(0.01, pc.w)); material.uniforms.uKind.value = 1;
      const X = u.multiplyScalar(Math.max(0.01, pb.w)), Y = dir.clone().multiplyScalar(len), Z = v.multiplyScalar(Math.max(0.01, pc.w));
      const mat = new THREE.Matrix4().makeBasis(X, Y, Z); if (mat.determinant() < 0) mat.makeBasis(X.negate(), Y, Z); mat.setPosition(at);
      mesh.geometry = boxGeo; mesh.matrixAutoUpdate = false; mesh.matrix.copy(mat); mesh.matrixWorldNeedsUpdate = true;
    }
    material.uniforms.uColor.value.copy(col); material.uniforms.uAt.value.copy(at); material.uniforms.uDir.value.copy(dir); material.uniforms.uLen.value = len; material.uniforms.uStrength.value = cfg.beam;
    mesh.visible = true; any = true;
  }
  return any;
}

function quadDraw(R, material, target, clear = false) {
  quad.material = material; R.setRenderTarget(target); R.autoClear = clear; R.render(quadScene, quadCam);
}
function blurPair(R, src, dst, radius, tw, th) {
  const spacing = radius / 4;
  blurMat.uniforms.tMap.value = src.texture; blurMat.uniforms.uStep.value.set(spacing / tw, 0); quadDraw(R, blurMat, dst);
  blurMat.uniforms.tMap.value = dst.texture; blurMat.uniforms.uStep.value.set(0, spacing / th); quadDraw(R, blurMat, src);
}
function restoreMarked(list, nm) { for (const [m, v] of list) m.visible = v; }

export function lit(R, scene, cam, o = {}) {
  if (o && o.on === false) { R.render(scene, cam); return; }
  const state = STATES[o && o.state] ? o.state : 'day', cfg = STATES[state], T = targets(R);
  const oldTarget = R.getRenderTarget(), oldAutoClear = R.autoClear, oldACC = R.autoClearColor, oldACD = R.autoClearDepth, oldACS = R.autoClearStencil;
  const oldColor = new THREE.Color(); R.getClearColor(oldColor); const oldAlpha = R.getClearAlpha();
  const oldShadowAuto = R.shadowMap.autoUpdate, oldShadowNeed = R.shadowMap.needsUpdate;
  const oldU = { only: U.uOnlyGlow.value, mon: U.uMirrorOn.value, mmap: U.uMirrorMap.value, mmat: U.uMirrorMat.value.clone(), grade: U.uGrade.value.clone() };
  const bg = scene.background, bgCopy = bg && bg.isColor ? bg.clone() : null;
  const marked = [], oldVis = [], oldMatK = new Map();
  let baseInfo = null, beamsIn = false;
  try {
    scene.updateMatrixWorld(true); cam.updateMatrixWorld(true); cam.matrixWorldInverse.copy(cam.matrixWorld).invert();
    const frustum = new THREE.Frustum().setFromProjectionMatrix(new THREE.Matrix4().multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse));
    let mirrorHit = false;
    scene.traverseVisible(m => {
      if (!m.isMesh || !(m.userData.mirror > 0) || !m.material || !m.material.uniforms || !m.material.uniforms.uMirrorK) return;
      marked.push(m); if (!m.geometry.boundingSphere) m.geometry.computeBoundingSphere();
      if (frustum.intersectsObject(m)) mirrorHit = true;
    });
    for (const m of marked) { if (!oldMatK.has(m.material)) oldMatK.set(m.material, m.material.uniforms.uMirrorK.value); m.material.uniforms.uMirrorK.value = m.userData.mirror; }
    R.autoClear = true; R.autoClearColor = true; R.autoClearDepth = true; R.autoClearStencil = true; R.setClearColor(0x000000, 1);
    U.uOnlyGlow.value = 0; U.uMirrorOn.value = 0; U.uGrade.value.set(1, 0, 0, 0);

    const mi = mirrorHit ? mirrorCamera(cam) : null;
    if (mi) {
      for (const m of marked) { oldVis.push([m, m.visible]); m.visible = false; }
      scene.background = null; R.setRenderTarget(T.mirror); R.autoClear = true; R.render(scene, mi.camera);
      restoreMarked(oldVis, 'mirror');
      U.uMirrorOn.value = 1; U.uMirrorMap.value = T.mirror.texture; U.uMirrorMat.value.copy(mi.mat);
    } else { U.uMirrorOn.value = 0; U.uMirrorMap.value = null; }
    if (mi && oldShadowAuto) R.shadowMap.autoUpdate = false;      // the mirror's drawing made this frame's shadows already

    if (bgCopy) gradeColor(bg, cfg.grade); scene.background = bg;
    U.uGrade.value.set(cfg.grade[0], cfg.grade[1], cfg.grade[2], 1);
    if (buildBeams(state)) { scene.add(beamGroup); beamsIn = true; }
    R.setRenderTarget(null); R.autoClear = true; R.render(scene, cam);
    if (oldShadowAuto) R.shadowMap.autoUpdate = false;            // the glow's drawing needs no new ones
    baseInfo = { ...R.info.render }; delete baseInfo.frame;      // three.js sends a body to the graphics card once a number of `frame`: turned back, the next picture keeps the old pose
    if (beamsIn) { scene.remove(beamGroup); beamsIn = false; }

    U.uOnlyGlow.value = 1; U.uMirrorOn.value = 0; U.uGrade.value.w = 0; scene.background = null;
    R.setRenderTarget(T.ga); R.autoClear = true; R.render(scene, cam);
    downMat.uniforms.tMap.value = T.ga.texture; downMat.uniforms.uTex.value.set(0, 0); quadDraw(R, downMat, T.core);   // the sharp glow, kept so the halo alone is laid over it
    R.autoClear = false;
    blurPair(R, T.ga, T.gb, 10 * T.hh / 1080, T.hw, T.hh);
    downMat.uniforms.tMap.value = T.ga.texture; downMat.uniforms.uTex.value.set(0.5 / T.hw, 0.5 / T.hh); quadDraw(R, downMat, T.wa);
    blurPair(R, T.wa, T.wb, 60 * T.qh / 1080, T.qw, T.qh);
    screenMat.uniforms.tNear.value = T.ga.texture; screenMat.uniforms.tWide.value = T.wa.texture; screenMat.uniforms.tCore.value = T.core.texture; screenMat.uniforms.uStr.value = cfg.glow * (state === 'night' && U.uLeadOn.value > 0.5 ? 2 / 3 : 1);   // LEADS: the halo at night is cut by a third, so the pools themselves, not their glow, carry the light
    R.autoClear = false; quadDraw(R, screenMat, null);
    if (baseInfo) Object.assign(R.info.render, baseInfo);
  } finally {
    if (beamsIn || beamGroup.parent) { beamGroup.parent?.remove(beamGroup); }
    restoreMarked(oldVis, 'f');
    for (const m of marked) m.visible = true;
    for (const [m, v] of oldMatK) m.uniforms.uMirrorK.value = v;
    scene.background = bg; if (bgCopy) bg.copy(bgCopy);
    U.uOnlyGlow.value = oldU.only; U.uMirrorOn.value = oldU.mon; U.uMirrorMap.value = oldU.mmap; U.uMirrorMat.value.copy(oldU.mmat); U.uGrade.value.copy(oldU.grade);
    R.shadowMap.autoUpdate = oldShadowAuto; R.shadowMap.needsUpdate = oldShadowNeed;
    R.setClearColor(oldColor, oldAlpha); R.autoClear = oldAutoClear; R.autoClearColor = oldACC; R.autoClearDepth = oldACD; R.autoClearStencil = oldACS;
    R.setRenderTarget(oldTarget);
  }
}
