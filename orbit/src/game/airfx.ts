import * as THREE from 'three';
import type { Engine } from '../core/engine';
import { U, cam } from '../core/shared';
import { CURVE, LIT } from '../core/glsl';
import { clamp, sstep } from './body';
/** What engines and wings write into the air: flames with their shock diamonds, and ribbons of vapour or smoke. */
const ADD = { transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor } as const;
const OVER = { transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor } as const;
const fixed = (m: THREE.Mesh, order: number) => { m.frustumCulled = false; m.matrixAutoUpdate = m.matrixWorldAutoUpdate = false; m.renderOrder = order; return m; };
export class Plumes {
  private g: THREE.InstancedBufferGeometry; private a = new Float32Array(48 * 12); private b: THREE.InstancedInterleavedBuffer; private m: THREE.Mesh; private n = 0; private t = { value: 0 };
  constructor(e: Engine) {
    const R = 16, K = 14, p: number[] = [], ix: number[] = []; for (let k = 0; k <= K; k++) for (let i = 0; i <= R; i++) { const a = i / R * Math.PI * 2; p.push(Math.cos(a), Math.sin(a), (k / K) ** 1.4); } for (let k = 0; k < K; k++) for (let i = 0; i < R; i++) { const o = k * (R + 1) + i; ix.push(o, o + 1, o + R + 1, o + 1, o + R + 2, o + R + 1); }
    const g = (this.g = new THREE.InstancedBufferGeometry()); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setIndex(ix); const b = (this.b = new THREE.InstancedInterleavedBuffer(this.a, 12)); b.setUsage(THREE.DynamicDrawUsage); ['i0', 'i1', 'i2'].forEach((k, i) => g.setAttribute(k, new THREE.InterleavedBufferAttribute(b, 4, i * 4))); g.instanceCount = 0;
    this.m = fixed(new THREE.Mesh(g, new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, ...ADD, side: THREE.DoubleSide, uniforms: { ...U, uT: this.t }, vertexShader: LIT + CURVE + `in vec4 i0,i1,i2; uniform float uT; out vec3 vR, N; out float z; flat out vec4 k; out vec2 q;
void main(){ vec3 A = normalize(i1.xyz), X = normalize(cross(abs(A.y) > .9 ? vec3(1.,0.,0.) : vec3(0.,1.,0.),A)), Y = cross(A,X); z = position.z; float L = i1.w, ab = i2.x, core = i2.w; float w = core > .5 ? .62*(1.-z*.72) : (1.+.22*sin(min(z*3.2,1.6)))*(1.-z*z*.62); float fl = 1.+.05*sin(uT*61.+i2.y*7.+z*9.)+.035*sin(uT*97.+z*17.+i2.y);
  vec2 e = position.xy; e.y *= mix(1.,.42+.4*z,i2.z); vec3 r = (X*e.x+Y*e.y)*i0.w*w*fl; vec3 p = i0.xyz+A*(z*L*fl)+r; N = normalize(X*e.x+Y*e.y+A*.12); q = vec2(z*L/i0.w, atan(position.y,position.x)); k = i2; vR = curve(p,uCamAlt); gl_Position = projectionMatrix*viewMatrix*vec4(vR,1.); }`, fragmentShader: LIT + `in vec3 vR, N; in float z; flat in vec4 k; in vec2 q; uniform float uT; layout(location=0) out vec4 o;
void main(){ vec3 v = -normalize(vR); float f = abs(dot(normalize(N),v)), ab = k.x, d = q.x; float n = vnoise(vec2(q.y*2.6,d*1.3-uT*34.))*.6+vnoise(vec2(q.y*6.1+3.,d*3.1-uT*57.))*.4; float soft = pow(f,1.6)*(.72+.55*n);
  float dia = pow(max(0.,cos(d*2.05-.35)),10.)*exp(-d*.16)*step(.05,d); vec3 c;
  if (k.w > .5) { c = (vec3(1.,.62,.34)*exp(-z*3.2)*1.5+vec3(.55,.62,1.)*dia*2.6)*soft*(1.-z)*ab*20.; }
  else { vec3 hot = mix(vec3(.36,.42,1.),vec3(1.,.36,.1),smoothstep(.04,.42,z)); c = hot*soft*pow(1.-z,1.7)*ab*7.5; c += vec3(1.,.25,.05)*soft*exp(-z*9.)*(1.-ab)*k.y*0.; }
  float day = mix(.55,1.35,uNight); o = vec4(c*day*exp(-length(vR)*.00022),0.); }` })), 9); e.fx.add(this.m);
  }
  begin() { this.n = 0; }
  /** nozzle at p blowing along d; r radius, ab reheat 0..1, flat 1 for square nozzles */
  add(p: THREE.Vector3, d: THREE.Vector3, r: number, len: number, ab: number, seed: number, flat: number) { if (this.n > 46 || ab < .02) return; const L = len * (.35 + .65 * ab); for (const c of [0, 1]) this.a.set([p.x - cam.x, p.y - cam.y, p.z - cam.z, r * .96, d.x, d.y, d.z, c ? L * .62 : L, ab, seed, flat, c], this.n++ * 12); }
  end(dt: number) { this.t.value = (this.t.value + dt) % 100; const n = this.n; this.m.visible = n > 0; this.g.instanceCount = n; if (!n) return; this.b.clearUpdateRanges(); this.b.addUpdateRange(0, n * 12); this.b.needsUpdate = true; }
}
/** Propellers and rotors at speed: a see-through disc in which the blades are only guessed, with their light tips drawing a ring. */
export class Discs {
  private g: THREE.InstancedBufferGeometry; private a = new Float32Array(16 * 12); private b: THREE.InstancedInterleavedBuffer; private m: THREE.Mesh; private n = 0;
  constructor(e: Engine) {
    const g = (this.g = new THREE.InstancedBufferGeometry()), p: number[] = [0, 0, 0], ix: number[] = [], R = 40; for (let i = 0; i < R; i++) { const a = i / R * Math.PI * 2; p.push(Math.cos(a) * 1.004, Math.sin(a) * 1.004, 0); ix.push(0, i + 1, (i + 1) % R + 1); } g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setIndex(ix); const b = (this.b = new THREE.InstancedInterleavedBuffer(this.a, 12)); b.setUsage(THREE.DynamicDrawUsage); ['i0', 'i1', 'i2'].forEach((k, i) => g.setAttribute(k, new THREE.InterleavedBufferAttribute(b, 4, i * 4))); g.instanceCount = 0;
    this.m = fixed(new THREE.Mesh(g, new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, ...OVER, side: THREE.DoubleSide, uniforms: { ...U }, vertexShader: LIT + CURVE + `in vec4 i0,i1,i2; out vec3 vR; out vec2 q; flat out vec4 k; flat out vec3 A, L, N;
void main(){ vec3 n = normalize(i1.xyz), X = normalize(cross(abs(n.y) > .9 ? vec3(1.,0.,0.) : vec3(0.,1.,0.),n)), Y = cross(n,X); vec3 p = i0.xyz+(X*position.x+Y*position.y)*i0.w; q = position.xy; k = vec4(i1.w,i2.xyz); N = n; vec2 m = sunMask(i0.xyz); L = uSunE*transmittance((uCamAlt+i0.y)*.001,uSunDir.y)*m.x*m.y; A = ambientCube(n)*.5+ambientCube(-n)*.5; vR = curve(p,uCamAlt); gl_Position = projectionMatrix*viewMatrix*vec4(vR,1.); }`, fragmentShader: LIT + `in vec3 vR; in vec2 q; flat in vec4 k; flat in vec3 A, L, N; layout(location=0) out vec4 o;
void main(){ float r = length(q), a = atan(q.y,q.x); if (r > 1. || r < k.w) discard; float bl = k.z, px = fwidth(r); /* how much of a turn is blade at this radius, seen flat on */ float chord = .055*(1.1-.45*r); float cover = clamp(bl*chord/(6.2832*max(r,.08))*.9,0.,.5); float gh = pow(.5+.5*cos((a-k.x)*bl),10.)*.55+pow(.5+.5*cos((a-k.x*.37+1.)*bl),18.)*.3; float al = (cover*1.15+gh*.075*(1.-.4*r))*k.y*smoothstep(1.,1.-max(px*2.,.012),r)*smoothstep(k.w,k.w+.05,r); float tip = smoothstep(.905,.92,r)*smoothstep(.968,.955,r); vec3 v = normalize(-vR), h = normalize(v+uSunDir); vec3 c = mix(vec3(.028),vec3(.62),tip); float sp = pow(max(abs(dot(N,h)),0.),40.)*.05; vec3 col = c*(A*1.05+L*(.14+.22*abs(dot(N,uSunDir))))+L*sp; vec4 ap = aerial(vR); al = clamp(al*(1.+tip*.7),0.,.6); o = vec4((col*ap.a+ap.rgb)*al,al); }` })), 7); e.fx.add(this.m); this.m.visible = false;
  }
  begin() { this.n = 0; }
  /** hub p, axis d, radius r, blades, where the ghost blades stand (rad), strength 0..1, part of the radius taken by the hub */
  add(p: THREE.Vector3, d: THREE.Vector3, r: number, blades: number, ph: number, k: number, hub: number) { if (this.n > 14 || k < .02) return; this.a.set([p.x - cam.x, p.y - cam.y, p.z - cam.z, r, d.x, d.y, d.z, ph, k, blades, hub, 0], this.n++ * 12); }
  end() { const n = this.n; this.m.visible = n > 0; this.g.instanceCount = n; if (!n) return; this.b.clearUpdateRanges(); this.b.addUpdateRange(0, n * 12); this.b.needsUpdate = true; }
}
const NT = 16, NP = 72;
interface Rib { on: boolean; n: number; p: Float64Array; /** half width, strength, age */ q: Float32Array; L: number; gap: number; live: boolean; key: string; grow: number; c: number; last: number }
/** ribbons that always face the eye: tip vortices, contrails, rocket smoke */
export class Ribbons {
  private v = new Float32Array(NT * NP * 2 * 8); private b: THREE.InterleavedBuffer; private m: THREE.Mesh; private r: Rib[] = []; private t = 0;
  constructor(e: Engine) {
    const g = new THREE.BufferGeometry(), b = (this.b = new THREE.InterleavedBuffer(this.v, 8)); b.setUsage(THREE.DynamicDrawUsage); g.setAttribute('aP', new THREE.InterleavedBufferAttribute(b, 4, 0)); g.setAttribute('aT', new THREE.InterleavedBufferAttribute(b, 4, 4)); const ix: number[] = []; for (let k = 0; k < NT; k++) for (let i = 0; i < NP - 1; i++) { const o = (k * NP + i) * 2; ix.push(o, o + 1, o + 2, o + 1, o + 3, o + 2); } g.setIndex(ix);
    for (let i = 0; i < NT; i++) this.r.push({ on: false, n: 0, p: new Float64Array(NP * 3), q: new Float32Array(NP * 3), L: 1, gap: 1, live: false, key: '', grow: 0, c: 1, last: 0 });
    this.m = fixed(new THREE.Mesh(g, new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, ...OVER, side: THREE.DoubleSide, uniforms: { ...U }, vertexShader: LIT + CURVE + `in vec4 aP, aT; out vec3 vR; out vec3 q; flat out vec3 L, A;
void main(){ float s = sign(aT.w), a = abs(aT.w)-1.; vec3 T = aT.xyz, w = cross(T,aP.xyz); float l = length(w); w = l > 1e-4 ? w/l : vec3(0.,1.,0.); vec3 p = aP.xyz+w*aP.w*s; vR = curve(p,uCamAlt); q = vec3(s,a,aP.w); vec2 m = sunMask(aP.xyz); L = uSunE*transmittance((uCamAlt+aP.y)*.001,uSunDir.y)*m.x*m.y; A = ambientCube(vec3(0.,1.,0.)); gl_Position = projectionMatrix*viewMatrix*vec4(vR,1.); }`, fragmentShader: LIT + `in vec3 vR; in vec3 q; flat in vec3 L, A; layout(location=0) out vec4 o;
void main(){ float x = q.x, a = q.y*exp(-x*x*3.2)*(1.-smoothstep(.8,1.,abs(x))); if (a < .004) discard; vec3 v = normalize(vR); float f = pow(saturate(dot(v,uSunDir)),8.)*.5; vec3 c = .86*(A*1.05+L*(.24+f)); vec4 ap = aerial(vR); o = vec4((c*ap.a+ap.rgb)*a,a); }` })), 6); e.fx.add(this.m); this.m.visible = false;
  }
  /** call every frame while the source is writing; w half width m, a strength, life s */
  put(key: string, x: number, y: number, z: number, w: number, a: number, L: number, gap: number, grow = 0) {
    let r = this.r.find((q) => q.on && q.key === key && q.live); if (!r) { if (a < .02) return; r = this.r.find((q) => !q.on) || this.r.reduce((p, q) => (q.live ? p : q)); r.on = true; r.key = key; r.n = 0; r.last = 0; } r.L = L; r.gap = gap; r.grow = grow; r.live = true; r.c = 2; const p = r.p, q = r.q; if (r.n < 2) { for (let i = 0; i < 2; i++) { p.set([x, y, z], i * 3); q.set([w, a, 0], i * 3); } r.n = 2; return; } p[0] = x; p[1] = y; p[2] = z; q[0] = w; q[1] = a; q[2] = 0; if (Math.hypot(x - p[3], y - p[4], z - p[5]) > gap) { if (r.n < NP) r.n++; p.copyWithin(3, 0, (r.n - 1) * 3); q.copyWithin(3, 0, (r.n - 1) * 3); }
  }
  clear() { for (const r of this.r) r.on = false; }
  update(dt: number) {
    this.t += dt; let any = false; const v = this.v, w = U.uWind.value; for (let k = 0; k < NT; k++) { const r = this.r[k], o0 = k * NP * 16; if (!r.on) { if (r.n) { v.fill(0, o0, o0 + NP * 16); r.n = 0; } continue; } if (r.c-- <= 0) r.live = false; const p = r.p, q = r.q; for (let i = r.live ? 1 : 0; i < r.n; i++) { q[i * 3 + 2] += dt; q[i * 3] += r.grow * dt; p[i * 3] += w.x * dt * .5; p[i * 3 + 2] += w.y * dt * .5; } while (r.n > 2 && q[(r.n - 1) * 3 + 2] > r.L) r.n--; if (!r.live && r.n <= 2) { r.on = false; v.fill(0, o0, o0 + NP * 16); r.n = 0; continue; } any = true;
      for (let i = 0; i < NP; i++) { const j = Math.min(i, r.n - 1), a = Math.max(0, j - 1), b = Math.min(r.n - 1, j + 1); let tx = p[a * 3] - p[b * 3], ty = p[a * 3 + 1] - p[b * 3 + 1], tz = p[a * 3 + 2] - p[b * 3 + 2]; const l = Math.hypot(tx, ty, tz) || 1; tx /= l; ty /= l; tz /= l; const X = p[j * 3] - cam.x, Y = p[j * 3 + 1] - cam.y, Z = p[j * 3 + 2] - cam.z, g = q[j * 3 + 2] / r.L, al = i >= r.n ? 0 : q[j * 3 + 1] * (1 - g) * (1 - g * .4) * sstep(0, .02, g + (r.live ? 0 : 1)) * (i === r.n - 1 ? 0 : 1); const o = o0 + i * 16, W = q[j * 3]; v[o] = v[o + 8] = X; v[o + 1] = v[o + 9] = Y; v[o + 2] = v[o + 10] = Z; v[o + 3] = v[o + 11] = W; v[o + 4] = v[o + 12] = tx; v[o + 5] = v[o + 13] = ty; v[o + 6] = v[o + 14] = tz; const m = 1 + clamp(al, 0, 1); v[o + 7] = m; v[o + 15] = -m; } }
    this.m.visible = any; if (any) { this.b.clearUpdateRanges(); this.b.addUpdateRange(0, v.length); this.b.needsUpdate = true; }
  }
}
