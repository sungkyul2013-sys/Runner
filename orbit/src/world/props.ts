import * as THREE from 'three';
import type { Engine } from '../core/engine';
import { U, cam, tier } from '../core/shared';
import { CURVE, LIT, PREC } from '../core/glsl';
import type { Chunk } from './city';
import { MODELS } from './kit';
import { PR } from './build';
import { DR, opDress } from './dress';
import { job } from './loader';
/** Street furniture, building equipment, light points and wires. Everything is instanced from the records the workers leave in each chunk. */
const IV = /* glsl */ `
in vec4 iA; in vec4 iB; in vec4 iC; uniform float uCamAlt; // place+angle; scale+seed; signal axis, palette, picture layer, picture part
vec3 turn(vec3 q){ float c = cos(iA.w), s = sin(iA.w); return vec3(q.x*c+q.z*s, q.y, -q.x*s+q.z*c); }
vec3 place(vec3 q){ return modelMatrix[3].xyz+iA.xyz+turn(q*iB.xyz); }`;
const PV = PREC + CURVE + IV + /* glsl */ `
in vec4 aC; in vec4 aM; out vec3 vP; out vec3 vR; out vec3 vN; out vec2 vT; out vec3 vL; flat out vec4 vC; flat out vec4 vM; flat out vec4 vB; flat out vec3 vD;
void main(){ vP = place(position); vL = position*iB.xyz; vN = turn(normal/iB.xyz); vD = normal; vT = uv; vC = aC; vM = aM; vB = vec4(iB.w,iC.xyz); if (iC.w > 4.5) { float q = iC.w-5.; vT = (uv+vec2(mod(q,2.),1.-floor(q*.5)))*.5; } else if (iC.w > .5) vT.x = (uv.x+iC.w-1.)*.25; vR = curve(vP,uCamAlt); gl_Position = projectionMatrix*viewMatrix*vec4(vR,1.); }`;
export const SIG = /* glsl */ `
/** 0 green 1 amber 2 red for one of two crossing directions */
float sigState(float ax, float t){ t = mod(t+ax*31.,62.); return t < 26. ? 0. : t < 29. ? 1. : 2.; }`;
const PF = LIT + SIG + /* glsl */ `
uniform sampler2DArray uPa; in vec3 vP; in vec3 vR; in vec3 vN; in vec2 vT; in vec3 vL; flat in vec4 vC; flat in vec4 vM; flat in vec4 vB; flat in vec3 vD; layout(location=0) out vec4 o;
const vec3 TN[6] = vec3[6](vec3(1.), vec3(.5,.47,.44), vec3(.26,.23,.2), vec3(1.15), vec3(.45,.6,.52), vec3(.8,.78,.7)); const vec3 VC[4] = vec3[4](vec3(.85,.86,.86), vec3(.55,.03,.03), vec3(.03,.12,.42), vec3(.05,.05,.055));
const vec3 FB[8] = vec3[8](vec3(.45,.03,.03), vec3(.02,.16,.09), vec3(.03,.08,.3), vec3(.55,.3,.03), vec3(.32,.05,.12), vec3(.08,.08,.09), vec3(.02,.24,.28), vec3(.5,.46,.38));
void main(){
  float dist = length(vP); vec3 v = -vP/dist, N = normalize(vN); if (dot(N,v) < 0.) N = -N; Surf s; s.rough = vM.x/255.; s.metal = vM.y/255.; s.spec = .5; s.ao = 1.; s.emit = vec3(0.); s.n = N; int e = int(vM.z+.5); float sd = vB.x, pal = vB.z;
  s.alb = vC.rgb; if (vC.a > .5) s.alb = pal > 1.5 ? FB[int(mod(sd,8.))] : pal > .5 ? VC[int(mod(sd,4.))] : s.alb*TN[int(mod(sd,6.))];
  if (vM.w > .5) { vec4 t = texture(uPa, vec3(vT.x, 1.-vT.y, vM.w-1.+vB.w)); s.alb = t.rgb*.8; if (e == 5) s.emit = t.rgb*mix(.02,1.25,uNight); else if (e == 27) s.emit = t.rgb*.12*(1.-uNight); }
  float n = uNight; if (e == 1) { s.emit = (mod(sd,3.) < 1. ? vec3(1.,.66,.36) : vec3(1.,.9,.74))*n*14.; }
  else if (e >= 2 && e <= 4) { float on = step(abs(sigState(vB.y,uTime)-float(e-2)),.5); vec2 g = fract(vT*11.)-.5; vec3 c = e==2?vec3(.05,1.,.62):e==3?vec3(1.,.55,.04):vec3(1.,.06,.03); s.emit = c*on*mix(5.,2.6,n)*(.55+.45*smoothstep(.5,.2,length(g))); }
  else if (e == 6 || e == 7) { float g = sigState(1.-vB.y,uTime); float on = e == 7 ? step(g,.5) : step(.5,g); vec2 q = vT*vec2(1.,1.); float body = step(length((q-vec2(.5,.8))*vec2(1.,1.)),.13)+step(abs(q.x-.5),.13)*step(.12,q.y)*step(q.y,.66); s.emit = (e==7?vec3(.05,1.,.7):vec3(1.,.08,.04))*min(body,1.)*on*2.; }
  else if (e >= 20) { // surface patterns in local metres
    vec3 d = abs(vD); vec2 q = d.y > .7 ? vL.xz : d.z >= d.x ? vL.xy : vL.zy; float px = fwidth(q.x)+fwidth(q.y)+1e-4, near = smoothstep(.06,.008,px); vec3 t = texture(uDet, vec3(q*.55+sd*.13,8.)).rgb*2.; vec4 nm = texture(uDet, vec3(q*.55+sd*.13,20.)); float dirt = vnoise(q*vec2(2.6,.9)+sd)*.6+vnoise(q*7.+sd)*.4;
    if (e == 20) { float row = floor(q.y/.2), u = q.x/.4+mod(row,2.)*.5+fract(sd*.37); vec2 f = vec2(fract(u)*.4, fract(q.y/.2)*.2); float j = min(min(f.x,.4-f.x),min(f.y,.2-f.y)), jt = mix(1.,smoothstep(.003,.009+px*.5,j),near); float h = hash12(vec2(floor(u),row)+sd); vec3 c = mod(sd,5.)<1.?vec3(.46,.4,.32):mod(sd,5.)<2.?vec3(.5,.49,.46):vec3(.36,.355,.335); s.alb = c*(.82+.3*h)*mix(vec3(1.),t,.75)*mix(.45,1.,jt); s.alb *= mix(vec3(.62,.6,.5),vec3(1.),smoothstep(0.,.5,q.y+dirt*.35)); s.alb = mix(s.alb, vec3(.09,.11,.05), smoothstep(.62,.8,dirt)*smoothstep(.6,.05,q.y)*.6); s.rough = .92; }
    else if (e == 21 || e == 26) { s.alb *= mix(vec3(1.),t,.85)*(.72+.42*dirt); if (e == 26) s.alb = mix(s.alb, vec3(.2,.09,.04), smoothstep(.66,.8,dirt)*.7); }
    else if (e == 22) { float w = step(.5,fract(q.x/.44)); if (mod(sd,3.) < 1.) s.alb = mix(s.alb, vec3(.62,.6,.55), w); s.alb *= .8+.3*dirt; s.emit = s.alb*.1*(1.-n); }
    else if (e == 23) { float l = fract(q.y/.055), g = step(.25,abs(vD.y)); float grille = step(d.y,.7)*step(.35,q.y)*step(q.y,1.65); s.alb *= mix(1.,mix(.55,mix(.22,1.,smoothstep(.35,.55,l)),near),grille)*(.8+.28*dirt); }
    else if (e == 24) { vec2 f = fract(q+vec2(.1,.05))-.5; float r = max(abs(f.x),abs(f.y)), j = smoothstep(.47,.5,r), emb = smoothstep(.36,.3,length(f))*.5+smoothstep(.02,.0,abs(abs(f.x)-abs(f.y)))*smoothstep(.42,.3,r)*.35; s.alb *= mix(1.,.55,j)*(.82+.22*emb)*(.78+.32*dirt); s.alb = mix(s.alb, vec3(.24,.22,.16), smoothstep(.55,.85,dirt)*.35); }
    else if (e == 25) { float lf = hash12(floor(q*34.)+sd), l2 = vnoise(q*19.+sd); s.alb = mix(vec3(.018,.036,.008),mod(sd,4.)<1.?vec3(.17,.09,.035):vec3(.085,.15,.03),l2*.75+lf*.35)*mix(.45,1.15,lf)*1.25; s.n = normalize(N+(vec3(lf,l2,hash12(floor(q*34.)+9.))-.5)*1.1*near); s.ao = .4+.6*l2; s.emit = s.alb*uSunE*.012*max(uSunDir.y,0.); }
    else if (e == 29) { s.emit = vec3(1.,.9,.74)*(.06+n*2.4); }
    if (e <= 21) { vec2 k = (nm.xy*2.-1.)*near*.6; s.n = normalize(N+cross(N,vec3(0.,1.,.001))*k.x+vec3(0.,k.y,0.)); }
  }
  if (uWet>0. && N.y>.6) s.rough = mix(s.rough,.2,uWet*.6); gN = s.n;
  o = vec4(applyAP(shade(s, vP, v, sunShadow(vP,N)), vR), encD(vR));
}`;
const PD = PREC + IV + 'void main(){ gl_Position = projectionMatrix*viewMatrix*vec4(place(position),1.); }';
const DF = 'precision mediump float; out vec4 o; void main(){ o = vec4(1.); }';
// ------------------------------------------------------------ light points: visible for kilometres
const LV = PREC + CURVE + /* glsl */ `
in vec4 aL; in vec4 aK; uniform float uCamAlt, uTime, uNight, uPx; out vec3 vC; out vec3 vR; flat out float vS;
void main(){
  vec3 p = modelMatrix[3].xyz+aL.xyz; vR = curve(p,uCamAlt); float d = length(vR), k = aK.w; vec4 c = projectionMatrix*viewMatrix*vec4(vR,1.); float f = projectionMatrix[1][1]*uPx*.5/d; // pixels per metre
  float size = aL.w*f, on = uNight; vec3 col = aK.rgb; if (k > .5) { float t = fract(uTime*.5+fract(p.x*.013+p.z*.007)*.0); on = max(uNight,.0)*smoothstep(0.,.25,t)*smoothstep(1.,.55,t); }
  float px = max(size, 1.35), e = min(1., pow(size/px,1.15)); col *= on*e*(k > .5 ? 9. : 11.)*smoothstep(16000.,9000.,d); if (k < .5) col *= smoothstep(18.,60.,d); vC = col; vS = px; gl_PointSize = clamp(px*2.6,2.,44.); gl_Position = c; if (max(col.r,max(col.g,col.b)) < .004) gl_Position = vec4(0.,0.,2.,1.);
}`;
const LF = PREC + /* glsl */ `in vec3 vC; in vec3 vR; flat in float vS; layout(location=0) out vec4 o; void main(){ vec2 q = (gl_PointCoord-.5)*2.; float r = dot(q,q); if (r > 1.) discard; o = vec4(vC*(exp(-r*5.)-.0067)*1.1, 0.); }`;
// ------------------------------------------------------------ overhead wires, never thinner than a pixel
const WV = PREC + CURVE + /* glsl */ `
in vec3 iP; in vec3 iQ; in vec4 iW; uniform float uCamAlt; uniform vec2 uRes; out float vA; out vec3 vR;
void main(){ float t = position.x; vec3 a = mix(iP,iQ,t); a.y -= iW.x*4.*t*(1.-t); vec3 p = modelMatrix[3].xyz+a; vec3 d = iQ-iP; d.y -= iW.x*4.*(1.-2.*t); vR = curve(p,uCamAlt); vec4 c = projectionMatrix*viewMatrix*vec4(vR,1.), e = projectionMatrix*viewMatrix*vec4(vR+d*.01,1.); vec2 s = normalize((e.xy/e.w-c.xy/c.w)*uRes+1e-6), n = vec2(-s.y,s.x); float w = iW.y*projectionMatrix[1][1]*uRes.y*.5/max(c.w,.1), px = max(w,1.3); vA = min(1.,w/px)*smoothstep(170.,90.,length(p)); c.xy += n*position.y*px*.5/(uRes*.5)*c.w; gl_Position = c; }`;
const WF = PREC + 'in float vA; in vec3 vR; uniform float uNight; layout(location=0) out vec4 o; void main(){ o = vec4(vec3(.012,.012,.013)*(1.-uNight*.8), vA*.92); }';
const NF = 12; interface Pool { k: string; m: THREE.Mesh; s: THREE.Mesh | null; a: Float32Array; b: THREE.InstancedInterleavedBuffer; n: number; r: number; max: number; all: Float32Array; na: number; h: number }
export interface Lamp { x: number; y: number; z: number; r: number; c: [number, number, number] }
/** model, visible range, most at once, casts a shadow within (m), size for culling */
const TYPE: Record<number, [string, number, number, number]> = { [PR.LAMP]: ['lamp', 420, 600, 8], [PR.POLE]: ['pole', 260, 420, 8], [PR.SIGNAL]: ['signal', 260, 200, 5], [PR.VEND]: ['vend', 160, 120, 2], [PR.BIN]: ['bin', 90, 60, 1], [PR.BENCH]: ['bench', 100, 60, 1],
  [DR.BLADE]: ['blade', 330, 900, 8], [DR.AWNING]: ['awning', 150, 200, 3], [DR.ACU]: ['acu', 85, 500, 1], [DR.TANK]: ['tank', 380, 260, 3], [DR.ROOFAC]: ['roofac', 300, 700, 2], [DR.STAIR]: ['stair', 480, 700, 4], [DR.ANT]: ['ant', 130, 90, 2], [DR.BILL]: ['bill', 800, 160, 7], [DR.WALL]: ['wall', 120, 600, 2], [DR.FENCE]: ['fence', 90, 260, 2], [DR.HEDGE]: ['hedge', 110, 300, 2], [DR.BIKE]: ['bike', 60, 90, 1], [DR.NOBORI]: ['nobori', 100, 90, 2], [DR.AFRAME]: ['aframe', 70, 40, 1], [DR.CONE]: ['cone', 70, 40, 1], [DR.MIRROR]: ['mirror', 100, 60, 3], [DR.POT]: ['pot', 55, 90, 1], [DR.GRAIL]: ['grail', 105, 260, 2], [DR.PIPE]: ['pipe', 80, 120, 9], [DR.CANOPY]: ['canopy', 160, 60, 7] };
/** glow each blade sign throws on the street */
const GLOW: [number, number, number][] = [[1, .9, .8], [1, .16, .08], [1, .8, .2], [.25, .3, 1], [.8, .55, .3], [.9, .95, 1], [.8, 1, .95], [.2, 1, .5], [.9, .7, .35], [1, .25, .8], [.35, .5, 1], [1, .92, .3]];
export class Props {
  mat!: THREE.ShaderMaterial; dep!: THREE.ShaderMaterial;
  root = new THREE.Group(); sh = new THREE.Group(); private pools = new Map<number, Pool>(); private O = { x: 1e9, z: 1e9 }; private at = { x: 1e9, z: 1e9 }; private dirty = true; private t = 0; private lights = new Map<string, THREE.Points>(); private lm: THREE.ShaderMaterial; private wires: { m: THREE.Mesh; a: Float32Array; b: THREE.InstancedInterleavedBuffer }; near: Lamp[] = []; pa: { value: THREE.Texture | null } = { value: null }; det: { value: THREE.Texture | null } = { value: null }; private q = tier.name === 'low' ? .55 : tier.name === 'mid' ? .8 : 1; private kits = new Map<string, Float32Array | null>(); private fr = new THREE.Frustum(); private M = new THREE.Matrix4(); private view = [1e9, 0, 0, 0, 0]; private kitN = 0;
  /** cars standing in driveways, for the traffic system */
  lots: Float32Array[] = [];
  constructor(private e: Engine) {
    const mk = (v: string, f: string, u: any, o: any = {}) => new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: v, fragmentShader: f, uniforms: u, side: THREE.DoubleSide, ...o }); const mat = mk(PV, PF, { ...U, uPa: this.pa, uDet: this.det }), dep = mk(PD, DF, { ...U }); this.mat = mat; this.dep = dep;
    for (const [t, [name, r, max, h]] of Object.entries(TYPE)) { const g0 = MODELS[name]().geo(), a = new Float32Array(max * NF), b = new THREE.InstancedInterleavedBuffer(a, NF); b.setUsage(THREE.DynamicDrawUsage); const g = new THREE.InstancedBufferGeometry(); g.setIndex(g0.index); for (const k of ['position', 'normal', 'aC', 'aM', 'uv']) g.setAttribute(k, g0.getAttribute(k)); g.setAttribute('iA', new THREE.InterleavedBufferAttribute(b, 4, 0)); g.setAttribute('iB', new THREE.InterleavedBufferAttribute(b, 4, 4)); g.setAttribute('iC', new THREE.InterleavedBufferAttribute(b, 4, 8)); g.instanceCount = 0; const f = (mm: THREE.Material) => { const m = new THREE.Mesh(g, mm); m.frustumCulled = false; m.matrixAutoUpdate = false; m.matrixWorldAutoUpdate = false; return m; }; const m = f(mat), s = f(dep); this.root.add(m); this.sh.add(s); this.pools.set(+t, { k: name, m, s, a, b, n: 0, r: r * this.q, max, all: new Float32Array(256 * NF), na: 0, h }); }
    this.lm = mk(LV, LF, { ...U, uPx: { value: 1000 } }, { transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor });
    const n = 14, P: number[] = [], I: number[] = []; for (let i = 0; i <= n; i++) { P.push(i / n, -1, 0, i / n, 1, 0); if (i) I.push(i * 2 - 2, i * 2 - 1, i * 2 + 1, i * 2 - 2, i * 2 + 1, i * 2); } const wg = new THREE.InstancedBufferGeometry(); wg.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); wg.setIndex(I); const wa = new Float32Array(1600 * 10), wb = new THREE.InstancedInterleavedBuffer(wa, 10); wb.setUsage(THREE.DynamicDrawUsage); wg.setAttribute('iP', new THREE.InterleavedBufferAttribute(wb, 3, 0)); wg.setAttribute('iQ', new THREE.InterleavedBufferAttribute(wb, 3, 3)); wg.setAttribute('iW', new THREE.InterleavedBufferAttribute(wb, 4, 6)); wg.instanceCount = 0;
    const wm = new THREE.Mesh(wg, mk(WV, WF, { ...U, uRes: { value: new THREE.Vector2(1, 1) } }, { transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.SrcAlphaFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor })); wm.frustumCulled = false; wm.matrixAutoUpdate = wm.matrixWorldAutoUpdate = false; this.wires = { m: wm, a: wa, b: wb }; e.fx.add(wm);
    e.scene.add(this.root); e.shadows.scene.add(this.sh); e.city.onChunk.push((c, add) => { this.dirty = true; if (add) this.points(c); else { this.unpoint(c.key); this.kits.delete(c.key); } }); e.onLamps.push((l) => { for (const q of this.near) l.add(q.x, q.z, q.r, q.c[0], q.c[1], q.c[2]); }); e.onUpdate.push((dt) => this.update(dt)); e.onShadow.push((c, _k, R) => { this.sh.visible = c < 2 || c === 3; void R; });
  }
  private unpoint(k: string) { const o = this.lights.get(k); if (o) { this.e.fx.remove(o); o.geometry.dispose(); this.lights.delete(k); } }
  private cloud(P: number[], K: number[], x: number, z: number) { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(new Float32Array(P.length / 4 * 3), 3)); g.setAttribute('aL', new THREE.Float32BufferAttribute(P, 4)); g.setAttribute('aK', new THREE.Float32BufferAttribute(K, 4)); const m = new THREE.Points(g, this.lm); m.frustumCulled = false; m.matrixAutoUpdate = m.matrixWorldAutoUpdate = false; m.userData.x = x; m.userData.z = z; return m; }
  /** street lamps and aircraft warning lights as seen from the air */
  private points(c: Chunk) {
    this.unpoint(c.key); const d = c.d!; const P: number[] = [], K: number[] = []; for (let i = 0; i < d.pr.length; i += 8) if (d.pr[i] === PR.LAMP) { const s = d.pr[i + 5] ? 1.3 : 1, a = d.pr[i + 4], w = d.pr[i + 6] % 3 < 1; P.push(d.pr[i + 1] + Math.sin(a) * 2 * s, d.pr[i + 2] + 8.05 * s, d.pr[i + 3] + Math.cos(a) * 2 * s, .3); K.push(...(w ? [1, .62, .3, 0] : [1, .86, .68, 0])); }
    for (let i = 0; i < d.nBox; i++) { const o = i * 7, h = d.ob[o + 3]; if (h < 96) continue; const hx = d.ob[o + 4], hz = d.ob[o + 5], C = Math.cos(d.ob[o + 6]), S = Math.sin(d.ob[o + 6]); for (const [a, b] of h > 150 ? [[1, 1], [-1, -1], [1, -1], [-1, 1]] : [[1, 1], [-1, -1]]) for (const y of h > 190 ? [h + .6, h * .5] : [h + .6]) { const u = a * hx, w = b * hz; P.push(d.ob[o] + u * C - w * S, d.ob[o + 2] + y, d.ob[o + 1] + u * S + w * C, .34); K.push(.5, .02, .01, 1); } }
    if (!P.length) return; const m = this.cloud(P, K, c.x0, c.z0); this.lights.set(c.key, m); this.e.fx.add(m);
  }
  setExtra(k: string, P: number[], K: number[], x: number, z: number) { this.unpoint(k); if (P.length) { const m = this.cloud(P, K, x, z); this.lights.set(k, m); this.e.fx.add(m); } }
  /** asks a worker for the equipment of the buildings around the player */
  private wantKits(agl: number) {
    const R = 460 * this.q; for (const [k] of this.kits) { const c = this.e.city.chunks.get(k); if (!c || c.dist > R + 400) { this.kits.delete(k); this.dirty = true; } } if (agl > 700) return;
    for (const c of this.e.city.chunks.values()) { if (c.st !== 2 || !c.full || c.dist > R || this.kits.has(c.key) || this.kitN >= (this.e.city.instant ? 9 : 2)) continue; this.kits.set(c.key, null); this.kitN++; const ci = c.gx >> 3, cj = c.gz >> 3, { h } = this.e.terrain.block(c.x0, c.z0), kr = Math.hypot(c.x0 - 37000, c.z0 - 5000) < 26000;
      job<Float32Array>('dress', { key: ci + '_' + cj, k: (c.gz & 7) * 8 + (c.gx & 7), h, kr }, opDress, [h.buffer]).then((r) => { if (this.kits.has(c.key)) { this.kits.set(c.key, r); this.dirty = true; } }).catch((x) => { console.warn('dress', String(x)); this.kits.delete(c.key); }).finally(() => { this.kitN--; }); }
  }
  get busy() { return this.kitN > 0; }
  private rebuild() {
    this.O.x = Math.round(cam.x / 512) * 512; this.O.z = Math.round(cam.z / 512) * 512; for (const p of this.pools.values()) p.na = 0; this.near = []; this.lots = []; const { x: ox, z: oz } = this.O, W = this.wires.a; let nw = 0; const wire = (a: number[], b: number[], sag: number, w: number) => { if (nw < 1600) W.set([a[0] - ox, a[1], a[2] - oz, b[0] - ox, b[1], b[2] - oz, sag, w, 0, 0], nw++ * 10); };
    const put = (p: Pool, x: number, y: number, z: number, a: number, sx: number, sy: number, sz: number, sd: number, ax: number, pal: number, pic: number, part: number) => { if ((p.na + 1) * NF > p.all.length) { const n = new Float32Array(p.all.length * 2); n.set(p.all); p.all = n; } const A = p.all, o = p.na++ * NF; A[o] = x - ox; A[o + 1] = y; A[o + 2] = z - oz; A[o + 3] = a; A[o + 4] = sx; A[o + 5] = sy; A[o + 6] = sz; A[o + 7] = sd; A[o + 8] = ax; A[o + 9] = pal; A[o + 10] = pic; A[o + 11] = part; };
    const lit = (x: number, y: number, z: number, r: number, c: [number, number, number]) => { if (this.near.length < 900) this.near.push({ x, y, z, r, c }); };
    for (const c of this.e.city.chunks.values()) { if (c.st !== 2 || !c.d || c.dist > 820 * this.q) continue; const r = c.d.pr;
      if (c.dist < 430) for (let i = 0; i < r.length; i += 8) { const p = this.pools.get(r[i]); if (!p) continue; const x = c.x0 + r[i + 1], z = c.z0 + r[i + 3], dx = x - cam.x, dz = z - cam.z, d2 = dx * dx + dz * dz; if (d2 > p.r * p.r) continue; const ty = r[i], y = r[i + 2], an = r[i + 4], a = r[i + 5]; let s = 1, sd = r[i + 6], ax = 0, pal = 0, pic = 0;
        if (ty === PR.LAMP) { s = a ? 1.3 : 1; if (d2 < 380 * 380) { const w = sd % 3 < 1; lit(x + Math.sin(an) * 2 * s, y + 8 * s, z + Math.cos(an) * 2 * s, 19 * s, w ? [1.5, .92, .46] : [1.35, 1.18, .95]); } } else if (ty === PR.SIGNAL) { ax = r[i + 6]; sd = 0; if (d2 < 260 * 260) lit(x - Math.sin(an) * 2.8, y + 9.2, z - Math.cos(an) * 2.8, 23, [1.35, 1.18, .95]); } else if (ty === PR.VEND) { sd = a; pal = 1; pic = a & 3; if (d2 < 150 * 150) lit(x + Math.sin(an) * 1.2, y + 1, z + Math.cos(an) * 1.2, 5, [.8, .85, .95]); }
        else if (ty === PR.POLE && r[i + 7] && r[i + 8] === PR.POLE) { const x2 = c.x0 + r[i + 9], y2 = r[i + 10], z2 = c.z0 + r[i + 11], a1 = r[i + 4], a2 = r[i + 12]; for (const [yy, zz, w] of [[10.92, -.75, .012], [10.92, .1, .012], [10.92, .95, .012], [9.87, -.75, .016], [9.87, .1, .016], [9.87, .95, .016], [6.25, .5, .035], [5.88, .3, .05], [6.25, -.2, .024]]) wire([x + Math.sin(a1) * zz, y + yy, z + Math.cos(a1) * zz], [x2 + Math.sin(a2) * zz, y2 + yy, z2 + Math.cos(a2) * zz], w > .02 ? .75 : .5, w); }
        put(p, x, y, z, an, s, s, s, sd, ax, pal, pic, 0); }
      const k = this.kits.get(c.key); if (!k) continue; const lc: number[] = []; for (let i = 0; i < k.length; i += 8) { const ty = k[i], x = c.x0 + k[i + 1], z = c.z0 + k[i + 3], dx = x - cam.x, dz = z - cam.z, d2 = dx * dx + dz * dz, y = k[i + 2], an = k[i + 4], a = k[i + 5], b = k[i + 6], q = k[i + 7]; if (ty === DR.LOTCAR) { if (d2 < 220 * 220) lc.push(x, y, z, an, a); continue; } const p = this.pools.get(ty); if (!p || d2 > p.r * p.r) continue;
        switch (ty) {
          case DR.BLADE: put(p, x, y, z, an, b, a, 1, q, 0, 0, 20 + (q >> 2), 1 + (q & 3)); if (d2 < 170 * 170) lit(x, y, z, 7 + a * .8, GLOW[q % 12]); break;
          case DR.AWNING: put(p, x, y, z, an, a, 1, 1, b, 0, 2, 0, 0); break; case DR.BILL: put(p, x, y, z, an, a, a, a, 0, 0, 0, b, 0); break; case DR.WALL: case DR.FENCE: case DR.HEDGE: put(p, x, y, z, an, a, ty === DR.HEDGE ? b * 1.1 : b, 1, q, 0, 0, 0, 0); break;
          case DR.NOBORI: put(p, x, y, z, an, 1, 1, 1, 0, 0, 0, b >> 2, 1 + (b & 3)); break; case DR.AFRAME: put(p, x, y, z, an, 1, 1, 1, 0, 0, 0, 0, 5 + b); break; case DR.PIPE: put(p, x, y, z, an, 1, a, 1, 0, 0, 0, 0, 0); break; case DR.CANOPY: put(p, x, y, z, an, a, 1, 1, 0, 0, 0, 0, 0); if (d2 < 140 * 140) lit(x + Math.sin(an), y - 3, z + Math.cos(an), 7, [1, .86, .6]); break; case DR.POT: put(p, x, y, z, an, a, a, a, b, 0, 0, 0, 0); break;
          case DR.GRAIL: put(p, x, y, z, an, 1, 1, 1, a ? 2 : 0, 0, 0, 0, 0); break; case DR.STAIR: case DR.TANK: put(p, x, y, z, an, a, a, a, b, 0, 0, 0, 0); break; default: put(p, x, y, z, an, 1, 1, 1, b, 0, 0, 0, 0); } } if (lc.length) this.lots.push(new Float32Array(lc)); }
    this.wires.b.clearUpdateRanges(); this.wires.b.addUpdateRange(0, nw * 10); this.wires.b.needsUpdate = true; (this.wires.m.geometry as THREE.InstancedBufferGeometry).instanceCount = nw; this.view[0] = 1e9;
  }
  /** keeps what the camera can see, plus everything close by for its shadow */
  private cull(c: THREE.PerspectiveCamera) {
    const f = c.getWorldDirection(new THREE.Vector3()), v = this.view; if (Math.hypot(cam.x - v[0], cam.z - v[1]) < 2.5 && f.x * v[2] + f.y * v[3] + f.z * v[4] > .9976) return; this.view = [cam.x, cam.z, f.x, f.y, f.z]; const P = c.projectionMatrix.clone(); P.elements[0] *= .82; P.elements[5] *= .8; this.fr.setFromProjectionMatrix(this.M.multiplyMatrices(P, c.matrixWorldInverse)); const pl = this.fr.planes, X = this.O.x - cam.x, Y = -cam.y, Z = this.O.z - cam.z;
    for (const p of this.pools.values()) { const A = p.all, B = p.a; let n = 0; for (let i = 0; i < p.na && n < p.max; i++) { const o = i * NF, x = A[o] + X, y = A[o + 1] + Y + p.h * .5, z = A[o + 2] + Z; if (x * x + z * z > 1400) { let out = false; for (let q = 0; q < 4; q++) { const l = pl[q]; if (l.normal.x * x + l.normal.y * y + l.normal.z * z + l.constant < -p.h) { out = true; break; } } if (out) continue; } const w = n++ * NF; for (let q = 0; q < NF; q++) B[w + q] = A[o + q]; } p.n = n; p.b.clearUpdateRanges(); p.b.addUpdateRange(0, n * NF); p.b.needsUpdate = true; (p.m.geometry as THREE.InstancedBufferGeometry).instanceCount = n; p.m.visible = n > 0; if (p.s) p.s.visible = n > 0; }
  }
  update(dt: number) {
    this.t -= dt; const agl = cam.y - Math.max(0, this.e.terrain.height(cam.x, cam.z)); if ((this.dirty && this.t <= 0) || Math.hypot(cam.x - this.at.x, cam.z - this.at.z) > 24) { this.wantKits(agl); this.dirty = false; this.t = .25; this.at = { x: cam.x, z: cam.z }; this.rebuild(); }
    this.root.visible = this.wires.m.visible = agl < 700; if (this.root.visible) this.cull(this.e.camera); const set = (m: THREE.Object3D, x: number, z: number) => { const E = m.matrixWorld.elements; E[12] = x - cam.x; E[13] = -cam.y; E[14] = z - cam.z; }; for (const p of this.pools.values()) { set(p.m, this.O.x, this.O.z); if (p.s) set(p.s, this.O.x, this.O.z); } set(this.wires.m, this.O.x, this.O.z); ((this.wires.m.material as THREE.ShaderMaterial).uniforms.uRes.value as THREE.Vector2).set(this.e.w, this.e.h); this.lm.uniforms.uPx.value = this.e.h; const n = U.uNight.value > .02; for (const l of this.lights.values()) { l.visible = n; set(l, l.userData.x, l.userData.z); }
  }
}
