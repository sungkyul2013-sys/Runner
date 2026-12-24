import * as THREE from 'three';
import type { Engine } from '../core/engine';
import { U, cam } from '../core/shared';
import { CURVE, PREC, LIT } from '../core/glsl';
/** Frames of light in the sky: the way down to a runway, the gates of an air race. Thin slanted squares that stay readable near and far. */
export interface Gate { x: number; y: number; z: number; /** heading and climb of the way through, radians */ yaw: number; pit?: number; /** half width and half height, m */ w: number; h: number; /** 0 waiting, 1 next, 2 landing path, 3 passed, 4 an activity begins here, 5 speed trap */ k: number }
const N = 48, VS = PREC + CURVE + /* glsl */ `in vec4 aP, aQ, aR; uniform float uCamAlt; uniform float uT; out vec2 vU, vW; out vec3 vR; flat out float vK; void main(){
  float cy = cos(aQ.x), sy = sin(aQ.x), cp = cos(aQ.y), sp = sin(aQ.y); vec3 f = vec3(sy*cp, sp, -cy*cp), r = vec3(cy, 0., sy), u = cross(r, f); vec2 q = position.xy; float t = aP.w; vec2 half_ = aR.xy; vec2 g = q*(half_+vec2(t+half_.y*.26, t)); vU = g; vW = half_; vK = aR.z; vec3 P = aP.xyz + r*g.x + u*g.y; vR = curve(P, uCamAlt); gl_Position = projectionMatrix*viewMatrix*vec4(vR, 1.); }`;
const FS = LIT + /* glsl */ `
in vec2 vU, vW; in vec3 vR; flat in float vK; uniform float uT; layout(location=0) out vec4 o;
float ln(float d, float w, float px){ return smoothstep(px, -px*.35, d-w); }
float bx(vec2 p, vec2 h){ vec2 q = abs(p)-h; return length(max(q,0.))+min(max(q.x,q.y),0.); }
float chev(vec2 p, float s, float w){ p.x = abs(p.x); vec2 d = normalize(vec2(1.,.72)); float t = clamp(dot(p,d),0.,s); return length(p-d*t)-w; }
void main(){
  // everything leans like the lettering of the interface: 14 degrees
  float W = vW.x, H = vW.y, d = length(vR); vec2 p = vec2(vU.x-vU.y*.25, vU.y), q = abs(p); float px = max(max(fwidth(vU.x), fwidth(vU.y)), 1e-4); float day = 1.-uNight, a = 0., g = 0.; vec3 c;
  if (vK < 3.5) { // race gates and the landing path: four open corners
    float next = step(.5,vK)*step(vK,1.5), w = max(W*mix(.011,.017,next), px*mix(.8,1.25,next)), L = mix(.26,.42,next); if (vK > 1.5 && vK < 2.5) p = vU, q = abs(p); vec2 e = vec2(W,H);
    float s1 = bx(q-vec2(W-W*L*.5, H), vec2(W*L*.5, 0.)), s2 = bx(q-vec2(W, H-H*L*.5), vec2(0., H*L*.5)), s = min(s1,s2); a = ln(s, w, px); g = exp(-max(s,0.)/(W*.055))*mix(.1,.3,next);
    if (next > .5) for (int i = 0; i < 3; i++) { float k = fract(uT*.9-float(i)*.2), m = chev(vec2(vU.y, (W*1.16+float(i)*W*.1)-abs(vU.x)), H*.12, w*.8); a = max(a, ln(m, 0., px)*(.35+.65*smoothstep(1.,.2,k))); }
    c = vK < .5 ? vec3(.92,.9,.86) : vK < 1.5 ? vec3(1.,.13,.035) : vK < 2.5 ? vec3(.16,1.,.46) : vec3(.5); a *= vK < .5 ? .6 : vK > 2.5 ? .2 : 1.;
  } else { // something begins here: slashes on both sides, a low curtain of light, chevrons that point at the road
    bool trap = vK > 4.5; c = trap ? vec3(.07,.5,1.) : vec3(1.,.42,.03); float w = max(W*.0085, px*.8), sx = q.x;
    for (int i = 0; i < 3; i++) { float k = float(i), top = H*(.62-.3*k), s = bx(vec2(sx-W*(1.+.055*k), p.y+H-(top+H)*.5), vec2(0.,(top+H)*.5)); a = max(a, ln(s, w*(1.-.2*k), px)*(1.-.33*k)); if (i == 0) g = exp(-max(s,0.)/(W*.05))*.28; }
    float yb = (p.y+H)/(2.*H), inn = step(sx,W); g += inn*exp(-yb*(trap ? 9. : 6.))*(trap ? .1 : .2)*(.86+.14*sin(p.x*9./W+uT*1.7)); float base = bx(vec2(p.x, p.y+H*.995), vec2(W,0.)); a = max(a, ln(base, w*.7, px)*.7);
    if (trap) { float s = bx(vec2(p.x, p.y-H*.62), vec2(W,0.)); a = max(a, ln(s, w*.7, px)*step(.4,fract(p.x/W*7.+.2))); }
    else for (int i = 0; i < 3; i++) { float k = fract(uT*.8-float(i)*.22), m = chev(vec2(vU.x-H*.16, vU.y-H*(.34+.17*float(2-i))), W*.13, w*1.5); a = max(a, ln(m, 0., px)*(.3+.7*smoothstep(1.,.15,k))); }
    float fr = smoothstep(W*165., W*80., d); a *= fr; g *= fr;
  }
  float far = 1.-smoothstep(9000., 14000., d), near = smoothstep(4., 34., d), pulse = vK > .5 && vK < 1.5 ? .9+.25*sin(uT*5.) : 1.; a = min(1., a+g*(1.-a))*far*near; if (a < .004) discard; o = vec4(c*pulse*mix(2., 6.2, day), a*mix(.95,1.,day)); }`;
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
