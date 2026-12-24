import * as THREE from 'three';
import type { Engine } from '../../core/engine';
import { TexArray } from '../../core/glx';
import { U, cam, tier } from '../../core/shared';
import type { End } from '../../world/airfield';
import type { PlaneRide } from '../../game/fly';
import { Pilot } from '../../game/pilot';
import type { VehModel } from '../model';
import { Cabin, seatFov } from './cabin';
import type { V2 } from './kit';
import { Shell } from './shell';
import { type Fl, type HudBox, PAGES, hud, setHours } from './pages';
import { JETS as WAR, L, type Plan } from './jets';
import { DECKS } from './deck';
const JETS: Record<string, Plan> = { ...WAR, ...DECKS };
const Q1 = new THREE.Quaternion(), E1 = new THREE.Euler(), M0 = new THREE.Matrix4(), M1 = new THREE.Matrix4(), V1 = new THREE.Vector3(), V0 = new THREE.Vector3(1, 1, 1), KT = 1.943844, FT = 3.28084, D = Math.PI / 180;
export const hasPit = (id: string) => !!JETS[id];
/** the cockpit of an aircraft */
export class Pit extends Cabin<Fl> {
  plan: Plan; shell: Shell; private hudT: TexArray | null = null; private hc = document.createElement('canvas'); private hg: CanvasRenderingContext2D; box: HudBox; private ht = 0; goal: { n: string; x: number; z: number } | null = null;
  constructor(e: Engine, public id: string, model: VehModel, private ends: () => End[]) {
    const plan = JETS[id], small = tier.name !== 'high' && tier.name !== 'ultra' && !plan.deck; setHours(() => e.time); let sh!: Shell;
    super(e, { id, sheet: plan.sheet, look: plan.look, glow: plan.glow, fov: plan.fov, live: small ? [768, 1024] : [1024, 2048], pages: PAGES, build: (shop) => { sh = new Shell(shop, plan.cab); if (!plan.deck) sh.build(); plan.make(sh, arch(model, (model.p.x as any).eye)); return { walls: sh.walls, moves: sh.moves as any, g: sh.g }; } }, () => ({ uHud: { value: null }, uHb: { value: new THREE.Vector4() }, uHc: { value: new THREE.Vector3(.14, 1, .36) } }));
    this.plan = plan; this.shell = sh; const hb = sh.win || { a: .2, u: .2, d: .2 }; this.box = { a: hb.a + .1, u: hb.u + .1, d: hb.d + .1, s: 16, big: 1, style: id === 'rafale' ? 'fr' : id === 'su57' ? 'ru' : 'us' }; this.U.uHb.value.set(this.box.a, this.box.u, this.box.d, 9); this.hg = this.hc.getContext('2d')!; this.fit();
  }
  static fov(plan: { fov: number }, aspect: number) { return seatFov(plan.fov, aspect); }
  /** pixels of the head-up display for the size of the picture; writing that a phone would show too small grows */
  private size = ''; private fit() { const e = this.e, k = `${e.w}x${e.h}`; if (k === this.size) return; this.size = k; const F = Pit.fov(this.plan, e.w / Math.max(1, e.h)), s = Math.min(30, Math.max(13, e.h / F * 1.2)), css = innerHeight / F, B = this.box; B.big = Math.min(2.4, Math.max(1, 15 / css)); if (this.hudT && Math.abs(s - B.s) < 1) return; B.s = s; const w = (this.hc.width = Math.round(B.a * 2 * s)), h = (this.hc.height = Math.round((B.u + B.d) * s)), gl = e.r.getContext() as WebGL2RenderingContext; if (this.hudT) gl.deleteTexture(this.hudT.id); this.hudT = new TexArray(e.r, w, h, 1, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, 1); this.dead = [this.hudT]; this.U.uHud.value = this.hudT.tex; for (const u of this.units) if (u.id === 'glass') (u.m.material as THREE.ShaderMaterial).uniforms.uHud.value = this.hudT.tex; e.r.state.reset(); }
  /** pictures and lamps; called once a frame while the pilot looks out of this cockpit */
  update(r: PlaneRide, dt: number) {
    const v = r.v, p = r.p, b = r.b, e = r.eye, R = b.R; this.t += dt; const hours = this.e.time; void hours; M0.compose(V1.set(v.x - cam.x, v.y - cam.y, v.z - cam.z), v.q, V0).multiply(M1.makeTranslation(e[0], e[1], e[2]));
    const f: Fl = { r, ends: this.ends(), goal: this.goal, t: this.t, hdg: ((b.yaw / D) % 360 + 360) % 360, pitch: Math.asin(Math.max(-1, Math.min(1, -R[5]))) / D, roll: b.roll / D, kt: p.ias * KT, ft: (b.py - r.s.cg[1]) * FT, fpm: b.vy * 196.85, agl: p.agl * FT, fuel: p.fuel * 2.20462, rpm: p.e.map((q) => (q.dead ? 12 : 62 + q.n * 38 + q.ab * 2)), met: this.id === 'su57', k: 1, ils: null }; const n = r.near; if (n && !p.wow) { const q = Pilot.rel(p, n); if (q.s > 0 && q.s < 22000 && Math.abs(q.d) < .8 && Math.abs(q.l) < 2500 && (p.gearDn || r.s.fixed || r.pilot.mode === 'land')) f.ils = { l: q.l / Math.max(18, (q.s + 300) * .0436), g: (q.y - (q.s + n.aim) * .0524) / Math.max(5, (q.s + 300) * .0122), d: q.s }; }
    for (const u of this.units) { const B = u.B.value; if (u.id === 'shell' || u.id === 'glass') { B.copy(M0); continue; } let ax = 0, az = 0, ay = 0; const st = p.stick, lev = r.pilot.mode !== 'off' ? p.thr : r.lev; if (u.id === 'stick') { const k = this.plan.cab.cr && u.p[1] > -.7 ? .13 : .2; ax = (st.p + (r.pilot.mode !== 'off' ? p.c.e * .5 : 0)) * k; az = -(st.r + (r.pilot.mode !== 'off' ? p.c.a * .5 : 0)) * k; } else if (u.id.startsWith('thr')) ax = .42 - lev * .84; else if (u.id === 'gear') ax = p.gearDn ? .42 : -.42; else if (u.id === 'sbk') ax = .4 - (p.sb ? .8 : 0); else if (u.id === 'flap') ax = p.flapI / Math.max(1, r.s.flaps.length - 1) * .8 - .4; else if (u.id === 'push0' || u.id === 'mix') { B.copy(M0).multiply(M1.makeTranslation(u.p[0], u.p[1], u.p[2] - (u.id === 'mix' ? .082 : lev * .082))); continue; } else if (u.id === 'flapv') { B.copy(M0).multiply(M1.makeTranslation(u.p[0], u.p[1] - p.flapI / Math.max(1, r.s.flaps.length - 1) * .0675, u.p[2])); continue; } else if (u.id.startsWith('yoke')) { az = -st.r * 1.1; B.copy(M0).multiply(M1.makeTranslation(u.p[0], u.p[1], u.p[2] + st.p * .07)).multiply(M1.makeRotationFromEuler(E1.set(0, 0, az))); continue; } B.copy(M0).multiply(M1.compose(V1.set(u.p[0], u.p[1], u.p[2]), Q1.setFromEuler(E1.set(ax, ay, az, 'YXZ')), V0)); }
    // lamps
    const l = this.lv, sec = this.t % 1 < .5 ? 1 : 0, wn = r.warn, g = p.gear, up = (h: number) => (g > .99 && !h ? 1 : g > .01 ? .35 * sec : 0), al = p.alpha / D; l.fill(0); l[L.ON] = .8; l[L.MC] = wn ? sec : 0; l[L.FIRE] = p.burning > 0 ? sec : 0; l[L.STALL] = p.stall > .5 && !p.wow ? 1 : 0; l[L.GN] = up(p.hurt.n); l[L.GL] = up(p.hurt.l); l[L.GR] = up(p.hurt.r); l[L.SB] = p.sb ? 1 : 0; l[L.HOOK] = p.hookDn ? 1 : 0; l[L.GH] = g > .02 && g < .98 ? 1 : wn === '기어 내려' ? sec : 0; l[L.N0] = p.e[0]?.dead ? 1 : 0; l[L.N1] = p.wow ? 1 : 0; l[L.LOWF] = p.fuel < r.s.fmax * .1 ? 1 : 0; l[L.OVSP] = p.ias > r.s.vmo || p.mach > r.s.mmo ? 1 : 0; l[L.AP] = r.pilot.mode !== 'off' ? 1 : 0; l[L.FLAP] = p.flapI ? 1 : 0; l[L.BRK] = p.park || p.brake > .1 ? 1 : 0; const ref = r.s.cls === 'jet' ? 13 : 8, near = p.gearDn && !p.wow; l[L.A0] = near && al > ref + .8 ? 1 : 0; l[L.A1] = near && Math.abs(al - ref) < 1.6 ? 1 : 0; l[L.A2] = near && al < ref - .8 ? 1 : 0; l[14] = Math.max(l[14], l[L.N1]);
    // light: displays and lamps follow the brightness outside
    const nt = U.uNight.value, day = this.light(); void nt; this.U.uHb.value.w = .75 + 8.5 * day * day;
    // head-up display thirty times a second, the other pictures in turn
    this.ht += dt; if (this.shell.win && (this.ht > .03 || this.first)) { this.ht = 0; this.fit(); hud(this.hg, this.box, f); this.hudT!.putImage(0, 0, 0, this.hc, this.hc.width, this.hc.height); } this.draw(f);
  }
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
