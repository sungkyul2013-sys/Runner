import type { End } from '../world/airfield';
import { G0, clamp, sstep } from './body';
import type { Plane } from './plane';
/** The second pilot: holds what you were doing, flies a whole circuit and lands, watches limits, and judges your landings. It only ever acts when asked. */
const D2R = Math.PI / 180, wrap = (a: number) => Math.atan2(Math.sin(a), Math.cos(a)), KT = 1.94384, FPM = 196.85;
export type ApMode = 'off' | 'hold' | 'land';
export interface Rel { /** metres before the threshold */ s: number; /** metres right of the centre line */ l: number; /** heading error, radians */ d: number; /** height above the runway */ y: number }
export class Pilot {
  mode: ApMode = 'off'; end: End | null = null; alt = 0; hdg = 0; spd = 0; /** 0 to the pattern, 1 turning in, 2 final, 3 flare, 4 on the ground */ stage = 0; private I = 0; private side = 1; private v0 = 0; private a = 0; done: ((ok: boolean) => void) | null = null;
  constructor(private p: Plane, private ht: (x: number, z: number) => number) {}
  static rel(p: Plane, e: End): Rel { const b = p.b, h = e.hdg * D2R, dx = b.px - e.x, dz = b.pz - e.z, fx = Math.sin(h), fz = -Math.cos(h); return { s: -(dx * fx + dz * fz), l: -dx * fz + dz * fx, d: wrap(b.yaw - h), y: b.py - p.s.cg[1] - e.elev }; }
  /** metres above (+) the three-degree path to the aiming point */
  static path(r: Rel, e: End) { return r.y - (r.s + e.aim) * Math.tan(3 * D2R); }
  off() { this.mode = 'off'; this.p.want = null; this.end = null; }
  hold() { const p = this.p; this.mode = 'hold'; this.alt = p.b.py; this.hdg = p.b.yaw + p.b.roll * .12; this.spd = Math.max(p.ias, p.s.vs * 1.45); this.I = p.thr - .25; this.v0 = p.ias; this.a = 0; }
  /** runway with the shortest way in for this machine */
  pick(ends: End[]): End | null {
    const p = this.p, s = p.s, need = s.cls === 'air' ? 1700 : s.cls === 'fast' ? 2300 : s.cls === 'jet' ? 1200 : 500, w = this.geo(); let b = 1e12, r: End | null = null; for (const e of ends) { if (e.len < need) continue; const q = Pilot.rel(p, e); let c: number; if (q.s > w.faf * .7 && Math.cos(q.d) > .2 && Math.abs(q.l) < q.s) c = q.s + Math.abs(q.l) * .6; else { const sd = Math.abs(q.l) > w.R * .5 ? Math.sign(q.l) : 1; c = Math.hypot(q.s - (w.faf + 1.6 * w.R), q.l - sd * 2.1 * w.R) + w.faf + 5 * w.R; } if (c < b) { b = c; r = e; } } return r;
  }
  land(e: End) { this.mode = 'land'; this.end = e; this.I = this.p.thr - .25; this.v0 = this.p.ias; this.a = 0; const q = Pilot.rel(this.p, e), w = this.geo(); this.side = Math.abs(q.l) > w.R * .4 ? Math.sign(q.l) : wrap(this.p.b.yaw - e.hdg * D2R) > 0 ? 1 : -1; this.stage = q.s > w.faf * .55 && Math.cos(q.d) > .3 && Math.abs(q.l) < Math.max(400, q.s * .55) ? 1 : 0; }
  private geo() { const p = this.p, s = p.s, V = Math.max(s.vref * 1.3, Math.min(p.gs, s.vref * 2.2)), bm = (s.cls === 'jet' ? 42 : 27) * D2R; return { V, bm, R: V * V / (G0 * Math.tan(bm * .8)), faf: s.cls === 'prop' ? 3400 : s.cls === 'jet' ? 6500 : 9500 }; }
  private speed(v: number, dt: number) { const p = this.p, e = v - p.ias, top = p.hasAb() ? .88 : 1; this.a += ((p.ias - this.v0) / Math.max(dt, .001) - this.a) * Math.min(1, dt * 3); this.v0 = p.ias; if (Math.abs(e) < v * .2) this.I = clamp(this.I + e * dt * .02, -.25, .7); const t = clamp(.25 + e * .06 + this.I - this.a * .05, 0, top); p.thr += clamp(t - p.thr, -dt * .6, dt * .6); p.sb = e < -v * .16 && !p.wow && this.stage < 3; }
  private turn(h: number, bm: number) { const d = wrap(h - this.p.b.yaw - this.p.beta); return clamp(d * 1.7, -1, 1) * bm; }
  step(dt: number) {
    const p = this.p, b = p.b, s = p.s; if (this.mode === 'off') return; const V = Math.max(20, p.V), up = s.cls === 'jet' ? .22 : .1;
    if (this.mode === 'hold') { let A = this.alt; for (const k of [4, 10, 18]) A = Math.max(A, this.ht(b.px + b.vx * k, b.pz + b.vz * k) + 120); p.want = { g: clamp((A - b.py) / Math.max(120, V * 6) - (b.vy / V - 0) * .25, -.12, A > this.alt + 1 ? .5 : up), b: this.turn(this.hdg, (s.cls === 'jet' ? 45 : 25) * D2R) }; this.speed(this.spd, dt); return; }
    const e = this.end!, q = Pilot.rel(p, e), w = this.geo(), h = e.hdg * D2R, T3 = Math.tan(3 * D2R), H0 = w.faf * T3, fx = Math.sin(h), fz = -Math.cos(h); let g = 0, bk = 0, v = s.vref * 1.03;
    if (p.wow && this.stage < 4 && p.wowT > .05 && this.stage > 0) this.stage = 4;
    if (this.stage === 4) { p.want = null; p.thr = Math.max(0, p.thr - dt); p.stick.p = 0; p.stick.r = 0; p.stick.y = p.gs > 2 ? clamp(-q.l * .012 - q.d * 2 - p.r * 1.1, -.6, .6) : 0; p.brake = p.wowT > .8 ? .55 : 0; if (p.gs < .6) { p.park = true; this.mode = 'off'; p.stick.y = 0; const d = this.done; d?.(true); } return; }
    // height wanted on the way in: never below the hills, down the slope at the right distance
    let A = e.elev + s.cg[1] + H0; for (const k of [3, 9, 16, 26]) A = Math.max(A, this.ht(b.px + b.vx * k, b.pz + b.vz * k) + 170); const lev = (lim: number) => clamp((A - b.py) / Math.max(150, V * 7) - b.vy / V * .2, -lim, up * 1.3);
    if (this.stage === 0) { const S = w.faf + 1.7 * w.R, L = this.side * 2.15 * w.R, X = e.x - fx * S - fz * L, Z = e.z - fz * S + fx * L, dx = X - b.px, dz = Z - b.pz, D = Math.hypot(dx, dz); A = Math.max(A, e.elev + H0 + Math.max(0, D - 2.5 * w.R) * .062); if (A > b.py) A = Math.min(A, Math.max(b.py, e.elev + s.cg[1] + H0)); g = lev(s.cls === 'jet' ? .14 : .085); bk = this.turn(Math.atan2(dx, -dz), w.bm); v = D > 4 * w.R ? Math.max(s.vref * 1.7, Math.min(this.v0, s.vref * 2.6)) : s.vref * 1.55; if (D < w.R * .9 || (q.s > S - w.R * .15 && Math.abs(q.l) < 2.9 * w.R)) this.stage = 1; if (p.flapI && p.ias > s.vfe * .95) p.flapI = 0; }
    else if (this.stage === 1) { bk = this.turn(h - clamp(q.l / (1.5 * w.R), -1, 1) * 58 * D2R, w.bm); g = lev(.09); v = s.vref * 1.3; if (p.ias < s.vfe * .95) p.flapI = Math.max(p.flapI, Math.min(s.flaps.length - 1, 1 + (s.flaps.length >> 2))); if (Math.abs(q.l) < Math.max(90, V * 1.6) && Math.abs(q.d) < .35) this.stage = 2; if (q.s < w.faf * .3) { this.stage = 0; this.side = q.l < 0 ? -1 : 1; } }
    else { const vl = -b.vx * fz + b.vz * fx, wl = -clamp(q.l / 6.5, -V * .22, V * .22), ag = Math.max(0, p.agl), E = Pilot.path(q, e), fl = ag < s.vref * .16 + (s.cls === 'air' || s.cls === 'fast' ? 3 : 0) && q.s < 400; bk = clamp(Math.atan((wl - vl) * .5 / G0), -w.bm * .8, w.bm * .8) * (fl ? .5 : 1); if (fl) bk = clamp(bk, -.07, .07); if (this.stage === 2 && fl) this.stage = 3; if (this.stage === 3) g = -Math.max(.006, ag * .0032); else g = E < -22 ? 0 : -3 * D2R - clamp(E * .0042, -.045, .05); if (q.s < w.faf * .8 && p.ias < s.vfe) p.flapI = s.flaps.length - 1; if (this.stage === 3) { p.thr = Math.max(0, p.thr - dt * .3); p.want = { g, b: bk }; return; } if (q.s < -e.len * .5) { this.stage = 0; } }
    if (this.stage > 0 && q.s < w.faf * 1.15 && !p.gearDn && p.ias < s.vle * .98) p.gearDn = true; p.want = { g, b: bk }; this.speed(v, dt);
  }
}
/** what an examiner would write down about a landing */
export interface Score { grade: string; score: number; fpm: number; kt: number; ref: number; off: number; zone: number; g: number; bank: number; bounces: number; roll: number; field: string; name: string; on: boolean; hurt: boolean; x: number; z: number }
export class Judge {
  private s: Score | null = null; private t = 0; private air = 0; last: Score | null = null; /** a touch only counts after a real flight, not after being set down */ flown: () => boolean = () => true;
  constructor(private p: Plane, private ends: () => End[]) { p.onTouch = () => this.touch(); }
  reset() { this.s = null; this.t = 0; }
  private touch() {
    const p = this.p, T = p.touch!; if (!this.s && !this.flown()) return; if (this.s) { this.s.bounces++; this.s.fpm = Math.max(this.s.fpm, T.vs * FPM); this.air = 0; return; } let b = 1e9, e: End | null = null, r: Rel | null = null; for (const q of this.ends()) { const k = Pilot.rel(p, q); if (k.s > 400 || k.s < -q.len - 60 || Math.abs(k.l) > 400) continue; const c = Math.abs(k.l) + Math.abs(k.d) * 900; if (c < b) { b = c; e = q; r = k; } }
    this.s = { grade: '', score: 0, fpm: T.vs * FPM, kt: T.v * KT, ref: p.s.vref * KT, off: r ? r.l : 0, zone: r ? -r.s : 0, g: T.g, bank: T.b / D2R, bounces: 0, roll: 0, field: e?.field || '', name: e?.name || '', on: !!e && Math.abs(r!.l) < e.w / 2 + 3 && r!.s < 25, hurt: false, x: T.x, z: T.z }; this.end = e; this.t = this.air = 0;
  }
  end: End | null = null;
  /** returns the result once, when the plane has slowed down or gone around */
  step(dt: number): Score | null {
    const s = this.s, p = this.p; if (!s) return null; this.t += dt; if (p.touch) s.g = Math.max(s.g, p.touch.g); this.air = p.wow ? 0 : this.air + dt; if (p.wreck) { this.s = null; return null; } if (this.air > 7) { this.s = null; return null; } if (!(p.gs < 4 && p.wow) && this.t < 90) return null; this.s = null; const H = p.hurt; s.hurt = H.body + H.wl + H.wr + H.t + H.n + H.l + H.r > .05; s.roll = Math.hypot(p.b.px - s.x, p.b.pz - s.z);
    const big = p.s.cls === 'air' || p.s.cls === 'fast', aim = this.end?.aim ?? 300; let v = 100; v -= clamp((s.fpm - (big ? 180 : 150)) / 14, 0, 45); v -= clamp((Math.abs(s.off) - 2) * 1.6, 0, 22); v -= clamp((Math.abs(s.zone - aim) - 140) / 22, 0, 18); v -= clamp((Math.abs(s.kt - s.ref) - 7) * 1.1, 0, 14); v -= clamp((Math.abs(s.bank) - 2) * 2, 0, 12); v -= s.bounces * 8; if (s.hurt) v -= 30; if (!s.on) v = Math.min(v, 45); s.score = Math.round(clamp(v, 0, 100)); s.grade = v >= 94 ? 'S' : v >= 84 ? 'A' : v >= 70 ? 'B' : v >= 52 ? 'C' : 'D'; this.last = s; return s;
  }
}
/** the one thing the pilot has to know now, most urgent first */
export function warning(p: Plane, ground: number): string {
  if (p.wreck) return ''; const b = p.b, vs = b.vy, s = p.s; if (p.burning) return 'ENGINE FIRE'; if (!p.wow && vs < -12 && b.py - s.cg[1] - ground < -vs * 4.2 && !(p.gearDn && p.agl < 25)) return 'PULL UP'; if (p.stall > .55 && !p.wow && p.V > 15) return 'STALL'; if (p.ias > s.vmo * 1.02 || p.mach > s.mmo * 1.02) return 'OVERSPEED'; if (!s.fixed && p.gear > .05 && p.ias > s.vle * (p.gearDn ? 1.03 : 1.2)) return 'GEAR SPEED'; if (!s.fixed && !p.gearDn && p.agl < 130 && p.ias < s.vref * 1.35 && vs < -1) return 'GEAR'; if (p.fuel < s.fmax * .06) return p.fuel <= 0 ? 'NO FUEL' : 'FUEL LOW'; if (!p.wow && p.e.some((e) => e.dead)) return 'ENGINE OUT'; return '';
}
void sstep;
