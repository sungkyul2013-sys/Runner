import * as THREE from 'three';
import { FullScreen, fsPass } from './fs';
import { PREC } from './glsl';
import { U, cam, tier } from './shared';
/** City light: a top-down height map of everything built around the camera, and from it a small volume of
 *  directional sky visibility. Streets, courtyards and wall bases darken the way they do outside, and glass
 *  traces the same height map to mirror the block across the road. */
const NZ = 8;
const VOL = PREC + /* glsl */ `
uniform sampler2D uH; uniform vec4 uQ; in vec2 vUv; out vec4 o; // uQ: size m, texel m, slices w,h
void main(){
  vec2 t = vUv*vec2(4.,2.); ivec2 c = ivec2(t); float k = float(c.y*4+c.x); vec2 uv = fract(t); vec2 g = textureLod(uH,uv,0.).rg; float h = g.y+.6+1.2*(exp2(k*.97)-1.);
  float V = 0.; vec3 B = vec3(0.); float rot = fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))));
  for (int i=0;i<12;i++) { float a = (float(i)+rot)*.5235988; vec2 d = vec2(cos(a),sin(a)); float m = 0., s = uQ.y*1.1, s0 = g.x > h+.3 ? -1. : 0.; // samples inside a building look out through its wall
    for (int j=0;j<8;j++) { float q = textureLod(uH, uv+d*s/uQ.x, 0.).r; if (s0<0.) { if (q < h+.3) s0 = s; else if (s > uQ.y*7.) break; } else m = max(m, (q-h)/(s-s0+.6)); s = s*1.55+uQ.y*.3; } if (s0<0.) continue;
    float th = atan(m), sn = sin(th), cs = cos(th); V += 1.-sn; B += vec3(d.x*((1.5707963-th)*.5-sn*cs*.5), cs*cs*.5, d.y*((1.5707963-th)*.5-sn*cs*.5)); }
  o = vec4(clamp(B/12.,-1.,1.)*.5+.5, V/12.);
}`;
export class Occ {
  private hr!: THREE.WebGLRenderTarget; private vol: THREE.WebGLRenderTarget[] = []; private p: FullScreen; private bg: FullScreen; private k = 0; private c = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 4000); private t = 0; private at = { x: 1e9, z: 0, s: 0 }; dirty = true; private G = new THREE.DataTexture(new Uint16Array(32 * 32), 32, 32, THREE.RedFormat, THREE.HalfFloatType); private fade = 1; private prev = { x: 0, z: 0, s: 1, b: 0 }; private cur = { x: 0, z: 0, s: 1, b: 0 };
  constructor(private ground: (x: number, z: number) => number, private draw: (r: THREE.WebGLRenderer, c: THREE.Camera, base: number, x: number, z: number, half: number) => void) {
    const n = tier.name === 'low' ? 256 : tier.name === 'mid' ? 384 : 512, v = tier.name === 'low' ? 96 : tier.name === 'mid' ? 128 : 160;
    this.hr = new THREE.WebGLRenderTarget(n, n, { type: THREE.HalfFloatType, format: THREE.RGFormat, magFilter: THREE.LinearFilter, minFilter: THREE.LinearFilter, depthBuffer: false });
    this.vol = [0, 1].map(() => new THREE.WebGLRenderTarget(v * 4, v * 2, { depthBuffer: false, magFilter: THREE.LinearFilter, minFilter: THREE.LinearFilter }));
    this.G.magFilter = this.G.minFilter = THREE.LinearFilter; this.p = fsPass(VOL, { uH: { value: this.hr.texture }, uQ: { value: new THREE.Vector4() } }); this.bg = fsPass(PREC + 'uniform sampler2D uG; in vec2 vUv; out vec4 o; void main(){ float h=textureLod(uG,vUv*(31./32.)+.5/32.,0.).r; o=vec4(h,h,0.,1.); }', { uG: { value: this.G } });
    U.uOccH.value = this.hr.texture; U.uOccA.value = this.vol[0].texture; U.uOccB.value = this.vol[1].texture; U.uOccN.value = v;
  }
  update(r: THREE.WebGLRenderer, dt: number, agl: number) {
    this.t -= dt; this.fade = Math.min(1, this.fade + dt * 2.5); const s = agl < 170 ? 768 : agl < 420 ? 1536 : 3072, moved = Math.hypot(cam.x - this.at.x, cam.z - this.at.z);
    if (this.fade >= 1 && (s !== this.at.s || moved > s * .07 || (this.dirty && this.t <= 0))) {
      this.dirty = false; this.t = .8; const step = s / this.hr.width * 4, x = Math.round(cam.x / step) * step, z = Math.round(cam.z / step) * step, b = Math.round(this.ground(x, z)); this.at = { x: cam.x, z: cam.z, s }; const D = this.G.image.data as unknown as Uint16Array;
      for (let j = 0; j < 32; j++) for (let i = 0; i < 32; i++) D[j * 32 + i] = THREE.DataUtils.toHalfFloat(Math.max(0, this.ground(x + (i / 31 - .5) * s, z + (j / 31 - .5) * s)) - b); this.G.needsUpdate = true;
      const h = s / 2; Object.assign(this.c, { left: -h, right: h, top: h, bottom: -h }); this.c.updateProjectionMatrix(); const X = x - cam.x, Z = z - cam.z; this.c.matrixWorldInverse.fromArray([1, 0, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0, -X, -Z, -(1500 + b - cam.y), 1]); this.c.matrixAutoUpdate = false; this.c.matrixWorldAutoUpdate = false;
      this.bg.render(r, this.hr); r.setRenderTarget(this.hr); this.draw(r, this.c, b, x, z, h); this.prev = this.cur; this.cur = { x, z, s, b }; this.k ^= 1; (this.p.mat.uniforms.uQ.value as THREE.Vector4).set(s, s / this.hr.width, 0, 0); this.p.render(r, this.vol[this.k]); r.setRenderTarget(null); this.fade = 0; U.uOccA.value = this.vol[this.k].texture; U.uOccB.value = this.vol[this.k ^ 1].texture;
    }
    const q = (o: typeof this.cur, v: THREE.Vector4) => v.set(cam.x - o.x, cam.z - o.z, 1 / o.s, o.b); q(this.cur, U.uOccP.value); q(this.prev, U.uOccQ.value); U.uOccF.value = this.prev.s === 1 ? 1 : this.fade;
  }
}
