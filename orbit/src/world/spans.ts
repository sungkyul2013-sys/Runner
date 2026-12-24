import * as THREE from 'three';
import { inflateSync } from 'fflate';
import type { Engine } from '../core/engine';
import { U, cam, tier } from '../core/shared';
import { CURVE, LIT, PREC } from '../core/glsl';
import { BASE } from './loader';
import { fetchPack } from './codec';
/** Bridges over water, seen from beyond the streets that are built in full: deck, parapets and piers as plain shapes, one instance every 40 m. */
const VS = PREC + CURVE + `in vec4 iA; in vec4 iB; in vec3 aC; uniform float uCamAlt, uIn; out vec3 vP, vR; flat out vec3 vN; flat out float vC; void main(){
  vec3 a = iA.xyz, b = iB.xyz, d = b-a; float L = length(d.xz); vec2 t = d.xz/max(L,.01), r = vec2(-t.y,t.x); float W = iA.w+.3, big = step(6.,iA.w); vec3 q = modelMatrix[3].xyz;
  if (aC.x < .5) q += mix(a,b,position.z)+vec3(r.x*position.x*W,position.y,r.y*position.x*W); else { float top = a.y-1.1, w = position.x*mix(.85,1.3,big), h = position.z*mix(.7,1.05,big); q += vec3(a.x+r.x*w+t.x*h, mix(iB.w-3.,top,position.y), a.z+r.y*w+t.y*h); }
  vN = aC.x < .5 ? (aC.y > .5 ? vec3(0.,1.,0.) : aC.y < -.5 ? vec3(0.,-1.,0.) : vec3(r.x,0.,r.y)*aC.z) : vec3(r.x*aC.y+t.x*aC.z,0.,r.y*aC.y+t.y*aC.z);
  if (length((modelMatrix[3].xyz+(a+b)*.5).xz) < uIn) q = vec3(0.,-9e5,0.); vC = aC.x < .5 && aC.y > .5 ? 1. : 0.; vP = q; vR = curve(q,uCamAlt); gl_Position = projectionMatrix*viewMatrix*vec4(vR,1.); }`;
const FS = LIT + `in vec3 vP, vR; flat in vec3 vN; flat in float vC; layout(location=0) out vec4 o; void main(){ vec3 v = normalize(-vP), N = vN; if (dot(N,v) < 0.) N = -N; Surf s; s.alb = vC > .5 ? vec3(.075,.077,.08) : vec3(.36,.35,.33); s.rough = .9; s.metal = 0.; s.spec = .4; s.ao = vN.y < -.5 ? .35 : .9; s.emit = vC*vec3(1.,.72,.42)*.055*uNight; s.n = N; gN = N; o = vec4(applyAP(shade(s,vP,v,sunShadow(vP,N)),vR), encD(vR)); }`;
const SEC = 8192;
export class Spans {
  private list: { x: number; z: number; m: THREE.Mesh }[] = []; private fr = new THREE.Frustum(); private M = new THREE.Matrix4(); private box = new THREE.Box3(); private inn = { value: 400 };
  constructor(private e: Engine) { void this.load(); e.onUpdate.push(() => this.update()); }
  private async load() {
    try {
      const a = await fetchPack(new URL(BASE + 'spans.json', location.href).href), n = new DataView(a.buffer, a.byteOffset).getUint32(0, true), raw = inflateSync(a.subarray(16)), f = new Float32Array(raw.buffer.slice(raw.byteOffset, raw.byteOffset + n * 32)), by = new Map<string, number[]>();
      for (let i = 0; i < n; i++) { const k = Math.floor(f[i] / SEC) + '_' + Math.floor(f[2 * n + i] / SEC); let l = by.get(k); if (!l) by.set(k, (l = [])); l.push(i); }
      const P: number[] = [], C: number[] = [], I: number[] = [], quad = (p: number[][], c: number[]) => { const b = P.length / 3; for (const q of p) { P.push(...q); C.push(...c); } I.push(b, b + 1, b + 2, b, b + 2, b + 3); };
      quad([[-1, -.12, 0], [-1, -.12, 1], [1, -.12, 1], [1, -.12, 0]], [0, 1, 0]); quad([[-1, -1.2, 0], [1, -1.2, 0], [1, -1.2, 1], [-1, -1.2, 1]], [0, -1, 0]); for (const s of [-1, 1]) quad([[s, -1.2, 0], [s, -1.2, 1], [s, .95, 1], [s, .95, 0]], [0, 0, s]);
      for (const [x, z] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) quad([[x - z, 0, z - x], [x + z, 0, z + x], [x + z, 1, z + x], [x - z, 1, z - x]], [1, x, z]);
      const mat = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: VS, fragmentShader: FS, uniforms: { ...U, uIn: this.inn }, side: THREE.DoubleSide }), pos = new THREE.Float32BufferAttribute(P, 3), col = new THREE.Float32BufferAttribute(C, 3);
      for (const [k, l] of by) { const [i, j] = k.split('_').map(Number), x = i * SEC, z = j * SEC, A = new Float32Array(l.length * 8); l.forEach((q, r) => A.set([f[q] - x, f[n + q], f[2 * n + q] - z, f[6 * n + q], f[3 * n + q] - x, f[4 * n + q], f[5 * n + q] - z, f[7 * n + q]], r * 8)); const g = new THREE.InstancedBufferGeometry(), b = new THREE.InstancedInterleavedBuffer(A, 8); g.setAttribute('position', pos); g.setAttribute('aC', col); g.setIndex(I); g.setAttribute('iA', new THREE.InterleavedBufferAttribute(b, 4, 0)); g.setAttribute('iB', new THREE.InterleavedBufferAttribute(b, 4, 4)); g.instanceCount = l.length; const m = new THREE.Mesh(g, mat); m.frustumCulled = false; m.matrixAutoUpdate = m.matrixWorldAutoUpdate = false; m.visible = false; this.e.scene.add(m); this.list.push({ x, z, m }); }
    } catch (x) { console.warn('spans', x); }
  }
  private update() {
    const e = this.e; this.inn.value = Math.max(350, e.city.hole - 60); this.fr.setFromProjectionMatrix(this.M.multiplyMatrices(e.camera.projectionMatrix, e.camera.matrixWorldInverse)); const far = tier.name === 'low' ? 14000 : tier.name === 'mid' ? 20000 : 30000;
    for (const s of this.list) { const X = s.x - cam.x, Z = s.z - cam.z, d = Math.hypot(Math.max(0, X, -X - SEC), Math.max(0, Z, -Z - SEC)); this.box.min.set(X - 50, -40 - cam.y - d * d * 8e-8, Z - 50); this.box.max.set(X + SEC + 50, 240 - cam.y, Z + SEC + 50); s.m.visible = d < far && this.fr.intersectsBox(this.box); if (s.m.visible) { const E = s.m.matrixWorld.elements; E[12] = X; E[13] = -cam.y; E[14] = Z; } }
  }
}
