import * as THREE from 'three';
import type { Engine } from '../core/engine';
import { U, cam, tier } from '../core/shared';
import { CURVE, LIT, PREC } from '../core/glsl';
import type { VehInst, Vehicles } from '../veh/model';
import type { CarRide, Ride } from './drive';
import { S as SU, SURF, clamp, sstep } from './body';
/** What machines leave behind: the dark contact below them, rubber and ruts, smoke, dust, spray and sparks. */
const MUL = { transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.ZeroFactor, blendDst: THREE.SrcColorFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor } as const;
const OVER = { transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor } as const;
const fixed = (m: THREE.Mesh, order: number) => { m.frustumCulled = false; m.matrixAutoUpdate = m.matrixWorldAutoUpdate = false; m.renderOrder = order; return m; };
const quad = (n: number, at: string[]) => { const g = new THREE.InstancedBufferGeometry(), a = new Float32Array(n * at.length * 4), b = new THREE.InstancedInterleavedBuffer(a, at.length * 4); b.setUsage(THREE.DynamicDrawUsage); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, 0, -1, 1, 0, -1, 1, 0, 1, -1, 0, 1], 3)); g.setIndex([0, 2, 1, 0, 3, 2]); at.forEach((k, i) => g.setAttribute(k, new THREE.InterleavedBufferAttribute(b, 4, i * 4))); g.instanceCount = 0; return { g, a, b }; };
/** soft dark patch where a car keeps the sky from the ground, darker still at each tyre */
class Contact {
  private q = quad(320, ['i0', 'i1', 'i2']); private m: THREE.Mesh; private P = [0, 1, 2, 3].map(() => new THREE.Vector3()); private X = new THREE.Vector3(); private Z = new THREE.Vector3();
  constructor(e: Engine, private V: Vehicles) {
    this.m = fixed(new THREE.Mesh(this.q.g, new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, ...MUL, side: THREE.DoubleSide, uniforms: { uCamAlt: U.uCamAlt }, vertexShader: PREC + CURVE + `in vec4 i0,i1,i2; uniform float uCamAlt; out vec2 q; flat out vec4 h;
void main(){ float w = length(i1.xyz), l = length(i2.xyz), m = i0.w*1.2; vec2 g = position.xz*(vec2(w,l)+m); vec3 p = i0.xyz+i1.xyz/w*g.x+i2.xyz/l*g.y, r = curve(p,uCamAlt); float d = length(r); q = g; h = vec4(w,l,i1.w*exp(-d*.0014),i0.w); gl_Position = projectionMatrix*viewMatrix*vec4(r*(1.-.0052-.022/max(d,1.)),1.); }`, fragmentShader: PREC + `in vec2 q; flat in vec4 h; layout(location=0) out vec4 o;
void main(){ float r = min(h.x,h.y)*.4; vec2 d = abs(q)-h.xy+r; float s = length(max(d,0.))+min(max(d.x,d.y),0.)-r, a = h.z*smoothstep(h.w,-h.w*1.5,s); o = vec4(vec3(1.-a),1.); }` })), -20); e.fx.add(this.m);
  }
  update() {
    const a = this.q.a, P = this.P, X = this.X, Z = this.Z; let n = 0; for (const v of this.V.insts) {
      const W: number[][] = v.m.p.x?.wheels; if (!W || W.length < 4 || !v.visible || !v.m.ready || v.near > 260 || v.inside && v.near > 9 || n > 300) continue; const k = 1 - clamp(v.gnd, 0, 1); if (k < .03) continue;
      for (let i = 0; i < 4; i++) { const e = v.hubs[i].elements; P[i].set(e[12], e[13] - W[i][3] * .985, e[14]).applyQuaternion(v.q); P[i].x += v.x - cam.x; P[i].y += v.y - cam.y; P[i].z += v.z - cam.z; }
      X.copy(P[1]).sub(P[0]).add(P[3]).sub(P[2]).normalize(); Z.copy(P[2]).sub(P[0]).add(P[3]).sub(P[1]).normalize(); const lo = v.m.p.lo, hi = v.m.p.hi, hw = (hi[0] - lo[0]) / 2 - .1, hl = (hi[2] - lo[2]) / 2 - .06, zc = (lo[2] + hi[2]) / 2 - (W[0][2] + W[2][2]) / 2, cx = (P[0].x + P[1].x + P[2].x + P[3].x) / 4 + Z.x * zc, cy = (P[0].y + P[1].y + P[2].y + P[3].y) / 4 + Z.y * zc, cz = (P[0].z + P[1].z + P[2].z + P[3].z) / 4 + Z.z * zc, big = W[0][3] > .55, so = big ? .8 : .3;
      a.set([cx, cy, cz, so, X.x * hw, X.y * hw, X.z * hw, (big ? .5 : .8) * k, Z.x * hl, Z.y * hl, Z.z * hl, 0], n++ * 12);
      if (v.near < 90) for (let i = 0; i < 4; i++) { const w = (W[i][4] ?? .24) / 2, l = W[i][3] * .34; a.set([P[i].x, P[i].y, P[i].z, .07 + W[i][3] * .12, X.x * w, X.y * w, X.z * w, .72 * k, Z.x * l, Z.y * l, Z.z * l, 0], n++ * 12); }
    } this.q.g.instanceCount = n; this.m.visible = n > 0; if (n) { this.q.b.clearUpdateRanges(); this.q.b.addUpdateRange(0, n * 12); this.q.b.needsUpdate = true; }
  }
}
const MK = tier.name === 'low' ? 1600 : 4200;
/** rubber on asphalt, ruts in grass, dirt and snow: a ring of short strips */
class Marks {
  private q = quad(MK, ['i0', 'i1', 'i2', 'i3']); private m: THREE.Mesh; private ox = 0; private oz = 0; private at = 0; n = 0; private lo = 1e9; private hi = -1;
  constructor(e: Engine) {
    this.m = fixed(new THREE.Mesh(this.q.g, new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, ...MUL, side: THREE.DoubleSide, uniforms: { uCamAlt: U.uCamAlt }, vertexShader: PREC + CURVE + `in vec4 i0,i1,i2,i3; uniform float uCamAlt; out vec3 q; flat out float k; out float D;
void main(){ float t = position.z*.5+.5; vec3 p = mix(i0.xyz,i1.xyz,t)+modelMatrix[3].xyz; vec2 s = mix(i2.xy,i2.zw,t); p.xz += s*position.x; p.y += .006; vec3 r = curve(p,uCamAlt); D = length(r); q = vec3(position.x, mix(i3.y,i3.z,t), mix(i0.w,i1.w,t)); k = i3.x; gl_Position = projectionMatrix*viewMatrix*vec4(r*(1.-.0044-.012/max(D,1.)),1.); }`, fragmentShader: PREC + `in vec3 q; flat in float k; in float D; layout(location=0) out vec4 o;
float h(vec2 p){ vec3 a = fract(vec3(p.xyx)*.1031); a += dot(a,a.yzx+33.33); return fract((a.x+a.y)*a.z); } float vn(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y); }
void main(){ float x = abs(q.x), e = smoothstep(1.,.86,x), n = smoothstep(60.,18.,D); float st = mix(.8, .5+.6*vn(vec2(q.x*9.+7.,q.y*1.3)), n)*mix(1., .72+.5*vn(vec2(q.x*3.,q.y*21.)), n), rim = .78+.3*smoothstep(.35,.85,x); float a = clamp(q.z*e*st*rim,0.,1.)*smoothstep(380.,240.,D);
  vec3 c = k < .5 ? vec3(.16,.155,.155) : k < 1.5 ? vec3(.46,.38,.3) : k < 2.5 ? vec3(.66,.72,.8) : vec3(.5,.46,.42); if (k > .5 && k < 1.5 || k > 2.5) { float b = step(.5,fract(q.y*7.+sign(q.x)*.25))*n; a *= .7+.45*b; } o = vec4(mix(vec3(1.),c,a),1.); }` })), -19); e.fx.add(this.m);
  }
  /** one strip from A to B; w half widths across, a strength */
  add(ax: number, ay: number, az: number, bx: number, by: number, bz: number, pa: number[], pb: number[], a0: number, a1: number, kind: number, u0: number, u1: number) {
    if (Math.hypot(bx - this.ox, bz - this.oz) > 6000) { this.ox = Math.round(bx); this.oz = Math.round(bz); this.n = this.at = 0; } const i = this.at; this.q.a.set([ax - this.ox, ay, az - this.oz, a0, bx - this.ox, by, bz - this.oz, a1, pa[0], pa[1], pb[0], pb[1], kind, u0, u1, 0], i * 16); this.lo = Math.min(this.lo, i); this.hi = Math.max(this.hi, i); this.at = (i + 1) % MK; this.n = Math.max(this.n, Math.min(MK, i + 1));
  }
  update() { this.m.visible = this.n > 0; if (!this.n) return; const e = this.m.matrixWorld.elements; e[12] = this.ox - cam.x; e[13] = -cam.y; e[14] = this.oz - cam.z; this.q.g.instanceCount = this.n; if (this.hi >= this.lo) { this.q.b.clearUpdateRanges(); this.q.b.addUpdateRange(this.lo * 16, (this.hi - this.lo + 1) * 16); this.q.b.needsUpdate = true; this.lo = 1e9; this.hi = -1; } }
}
/** four soft puffs with their own relief, drawn once */
function puffs() {
  const S = 128, d = new Uint8Array(S * S * 4 * 4), H = (x: number, y: number) => { const s = Math.sin(x * 127.1 + y * 311.7) * 43758.5453; return s - Math.floor(s); }, vn = (x: number, y: number) => { const i = Math.floor(x), j = Math.floor(y); let f = x - i, g = y - j; f = f * f * (3 - 2 * f); g = g * g * (3 - 2 * g); return (H(i, j) * (1 - f) + H(i + 1, j) * f) * (1 - g) + (H(i, j + 1) * (1 - f) + H(i + 1, j + 1) * f) * g; };
  for (let k = 0; k < 4; k++) { const D = new Float32Array(S * S); for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) { const u = (x + .5) / S * 2 - 1, v = (y + .5) / S * 2 - 1, r = Math.hypot(u, v), o = k * 17.3; const w = vn(u * 1.7 + o, v * 1.7 + o) - .5, z = vn(v * 1.9 + o + 5, u * 1.9 + o) - .5; let n = 0, a = .5, f = 2.4; for (let q = 0; q < 5; q++) { n += a * vn((u + w * .7) * f + o + q * 9, (v + z * .7) * f + o); a *= .55; f *= 2.05; } const e = Math.max(0, 1 - r); D[y * S + x] = clamp((n * 1.35 - .3 + e * 1.15 - .42) * 1.7, 0, 1) * sstep(1, .72, r); }
    for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) { const at = (a: number, b: number) => D[Math.min(S - 1, Math.max(0, b)) * S + Math.min(S - 1, Math.max(0, a))], c = at(x, y), u = (x + .5) / S * 2 - 1, v = (y + .5) / S * 2 - 1, nx = (at(x - 3, y) - at(x + 3, y)) * 1.1 + u * .75, ny = (at(x, y - 3) - at(x, y + 3)) * 1.1 + v * .75, i = (((k >> 1) * S + y) * S * 2 + (k & 1) * S + x) * 4; d[i] = clamp(nx * .5 + .5, 0, 1) * 255; d[i + 1] = clamp(ny * .5 + .5, 0, 1) * 255; d[i + 2] = c * 255; d[i + 3] = 255; } }
  const t = new THREE.DataTexture(d, S * 2, S * 2, THREE.RGBAFormat); t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.needsUpdate = true; return t;
}
const PN = 420;
interface Puff { x: number; y: number; z: number; vx: number; vy: number; vz: number; s: number; g: number; t: number; L: number; a: number; r: number; gr: number; b: number; rot: number; spin: number; tile: number; gy: number; drag: number; up: number }
class Smoke {
  p: Puff[] = []; private q = quad(PN, ['i0', 'i1', 'i2']); private m: THREE.Mesh; max = tier.name === 'low' ? 110 : tier.name === 'mid' ? 200 : PN; private ord: number[] = [];
  constructor(e: Engine) {
    this.m = fixed(new THREE.Mesh(this.q.g, new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, ...OVER, side: THREE.DoubleSide, uniforms: { ...U, uPuff: { value: puffs() } }, vertexShader: LIT + CURVE + `in vec4 i0,i1,i2; out vec2 q; out vec3 vR; out vec4 c; flat out vec3 L, A; out float y; flat out vec2 T;
void main(){ float s = sin(i2.x), k = cos(i2.x); vec2 g = position.xz; q = g; vec2 r = vec2(g.x*k-g.y*s, g.x*s+g.y*k)*i0.w; vec3 R = vec3(uViewR[0][0],uViewR[1][0],uViewR[2][0]), Up = vec3(uViewR[0][1],uViewR[1][1],uViewR[2][1]); vec3 p = i0.xyz+R*r.x+Up*r.y; y = (p.y-i2.z)/max(i0.w*.45,.08); vR = curve(p,uCamAlt); float d = length(i0.xyz); c = i1; c.a *= smoothstep(.5,2.6,d); T = vec2(mod(i2.y,2.),floor(i2.y*.5));
  vec2 m = sunMask(i0.xyz); L = uSunE*transmittance((uCamAlt+i0.y)*.001,uSunDir.y)*m.x*m.y*sunShadow(i0.xyz,vec3(0.,1.,0.)); A = ambientCube(vec3(0.,1.,0.))+lamps(i0.xyz,vec3(0.,1.,0.))*3.; gl_Position = projectionMatrix*viewMatrix*vec4(vR,1.); T += vec2(s,k)*0.; }`, fragmentShader: LIT + `in vec2 q; in vec3 vR; in vec4 c; flat in vec3 L, A; in float y; flat in vec2 T; uniform sampler2D uPuff; layout(location=0) out vec4 o;
void main(){ vec4 t = texture(uPuff,(q*.5+.5+T)*.5); float a = t.b*c.a*smoothstep(0.,1.,y); if (a < .004) discard; vec3 v = -normalize(vR), X = normalize(cross(vec3(0.,1.,0.),v)), Y = cross(v,X); vec2 n = t.xy*2.-1.; vec3 N = normalize(X*n.x+Y*n.y+v*.55); float w = saturate(dot(N,uSunDir)*.6+.4), f = pow(saturate(dot(-v,uSunDir)),6.)*(1.-t.b)*1.4; vec3 l = c.rgb*(A*(.72+.28*N.y)+L*(w*.26+f*.3)); vec4 ap = aerial(vR); o = vec4((l*ap.a+ap.rgb)*a,a); }` })), 7); e.fx.add(this.m);
  }
  add(o: Partial<Puff> & { x: number; y: number; z: number }) { if (this.p.length >= this.max) { let k = 0, m = -1; for (let i = 0; i < this.p.length; i += 7) { const f = this.p[i].t / this.p[i].L; if (f > m) { m = f; k = i; } } this.p[k] = this.p[this.p.length - 1]; this.p.pop(); } this.p.push({ vx: 0, vy: .3, vz: 0, s: .5, g: 1.2, t: 0, L: 1.6, a: .4, r: .8, gr: .8, b: .82, rot: Math.random() * 6.3, spin: (Math.random() - .5) * 1.2, tile: Math.random() * 4 | 0, gy: o.y, drag: 1.6, up: .25, ...o }); }
  update(dt: number) {
    const P = this.p, w = U.uWind.value; for (let i = P.length - 1; i >= 0; i--) { const p = P[i]; p.t += dt; if (p.t > p.L) { P[i] = P[P.length - 1]; P.pop(); continue; } const k = Math.exp(-p.drag * dt); p.vx = p.vx * k + w.x * .16 * (1 - k); p.vz = p.vz * k + w.y * .16 * (1 - k); p.vy = p.vy * k + p.up * (1 - k); p.x += p.vx * dt; p.y += p.vy * dt; p.z += p.vz * dt; p.s += p.g * dt * (1 - p.t / p.L * .6); p.rot += p.spin * dt; }
    const n = P.length; this.m.visible = n > 0; this.q.g.instanceCount = n; if (!n) return; const O = this.ord; O.length = n; for (let i = 0; i < n; i++) O[i] = i; const D = (p: Puff) => (p.x - cam.x) ** 2 + (p.y - cam.y) ** 2 + (p.z - cam.z) ** 2; O.sort((a, b) => D(P[b]) - D(P[a])); const a = this.q.a; for (let i = 0; i < n; i++) { const p = P[O[i]], f = p.t / p.L; a.set([p.x - cam.x, p.y - cam.y, p.z - cam.z, p.s, p.r, p.gr, p.b, p.a * sstep(0, .12, f) * (1 - f) * (1 - f * .35), p.rot, p.tile, p.gy - cam.y, 0], i * 12); } this.q.b.clearUpdateRanges(); this.q.b.addUpdateRange(0, n * 12); this.q.b.needsUpdate = true;
  }
}
/** colour of what a wheel throws up, per surface; null = nothing loose there */
const DUST: Record<number, [number, number, number, number]> = { [SU.gravel]: [.42, .37, .31, .8], [SU.dirt]: [.36, .26, .17, 1], [SU.grass]: [.25, .24, .14, .3], [SU.sand]: [.62, .52, .38, 1.1], [SU.snow]: [.9, .93, .97, 1], [SU.mud]: [.2, .14, .09, .3], [SU.ice]: [.85, .9, .95, .25] };
interface Tr { on: boolean; x: number; y: number; z: number; p: number[]; a: number; u: number; k: number; e: number; d: number }
interface Spark { x: number; y: number; z: number; vx: number; vy: number; vz: number; t: number; L: number; gy: number }
export class Fx {
  contact: Contact; marks: Marks; smoke: Smoke; private tr = new Map<Ride, Tr[]>(); private sp: Spark[] = [];
  constructor(private e: Engine, private V: Vehicles, private rides: Ride[]) { this.contact = new Contact(e, V); this.marks = new Marks(e); this.smoke = new Smoke(e); }
  /** burst of sparks and grit where metal met something, world position, speed of the hit */
  hit(x: number, y: number, z: number, v: number, vx = 0, vy = 0, vz = 0) { const n = Math.min(26, 4 + v * 1.6 | 0); for (let i = 0; i < n && this.sp.length < 240; i++) this.sp.push({ x, y, z, vx: vx * .5 + (Math.random() - .5) * v * 1.1, vy: vy * .3 + Math.random() * v * .55 + .5, vz: vz * .5 + (Math.random() - .5) * v * 1.1, t: 0, L: .25 + Math.random() * .7, gy: y - 1.2 }); if (v > 3.5) for (let i = 0; i < Math.min(7, v * .7); i++) this.smoke.add({ x, y, z, vx: vx * .3 + (Math.random() - .5) * 3, vy: .8 + Math.random(), vz: vz * .3 + (Math.random() - .5) * 3, s: .25, g: 1.6, L: .9 + Math.random() * .6, a: .3, r: .4, gr: .38, b: .36, gy: y - 1.5 }); }
  private car(r: CarRide, dt: number) {
    let T = this.tr.get(r); if (!T) this.tr.set(r, (T = [0, 1, 2, 3].map(() => ({ on: false, x: 0, y: 0, z: 0, p: [0, 0], a: 0, u: 0, k: 0, e: 0, d: 0 })))); const b = r.b, wet = U.uWet.value, sp = b.speed;
    for (let i = 0; i < 4; i++) {
      const w = r.car.w[i], t = T[i]; if (!w.on || w.Fz < 50) { t.on = false; continue; } const s = w.s, sf = SURF[w.surf], x = b.px + w.cx, y = b.py + w.cy, z = b.pz + w.cz, vs = Math.hypot(w.w * s.R - w.vx, w.vy), load = clamp(w.Fz / s.F0, 0, 1.6), loose = sf.loose > .08 || sf.soft > .1, snow = w.surf === SU.snow || w.surf === SU.ice;
      const hard = sstep(1.05, 2.4, w.slip) * sstep(.7, 3.2, vs) * load, a = loose ? clamp(.22 * sf.soft * 1.6 + .18 + sstep(1, 4, vs) * .5, 0, .85) * (w.surf === SU.ice ? .3 : 1) : clamp(hard * .85, 0, .92) * (1 - wet * .7), k = loose ? (snow ? 2 : w.surf === SU.gravel ? 3 : 1) : 0;
      const hw = s.W * .47, px = w.rx * hw, pz = w.rz * hw; if (a > .03 || t.a > .03) { const d = Math.hypot(x - t.x, z - t.z); if (!t.on || d > 6 || t.k !== k) { t.on = true; t.x = x; t.y = y; t.z = z; t.p = [px, pz]; t.a = 0; t.k = k; } else if (d > .16 + sp * .004) { this.marks.add(t.x, t.y, t.z, x, y, z, t.p, [px, pz], t.a, a, k, t.u, t.u + d); t.u = (t.u + d) % 400; t.x = x; t.y = y; t.z = z; t.p = [px, pz]; t.a = a; } } else t.on = false;
      // smoke from hard sliding rubber, dust from anything loose, spray from wet ground
      const back = w.w * s.R - w.vx; if (!loose && wet < .4) { const pw = Math.min(vs * w.Fz * w.muN / 9000, 5.5) * sstep(1.2, 2.6, w.slip) * sstep(1.4, 5, vs); t.e += pw * dt * 13; while (t.e > 1) { t.e--; const j = .25; this.smoke.add({ x: x + (Math.random() - .5) * j, y: y + .1, z: z + (Math.random() - .5) * j, vx: b.vx * .22 - w.ex * back * .16 + (Math.random() - .5) * .9, vy: .5 + Math.random() * .7, vz: b.vz * .22 - w.ez * back * .16 + (Math.random() - .5) * .9, s: .2 + Math.random() * .16, g: 1.5 + pw * .3, L: 1.3 + Math.random() * 1.3, a: clamp(.13 + pw * .06, 0, .42), r: .78, gr: .78, b: .8, gy: y, up: .5 }); } }
      const D = DUST[w.surf]; if (D && !(wet > .5 && !snow)) { const q = (sstep(3, 26, sp) * .8 + sstep(1.5, 8, vs) * 1.5) * D[3] * load; t.d += q * dt * 16; while (t.d > 1) { t.d--; this.smoke.add({ x: x - w.ex * .2, y: y + .08, z: z - w.ez * .2, vx: b.vx * .32 - w.ex * back * .22 + (Math.random() - .5) * 1.4, vy: .5 + Math.random() * 1.2 + vs * .06, vz: b.vz * .32 - w.ez * back * .22 + (Math.random() - .5) * 1.4, s: .22 + Math.random() * .2, g: 1.5 + sp * .035, L: 1.1 + Math.random() * 1.5, a: .22 + .1 * D[3], r: D[0], gr: D[1], b: D[2], gy: y, up: .12, drag: 1.9 }); } }
      if ((wet > .25 || w.wet > .3) && !loose && sp > 9) { t.d += sstep(9, 38, sp) * Math.max(wet, w.wet) * dt * 34; while (t.d > 1) { t.d--; this.smoke.add({ x: x - w.ex * .3, y: y + .15, z: z - w.ez * .3, vx: b.vx * .55 + (Math.random() - .5) * 1.8, vy: 1 + Math.random() * 1.6, vz: b.vz * .55 + (Math.random() - .5) * 1.8, s: .25, g: 2.2, L: .5 + Math.random() * .6, a: .17, r: .72, gr: .76, b: .8, gy: y, up: -.8, drag: 2.4 }); } }
    }
    for (const h of r.hits) if (h.v > 1.6) { const R = b.R; void R; this.hit(h.x, h.y, h.z, h.v, b.vx, b.vy, b.vz); }
  }
  update(dt: number, live: boolean) {
    if (live && dt > 0) for (const r of this.rides) if (r.kind === 'car' && (!r.idle || r.b.speed > .5) && r.v.near < 220) this.car(r as CarRide, dt);
    this.contact.update(); this.marks.update(); this.smoke.update(live ? dt : 0); const G = this.V.glow, L = this.sp; for (let i = L.length - 1; i >= 0; i--) { const p = L[i]; if (live) { p.t += dt; p.vy -= 9.8 * dt; p.x += p.vx * dt; p.y += p.vy * dt; p.z += p.vz * dt; if (p.y < p.gy) { p.y = p.gy; p.vy *= -.35; } } if (p.t > p.L) { L[i] = L[L.length - 1]; L.pop(); continue; } const f = 1 - p.t / p.L; this.late.push(p.x - cam.x, p.y - cam.y, p.z - cam.z, f); } void G;
  }
  /** glow points are collected again every frame by the vehicles, so sparks wait for that moment */
  private late: number[] = []; sparks() { const l = this.late, G = this.V.glow; for (let i = 0; i < l.length; i += 4) G.add(l[i], l[i + 1], l[i + 2], 1, .5 + l[i + 3] * .3, .12, .035 + l[i + 3] * .05); l.length = 0; }
}
void ({} as VehInst);
