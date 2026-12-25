import * as THREE from 'three';
import type { Engine } from '../core/engine';
import { U, cam } from '../core/shared';
import { CURVE, LIT, PREC } from '../core/glsl';
import type { Vehicles } from '../veh/model';
/** The showroom: a polished round deck standing in open sky above the clouds. The machine on it is mirrored in the floor. */
const VS = PREC + CURVE + /* glsl */ `uniform float uCamAlt; out vec3 vP, vR, vN, vO; void main(){ vO = position; vP = modelMatrix[3].xyz+position; vR = curve(vP,uCamAlt); vN = normal; gl_Position = projectionMatrix*viewMatrix*vec4(vR,1.); }`;
const FS = LIT + /* glsl */ `
in vec3 vP, vR, vN, vO; uniform sampler2D uMt; uniform vec2 uMs; uniform float uR0, uMo; layout(location=0) out vec4 o;
void main(){
  float dist = length(vP), r = length(vO.xz), q = r/uR0, a = atan(vO.x,-vO.z)*57.29578; vec3 v = -vP/dist, N = normalize(vN); if (dot(N,v) < 0.) N = -N; Surf s; s.alb = vec3(.026,.028,.032); s.rough = .34; s.metal = 0.; s.spec = 0.; s.ao = 1.; s.emit = vec3(0.); s.n = N; float px = fwidth(r)+1e-5, refl = 0.;
  if (vO.y > -.004) { refl = 1.; float g = vnoise(vec2(a*2.3+80., r*60.)); s.alb *= .82+.36*g; vec2 cell = fract(vO.xz/1.2)-.5; float jt = smoothstep(.0035+px,.002,min(.5-abs(cell.x),.5-abs(cell.y))*1.2); s.alb *= 1.-.6*jt*step(q,.86); refl *= 1.-.8*jt*step(q,.86);
    for (int i = 0; i < 3; i++) { float R = i == 0 ? .865 : i == 1 ? .948 : .987; float l = smoothstep(.006+px,.003,abs(r-R*uR0)); s.alb = mix(s.alb, vec3(.32,.33,.34), l*.8); refl *= 1.-l*.7; }
    float k = a/3., f = abs(fract(k+.5)-.5)*3.*.0174533*r, big = step(abs(mod(floor(k+.5),5.)),.5); float hot = step(28.,a)*step(a,92.); float t = smoothstep(.011+px,.006,f)*step(mix(.905,.878,big),q)*step(q,.937); vec3 c = hot > .5 ? vec3(1.,.075,.0) : vec3(.62,.64,.67); s.alb = mix(s.alb, c, t); s.emit = c*t*(hot > .5 ? .5 : .1)*(.5+uNight); refl *= 1.-t; float arc = step(.948,q)*step(q,.987)*hot; s.alb = mix(s.alb, vec3(1.,.075,0.), arc); s.emit += vec3(1.,.075,0.)*arc*(.12+.5*uNight); refl *= 1.-arc*.6; }
  else if (vO.y > -.115 && vO.y < -.03) { s.emit = vec3(1.,.93,.84)*3.2; } else { s.metal = 1.; s.alb = vec3(.3,.31,.33); s.rough = .32; s.spec = .5; }
  gN = N; float sh = sunShadow(vP,N); vec3 c = shade(s, vP, v, sh);
  if (refl > 0.) { vec3 e = envMap(reflect(-v,N), .06); vec2 u = gl_FragCoord.xy/uMs; vec4 m = vec4(0.); float w = 0.; for (int i = 0; i < 9; i++) { vec2 d = i == 0 ? vec2(0.) : vec2(cos(float(i)*2.4),sin(float(i)*2.4))*sqrt(float(i))*.75; vec4 t = texture(uMt, u+d/uMs*1.3); t.a = step(.0001,t.a); m += vec4(t.rgb*t.a,t.a); } m.a /= 9.; m.rgb /= 9.; e = e*(1.-m.a*uMo)+m.rgb*uMo; vec3 h = normalize(v+uSunDir); float F = .075+.925*pow(1.-max(dot(N,v),0.),5.); c = mix(c, e, F*refl); }
  o = vec4(applyAP(c,vR), encD(vR));
}`;
export class Deck {
  x = 0; y = 0; z = 0; R = 6; on = false; private m: THREE.Mesh; private rt = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, samples: 4 }); private u: any; private sm: THREE.Mesh;
  constructor(private e: Engine, private V: Vehicles) {
    this.u = { ...U, uMt: { value: this.rt.texture }, uMs: { value: new THREE.Vector2(1, 1) }, uR0: { value: 6 }, uMo: { value: 1 } }; const mk = (mat: THREE.Material) => { const m = new THREE.Mesh(new THREE.BufferGeometry(), mat); m.frustumCulled = false; m.matrixAutoUpdate = m.matrixWorldAutoUpdate = false; m.visible = false; m.layers.enable(1); return m; }; this.m = mk(new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: VS, fragmentShader: FS, uniforms: this.u, side: THREE.DoubleSide })); e.scene.add(this.m); this.sm = mk(new THREE.MeshBasicMaterial()); this.size(6); e.onPre.push((r) => this.pre(r)); e.onUpdate.push(() => this.update());
  }
  private size(R: number) { this.R = R; this.u.uR0.value = R; const k = Math.max(1, R / 6); this.m.geometry.dispose(); this.m.geometry = new THREE.LatheGeometry([[0, 0], [R, 0], [R, -.0001], [R + .03, -.03], [R + .03, -.115], [R - .12 * k, -.42 * k], [R * .55, -.8 * k], [0, -1 * k]].map(([a, b]) => new THREE.Vector2(a, b)), 128); this.m.geometry.computeVertexNormals(); const p = this.m.geometry.attributes.position as THREE.BufferAttribute, n = this.m.geometry.attributes.normal as THREE.BufferAttribute; for (let i = 0; i < p.count; i++) if (p.getY(i) > -.00005) n.setXYZ(i, 0, 1, 0); }
  place(x: number, y: number, z: number, R: number) { this.x = x; this.y = y; this.z = z; if (Math.abs(R - this.R) > .01) this.size(R); }
  private was = false;
  private update() { const V = this.V; if (!this.on) { if (this.was) { this.was = false; this.m.visible = false; V.mirrorOn = false; V.mir.value.w = 0; U.uStd.value.w = 0; this.rt.dispose(); } return; } this.was = V.mirrorOn = this.m.visible = true; const X = this.x - cam.x, Y = this.y - cam.y, Z = this.z - cam.z; V.mir.value.set(X, Y, Z, this.R * 1.02); U.uStd.value.set(X, Y, Z, 11); const E = this.m.matrixWorld.elements; E[12] = X; E[13] = Y; E[14] = Z; }
  private pre(r: THREE.WebGLRenderer) { if (!this.on) return; const w = this.e.hdr.width, h = this.e.hdr.height, a = Math.max(4, w >> 1), b = Math.max(4, h >> 1); if (this.rt.width !== a || this.rt.height !== b) this.rt.setSize(a, b); this.u.uMs.value.set(w, h); r.setRenderTarget(this.rt); const c = r.getClearColor(new THREE.Color()), al = r.getClearAlpha(); r.setClearColor(0, 0); r.clear(true, true, false); r.render(this.V.mirror, this.e.camera); r.setClearColor(c, al); }
}
