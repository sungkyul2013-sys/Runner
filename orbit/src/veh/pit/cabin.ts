import * as THREE from 'three';
import type { Engine } from '../../core/engine';
import { LIT, PREC } from '../../core/glsl';
import { TexArray } from '../../core/glx';
import { U, tier } from '../../core/shared';
import { Sheet, Sky, type Solid, type V2, type V3 } from './kit';
import { type Live, type Look, Shop } from './parts';
/** The cockpit around the pilot: built once when the machine is first entered, then lit by the same sky, sun and lamps as the world. */
const VS = PREC + /* glsl */ `
in vec4 aC; in vec4 aM; uniform mat4 uB; out vec3 vP; out vec3 vN; out vec2 vT; out vec4 vC; out vec4 vM; out vec3 vO;
void main(){ vO = position; vP = (uB*vec4(position,1.)).xyz; vN = mat3(uB)*normal; vT = uv; vC = aC; vM = aM; gl_Position = projectionMatrix*viewMatrix*vec4(vP,1.); }`;
const HEAD = '#define MACHINE\n' + LIT + /* glsl */ `
in vec3 vP; in vec3 vN; in vec2 vT; in vec4 vC; in vec4 vM; in vec3 vO; layout(location=0) out vec4 o; uniform mat4 uB; uniform highp sampler2DArray uArt, uLive; uniform vec4 uLv[6]; uniform vec3 uGlow; uniform vec4 uPit;
vec3 facing(vec3 N, vec3 v){ vec3 g = cross(dFdx(vP),dFdy(vP)); if (dot(g,v) < 0.) g = -g; if (dot(N,g) < 0.) N = -N; return N; }
/** what a pane or a gloss mirrors: only the part of the sky that comes in through the canopy */
vec3 pane(vec3 N, vec3 v, float ro){ vec3 r = reflect(-v,N); float up = dot(r,uB[1].xyz), bk = dot(r,uB[2].xyz); return mix(envMap(r,ro), cvEnv(r,ro,vP), uCw.w)*smoothstep(.02,.42,up-.25*max(bk,0.)); }
`;
const FS = HEAD + /* glsl */ `
void main(){
  gCv = uCw.w; float dist = length(vP); vec3 v = -vP/max(dist,1e-4), N = facing(normalize(vN),v); int k = int(vM.z+.5); float px = length(fwidth(vO)); vec3 q = vO;
  Surf s; s.alb = vC.rgb*vC.rgb; s.rough = vM.x/255.; s.metal = vM.y/255.; s.spec = .5; s.emit = vec3(0.); s.ao = vC.a; float coat = 0., cr = .06;
  if (k == 1 || k == 6) { vec3 t = texture(uArt, vec3(vT,0.)).rgb; s.alb = t; float a = max(t.r,max(t.g,t.b)), b = min(t.r,min(t.g,t.b)); s.rough = clamp(s.rough*(.86+.3*vnoise(q.xy*46.+q.z*31.)),.05,1.); if (k == 1) s.emit = uGlow*smoothstep(.26,.62,a)*smoothstep(.5,.2,(a-b)/max(a,.01))*uPit.z; }
  else if (k == 0) { float n = vnoise(q.xz*38.+q.y*27.); s.rough = clamp(s.rough*(.86+.3*n),.04,1.); s.alb *= .94+.12*n; }
  else if (k == 7) { float n = vnoise(q.xy*620.+q.z*400.)*smoothstep(.0016,.0004,px); s.alb *= .9+.25*n; }
  else if (k == 3) { float f = smoothstep(.0016,.0003,px), w = vnoise(vec2(q.x*1500.,(q.z+q.y)*420.))*.5+vnoise(vec2(q.x*420.,(q.z-q.y)*1500.))*.5; s.alb *= mix(1.,.62+.76*w,f); s.spec = .25; float d = p5(1.-max(dot(N,v),0.)); s.alb += s.alb*d*1.4; }
  else if (k == 2) { vec3 t = texture(uLive, vec3(vT,0.)).rgb; s.alb = vec3(.004); s.rough = .34; s.spec = .1; coat = .8; cr = .05; s.emit = (t+vec3(.0012,.0016,.002))*uPit.x; }
  else if (k == 5) { vec3 t = texture(uLive, vec3(vT,0.)).rgb; s.alb = t; s.rough = .7; coat = .8; cr = .04; s.emit = t*(uGlow*.55+.12)*uPit.z*smoothstep(.02,.2,max(t.r,max(t.g,t.b))); }
  else if (k == 4) { int i = int(vM.w+.5); float l = uLv[i>>2][i&3]; vec3 c = s.alb; s.alb = vec3(.02)+c*.03; coat = 1.; cr = .12; s.rough = .4; s.emit = c*l*uPit.w; }
  s.n = N; gN = N; float sh = sunShadow(vP,N)*smoothstep(.015,.15,dot(N,uSunDir)); s.emit += s.alb*uPit.y*(.45+.55*max(dot(N,uB[2].xyz*.6+uB[1].xyz*.5),0.))*(.4+.6*vC.a); /* light thrown about inside the cabin reaches what faces away from the windows */ s.emit += s.alb*mix(ambientCube(uB[1].xyz), cvAmb(uB[1].xyz,vP), uCw.w)*(.05+.1*max(-dot(N,uB[1].xyz),0.))*(.35+.65*vC.a);
  bool mir = s.metal > .8 && s.rough < .12; if (mir) { vec3 r = reflect(-v,N); gRefl = vec4(envMap(r,.03)*(r.y < 0. ? .8 : 1.),1.); }
  vec3 c = shade(s,vP,v,sh); if (coat > .01) { float F = (.04+.96*p5(1.-max(dot(N,v),0.)))*coat; c = mix(c-s.emit, pane(N,v,cr), F)+s.emit; }
  o = vec4(c, -encD(vP));
}`;
const GS = HEAD + /* glsl */ `
uniform highp sampler2DArray uHud; uniform vec4 uHb; uniform vec3 uHc;
void main(){
  float dist = length(vP); vec3 d = vP/dist, v = -d, N = facing(normalize(vN),v); vec3 b = d*mat3(uB); vec2 a = atan(b.xy/max(-b.z,.05))*57.2958; vec2 t = vec2((a.x+uHb.x)/(2.*uHb.x),(uHb.y-a.y)/(uHb.y+uHb.z)); float m = b.z < 0. && all(greaterThan(t,vec2(0.))) && all(lessThan(t,vec2(1.))) ? texture(uHud, vec3(t,0.)).g : 0.; if (vM.w > .5) m = 0.;
  float F = .032+.6*p5(1.-abs(dot(N,v))); vec3 e = pane(N,v,.02); vec3 col = vec3(.018,.05,.034)*(ambientCube(vec3(0.,1.,0.))+.12*uSunE*sunShadow(vP,N)*max(abs(dot(N,uSunDir)),0.)); float A = .075+F*.35;
  o = vec4((col*.5+e*F)*(1.-m*.7)+m*uHc*uHb.w, min(1.,A+m*.72));
}`;
const DVS = PREC + 'uniform mat4 uB; void main(){ gl_Position = projectionMatrix*viewMatrix*uB*vec4(position,1.); }', DFS = 'precision mediump float; layout(location=0) out vec4 o; void main(){ o = vec4(1.); }';
interface Unit { m: THREE.Mesh; d: THREE.Mesh | null; B: { value: THREE.Matrix4 }; id: string; p: number[] }
interface Leaf { l: Live; c: HTMLCanvasElement; g: CanvasRenderingContext2D; x: number; y: number; at: number; key: any; bg: HTMLCanvasElement | null; id: string }
type Draw<F> = (g: CanvasRenderingContext2D, w: number, h: number, f: F) => void;
/** one kind of picture on a display: redrawn at most hz times a second and only when its key has changed */
export interface Page<F> { hz: number; key: (f: F) => string | number; back?: Draw<F>; draw: Draw<F> }
export interface Mover { id: string; p: V3; k: Solid }
/** what a builder hands back: big walls that take light away, parts that move, panes */
export interface Built { walls: [V3, V3, V3][]; moves: Mover[]; g?: Solid }
export interface Spec<F> { id: string; sheet: V2; look: Look; glow: V3; fov: number; /** live sheet in pixels */ live: V2; pages: Record<string, Page<F>>; build: (s: Shop) => Built; reach?: number }
/** Everything a person sits in: built once when the machine is first entered, painted on one sheet, its instruments drawn live on another, lit by the same sky, sun and lamps as the world. */
export class Cabin<F> {
  units: Unit[] = []; private art: TexArray; private live: TexArray; private leaves: Leaf[] = []; lv = new Float32Array(24); U: any; t = 0; private on = false; tris = 0; ms: Record<string, number> = {}; first = 0; built!: Built; private pages: Record<string, Page<F>>;
  constructor(public e: Engine, o: Spec<F>, more: () => Record<string, { value: any }> = () => ({})) {
    const T0 = performance.now(), low = tier.name === 'low', mid = tier.name === 'mid', r = e.r, gl = r.getContext() as WebGL2RenderingContext; this.pages = o.pages;
    const dens = Math.min(1500, Math.max(520, e.h / (o.fov * Math.PI / 180))) * (low ? 1.35 : 1.5) / .7, [LW, LH] = o.live, sky = new Sky(LW, LH), sheet = new Sheet(o.sheet[0], o.sheet[1], low ? .55 : mid ? .75 : 1), shop = new Shop(sheet, o.look); const pos: V2[] = [], size: V2[] = [];
    shop.slot = (l) => { const s = l.w > .09 || l.h > .09 ? 1.15 : 1, W = Math.max(28, Math.min(512, Math.round(l.w * dens * s))), H = Math.max(20, Math.min(512, Math.round(l.h * dens * s))); let w = W, h = H, p: [number, number] | null = null; for (let f = 1; !p; f *= .86) { w = Math.round(W * f); h = Math.round(H * f); try { p = sky.take(w, h); } catch (q) { if (f < .2) throw q; } } pos.push(p); size.push([w, h]); return [p[0] / LW, p[1] / LH, (p[0] + w) / LW, (p[1] + h) / LH]; };
    const b = (this.built = o.build(shop)); this.ms.build = Math.round(performance.now() - T0); shop.k.occlude(b.walls, o.reach ?? 1.3, low ? 14 : 26); this.ms.ao = Math.round(performance.now() - T0);
    const W = sheet.w, H = Math.min(sheet.h, Math.ceil(sheet.used / 64) * 64 || 64), lvls = Math.floor(Math.log2(Math.max(W, H))) + 1; if (H < sheet.h) for (const s of [shop.k, ...b.moves.map((m) => m.k)]) for (let i = 0; i < s.m.length / 4; i++) { const kind = s.m[i * 4 + 2]; if (kind === 1 || kind === 6) s.t[i * 2 + 1] *= sheet.h / H; } this.art = new TexArray(r, W, H, 1, gl.SRGB8_ALPHA8, gl.RGBA, gl.UNSIGNED_BYTE, lvls, true, low ? 4 : 8); const cut = document.createElement('canvas'); cut.width = W; cut.height = H; cut.getContext('2d')!.drawImage(sheet.c, 0, 0); this.art.putImage(0, 0, 0, cut, W, H); this.art.allMips(); if (location.search.includes('s=1')) (window as any).__sheet = cut; sheet.c.width = sheet.c.height = 1;
    this.live = new TexArray(r, LW, LH, 1, gl.SRGB8_ALPHA8, gl.RGBA, gl.UNSIGNED_BYTE, 1); const extra = more(); r.state.reset();
    this.U = { ...U, uArt: { value: this.art.tex }, uLive: { value: this.live.tex }, uLv: { value: this.lv }, uGlow: { value: new THREE.Vector3(...o.glow) }, uPit: { value: new THREE.Vector4(2, 0, 0, 5) }, ...extra };
    const add = (id: string, s: Solid, p: number[], glass = false) => { const B = { value: new THREE.Matrix4() }, g = s.geo(), m = new THREE.Mesh(g, new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: VS, fragmentShader: glass ? GS : FS, uniforms: { ...this.U, uB: B }, side: THREE.DoubleSide, ...(glass ? { transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor } : {}) })); let d: THREE.Mesh | null = null; if (!glass) { d = new THREE.Mesh(g, new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: DVS, fragmentShader: DFS, uniforms: { uB: B }, side: THREE.DoubleSide })); e.shadows.scene.add(d); } m.renderOrder = glass ? 4 : -2; e.cockpit.add(m); for (const q of [m, d]) if (q) { q.frustumCulled = false; q.matrixAutoUpdate = q.matrixWorldAutoUpdate = false; q.visible = false; } this.units.push({ m, d, B, id, p }); this.tris += s.tris; };
    if (shop.k.tris) add('shell', shop.k, [0, 0, 0]); for (const m of b.moves) { for (let i = 3; i < m.k.c.length; i += 4) m.k.c[i] = 150; add(m.id, m.k, m.p); } if (b.g?.tris) add('glass', b.g, [0, 0, 0], true);
    shop.live.forEach((l, i) => { const c = document.createElement('canvas'); [c.width, c.height] = size[i]; this.leaves.push({ l, c, g: c.getContext('2d')!, x: pos[i][0], y: pos[i][1], at: -1, key: null, bg: null, id: l.id }); }); this.ms.all = Math.round(performance.now() - T0);
  }
  show(on: boolean) { if (on === this.on) return; this.on = on; for (const u of this.units) { u.m.visible = on; if (u.d) u.d.visible = on; } if (on) this.first = 2; }
  /** displays and lamps follow the brightness outside */
  protected light() { const nt = U.uNight.value, day = 1 - nt; this.U.uPit.value.set(.34 + 1.9 * day * day, .016 * nt, .75 * nt, .7 + 5 * day); this.e.shadows.hero.on = true; return day; }
  /** the pictures in turn, two a frame; all of them at the first look */
  protected draw(f: F) { let left = this.first ? 99 : 2; const P0 = this.pages, due = this.first ? this.leaves : this.leaves.filter((q) => this.t - q.at > 1 / P0[q.id].hz).sort((a, c) => a.at - c.at); for (const q of due) { const P = P0[q.id], key = P.key(f); if (key === q.key && !this.first) { q.at = this.t; continue; } if (left-- <= 0) break; q.key = key; q.at = this.t; const w = q.c.width, h = q.c.height; if (P.back) { if (!q.bg) { q.bg = document.createElement('canvas'); q.bg.width = w; q.bg.height = h; P.back(q.bg.getContext('2d')!, w, h, f); } q.g.drawImage(q.bg, 0, 0); } q.g.save(); P.draw(q.g, w, h, f); q.g.restore(); this.live.putImage(q.x, q.y, 0, q.c, w, h); } if (this.first) this.first--; this.e.r.state.reset(); }
  protected dead: TexArray[] = [];
  dispose() { for (const u of this.units) { this.e.cockpit.remove(u.m); if (u.d) { this.e.shadows.scene.remove(u.d); (u.d.material as THREE.Material).dispose(); } u.m.geometry.dispose(); (u.m.material as THREE.Material).dispose(); } const gl = this.e.r.getContext() as WebGL2RenderingContext; for (const t of [this.art, this.live, ...this.dead]) gl.deleteTexture(t.id); this.units = []; }
}
/** the vertical field of view that suits the shape of the screen: both side displays stay in sight on an upright phone, the glass stays readable on a flat one */
export const seatFov = (fov: number, aspect: number, half = 20.5) => { const D = Math.PI / 180; return aspect >= 1.4 ? fov * Math.min(1, 1.78 / aspect) ** .9 : Math.min(80, Math.max(fov, 2 * Math.atan(Math.tan(half * D) / aspect) / D)); };
