import * as THREE from 'three';
import type { Engine } from '../../core/engine';
import { LIT, PREC } from '../../core/glsl';
import { TexArray } from '../../core/glx';
import { U, cam, tier } from '../../core/shared';
import type { End } from '../../world/airfield';
import type { PlaneRide } from '../../game/fly';
import { Pilot } from '../../game/pilot';
import type { VehModel } from '../model';
import { Sheet, Sky, type Solid, type V2 } from './kit';
import { type Live, Shop } from './parts';
import { Shell } from './shell';
import { type Fl, type HudBox, PAGES, hud, setHours } from './pages';
import { JETS as WAR, L, type Plan } from './jets';
import { DECKS } from './deck';
const JETS: Record<string, Plan> = { ...WAR, ...DECKS };
/** The cockpit around the pilot: built once when the machine is first entered, then lit by the same sky, sun and lamps as the world. */
const VS = PREC + /* glsl */ `
in vec4 aC; in vec4 aM; uniform mat4 uB; out vec3 vP; out vec3 vN; out vec2 vT; out vec4 vC; out vec4 vM; out vec3 vO;
void main(){ vO = position; vP = (uB*vec4(position,1.)).xyz; vN = mat3(uB)*normal; vT = uv; vC = aC; vM = aM; gl_Position = projectionMatrix*viewMatrix*vec4(vP,1.); }`;
const HEAD = LIT + /* glsl */ `
in vec3 vP; in vec3 vN; in vec2 vT; in vec4 vC; in vec4 vM; in vec3 vO; layout(location=0) out vec4 o; uniform mat4 uB; uniform highp sampler2DArray uArt, uLive; uniform vec4 uLv[6]; uniform vec3 uGlow; uniform vec4 uPit;
vec3 facing(vec3 N, vec3 v){ vec3 g = cross(dFdx(vP),dFdy(vP)); if (dot(g,v) < 0.) g = -g; if (dot(N,g) < 0.) N = -N; return N; }
/** what a pane or a gloss mirrors: only the part of the sky that comes in through the canopy */
vec3 pane(vec3 N, vec3 v, float ro){ vec3 r = reflect(-v,N); float up = dot(r,uB[1].xyz), bk = dot(r,uB[2].xyz); return envMap(r,ro)*smoothstep(.02,.42,up-.25*max(bk,0.)); }
`;
const FS = HEAD + /* glsl */ `
void main(){
  float dist = length(vP); vec3 v = -vP/max(dist,1e-4), N = facing(normalize(vN),v); int k = int(vM.z+.5); float px = length(fwidth(vO)); vec3 q = vO;
  Surf s; s.alb = vC.rgb*vC.rgb; s.rough = vM.x/255.; s.metal = vM.y/255.; s.spec = .5; s.emit = vec3(0.); s.ao = vC.a; float coat = 0., cr = .06;
  if (k == 1 || k == 6) { vec3 t = texture(uArt, vec3(vT,0.)).rgb; s.alb = t; float a = max(t.r,max(t.g,t.b)), b = min(t.r,min(t.g,t.b)); s.rough = clamp(s.rough*(.86+.3*vnoise(q.xy*46.+q.z*31.)),.05,1.); if (k == 1) s.emit = uGlow*smoothstep(.26,.62,a)*smoothstep(.5,.2,(a-b)/max(a,.01))*uPit.z; }
  else if (k == 0) { float n = vnoise(q.xz*38.+q.y*27.); s.rough = clamp(s.rough*(.86+.3*n),.04,1.); s.alb *= .94+.12*n; }
  else if (k == 7) { float n = vnoise(q.xy*620.+q.z*400.)*smoothstep(.0016,.0004,px); s.alb *= .9+.25*n; }
  else if (k == 3) { float f = smoothstep(.0016,.0003,px), w = vnoise(vec2(q.x*1500.,(q.z+q.y)*420.))*.5+vnoise(vec2(q.x*420.,(q.z-q.y)*1500.))*.5; s.alb *= mix(1.,.62+.76*w,f); s.spec = .25; float d = p5(1.-max(dot(N,v),0.)); s.alb += s.alb*d*1.4; }
  else if (k == 2) { vec3 t = texture(uLive, vec3(vT,0.)).rgb; s.alb = vec3(.004); s.rough = .34; s.spec = .1; coat = .8; cr = .05; s.emit = (t+vec3(.0012,.0016,.002))*uPit.x; }
  else if (k == 5) { vec3 t = texture(uLive, vec3(vT,0.)).rgb; s.alb = t; s.rough = .7; coat = .8; cr = .04; s.emit = t*(uGlow*.55+.12)*uPit.z*smoothstep(.02,.2,max(t.r,max(t.g,t.b))); }
  else if (k == 4) { int i = int(vM.w+.5); float l = uLv[i>>2][i&3]; vec3 c = s.alb; s.alb = vec3(.02)+c*.03; coat = 1.; cr = .12; s.rough = .4; s.emit = c*l*uPit.w; }
  s.n = N; gN = N; float sh = sunShadow(vP,N)*smoothstep(.015,.15,dot(N,uSunDir)); s.emit += s.alb*uPit.y*(.45+.55*max(dot(N,uB[2].xyz*.6+uB[1].xyz*.5),0.))*(.4+.6*vC.a); /* light thrown about inside the cabin reaches what faces away from the windows */ s.emit += s.alb*ambientCube(uB[1].xyz)*(.05+.1*max(-dot(N,uB[1].xyz),0.))*(.35+.65*vC.a);
  bool mir = s.metal > .8 && s.rough < .12; if (mir) { vec3 r = reflect(-v,N); gRefl = vec4(envMap(r,.03)*(r.y < 0. ? .8 : 1.),1.); }
  vec3 c = shade(s,vP,v,sh); if (coat > .01) { float F = (.04+.96*p5(1.-max(dot(N,v),0.)))*coat; c = mix(c-s.emit, pane(N,v,cr), F)+s.emit; }
  o = vec4(c, encD(vP));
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
const Q1 = new THREE.Quaternion(), E1 = new THREE.Euler(), M0 = new THREE.Matrix4(), M1 = new THREE.Matrix4(), V1 = new THREE.Vector3(), V0 = new THREE.Vector3(1, 1, 1), KT = 1.943844, FT = 3.28084, D = Math.PI / 180;
export const hasPit = (id: string) => !!JETS[id];
export class Pit {
  plan: Plan; shell: Shell; private units: Unit[] = []; private art: TexArray; private live: TexArray; private hudT: TexArray; private leaves: Leaf[] = []; private hc = document.createElement('canvas'); private hg: CanvasRenderingContext2D; box: HudBox; private lv = new Float32Array(24); private U: any; private t = 0; private ht = 0; private on = false; tris = 0; ms: Record<string, number> = {}; private first = 0; goal: { n: string; x: number; z: number } | null = null; private eyeK = 0;
  constructor(private e: Engine, public id: string, model: VehModel, private ends: () => End[]) {
    const T0 = performance.now(), plan = (this.plan = JETS[id]), low = tier.name === 'low', mid = tier.name === 'mid', r = e.r, gl = r.getContext() as WebGL2RenderingContext; setHours(() => e.time);
    const dens = Math.min(1500, Math.max(520, e.h / (plan.fov * D))) * (low ? 1.35 : 1.5) / .7, LW = (low || mid) && !plan.deck ? 768 : 1024, LH = (low || mid) && !plan.deck ? 1024 : 2048, sky = new Sky(LW, LH), sheet = new Sheet(plan.sheet[0], plan.sheet[1], low ? .55 : mid ? .75 : 1), shop = new Shop(sheet, plan.look); const pos: V2[] = [], size: V2[] = [];
    shop.slot = (l) => { const s = l.w > .09 || l.h > .09 ? 1.15 : 1, W = Math.max(28, Math.min(512, Math.round(l.w * dens * s))), H = Math.max(20, Math.min(512, Math.round(l.h * dens * s))); let w = W, h = H, p: [number, number] | null = null; for (let f = 1; !p; f *= .86) { w = Math.round(W * f); h = Math.round(H * f); try { p = sky.take(w, h); } catch (q) { if (f < .2) throw q; } } pos.push(p); size.push([w, h]); return [p[0] / LW, p[1] / LH, (p[0] + w) / LW, (p[1] + h) / LH]; };
    this.shell = new Shell(shop, plan.cab); if (!plan.deck) this.shell.build(); plan.make(this.shell, arch(model, (model.p.x as any).eye)); this.ms.build = Math.round(performance.now() - T0); shop.k.occlude(this.shell.walls, 1.3, low ? 14 : 26); this.ms.ao = Math.round(performance.now() - T0);
    const k = sheet.k, W = sheet.w, H = Math.min(sheet.h, Math.ceil(sheet.used / 64) * 64); void k; const lvls = Math.floor(Math.log2(Math.max(W, H))) + 1; if (H < sheet.h) for (const s of [shop.k, ...this.shell.moves.map((m) => m.k)]) for (let i = 0; i < s.m.length / 4; i++) { const kind = s.m[i * 4 + 2]; if (kind === 1 || kind === 6) s.t[i * 2 + 1] *= sheet.h / H; } this.art = new TexArray(r, W, H, 1, gl.SRGB8_ALPHA8, gl.RGBA, gl.UNSIGNED_BYTE, lvls, true, low ? 4 : 8); const cut = document.createElement('canvas'); cut.width = W; cut.height = H; cut.getContext('2d')!.drawImage(sheet.c, 0, 0); this.art.putImage(0, 0, 0, cut, W, H); this.art.allMips(); if (location.search.includes('s=1')) (window as any).__sheet = cut; sheet.c.width = sheet.c.height = 1;
    this.live = new TexArray(r, LW, LH, 1, gl.SRGB8_ALPHA8, gl.RGBA, gl.UNSIGNED_BYTE, 1); const hb = this.shell.win || { a: .2, u: .2, d: .2 }; this.box = { a: hb.a + .1, u: hb.u + .1, d: hb.d + .1, s: 16, big: 1, style: id === 'rafale' ? 'fr' : id === 'su57' ? 'ru' : 'us' }; this.hg = this.hc.getContext('2d')!; this.hudT = null as any; this.fit(); r.state.reset();
    this.U = { ...U, uArt: { value: this.art.tex }, uLive: { value: this.live.tex }, uHud: { value: this.hudT.tex }, uLv: { value: this.lv }, uGlow: { value: new THREE.Vector3(...plan.glow) }, uPit: { value: new THREE.Vector4(2, 0, 0, 5) }, uHb: { value: new THREE.Vector4(this.box.a, this.box.u, this.box.d, 9) }, uHc: { value: new THREE.Vector3(.14, 1, .36) } };
    const add = (id: string, s: Solid, p: number[], glass = false) => { const B = { value: new THREE.Matrix4() }, g = s.geo(), m = new THREE.Mesh(g, new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: VS, fragmentShader: glass ? GS : FS, uniforms: { ...this.U, uB: B }, side: THREE.DoubleSide, ...(glass ? { transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor } : {}) })); let d: THREE.Mesh | null = null; if (!glass) { d = new THREE.Mesh(g, new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: DVS, fragmentShader: DFS, uniforms: { uB: B }, side: THREE.DoubleSide })); e.shadows.scene.add(d); } m.renderOrder = glass ? 4 : -2; e.cockpit.add(m); for (const o of [m, d]) if (o) { o.frustumCulled = false; o.matrixAutoUpdate = o.matrixWorldAutoUpdate = false; o.visible = false; } this.units.push({ m, d, B, id, p }); this.tris += s.tris; };
    add('shell', shop.k, [0, 0, 0]); for (const m of this.shell.moves) { for (let i = 3; i < m.k.c.length; i += 4) m.k.c[i] = 150; add(m.id, m.k, m.p); } if (this.shell.g.tris) add('glass', this.shell.g, [0, 0, 0], true);
    shop.live.forEach((l, i) => { const c = document.createElement('canvas'); [c.width, c.height] = size[i]; this.leaves.push({ l, c, g: c.getContext('2d')!, x: pos[i][0], y: pos[i][1], at: -1, key: null, bg: null, id: l.id }); }); this.ms.all = Math.round(performance.now() - T0);
  }
  /** the vertical field of view that suits the shape of the screen: both side displays stay in sight on an upright phone, the glass stays readable on a flat one */
  static fov(plan: Plan, aspect: number) { return aspect >= 1.4 ? plan.fov * Math.min(1, 1.78 / aspect) ** .9 : Math.min(80, Math.max(plan.fov, 2 * Math.atan(Math.tan(20.5 * D) / aspect) / D)); }
  /** pixels of the head-up display for the size of the picture; writing that a phone would show too small grows */
  private size = ''; private fit() { const e = this.e, k = `${e.w}x${e.h}`; if (k === this.size) return; this.size = k; const F = Pit.fov(this.plan, e.w / Math.max(1, e.h)), s = Math.min(30, Math.max(13, e.h / F * 1.2)), css = innerHeight / F, B = this.box; B.big = Math.min(2.4, Math.max(1, 15 / css)); if (this.hudT && Math.abs(s - B.s) < 1) return; B.s = s; const w = (this.hc.width = Math.round(B.a * 2 * s)), h = (this.hc.height = Math.round((B.u + B.d) * s)), gl = e.r.getContext() as WebGL2RenderingContext; if (this.hudT) gl.deleteTexture(this.hudT.id); this.hudT = new TexArray(e.r, w, h, 1, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, 1); if (this.U) this.U.uHud.value = this.hudT.tex; e.r.state.reset(); }
  show(on: boolean) { if (on === this.on) return; this.on = on; for (const u of this.units) { u.m.visible = on; if (u.d) u.d.visible = on; } if (on) this.first = 2; }
  /** pictures and lamps; called once a frame while the pilot looks out of this cockpit */
  update(r: PlaneRide, dt: number) {
    const v = r.v, p = r.p, b = r.b, e = r.eye, R = b.R; this.t += dt; const hours = this.e.time; void hours; M0.compose(V1.set(v.x - cam.x, v.y - cam.y, v.z - cam.z), v.q, V0).multiply(M1.makeTranslation(e[0], e[1], e[2]));
    const f: Fl = { r, ends: this.ends(), goal: this.goal, t: this.t, hdg: ((b.yaw / D) % 360 + 360) % 360, pitch: Math.asin(Math.max(-1, Math.min(1, -R[5]))) / D, roll: b.roll / D, kt: p.ias * KT, ft: (b.py - r.s.cg[1]) * FT, fpm: b.vy * 196.85, agl: p.agl * FT, fuel: p.fuel * 2.20462, rpm: p.e.map((q) => (q.dead ? 12 : 62 + q.n * 38 + q.ab * 2)), met: this.id === 'su57', k: 1, ils: null }; const n = r.near; if (n && !p.wow) { const q = Pilot.rel(p, n); if (q.s > 0 && q.s < 22000 && Math.abs(q.d) < .8 && Math.abs(q.l) < 2500 && (p.gearDn || r.s.fixed || r.pilot.mode === 'land')) f.ils = { l: q.l / Math.max(18, (q.s + 300) * .0436), g: (q.y - (q.s + n.aim) * .0524) / Math.max(5, (q.s + 300) * .0122), d: q.s }; }
    for (const u of this.units) { const B = u.B.value; if (u.id === 'shell' || u.id === 'glass') { B.copy(M0); continue; } let ax = 0, az = 0, ay = 0; const st = p.stick, lev = r.pilot.mode !== 'off' ? p.thr : r.lev; if (u.id === 'stick') { const k = this.plan.cab.cr && u.p[1] > -.7 ? .13 : .2; ax = (st.p + (r.pilot.mode !== 'off' ? p.c.e * .5 : 0)) * k; az = -(st.r + (r.pilot.mode !== 'off' ? p.c.a * .5 : 0)) * k; } else if (u.id.startsWith('thr')) ax = .42 - lev * .84; else if (u.id === 'gear') ax = p.gearDn ? .42 : -.42; else if (u.id === 'sbk') ax = .4 - (p.sb ? .8 : 0); else if (u.id === 'flap') ax = p.flapI / Math.max(1, r.s.flaps.length - 1) * .8 - .4; else if (u.id === 'push0' || u.id === 'mix') { B.copy(M0).multiply(M1.makeTranslation(u.p[0], u.p[1], u.p[2] - (u.id === 'mix' ? .082 : lev * .082))); continue; } else if (u.id === 'flapv') { B.copy(M0).multiply(M1.makeTranslation(u.p[0], u.p[1] - p.flapI / Math.max(1, r.s.flaps.length - 1) * .0675, u.p[2])); continue; } else if (u.id.startsWith('yoke')) { az = -st.r * 1.1; B.copy(M0).multiply(M1.makeTranslation(u.p[0], u.p[1], u.p[2] + st.p * .07)).multiply(M1.makeRotationFromEuler(E1.set(0, 0, az))); continue; } B.copy(M0).multiply(M1.compose(V1.set(u.p[0], u.p[1], u.p[2]), Q1.setFromEuler(E1.set(ax, ay, az, 'YXZ')), V0)); }
    // lamps
    const l = this.lv, sec = this.t % 1 < .5 ? 1 : 0, wn = r.warn, g = p.gear, up = (h: number) => (g > .99 && !h ? 1 : g > .01 ? .35 * sec : 0), al = p.alpha / D; l.fill(0); l[L.ON] = .8; l[L.MC] = wn ? sec : 0; l[L.FIRE] = p.burning > 0 ? sec : 0; l[L.STALL] = p.stall > .5 && !p.wow ? 1 : 0; l[L.GN] = up(p.hurt.n); l[L.GL] = up(p.hurt.l); l[L.GR] = up(p.hurt.r); l[L.SB] = p.sb ? 1 : 0; l[L.HOOK] = p.hookDn ? 1 : 0; l[L.GH] = g > .02 && g < .98 ? 1 : wn === '기어 내려' ? sec : 0; l[L.N0] = p.e[0]?.dead ? 1 : 0; l[L.N1] = p.wow ? 1 : 0; l[L.LOWF] = p.fuel < r.s.fmax * .1 ? 1 : 0; l[L.OVSP] = p.ias > r.s.vmo || p.mach > r.s.mmo ? 1 : 0; l[L.AP] = r.pilot.mode !== 'off' ? 1 : 0; l[L.FLAP] = p.flapI ? 1 : 0; l[L.BRK] = p.park || p.brake > .1 ? 1 : 0; const ref = r.s.cls === 'jet' ? 13 : 8, near = p.gearDn && !p.wow; l[L.A0] = near && al > ref + .8 ? 1 : 0; l[L.A1] = near && Math.abs(al - ref) < 1.6 ? 1 : 0; l[L.A2] = near && al < ref - .8 ? 1 : 0; l[14] = Math.max(l[14], l[L.N1]);
    // light: displays and lamps follow the brightness outside
    const nt = U.uNight.value, day = 1 - nt; this.U.uPit.value.set(.34 + 1.9 * day * day, .016 * nt, .75 * nt, .7 + 5 * day); this.U.uHb.value.w = .75 + 8.5 * day * day; this.e.shadows.hero.on = true; this.eyeK = this.e.time;
    // head-up display thirty times a second, the other pictures in turn
    this.ht += dt; if (this.shell.win && (this.ht > .03 || this.first)) { this.ht = 0; this.fit(); hud(this.hg, this.box, f); this.hudT.putImage(0, 0, 0, this.hc, this.hc.width, this.hc.height); } let left = this.first ? 99 : 2; const due = this.first ? this.leaves : this.leaves.filter((q) => this.t - q.at > 1 / PAGES[q.id].hz).sort((a, c) => (a.at - c.at) * 1); for (const q of due) { const P = PAGES[q.id], key = P.key(f); if (key === q.key && !this.first) { q.at = this.t; continue; } if (left-- <= 0) break; q.key = key; q.at = this.t; const w = q.c.width, h = q.c.height; if (P.back) { if (!q.bg) { q.bg = document.createElement('canvas'); q.bg.width = w; q.bg.height = h; P.back(q.bg.getContext('2d')!, w, h, f); } q.g.drawImage(q.bg, 0, 0); } q.g.save(); P.draw(q.g, w, h, f); q.g.restore(); this.live.putImage(q.x, q.y, 0, q.c, w, h); } if (this.first) this.first--; this.e.r.state.reset();
  }
  dispose() { for (const u of this.units) { this.e.cockpit.remove(u.m); if (u.d) this.e.shadows.scene.remove(u.d); u.m.geometry.dispose(); (u.m.material as THREE.Material).dispose(); } const gl = this.e.r.getContext() as WebGL2RenderingContext; for (const t of [this.art, this.live, this.hudT]) gl.deleteTexture(t.id); this.units = []; }
}
/** outline of the canopy at a distance z from the eye, right half from the rail up to the top, a little inside the glass. The frame itself has no glass, so the slices just before and behind it are read as well */
function arch(m: VehModel, eye: number[]) {
  const N = 24, slice = (z: number) => {
    const Z = eye[2] + z, q = m.p.q, best = new Float32Array(N + 1); for (const P of m.p.parts) { if (!P.g || P.n === 'pit') continue; const l = P.lods[0], o = P.o; for (let i = 0; i < l.idx.length; i += 3) { const v = [0, 1, 2].map((j) => { const k = l.idx[i + j] * 4; return [l.pos[k] * q + o[0], l.pos[k + 1] * q + o[1] - eye[1], l.pos[k + 2] * q + o[2] - Z]; }); const cut: V2[] = []; for (let j = 0; j < 3; j++) { const a = v[j], b = v[(j + 1) % 3]; if (a[2] * b[2] > 0 || a[2] === b[2]) continue; const t = a[2] / (a[2] - b[2]), x = Math.abs(a[0] + (b[0] - a[0]) * t), y = a[1] + (b[1] - a[1]) * t; if (x > .75 || y < -.62) continue; cut.push([x, y]); } if (cut.length > 1) { const [a, b] = cut; for (let s = 0; s <= 1.001; s += .05) { const x = a[0] + (b[0] - a[0]) * s, y = a[1] + (b[1] - a[1]) * s, n = Math.round(Math.atan2(y + .42, x) / (Math.PI / 2) * N); if (n >= 0 && n <= N) best[n] = Math.max(best[n], Math.hypot(x, y + .42)); } } } } return best;
  };
  return (z: number): V2[] => {
    const r = new Float32Array(N + 1), c = new Float32Array(N + 1); for (const d of [-.1, -.06, -.03, 0, .03, .06, .1]) { const b = slice(z + d); for (let n = 0; n <= N; n++) if (b[n] > .32) { const w = 1 / (1 + Math.abs(d) * 30); r[n] += b[n] * w; c[n] += w; } }
    const k = Array.from({ length: N + 1 }, (_, n) => n).filter((n) => c[n] > 0); if (!k.length) return [[.45, -.4], [.42, -.1], [.25, .1], [0, .16]]; const at = (n: number) => { if (c[n]) return r[n] / c[n]; const a = [...k].reverse().find((q) => q < n), b = k.find((q) => q > n); if (a == null) return r[b!] / c[b!]; if (b == null) return r[a] / c[a]; const t = (n - a) / (b - a); return r[a] / c[a] * (1 - t) + r[b] / c[b] * t; }; let R = Array.from({ length: N + 1 }, (_, n) => at(n)); for (let i = 0; i < 4; i++) R = R.map((v, n) => (R[Math.abs(n - 1)] + v * 2 + R[n < N ? n + 1 : N - 1]) / 4);
    return R.map((v, n) => { const a = n / N * Math.PI / 2; return [Math.cos(a) * (v - .014), Math.sin(a) * (v - .014) - .42] as V2; });
  };
}
