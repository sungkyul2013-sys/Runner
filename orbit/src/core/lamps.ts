import * as THREE from 'three';
import { U, cam } from './shared';
/** Night light baked every frame into a top-down map around the camera: street lamps, headlights, shop fronts, floodlights.
 *  Every lit material reads it, so hundreds of lights cost one texture fetch. */
export class Lamps {
  rt: THREE.WebGLRenderTarget; private scene = new THREE.Scene(); private c = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1); private a = new Float32Array(4096 * 8); private b: THREE.InstancedInterleavedBuffer; private g = new THREE.InstancedBufferGeometry(); size = 640; n = 0; on = false;
  constructor(res = 512) {
    this.rt = new THREE.WebGLRenderTarget(res, res, { type: THREE.HalfFloatType, depthBuffer: false, magFilter: THREE.LinearFilter, minFilter: THREE.LinearMipmapLinearFilter, generateMipmaps: true }); this.b = new THREE.InstancedInterleavedBuffer(this.a, 8); this.b.setUsage(THREE.DynamicDrawUsage);
    this.g.setAttribute('position', new THREE.Float32BufferAttribute([-1, 0, -1, 1, 0, -1, 1, 0, 1, -1, 0, 1], 3)); this.g.setIndex([0, 2, 1, 0, 3, 2]); this.g.setAttribute('i0', new THREE.InterleavedBufferAttribute(this.b, 4, 0)); this.g.setAttribute('i1', new THREE.InterleavedBufferAttribute(this.b, 4, 4));
    const m = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, uniforms: { uS: { value: 2 / this.size } }, vertexShader: `in vec4 i0,i1; uniform float uS; out vec2 q; out vec4 k; out float lo; void main(){ lo=i1.w; float r=abs(i0.z), c=cos(i0.w), s=sin(i0.w); q=position.xz; vec2 p=position.xz*r; if(i0.z<0.){ q=vec2(position.x,position.z*.5+.5); p=vec2(position.x*r*.42, -(position.z*.5+.5)*r); } p=vec2(p.x*c-p.y*s,p.x*s+p.y*c); k=vec4(i1.rgb, i0.z<0.?1.:0.); gl_Position=vec4((p+i0.xy)*uS*vec2(1.,1.),0.,1.); }`,
      fragmentShader: `precision highp float; in vec2 q; in vec4 k; in float lo; out vec4 o; void main(){ float a; if(k.w>.5){ float d=q.y, w=abs(q.x)/(.16+d*.84); a=exp(-w*w*3.2)*smoothstep(0.,.05,d)*(1.-d)*(1.-d)*1.7/(.35+d*3.); } else { float d=dot(q,q); a=max(0.,1.-d); a=a*a*(1.+2.*exp(-d*9.)); } o=vec4(k.rgb*a*(1.-lo),k.r*a*lo); }`, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, depthTest: false, depthWrite: false, side: THREE.DoubleSide });
    const M = new THREE.Mesh(this.g, m); M.frustumCulled = false; this.scene.add(M); U.uLampT.value = this.rt.texture;
  }
  begin() { this.n = 0; }
  /** r<0 makes a cone of length |r| pointing along ang (0 = -z). low = 1: the red glow of tail lamps, which falls on the road only (kept in the alpha channel, so it never colours the car it comes from) */
  add(x: number, z: number, r: number, cr: number, cg: number, cb: number, ang = 0, low = 0) { const X = x - cam.x, Z = z - cam.z, h = this.size / 2 + Math.abs(r); if (this.n >= 4096 || Math.abs(X) > h || Math.abs(Z) > h) return; this.a.set([X, Z, r, ang, cr, cg, cb, low], this.n++ * 8); }
  render(r: THREE.WebGLRenderer, ground: number) {
    U.uLampP.value.set(0, 0, 1 / this.size, ground); if (!this.n && !this.on) return; this.on = this.n > 0; this.b.needsUpdate = true; this.b.clearUpdateRanges(); this.b.addUpdateRange(0, this.n * 8); this.g.instanceCount = this.n; r.setRenderTarget(this.rt); r.setClearColor(0, 0); r.clear(true, false, false); if (this.n) r.render(this.scene, this.c); r.setRenderTarget(null);
  }
}
