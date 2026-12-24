import * as THREE from 'three';
import type { Engine } from '../core/engine';
import { U, cam } from '../core/shared';
import { CURVE, LIT } from '../core/glsl';
import { swell } from '../world/swell';
import { clamp, sstep } from './body';
/** Foam lying on the water: rings that run out from a blow, patches left behind by whatever ploughs through. They ride on the waves. */
interface Patch { x: number; y: number; z: number; r: number; g: number; t: number; L: number; a: number; k: number; s: number; rot: number }
const N = 180;
export class Foam {
  private p: Patch[] = []; private a = new Float32Array(N * 8); private b: THREE.InstancedInterleavedBuffer; private g = new THREE.InstancedBufferGeometry(); private m: THREE.Mesh;
  constructor(e: Engine) {
    const g = this.g, b = (this.b = new THREE.InstancedInterleavedBuffer(this.a, 8)); b.setUsage(THREE.DynamicDrawUsage); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, 0, -1, 1, 0, -1, 1, 0, 1, -1, 0, 1], 3)); g.setIndex([0, 2, 1, 0, 3, 2]); g.setAttribute('i0', new THREE.InterleavedBufferAttribute(b, 4, 0)); g.setAttribute('i1', new THREE.InterleavedBufferAttribute(b, 4, 4)); g.instanceCount = 0;
    const m = (this.m = new THREE.Mesh(g, new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor, side: THREE.DoubleSide, uniforms: { ...U }, vertexShader: LIT + CURVE + `in vec4 i0,i1; out vec2 q; out vec3 vR; flat out vec4 h; flat out vec3 L;
void main(){ float s = sin(i1.w*6.283), k = cos(i1.w*6.283); vec2 g = position.xz; q = g; vec3 p = i0.xyz+vec3(g.x*k-g.y*s, 0., g.x*s+g.y*k)*i0.w; vR = curve(p,uCamAlt); h = i1; float d = length(vR); vec2 m = sunMask(i0.xyz); L = ambientCube(vec3(0.,1.,0.))+uSunE*transmittance(.001,uSunDir.y)*max(uSunDir.y,0.)/PI*m.x*m.y*sunShadow(i0.xyz+vec3(0.,.1,0.),vec3(0.,1.,0.))+lamps(i0.xyz,vec3(0.,1.,0.)); gl_Position = projectionMatrix*viewMatrix*vec4(vR*(1.-.006-.03/max(d,1.)),1.); }`, fragmentShader: LIT + `in vec2 q; in vec3 vR; flat in vec4 h; flat in vec3 L; layout(location=0) out vec4 o;
void main(){ float d = length(q); if (d > 1.) discard; vec2 p = q*mix(2.2,4.4,h.y)+h.w*37.; float n = vnoise(p*2.3)*.45+vnoise(p*5.9+3.)*.33+vnoise(p*13.7)*.28; float s = h.y < .5 ? smoothstep(1.,.1,d) : smoothstep(.17,0.,abs(d-.8))*.95+.4*smoothstep(.85,.2,d)*(1.-h.z); float T = mix(.98,.4,s)+h.z*.2; /* lace: the older, the more holes */ float a = h.x*smoothstep(T, T+.24, n); if (a < .004) discard; vec4 ap = aerial(vR); o = vec4((L*.8*ap.a+ap.rgb)*a,a); }` }))); m.frustumCulled = false; m.matrixAutoUpdate = m.matrixWorldAutoUpdate = false; m.renderOrder = 2; e.fx.add(m);
  }
  /** kind 0 patch, 1 ring; g: how fast it widens */
  add(x: number, y: number, z: number, r: number, g: number, L: number, a: number, k: 0 | 1) { const q = { x, y, z, r, g, t: 0, L, a, k, s: Math.random(), rot: Math.random() }; if (this.p.length >= N) this.p[Math.random() * N | 0] = q; else this.p.push(q); }
  update(dt: number) {
    const P = this.p; let n = 0; for (let i = P.length - 1; i >= 0; i--) { const p = P[i]; p.t += dt; if (p.t > p.L) { P[i] = P[P.length - 1]; P.pop(); continue; } p.r += p.g * dt * (1 - p.t / p.L * .75); }
    for (const p of P) { const f = p.t / p.L; this.a.set([p.x - cam.x, p.y + swell.at(p.x, p.z) + .03 - cam.y, p.z - cam.z, p.r, p.a * sstep(0, .06, f) * (1 - f) * (1 - f * .4), p.k, f, p.rot], n++ * 8); } this.m.visible = n > 0; this.g.instanceCount = n; if (n) { this.b.clearUpdateRanges(); this.b.addUpdateRange(0, n * 8); this.b.needsUpdate = true; } void clamp;
  }
}
/** what one blow against the water throws up. k is how much hull went under times how fast */
export function crown(add: (o: any) => void, foam: Foam, x: number, y: number, z: number, v: number, k: number, vx: number, vz: number, w: number, amount = 1) {
  const R = Math.random, e = clamp(k * .32, .15, 2.6), up = Math.min(12, 1.6 + v * .42) * (.55 + .3 * e), n = Math.round((4 + 9 * e) * amount), c = { r: .88, gr: .92, b: .95, gy: y - .35, spin: 0 };
  for (let i = 0; i < n; i++) { const a = R() * 6.283, o = (.35 + .65 * R()) * w, s = R(); add({ ...c, x: x + Math.cos(a) * o, y: y + .1, z: z + Math.sin(a) * o, vx: vx * .3 + Math.cos(a) * (1 + up * .42) * (.5 + s), vy: up * (.45 + .75 * R()), vz: vz * .3 + Math.sin(a) * (1 + up * .42) * (.5 + s), s: .3 + .35 * e * R(), g: 1.1 + .7 * e, L: .7 + .35 * Math.sqrt(up) * R(), a: .85, tile: 4 + (R() * 2 | 0), up: -30, drag: .34, rot: (R() - .5) * .9 }); }
  for (let i = 0; i < 1 + e * 2; i++) add({ ...c, x: x + (R() - .5) * w, y: y + .4, z: z + (R() - .5) * w, vx: vx * .2 + (R() - .5) * 2, vy: up * .3 * R(), vz: vz * .2 + (R() - .5) * 2, s: .7 * e + .4, g: 2.2 + e, L: 1.1 + R() * .9, a: .24, tile: 6, up: -.6, drag: 1.3 });
  foam.add(x, y, z, w * .6, 1.4 + 1 * e, 1.8 + .6 * e, .8, 1); foam.add(x + vx * .1, y, z + vz * .1, w * (.55 + .28 * e), .4, 2.2 + 1.1 * e, .7, 0);
}
