import * as THREE from 'three';
import type { Engine } from '../core/engine';
import { U, cam } from '../core/shared';
import { CURVE, PREC, LIT } from '../core/glsl';
/** Frames of light in the sky: the way down to a runway, the gates of an air race. Thin slanted squares that stay readable near and far. */
export interface Gate { x: number; y: number; z: number; /** heading and climb of the way through, radians */ yaw: number; pit?: number; /** half width and half height, m */ w: number; h: number; /** 0 waiting, 1 next, 2 landing path, 3 passed, 4 an activity begins here, 5 speed trap */ k: number }
const N = 48, VS = PREC + CURVE + /* glsl */ `in vec4 aP, aQ, aR; uniform float uCamAlt; uniform float uT; out vec2 vU, vW; out vec3 vR; flat out float vK; void main(){
  float cy = cos(aQ.x), sy = sin(aQ.x), cp = cos(aQ.y), sp = sin(aQ.y); vec3 f = vec3(sy*cp, sp, -cy*cp), r = vec3(cy, 0., sy), u = cross(r, f); vec2 q = position.xy; float t = aP.w; vec2 half_ = aR.xy; vec2 g = q*(half_+t); vU = g; vW = half_; vK = aR.z; vec3 P = aP.xyz + r*g.x + u*g.y; vR = curve(P, uCamAlt); gl_Position = projectionMatrix*viewMatrix*vec4(vR, 1.); }`;
const FS = LIT + /* glsl */ `
in vec2 vU, vW; in vec3 vR; flat in float vK; uniform float uT; layout(location=0) out vec4 o;
void main(){
  vec2 p = abs(vU); float d = length(vR), px = max(fwidth(vU.x), fwidth(vU.y)), w = max(vW.x*(vK > .5 && vK < 1.5 ? .044 : .03), px*(vK > .5 && vK < 1.5 ? 2.3 : 1.6)); vec2 e = vW - p; float edge = min(e.x, e.y); float ln = smoothstep(px*1.2, 0., abs(edge) - w*.5) * step(-w, edge);
  // open corners: only the four L pieces and a short tick in the middle of each side
  float lo = vK > .5 && vK < 1.5 ? .3 : .52, cx = step(vW.x*lo, p.x), cz = step(vW.y*lo, p.y); float corner = max(cx*step(e.y, w*2.), cz*step(e.x, w*2.)); float tick = max(step(p.x, vW.x*.05)*step(e.y, vW.y*.16)*step(-w, e.y), step(p.y, vW.y*.05)*step(e.x, vW.x*.16)*step(-w, e.x)); float a = max(ln*corner, tick*.8); if (vK > .5 && vK < 1.5) a = max(a, .06*exp(-max(edge,0.)/(vW.x*.07))*step(0., edge));
  vec3 c = vK < .5 ? vec3(.92,.9,.86) : vK < 1.5 ? vec3(1.,.16,.05) : vK < 2.5 ? vec3(.24,1.,.55) : vK < 3.5 ? vec3(.5) : vK < 4.5 ? vec3(1.,.55,.08) : vec3(.2,.62,1.); float pulse = vK > .5 && vK < 1.5 ? .85+.35*sin(uT*5.) : 1.; float far = 1.-smoothstep(9000., 14000., d), near = smoothstep(4., 40., d); a *= far*near*(vK < .5 ? .5 : vK > 2.5 && vK < 3.5 ? .2 : vK > 3.5 ? .85*smoothstep(vW.x*165.,vW.x*80.,d) : .95); if (a < .004) discard; float day = 1.-uNight; o = vec4(c*pulse*mix(1.6, 17., day), a); }`;
export class Gates {
  list: Gate[] = []; private m: THREE.Mesh; private b: THREE.InstancedInterleavedBuffer; private a = new Float32Array(N * 12); private g: THREE.InstancedBufferGeometry; private t = { value: 0 };
  constructor(e: Engine) {
    const g = (this.g = new THREE.InstancedBufferGeometry()); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0]), 3)); g.setIndex([0, 1, 2, 0, 2, 3]); this.b = new THREE.InstancedInterleavedBuffer(this.a, 12, 1); this.b.setUsage(THREE.DynamicDrawUsage); g.setAttribute('aP', new THREE.InterleavedBufferAttribute(this.b, 4, 0)); g.setAttribute('aQ', new THREE.InterleavedBufferAttribute(this.b, 4, 4)); g.setAttribute('aR', new THREE.InterleavedBufferAttribute(this.b, 4, 8)); g.instanceCount = 0;
    this.m = new THREE.Mesh(g, new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: VS, fragmentShader: FS, uniforms: { ...U, uT: this.t }, transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.SrcAlphaFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor })); this.m.frustumCulled = false; this.m.matrixAutoUpdate = this.m.matrixWorldAutoUpdate = false; this.m.visible = false; this.m.renderOrder = 7; e.fx.add(this.m);
  }
  update(dt: number) {
    this.t.value = (this.t.value + dt) % 100; const L = this.list; this.m.visible = L.length > 0; if (!L.length) return; const s = L.map((g) => ({ g, d: Math.hypot(g.x - cam.x, g.y - cam.y, g.z - cam.z) })).filter((q) => q.d < 14000).sort((a, b) => b.d - a.d).slice(-N); let i = 0; const A = this.a; for (const { g } of s) { A[i] = g.x - cam.x; A[i + 1] = g.y - cam.y; A[i + 2] = g.z - cam.z; A[i + 3] = g.w * .06; A[i + 4] = g.yaw; A[i + 5] = g.pit || 0; A[i + 8] = g.w; A[i + 9] = g.h; A[i + 10] = g.k; i += 12; } this.g.instanceCount = s.length; this.b.clearUpdateRanges(); this.b.addUpdateRange(0, i); this.b.needsUpdate = true;
  }
}
