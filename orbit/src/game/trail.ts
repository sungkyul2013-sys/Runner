import * as THREE from 'three';
import type { Engine } from '../core/engine';
import { U, cam } from '../core/shared';
import { CURVE, PREC, LIT } from '../core/glsl';
import type { Body } from './body';
/** The way ahead, painted in light on the road: arrows in the proper lane, sky blue while the speed is right for the next bend, amber when it is time to lift, red when it is time to brake. */
const N = 26, SP = 7.2, ALAT = 6.2, ABRK = 6.4;
interface Spot { x: number; y: number; z: number; yaw: number; g: number; v: number; c: number }
const VS = PREC + CURVE + /* glsl */ `in vec4 aP, aQ; uniform float uCamAlt; out vec2 vU; out float D; flat out vec2 vK; void main(){
  float cy = cos(aP.w), sy = sin(aP.w); vec3 f = normalize(vec3(sy, aQ.x, -cy)), r = vec3(cy, 0., sy); vec3 P = aP.xyz + r*position.x*1.2 + f*position.y*1.75; vec3 q = curve(P, uCamAlt); D = length(q); vU = position.xy; vK = aQ.yz; gl_Position = projectionMatrix*viewMatrix*vec4(q*(1.-.0062-.03/max(D,1.)), 1.); }`;
const FS = LIT + /* glsl */ `
in vec2 vU; in float D; flat in vec2 vK; uniform float uT; layout(location=0) out vec4 o;
void main(){
  float y = vU.y - .42 + abs(vU.x)*1.02, px = fwidth(y)*1.1, w = .27; float a = smoothstep(w+px, w-px, abs(y)) * smoothstep(1., 1.-fwidth(vU.x)*1.6, abs(vU.x));
  float run = fract(vK.y*.16 - uT*1.15); a *= (.62 + .5*pow(run, 3.)) * smoothstep(5., 12., D) * (1.-smoothstep(105., 172., D)); if (a < .01) discard;
  vec3 c = vK.x < .5 ? mix(vec3(.1,.56,1.), vec3(1.,.5,.04), vK.x*2.) : mix(vec3(1.,.5,.04), vec3(1.,.07,.02), vK.x*2.-1.); o = vec4(c*mix(1.15, 8.5, 1.-uNight), a*.86); }`;
export class Trail {
  private m: THREE.Mesh; private b: THREE.InstancedInterleavedBuffer; private a = new Float32Array(N * 8); private g: THREE.InstancedBufferGeometry; private t = { value: 0 };
  private P: number[] = []; private L = new Float32Array(0); private at = 0; private C = new Map<number, Spot>(); /** distance along the way, and off to the side of it */ s = 0; off = 0;
  constructor(private e: Engine, private gy: (x: number, z: number, y?: number) => number) {
    const g = (this.g = new THREE.InstancedBufferGeometry()); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0]), 3)); g.setIndex([0, 1, 2, 0, 2, 3]); this.b = new THREE.InstancedInterleavedBuffer(this.a, 8, 1); this.b.setUsage(THREE.DynamicDrawUsage); g.setAttribute('aP', new THREE.InterleavedBufferAttribute(this.b, 4, 0)); g.setAttribute('aQ', new THREE.InterleavedBufferAttribute(this.b, 4, 4)); g.instanceCount = 0;
    this.m = new THREE.Mesh(g, new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: VS, fragmentShader: FS, uniforms: { ...U, uT: this.t }, transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.SrcAlphaFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor })); this.m.frustumCulled = false; this.m.matrixAutoUpdate = this.m.matrixWorldAutoUpdate = false; this.m.visible = false; this.m.renderOrder = 3; e.fx.add(this.m);
  }
  hide() { this.m.visible = false; }
  private point(d: number): [number, number, number, number] { const L = this.L, P = this.P, n = L.length; let a = 0, b = n - 1; while (b - a > 1) { const m = (a + b) >> 1; if (L[m] <= d) a = m; else b = m; } const t = Math.max(0, Math.min(1, (d - L[a]) / Math.max(1e-6, L[b] - L[a]))), dx = P[b * 2] - P[a * 2], dz = P[b * 2 + 1] - P[a * 2 + 1], l = Math.hypot(dx, dz) || 1; return [P[a * 2] + dx * t, P[a * 2 + 1] + dz * t, dx / l, dz / l]; }
  /** where the point is on the way: near the last place first, the whole way when it was lost */
  private find(x: number, z: number) { const P = this.P, L = this.L, n = L.length; const go = (a: number, b: number) => { let bd = 1e18, bi = 0, bs = 0; for (let i = a; i < b; i++) { const dx = P[i * 2 + 2] - P[i * 2], dz = P[i * 2 + 3] - P[i * 2 + 1], l2 = dx * dx + dz * dz + 1e-9, t = Math.max(0, Math.min(1, ((x - P[i * 2]) * dx + (z - P[i * 2 + 1]) * dz) / l2)), d = (P[i * 2] + dx * t - x) ** 2 + (P[i * 2 + 1] + dz * t - z) ** 2; if (d < bd) { bd = d; bi = i; bs = L[i] + (L[i + 1] - L[i]) * t; } } this.at = bi; this.s = bs; this.off = Math.sqrt(bd); }; go(Math.max(0, this.at - 6), Math.min(n - 1, this.at + 9)); if (this.off > 45) go(0, n - 1); }
  /** an arrow at distance d along the way: moved from the middle of a two-way road into the lane, set on the real road surface */
  private spot(d: number, y: number, near: number): Spot {
    const [x, z, tx, tz] = this.point(d), [, , ax, az] = this.point(Math.max(0, d - 9)), [, , bx, bz] = this.point(d + 9); let X = x, Z = z, Y = -1e9, fx = tx, fz = tz, bd = 15; let hw = 0, one = true; this.e.city.near(x, z, 15, (e, q, r, ex0, ez0) => { const ex = e.x[q + 1] - e.x[q], ez = e.z[q + 1] - e.z[q], l = Math.hypot(ex, ez) || 1, k = (ex * tx + ez * tz) / l, h = e.y[q]; if (Math.abs(k) < .7 || Math.abs(h - y) > 7) return; const s = r + (1 - Math.abs(k)) * 20; if (s < bd) { bd = s; hw = e.hw; one = !!e.one; const g = k < 0 ? -1 : 1; fx = ex / l * g; fz = ez / l * g; X = ex0; Z = ez0; } });
    if (hw && !one) { const o = hw * .5 * (x > 17500 && z < 45000 ? 1 : -1); X -= fz * o; Z += fx * o; } const yaw = Math.atan2(fx, -fz); Y = this.gy(X, Z, y + 2.2); const y2 = this.gy(X + fx * 2, Z + fz * 2, Y + 1.6), g = Math.max(-.3, Math.min(.3, (y2 - Y) / 2)); const da = Math.abs(Math.atan2(ax * bz - az * bx, ax * bx + az * bz)); return { x: X, y: Y, z: Z, yaw, g, v: Math.sqrt(ALAT * 18 / Math.max(da, .012)), c: near };
  }
  update(dt: number, path: number[], b: Body) {
    this.t.value = (this.t.value + dt) % 200; if (path.length < 4) { this.hide(); this.P = path; return; } if (path !== this.P) { this.P = path; this.C.clear(); this.at = 0; const n = path.length / 2, L = (this.L = new Float32Array(n)); for (let i = 1; i < n; i++) L[i] = L[i - 1] + Math.hypot(path[i * 2] - path[i * 2 - 2], path[i * 2 + 1] - path[i * 2 - 1]); }
    this.find(b.px, b.pz); if (this.off > 60) { this.hide(); return; } const end = this.L[this.L.length - 1], i0 = Math.ceil((this.s + 6) / SP), V = Math.max(0, b.fwd), A = this.a; let n = 0, y = b.py - .4; for (const k of this.C.keys()) if (k < i0 || k > i0 + N) this.C.delete(k);
    let fresh = 0; const vs: number[] = []; for (let i = i0; i < i0 + N && i * SP < end; i++) { const d = i * SP - this.s, cls = d < 40 ? 0 : d < 95 ? 1 : 2; let q = this.C.get(i); if (!q || (q.c !== cls && fresh < 5)) { fresh++; q = this.spot(i * SP, y, cls); this.C.set(i, q); } y = q.y; const o = n * 8; A[o] = q.x - cam.x; A[o + 1] = q.y + .03 - cam.y; A[o + 2] = q.z - cam.z; A[o + 3] = q.yaw; A[o + 4] = q.g; A[o + 6] = i; vs.push(q.v); n++; }
    /* the fastest one may be at each arrow and still make every bend behind it */ let v2 = 1e9; for (let k = n - 1; k >= 0; k--) { v2 = Math.min(vs[k] * vs[k], v2 + 2 * ABRK * SP); const q = V / Math.max(4, Math.sqrt(v2)); A[k * 8 + 5] = Math.max(0, Math.min(1, (q - .9) / .34)); }
    this.m.visible = n > 0; this.g.instanceCount = n; this.b.clearUpdateRanges(); this.b.addUpdateRange(0, n * 8); this.b.needsUpdate = true;
  }
}
