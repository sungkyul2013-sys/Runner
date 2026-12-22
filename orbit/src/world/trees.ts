import * as THREE from 'three';
import type { Engine } from '../core/engine';
import { FullScreen, fsPass } from '../core/fs';
import { U, cam, tier } from '../core/shared';
import { CURVE, LIT, PREC } from '../core/glsl';
import { LayerPass, TexArray } from '../core/glx';
import { BASE, job } from './loader';
import { HALF, PR } from './build';
import { SPEC_T, ball, growTree, opFlora } from './flora';
/** Trees: grown meshes near the player, baked pictures of the same trees further out, and a canopy placed by the GPU to the horizon. */
const CH = 1024, NS = 8, NF = 8;
/** season: leaf layer and colour of every species */
export const SEASONS: Record<string, number[][]> = { // layer, colour of one tree, colour of the next
  autumn: [[0, .92, .95, .9, 2.5, .92, .5], [1, 1, 1, 1, .8, .92, .9], [0, 2.3, .6, .5, 3.1, .85, .45], [3, 1, 1, 1, 1.15, 1.05, 1], [4, 1, 1, 1, 1.2, 1.1, 1], [5, 1, 1, 1, 1.1, 1.05, 1], [6, 1, 1, 1, 2.7, 1.15, .6], [7, 1, 1, 1, 1.15, 1.9, .9]],
  summer: [[0, 1, 1, 1, .85, .95, 1], [1, .22, .42, .7, .2, .36, .6], [0, .8, .85, .9, .7, .8, .9], [3, 1, 1, 1, 1.1, 1.05, 1], [4, 1, 1, 1, 1.2, 1.1, 1], [5, 1, 1, 1, 1.1, 1.05, 1], [6, 1, 1, 1, .9, 1, 1], [7, .28, 2.3, 1.4, .24, 2, 1.3]],
  spring: [[0, 1.2, 1.35, .9, 1.4, 1.5, .9], [1, .32, .6, .7, .36, .66, .7], [2, 1, 1, 1, 1.05, .93, .95], [3, 1.5, 1.35, .9, 1.1, 1.1, 1], [4, 1, 1, 1, 1.2, 1.1, 1], [5, 1.1, 1.15, 1, 1.1, 1.05, 1], [6, 1.5, 1.6, 1, 1.2, 1.3, 1], [7, .5, 3.2, 1.4, 1, .9, 1]],
};
const HEMI = /* glsl */ `
vec2 hemiEnc(vec3 d){ d.y = max(d.y,0.); d /= abs(d.x)+d.y+abs(d.z); return vec2(d.x+d.z, d.x-d.z)*.5+.5; }
vec3 hemiDec(vec2 u){ u = u*2.-1.; vec2 p = vec2(u.x+u.y, u.x-u.y)*.5; return normalize(vec3(p.x, 1.-abs(p.x)-abs(p.y)+1e-4, p.y)); }
void hemiBasis(vec3 d, out vec3 r, out vec3 u){ r = d.y > .999 ? vec3(1.,0.,0.) : normalize(cross(vec3(0.,1.,0.),d)); u = cross(d,r); }
vec3 rotY(vec3 q, float a){ float c = cos(a), s = sin(a); return vec3(q.x*c+q.z*s, q.y, -q.x*s+q.z*c); }`;
/** light on leaves: wrapped sun, light shining through, sky with crown shading */
const LEAF = LIT + /* glsl */ `
vec3 leafLight(vec3 alb, vec3 n, vec3 p, vec3 v, float ao, float sh, float thru, float rough){
  vec2 m = sunMask(p); sh *= m.x*m.y; vec3 sunC = uSunE*transmittance((uCamAlt+p.y)*.001, uSunDir.y); float nl = dot(n,uSunDir);
  float front = saturate((nl+.3)/1.3), back = saturate(-nl*.8+.25)*thru*pow(saturate(dot(-v,uSunDir)*.5+.62),2.); vec3 h = normalize(v+uSunDir); float a = rough*rough, nv = max(dot(n,v),.05);
  vec3 c = alb/PI*sunC*sh*(front*mix(1.,ao,.55)) + alb*vec3(1.35,1.2,.5)/PI*sunC*sh*back*1.15 + vec3(.04)*sunC*sh*min(D_GGX(saturate(dot(n,h)),a)*V_Smith(nv,max(nl,.05),a),6.)*saturate(nl)*thru*.6;
  vec4 oc = skyOcc(p+vec3(0.,1.5,0.)); float vis = saturate(.5*oc.w+dot(oc.xyz,n)); vec3 lb = bounce(sunC, oc.w, m.y); vec3 amb = ambientCube(normalize(vec3(n.x,abs(n.y)*.7+.5,n.z)))*vis+lb*(1.-vis)*.8; vec3 am2 = ambientCube(vec3(0.,1.,0.))*vis*.28*thru;
  return c + alb*(amb*ao+am2*ao*ao+lamps(p,n)*(.6+.4*ao));
}`;
const INST = /* glsl */ `
in vec4 iA; in vec4 iB; uniform float uCamAlt, uTime; uniform vec2 uWind; // place+turn; scale, tint, fade, species`;
const MV = PREC + 'invariant gl_Position;' + CURVE + INST + HEMI + /* glsl */ `
in vec4 aT; in vec4 aX; out vec3 vP; out vec3 vR; out vec3 vN; out vec3 vT; out vec3 vX; flat out float vF;
void main(){
  vec3 q = position*iB.x; float ph = iA.x*.13+iA.z*.17+iB.y*6.; vec2 wd = uWind*.11; float gust = sin(uTime*.7+ph)*.5+sin(uTime*1.37+ph*1.7)*.3+.6; vec3 p = rotY(q,iA.w); p.xz += wd*aX.y*gust*(.16*iB.x+.1); float fl = aX.z*(.018+.022*length(wd)); p += vec3(sin(uTime*3.1+aT.w*40.+ph),sin(uTime*3.7+aT.w*70.)*.7,cos(uTime*2.7+aT.w*50.+ph))*fl;
  vP = modelMatrix[3].xyz+iA.xyz+p; vN = rotY(normal,iA.w); vT = aT.xyz; vX = vec3(aX.x,iB.y,aX.z); vF = iB.z; vR = curve(vP,uCamAlt); gl_Position = projectionMatrix*viewMatrix*vec4(vR,1.); }`;
const DITH = `float ign(vec2 p){ return fract(52.9829189*fract(dot(p,vec2(.06711056,.00583715)))); }
void fade(float f){ float d = ign(floor(gl_FragCoord.xy)); if (f >= 0. ? d > f : d < -f) discard; }`;
const MF = LEAF + DITH + /* glsl */ `
uniform sampler2DArray uLf; uniform vec4 uLeaf; uniform vec3 uLeafB; uniform float uBark, uA2; in vec3 vP; in vec3 vR; in vec3 vN; in vec3 vT; in vec3 vX; flat in float vF; layout(location=0) out vec4 o;
void main(){
  if (vF < 1. && vF > -1.) fade(vF); float dist = length(vP), cov = 1.; vec3 v = -vP/dist, n = normalize(vN), alb; float sh = sunShadow(vP, n*.6), thru, r;
  if (vT.z < .5) { vec3 uv = vec3(vT.x,1.-vT.y,uLeaf.x); vec2 dx = dFdx(vT.xy)*vec2(textureSize(uLf,0).xy), dy = dFdy(vT.xy)*vec2(textureSize(uLf,0).xy); float lod = max(0.,.5*log2(max(dot(dx,dx),dot(dy,dy)))-.6); vec4 c = textureLod(uLf, uv, lod); cov = c.a*(1.+min(lod,4.)*.1); cov = saturate((cov-.42)/clamp(fwidth(cov),.04,.7)+.5); if (cov < mix(.5,.12,uA2)) discard;
    alb = c.rgb*mix(uLeaf.yzw,uLeafB,smoothstep(.25,.9,fract(vX.y*7.31)))*mix(vec3(.82,.88,.84),vec3(1.15,1.07,1.02),vX.y); thru = 1.; r = .5; if (dot(n,v) < -.35) n = -n; }
  else { vec4 c = texture(uLf, vec3(vT.xy,8.+uBark)); alb = c.rgb*mix(.8,1.1,vX.y); alb = mix(alb, vec3(.05,.065,.025), smoothstep(.55,.75,vnoise(vP.xz*0.+vT.xy*3.))*.35); thru = 0.; r = .9; vec2 g = vec2(dFdx(dot(c.rgb,vec3(.4))),dFdy(dot(c.rgb,vec3(.4)))); n = normalize(n-(normalize(dFdx(vP)+1e-6)*g.x+normalize(dFdy(vP)+1e-6)*g.y)*3.); }
  o = vec4(applyAP(leafLight(alb, n, vP, v, vX.x, sh, thru, r), vR), uA2 > .5 ? cov : encD(vR)); }`;
const SV = PREC + INST + HEMI + `in vec4 aT; in vec4 aX; out vec3 vT; void main(){ vec3 q = rotY(position*iB.x,iA.w); vT = aT.xyz; gl_Position = projectionMatrix*viewMatrix*vec4(modelMatrix[3].xyz+iA.xyz+q,1.); }`;
const SF = PREC + `uniform sampler2DArray uLf; uniform vec4 uLeaf; in vec3 vT; out vec4 o; void main(){ if (vT.z < .5 && texture(uLf, vec3(vT.x,1.-vT.y,uLeaf.x)).a < .4) discard; o = vec4(1.); }`;
/** baked pictures: 6x6 directions over the upper half of the sphere, 4x2 species */
const N6 = 6;
const PIC = HEMI + /* glsl */ `
uniform vec4 uBall[8]; out vec2 vU; flat out vec2 vO; out vec2 vL;
vec3 picture(vec3 c, vec3 dl, float sp, float rot, vec2 q, out float R){ // corner of the card, in world axes
  vec2 f = floor(hemiEnc(rotY(dl,-rot))*${N6 - 1}.+.5); vec3 d = hemiDec(f/${N6 - 1}.), r, u; hemiBasis(d,r,u); R = uBall[int(sp)].y; vO = (vec2(mod(sp,4.),floor(sp*.25))*${N6}.+f); vU = q*.5+.5; vL = q; return rotY(r*q.x+u*q.y,rot)*R; }`;
const BV = PREC + 'invariant gl_Position;' + CURVE + INST + PIC + /* glsl */ `
uniform vec3 uFrom; out vec3 vP; out vec3 vR; out vec3 vX; flat out float vF; flat out float vA;
void main(){ int s = int(iB.w); vec3 c = modelMatrix[3].xyz+iA.xyz+vec3(0.,uBall[s].x*iB.x,0.); float R; vec3 k = picture(c, uFrom.y > 0. ? uFrom : normalize(-c), iB.w, iA.w, position.xy, R); vP = c+k*iB.x; vF = iB.z; vA = iA.w; vX = vec3(iB.y,iB.w,R*iB.x); vR = curve(vP,uCamAlt); gl_Position = projectionMatrix*viewMatrix*vec4(uFrom.y > 0. ? vP : vR,1.); }`;
const ATLAS = /* glsl */ `
uniform sampler2D uPc, uPn; uniform vec4 uTint[8]; uniform vec3 uTinB[8]; uniform float uA2; in vec2 vU; flat in vec2 vO; in vec2 vL;
vec4 pick(sampler2D t, float lod){ vec2 u = clamp(vU,.012,.988); return textureLod(t, (vO+u)/vec2(${4 * N6}.,${2 * N6}.), lod); }
float lodOf(sampler2D t){ vec2 s = vec2(textureSize(t,0))/vec2(${4 * N6}.,${2 * N6}.), a = dFdx(vU)*s, b = dFdy(vU)*s; return clamp(.5*log2(max(dot(a,a),dot(b,b)))-.35,0.,3.2); }`;
const BF = LEAF + DITH + HEMI + ATLAS + /* glsl */ `
in vec3 vP; in vec3 vR; in vec3 vX; flat in float vF; flat in float vA; layout(location=0) out vec4 o;
void main(){
  if (vF < 1. && vF > -1.) fade(vF); float l = lodOf(uPc); vec4 c = pick(uPc,l); float a = c.a*(1.+l*.1); a = saturate((a-.42)/clamp(fwidth(a),.05,.8)+.5); if (a < mix(.5,.12,uA2)) discard; vec4 m = pick(uPn,l); vec3 n = normalize(rotY(m.xyz*2.-1.+1e-4,vA)); float dist = length(vP); vec3 v = -vP/dist, alb = c.rgb*c.rgb*mix(uTint[int(vX.y)].rgb,uTinB[int(vX.y)],smoothstep(.25,.9,fract(vX.x*7.31)))*mix(vec3(.82,.88,.84),vec3(1.15,1.07,1.02),vX.x);
  vec3 q = vP+uSunDir*vX.z*.35+n*vX.z*.25; o = vec4(applyAP(leafLight(alb, n, vP, v, m.a, sunShadow(q,vec3(0.)), .85, .6), vR), uA2 > .5 ? a : encD(vR)); }`;
/** second pass: the edge samples kept by the first one get their distance */
const AF = PREC + 'in vec3 vR; layout(location=0) out vec4 o; void main(){ o = vec4(0.,0.,0.,encD(vR)); }';
const BD = PREC + ATLAS + 'out vec4 o; void main(){ if (pick(uPc,0.).a < .4) discard; o = vec4(1.); }';
// ---- bake
const KV = PREC + 'in vec4 aT; in vec4 aX; uniform vec4 uQ; uniform vec3 uRt, uUp, uDr; out vec3 vN; out vec3 vT; out float vA; void main(){ vec3 p = position-vec3(0.,uQ.x,0.); vN = normal; vT = aT.xyz; vA = aX.x; gl_Position = vec4(dot(p,uRt)/uQ.y, dot(p,uUp)/uQ.y, -dot(p,uDr)/(uQ.y*2.), 1.); }';
const KF = PREC + `uniform sampler2DArray uLf; uniform vec4 uLeaf; uniform float uBark; uniform vec3 uDr; in vec3 vN; in vec3 vT; in float vA; layout(location=0) out vec4 a; layout(location=1) out vec4 b; void main(){ vec4 c = vT.z < .5 ? texture(uLf, vec3(vT.x,1.-vT.y,uLeaf.x), -.5) : vec4(texture(uLf, vec3(vT.xy,8.+uBark)).rgb,1.); if (c.a < .42) discard; vec3 n = normalize(vN); if (vT.z < .5 && dot(n,uDr) < -.35) n = -n; a = vec4(sqrt(c.rgb),1.); b = vec4(n*.5+.5,vA); }`;
const DN = PREC + `uniform sampler2D uA, uB; uniform float uW; in vec2 vUv; out vec4 o; void main(){ ivec2 p = ivec2(gl_FragCoord.xy)*2; ivec2 s = textureSize(uA,0); vec4 c = vec4(0.); float w = 0.; for (int j=0;j<2;j++) for (int i=0;i<2;i++) { ivec2 q = (p%s)+ivec2(i,j); float a = texelFetch(uA,q,0).a; c += vec4((uW<.5?texelFetch(uA,q,0).rgb:texelFetch(uB,q,0).rgb),1.)*a; w += a; if (uW > .5) c.a += (texelFetch(uB,q,0).a-1.)*a; } float cov = w*.25;
  if (w < .5) { for (int j=-5;j<=5;j++) for (int i=-5;i<=5;i++) { ivec2 q = clamp((p%s)+ivec2(i,j)*2,ivec2(0),s-1); float a = texelFetch(uA,q,0).a/(1.+float(i*i+j*j)); c += vec4(uW<.5?texelFetch(uA,q,0).rgb:texelFetch(uB,q,0).rgb,uW<.5?1.:texelFetch(uB,q,0).a)*a; w += a; } }
  c /= max(w,1e-4); o = uW < .5 ? vec4(c.rgb,cov) : c; }`;
interface Pool { sp: number; m: THREE.Mesh; d: THREE.Mesh | null; a: Float32Array; b: THREE.InstancedInterleavedBuffer; n: number; max: number }
interface Plot { key: string; x: number; z: number; r: Float32Array | null; off: Uint32Array; busy: boolean; t: number; hy: Uint8Array | null; full: boolean }
export class Trees {
  private pools: { l0: Pool[]; l1: Pool[]; s: Pool[]; b: Pool; bs: Pool }; lf!: TexArray; private plots = new Map<string, Plot>(); private u: Record<string, THREE.IUniform>; private leafU: { value: THREE.Vector4 }[] = []; private tint: THREE.Vector4[] = Array.from({ length: 8 }, () => new THREE.Vector4(1, 1, 1, 0)); private tinB: THREE.Vector3[] = Array.from({ length: 8 }, () => new THREE.Vector3(1, 1, 1)); private leafB: { value: THREE.Vector3 }[] = []; private view = [1e9, 0, 0, 0, 0]; dirty = true; private tick = 0; private inflight = 0; private pc!: THREE.WebGLRenderTarget; private pn!: THREE.WebGLRenderTarget; ready = false; season = 'autumn'; private fr = new THREE.Frustum(); private M = new THREE.Matrix4(); private lod0: THREE.BufferGeometry[] = []; private lod1: THREE.BufferGeometry[] = []; near: Float32Array = new Float32Array(0); private cu = { value: new THREE.Vector3(0, -1, 0) }; private cs = { value: new THREE.Vector3(0, 1, 0) }; clear: { x: number; z: number; r: number }[] = [];
  constructor(private e: Engine) {
    this.u = { ...U, uLf: { value: null }, uPc: { value: null }, uPn: { value: null }, uTint: { value: this.tint }, uTinB: { value: this.tinB }, uA2: { value: tier.msaa ? 1 : 0 }, uBall: { value: SPEC_T.map((_, i) => new THREE.Vector4(...ball(i), 0, 0)) } };
    const geo = (sp: number, l: number) => { const t = growTree(sp, 3, l), g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(t.p), 3)); g.setAttribute('normal', new THREE.BufferAttribute(new Float32Array(t.n), 3)); g.setAttribute('aT', new THREE.BufferAttribute(new Float32Array(t.t), 4)); g.setAttribute('aX', new THREE.BufferAttribute(new Float32Array(t.x), 4)); g.setIndex(t.i); return g; };
    const mk = (v: string, f: string, o: any = {}, u = this.u) => new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: v, fragmentShader: f, uniforms: u, side: THREE.DoubleSide, ...o });
    const pool = (sp: number, g0: THREE.BufferGeometry, m: THREE.Material, max: number, to: THREE.Object3D, two: THREE.Material | null = null): Pool => { const a = new Float32Array(max * NF), b = new THREE.InstancedInterleavedBuffer(a, NF); b.setUsage(THREE.DynamicDrawUsage); const g = new THREE.InstancedBufferGeometry(); g.setIndex(g0.index); for (const k in g0.attributes) g.setAttribute(k, g0.getAttribute(k)); g.setAttribute('iA', new THREE.InterleavedBufferAttribute(b, 4, 0)); g.setAttribute('iB', new THREE.InterleavedBufferAttribute(b, 4, 4)); g.instanceCount = 0; const M = new THREE.Mesh(g, m); M.frustumCulled = M.matrixAutoUpdate = M.matrixWorldAutoUpdate = false; M.visible = false; to.add(M); let d: THREE.Mesh | null = null; if (two) { d = new THREE.Mesh(g, two); d.frustumCulled = d.matrixAutoUpdate = d.matrixWorldAutoUpdate = false; d.matrixWorld = M.matrixWorld; d.renderOrder = 2; d.visible = false; to.add(d); } return { sp, m: M, d, a, b, n: 0, max }; };
    const on = tier.msaa > 0, a2 = on ? { alphaToCoverage: true } : {}, dis = { depthFunc: THREE.EqualDepth, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.ZeroFactor, blendDst: THREE.OneFactor, blendSrcAlpha: THREE.OneFactor, blendDstAlpha: THREE.ZeroFactor }; const l0: Pool[] = [], l1: Pool[] = [], s: Pool[] = []; for (let i = 0; i < NS; i++) { this.lod0.push(geo(i, 0)); this.lod1.push(geo(i, 1)); this.leafU.push({ value: new THREE.Vector4(i, 1, 1, 1) }); this.leafB.push({ value: new THREE.Vector3(1, 1, 1) }); const u = { ...this.u, uLeaf: this.leafU[i], uLeafB: this.leafB[i], uBark: { value: SPEC_T[i].bark } }; const lit = mk(MV, MF, a2, u), dep = mk(SV, SF, {}, u), two = on ? mk(MV, AF, dis, u) : null; l0.push(pool(i, this.lod0[i], lit, 60, e.scene, two)); l1.push(pool(i, this.lod1[i], lit, 900, e.scene, two)); s.push(pool(i, this.lod1[i], dep, 420, e.shadows.scene)); }
    const q = new THREE.BufferGeometry(); q.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)); q.setIndex([0, 1, 2, 0, 2, 3]); const cap = { low: 5000, mid: 9000, high: 18000, ultra: 30000 }[tier.name];
    this.pools = { l0, l1, s, b: pool(0, q, mk(BV, BF, a2, { ...this.u, uFrom: this.cu }), cap, e.scene, on ? mk(BV, AF, dis, { ...this.u, uFrom: this.cu }) : null), bs: pool(0, q, mk(BV, BD, {}, { ...this.u, uFrom: this.cs }), Math.round(cap * .5), e.shadows.scene) };
    e.onUpdate.push((dt) => this.update(dt)); e.onShadow.push((c) => { this.cs.value.copy(U.uSunDir.value); if (this.cs.value.y <= 0) this.cs.value.y = .01; for (const p of s) p.m.visible = c === 0 && p.n > 0 && this.ready; this.pools.bs.m.visible = c > 0 && this.pools.bs.n > 0 && this.ready; });
  }
  async load() {
    const r = this.e.r, gl = r.getContext() as WebGL2RenderingContext, q = tier.name === 'low' ? 256 : tier.name === 'mid' ? 512 : 1024; this.lf = new TexArray(r, q, q, 10, gl.SRGB8_ALPHA8, gl.RGBA, gl.UNSIGNED_BYTE, Math.log2(q) + 1, true, 4);
    const P = new LayerPass(r, 'void main(){ vec2 u = vec2(clamp(vUv.x,.002,.998)*.5,vUv.y); vec3 c = textureLod(a,u+vec2(k.x,0.),0.).rgb; float t = k.y > .5 ? 1. : textureLod(a,u+vec2(.5,0.),0.).g; o = vec4(c, t < .04045 ? t/12.92*12.92 : k.y > .5 ? 1. : pow(t,.4545)); }');
    const load = async (i: number) => { const b = await (await fetch(`${BASE}lf${i}.webp`)).blob(), im = await createImageBitmap(b, { colorSpaceConversion: 'none' }), t = P.image(im, true); if (i < 8) P.draw(this.lf, i, t, null, [0, 0, 0, 0]); else { P.draw(this.lf, 8, t, null, [0, 1, 0, 0]); P.draw(this.lf, 9, t, null, [.5, 1, 0, 0]); } P.drop(t); im.close(); };
    await Promise.all(Array.from({ length: 9 }, (_, i) => load(i))); P.end(); this.lf.allMips(); r.state.reset(); this.u.uLf.value = this.lf.tex; for (const o of [...this.pools.l0, ...this.pools.l1, ...this.pools.s]) (o.m.material as THREE.ShaderMaterial).uniforms.uLf.value = this.lf.tex; this.setSeason(this.season);
  }
  setSeason(n: string) { this.season = n; SEASONS[n].forEach((s, i) => { this.leafU[i].value.set(s[0], s[1], s[2], s[3]); this.leafB[i].value.set(s[4], s[5], s[6]); this.tint[i].set(s[1], s[2], s[3], 0); this.tinB[i].set(s[4], s[5], s[6]); }); this.bake(); }
  /** pictures of every tree from 36 directions, at twice the size and averaged down */
  private bake() {
    const r = this.e.r, S = tier.name === 'low' ? 56 : tier.name === 'mid' ? 80 : 128, W = 4 * N6 * S, H = 2 * N6 * S, big = new THREE.WebGLRenderTarget(N6 * S * 2, N6 * S * 2, { count: 2, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter }); this.pc?.dispose(); this.pn?.dispose(); const rt = () => new THREE.WebGLRenderTarget(W, H, { depthBuffer: false, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, generateMipmaps: true }); this.pc = rt(); this.pn = rt();
    const sc = new THREE.Scene(), cm = new THREE.Camera(); sc.matrixWorldAutoUpdate = false; const u: any = { uLf: { value: this.lf.tex }, uLeaf: { value: null }, uBark: { value: 0 }, uQ: { value: new THREE.Vector4() }, uRt: { value: new THREE.Vector3() }, uUp: { value: new THREE.Vector3() }, uDr: { value: new THREE.Vector3() } }, mat = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: KV, fragmentShader: KF, uniforms: u, side: THREE.DoubleSide }), mesh = new THREE.Mesh(this.lod0[0], mat); mesh.frustumCulled = false; sc.add(mesh); const dn = fsPass(DN, { uA: { value: big.textures[0] }, uB: { value: big.textures[1] }, uW: { value: 0 } }) as FullScreen;
    for (let sp = 0; sp < NS; sp++) { mesh.geometry = this.lod0[sp]; const s = SEASONS[this.season][sp]; u.uLeaf.value = new THREE.Vector4(s[0], 1, 1, 1); u.uBark.value = SPEC_T[sp].bark; u.uQ.value.set(...ball(sp), 0, 0); r.setClearColor(0, 0); big.scissorTest = false; big.viewport.set(0, 0, big.width, big.height); r.setRenderTarget(big); r.clear(true, true, false);
      for (let j = 0; j < N6; j++) for (let i = 0; i < N6; i++) { const a = i / (N6 - 1) * 2 - 1, b = j / (N6 - 1) * 2 - 1, px = (a + b) * .5, pz = (a - b) * .5, d = new THREE.Vector3(px, 1 - Math.abs(px) - Math.abs(pz) + 1e-4, pz).normalize(), R = d.y > .999 ? new THREE.Vector3(1, 0, 0) : new THREE.Vector3(0, 1, 0).cross(d).normalize(), Up = d.clone().cross(R); u.uRt.value = R; u.uUp.value = Up; u.uDr.value = d; big.viewport.set(i * S * 2, j * S * 2, S * 2, S * 2); r.setRenderTarget(big); r.render(sc, cm); }
      for (const [k, t] of [this.pc, this.pn].entries()) { dn.mat.uniforms.uW.value = k; t.viewport.set((sp % 4) * N6 * S, (sp >> 2) * N6 * S, N6 * S, N6 * S); t.texture.generateMipmaps = sp === NS - 1; dn.render(r, t); } }
    r.setRenderTarget(null); big.dispose(); mat.dispose(); dn.mat.dispose(); for (const p of [this.pools.b, this.pools.bs]) { const x = (p.m.material as THREE.ShaderMaterial).uniforms; x.uPc.value = this.pc.texture; x.uPn.value = this.pn.texture; } this.u.uPc.value = this.pc.texture; this.u.uPn.value = this.pn.texture; this.ready = true; this.dirty = true;
  }
  private region(x: number, z: number) { return Math.hypot(x - 37000, z - 5000) < 30000 && x > 17000 ? 2 : Math.hypot(x - 9000, z - 53000) < 13000 ? 3 : x < -36000 ? 1 : 0; }
  private want() {
    const R = tier.treeR + 120, now = performance.now() / 1000, T = this.e.terrain, gx = Math.floor((cam.x + HALF) / CH), gz = Math.floor((cam.z + HALF) / CH), n = Math.ceil(R / CH), city = this.e.city; const list: [number, number, number, string][] = [];
    for (let j = gz - n; j <= gz + n; j++) for (let i = gx - n; i <= gx + n; i++) { const x = i * CH - HALF, z = j * CH - HALF, d = Math.hypot(Math.max(0, x - cam.x, cam.x - x - CH), Math.max(0, z - cam.z, cam.z - z - CH)); if (d > R) continue; const k = i + '_' + j, p = this.plots.get(k); if (p) { p.t = now; if (p.r || p.busy) continue; } list.push([d, i, j, k]); }
    list.sort((a, b) => a[0] - b[0]); for (const [, i, j, k] of list) { if (this.inflight >= (this.e.city.instant ? 9 : 2)) break; const x = i * CH - HALF, z = j * CH - HALF, st = city.cellState(i, j); if (st === 1) continue; const b = T.block(x, z), tree = T.trees(x, z); if (!tree) continue; const p: Plot = { key: k, x, z, r: null, off: new Uint32Array(65), busy: true, t: now, hy: null, full: false }; this.plots.set(k, p); this.inflight++;
      job<{ r: Float32Array; off: Uint32Array }>('flora', { key: (i >> 3) + '_' + (j >> 3), k: (j & 7) * 8 + (i & 7), h: b.h, veg: b.veg, tree, reg: this.region(x + 512, z + 512), ox: x, oz: z, city: st === 2 }, opFlora, [b.h.buffer, b.veg.buffer, tree.buffer]).then((v) => { p.r = v.r; p.off = v.off; this.street(p, i, j); this.trim(p); p.hy = new Uint8Array(p.r.length / 7); this.dirty = true; }).catch((x) => { this.plots.delete(k); if (!String(x).includes('gone')) console.warn('flora', String(x)); }).finally(() => { p.busy = false; this.inflight--; }); }
    for (const [k, p] of this.plots) if (now - p.t > 5 && !p.busy) { this.plots.delete(k); this.dirty = true; }
  }
  /** avenue trees come from the road builder */
  private street(p: Plot, i: number, j: number) {
    const c = this.e.city.chunks.get(i + '_' + j); if (!c?.d || !c.full) return; p.full = true; const A = c.d.pr, bins: number[][] = Array.from({ length: 64 }, () => []); let m = 0; const kr = this.region(p.x + 512, p.z + 512) === 2, MAP = kr ? [1, 1, 0, 1] : [0, 1, 3, 2]; for (let q = 0; q < A.length; q += 8) if (A[q] === PR.TREE) { const x = A[q + 1], z = A[q + 3]; if (x < 0 || z < 0 || x >= CH || z >= CH) continue; bins[(z >> 7) * 8 + (x >> 7)].push(x, A[q + 2], z, A[q + 4], A[q + 5] * .62, MAP[A[q + 6] % 4], (q * .618) % 1); m += 7; } if (!m) return;
    const r = new Float32Array(p.r!.length + m), off = new Uint32Array(65); let o = 0; for (let b = 0; b < 64; b++) { off[b] = o / 7; r.set(p.r!.subarray(p.off[b] * 7, p.off[b + 1] * 7), o); o += (p.off[b + 1] - p.off[b]) * 7; r.set(bins[b], o); o += bins[b].length; } off[64] = o / 7; p.r = r; p.off = off;
  }
  private trim(p: Plot) { for (const q of this.clear) { if (q.x + q.r < p.x || q.x - q.r > p.x + CH || q.z + q.r < p.z || q.z - q.r > p.z + CH) continue; const r = p.r!; for (let i = 0; i < r.length; i += 7) if (Math.hypot(p.x + r[i] - q.x, p.z + r[i + 2] - q.z) < q.r) r[i + 4] = 0; } }
  get busy() { return this.inflight > 0; }
  /** sorts what the camera can see into meshes and pictures */
  private cull(c: THREE.PerspectiveCamera) {
    const f = c.getWorldDirection(new THREE.Vector3()), v = this.view; if (!this.dirty && Math.hypot(cam.x - v[0], cam.z - v[1]) < 1.6 && f.x * v[2] + f.y * v[3] + f.z * v[4] > .9982) return; this.view = [cam.x, cam.z, f.x, f.y, f.z]; this.dirty = false; const P = c.projectionMatrix.clone(); P.elements[0] *= .86; P.elements[5] *= .84; this.fr.setFromProjectionMatrix(this.M.multiplyMatrices(P, c.matrixWorldInverse)); const pl = this.fr.planes, { l0, l1, s, b, bs } = this.pools; for (const p of [...l0, ...l1, ...s, b, bs]) p.n = 0;
    const zoom = Math.min(3, .58 / Math.tan(c.fov * Math.PI / 360)), qk = { low: .5, mid: .7, high: 1, ultra: 1.5 }[tier.name] * zoom, r0 = 38 * qk, r1 = 115 * qk, R = tier.treeR, Rs = Math.min(R, 420 * qk), T = this.e.terrain, near: number[] = [], Y = cam.y; this.O.x = Math.round(cam.x / 256) * 256; this.O.z = Math.round(cam.z / 256) * 256; const ox = this.O.x, oz = this.O.z;
    const put = (p: Pool, x: number, y: number, z: number, a: number, sc: number, ti: number, fa: number, sp: number) => { if (p.n >= p.max) return; const o = p.n++ * NF, A = p.a; A[o] = x - ox; A[o + 1] = y; A[o + 2] = z - oz; A[o + 3] = a; A[o + 4] = sc; A[o + 5] = ti; A[o + 6] = fa; A[o + 7] = sp; };
    for (const p of this.plots.values()) { const A = p.r; if (!A) continue; if (Math.hypot(Math.max(0, p.x - cam.x, cam.x - p.x - CH), Math.max(0, p.z - cam.z, cam.z - p.z - CH)) > R) continue;
      for (let q = 0; q < 64; q++) { const a = p.off[q], e = p.off[q + 1]; if (a === e) continue; const bx = p.x + (q & 7) * 128 + 64 - cam.x, bz = p.z + (q >> 3) * 128 + 64 - cam.z, bd = Math.hypot(bx, bz); if (bd - 92 > R) continue; const by = A[a * 7 + 1] + 8 - Y; let out = false; for (let k = 0; k < 4 && !out; k++) { const l = pl[k]; out = l.normal.x * bx + l.normal.y * by + l.normal.z * bz + l.constant < -(130 + Math.abs(by) * .1); } if (out && bd - 92 > Rs) continue;
        for (let i = a; i < e; i++) { const o = i * 7, x = p.x + A[o], z = p.z + A[o + 2], dx = x - cam.x, dz = z - cam.z, h2 = dx * dx + dz * dz; if (h2 > R * R) continue; const sc = A[o + 4]; if (sc <= 0) continue; const sp = A[o + 5]; let y = A[o + 1]; if (h2 < 26000 && !(p.hy![i])) { const t = T.height(x, z); if (Math.abs(t - y) < 14) { A[o + 1] = y = t - .04; p.hy![i] = 1; } } const dy = y + 6 * sc - Y, d = Math.sqrt(h2 + dy * dy), rot = A[o + 3], ti = A[o + 6]; if (h2 < 3600) near.push(x, y, z, sc, sp);
          if (h2 < 62 * 62) put(s[sp], x, y, z, rot, sc, ti, 1, sp); if (h2 < Rs * Rs) put(bs, x, y, z, rot, sc, ti, 1, sp); if (out) continue; const rr = 12 * sc + 3; let cu = false; if (d > 25) for (let k = 0; k < 4 && !cu; k++) { const l = pl[k]; cu = l.normal.x * dx + l.normal.y * dy + l.normal.z * dz + l.constant < -rr; } if (cu) continue;
          const sr = sp === 4 ? 1.15 : sp === 7 ? .75 : 1, a0 = r0 * sr, a1 = r1 * sr * (.75 + sc * .3); if (d < a0) put(l0[sp], x, y, z, rot, sc, ti, 1, sp); else if (d < a0 * 1.15) { const t = (d / a0 - 1) / .15; put(l0[sp], x, y, z, rot, sc, ti, 1 - t, sp); put(l1[sp], x, y, z, rot, sc, ti, -(1 - t), sp); } else if (d < a1) put(l1[sp], x, y, z, rot, sc, ti, 1, sp); else if (d < a1 * 1.18) { const t = (d / a1 - 1) / .18; put(l1[sp], x, y, z, rot, sc, ti, 1 - t, sp); put(b, x, y, z, rot, sc, ti, -(1 - t), sp); } else { const t = (d / R - .86) / .14; put(b, x, y, z, rot, sc, ti, t > 0 ? Math.max(.02, 1 - t) : 1, sp); } } } }
    for (const p of [...l0, ...l1, ...s, b, bs]) { p.b.clearUpdateRanges(); p.b.addUpdateRange(0, p.n * NF); p.b.needsUpdate = true; (p.m.geometry as THREE.InstancedBufferGeometry).instanceCount = p.n; } this.near = new Float32Array(near);
  }
  private O = { x: 0, z: 0 };
  /** counts for tests */
  stats() { const q = this.pools; return { l0: q.l0.map((p) => p.n), l1: q.l1.map((p) => p.n), b: q.b.n, s: q.s.map((p) => p.n), bs: q.bs.n, plots: this.plots.size }; }
  update(dt: number) {
    if (!this.ready) return; this.tick -= dt; const agl = cam.y - Math.max(0, this.e.terrain.height(cam.x, cam.z)); if (this.tick <= 0) { this.tick = .3; if (agl < tier.treeR * 1.3) this.want(); } this.cull(this.e.camera); const { l0, l1, s, b, bs } = this.pools;
    for (const p of [...l0, ...l1, b]) { p.m.visible = p.n > 0; if (p.d) p.d.visible = p.n > 0; } for (const p of [...l0, ...l1, ...s, b, bs]) { const E = p.m.matrixWorld.elements; E[12] = this.O.x - cam.x; E[13] = -cam.y; E[14] = this.O.z - cam.z; }
  }
}
