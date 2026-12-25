import * as THREE from 'three';
import { LAMP, type Glow, type VehInst } from '../veh/model';
import { cam } from '../core/shared';
import type { End } from '../world/airfield';
import { Body, clamp, lerp, sstep } from './body';
import { Plane, type Law, type PlaneSpec } from './plane';
import { Judge, Pilot, type Score, warning } from './pilot';
import type { WorldGround } from './ground';
import type { Input } from './input';
import type { Ride } from './drive';
import { strike } from './clash';
/** An aeroplane the player can sit in: stick and lever in, moving surfaces, legs, wheels and lights out. */
const D = Math.PI / 180;
/** degrees of travel per unit of [flap, roll, pitch, yaw] for every moving surface; + is trailing edge down, or to the left on a fin */
const MOVE: Record<string, Record<string, number[]>> = {
  f16: { fll: [20, 21, 0, 0], flr: [20, -21, 0, 0], stabL: [0, 5.4, -25, 0], stabR: [0, -5.4, -25, 0], ru: [0, 0, 0, -30] }, f22: { fll: [25, 15, 0, 0], flr: [25, -15, 0, 0], all: [0, 25, 0, 0], alr: [0, -25, 0, 0], stabL: [0, 9, -30, 0], stabR: [0, -9, -30, 0], rul: [0, 0, 0, -30], rur: [0, 0, 0, -30] },
  f15e: { fll: [30, 0, 0, 0], flr: [30, 0, 0, 0], all: [0, 20, 0, 0], alr: [0, -20, 0, 0], stabL: [0, 7, -27, 0], stabR: [0, -7, -27, 0], rul: [0, 0, 0, -30], rur: [0, 0, 0, -30] }, su57: { fll: [28, 13, 0, 0], flr: [28, -13, 0, 0], all: [0, 25, 0, 0], alr: [0, -25, 0, 0], stabL: [0, 9, -28, 0], stabR: [0, -9, -28, 0] },
  rafale: { fll: [0, 24, -24, 0], flr: [0, -24, -24, 0], all: [0, 24, -24, 0], alr: [0, -24, -24, 0], ru: [0, 0, 0, -28], canL: [0, 0, 22, 0], canR: [0, 0, 22, 0] }, cessna: { fil: [34, 0, 0, 0], fir: [34, 0, 0, 0], all: [0, 18, 0, 0], alr: [0, -18, 0, 0], ell: [0, 0, -26, 0], elr: [0, 0, -26, 0], ru: [0, 0, 0, -17] },
  a320: { fil: [36, 0, 0, 0], fir: [36, 0, 0, 0], fol: [36, 0, 0, 0], for: [36, 0, 0, 0], all: [0, 22, 0, 0], alr: [0, -22, 0, 0], ell: [0, 0, -24, 0], elr: [0, 0, -24, 0], ru: [0, 0, 0, -24] }, sst: { fil: [22, 0, 0, 0], fir: [22, 0, 0, 0], all: [0, 22, 0, 0], alr: [0, -22, 0, 0], ell: [0, 0, -20, 0], elr: [0, 0, -20, 0], ru: [0, 0, 0, -25] } };
interface Hinge { n: string; m: THREE.Matrix4; P: THREE.Vector3; A: THREE.Vector3; O: THREE.Vector3; t: number[] }
interface Leg { i: number; id: string; P: THREE.Vector3; A: THREE.Vector3; d: number; U: THREE.Vector3; H: THREE.Vector3; b: number; parts: { k: string; n: string; m: THREE.Matrix4; O: THREE.Vector3 }[] }
export interface FlySet { law: Law; /** gear and flaps by themselves */ auto: boolean; sens: number; /** tanks never run dry */ inf?: boolean; /** nothing breaks */ inv?: boolean; /** rough air 0..1 */ gust?: number }
/** What the crew can set before a flight: fuel as a share of full tanks, engine rating, how hard the controls bite, how many g they allow, where the weight sits, wheel brakes. */
export interface PlaneTune { fuel?: number; pow?: number; gain?: number; g?: number; cg?: number; brk?: number }
export const PTUNE: { k: keyof PlaneTune; n: string; u: string; min: number; max: number; st: number; t: string }[] = [
  { k: 'fuel', n: '연료', u: '%', min: 10, max: 100, st: 5, t: '적게 실으면 가볍고 짧게 떠요.' }, { k: 'pow', n: '엔진 출력', u: '%', min: 70, max: 130, st: 1, t: '추력이 그대로 늘고 줄어요.' }, { k: 'gain', n: '조종 반응', u: '%', min: 50, max: 160, st: 5, t: '조종면이 얼마나 빠르고 크게 움직이는지 정해요.' },
  { k: 'g', n: '하중 제한', u: 'g', min: 2, max: 12, st: .5, t: '당길 때 허용하는 최대 하중이에요. 기체 한계를 크게 넘기면 날개가 상해요.' }, { k: 'cg', n: '무게 중심', u: 'cm', min: -30, max: 30, st: 1, t: '뒤로 옮기면 기수가 가볍고 예민해져요.' }, { k: 'brk', n: '바퀴 제동', u: '%', min: 50, max: 160, st: 5, t: '착륙 후 서는 거리가 달라져요.' }];
export const pstock = (s: PlaneSpec): Required<PlaneTune> => ({ fuel: Math.round(s.fuel / s.fmax * 20) * 5, pow: 100, gain: 100, g: s.g[1], cg: 0, brk: 100 });
/** the same aeroplane as the mechanics left it */
export function tuned(s: PlaneSpec, t?: PlaneTune): PlaneSpec {
  if (!t || !Object.keys(t).length) return s; const o = { ...pstock(s), ...t }, k = o.pow / 100, q = o.gain / 100, z = o.cg / 100; const f = Math.max(s.fmax * .05, s.fmax * o.fuel / 100), m = (s.m + f) / (s.m + s.fuel);
  return { ...s, fuel: t.fuel === undefined ? s.fuel : f, J: [s.J[0] * m, s.J[1] * m, s.J[2] * m], cg: [s.cg[0], s.cg[1], s.cg[2] + z], eng: s.eng.map((e) => ({ ...e, F: e.F * k, A: e.A ? e.A * k : e.A, P: e.P ? e.P * k : e.P })), gear: s.gear.map((g) => ({ ...g, brake: g.brake === undefined ? undefined : g.brake * o.brk / 100 })), kp: s.kp * q, kq: s.kq * q, kr: s.kr * Math.sqrt(q), roll: s.roll * Math.sqrt(q), act: s.act * Math.sqrt(q), g: [s.g[0], o.g] };
}
const V = (a: number[]) => new THREE.Vector3(a[0], a[1], a[2]);
export class PlaneRide implements Ride {
  kind = 'plane' as const; p: Plane; b: Body; com: [number, number, number]; dim: [number, number, number]; eye: [number, number, number]; id: string; name: string; sub: string; speed = 0; idle = false; wake = 0; pilot: Pilot; judge: Judge; set: FlySet = { law: 'easy', auto: true, sens: 1 }; /** power lever 0..1 */ lev = 0; lights = 1; say: (t: string, warn?: boolean) => void = () => {}; onScore: ((s: Score) => void) | null = null; onWreck: (() => void) | null = null; warn = ''; /** kilograms the fuel truck is asked to fill up to; 0 = no truck */ pump = 0; /** seconds in the air and metres flown since the wheels left the ground */ up = 0; way = 0; private st = [0, 0, 0]; private lim = 1; private p0 = new Float64Array(7); private hin: Hinge[] = []; private legs: Leg[] = []; private doors: Hinge[] = []; prop: { m: THREE.Matrix4; P: THREE.Vector3; O: THREE.Vector3; r: number; a: number } | null = null; private hand = 0; private t = 0; private dead = 0; private wt = 0; /** nozzles in body axes */ noz: number[][]; tips: number[][]; tail: number[]; /** loose gravel, runway… under each wheel */ near: End | null = null; brk = 0;
  constructor(public s: PlaneSpec, public v: VehInst, private ends: () => End[], ht: (x: number, z: number) => number) {
    const p = (this.p = new Plane(s).calibrate()), x: any = v.m.p.x || {}, lo = v.m.p.lo, hi = v.m.p.hi; this.b = p.b; this.com = s.cg; this.id = s.id; this.name = s.n; this.sub = s.sub; this.dim = [hi[0] - lo[0], hi[1] - Math.max(0, lo[1]), hi[2] - lo[2]]; this.eye = (x.eye || s.eye) as any; this.noz = x.noz || []; this.tips = x.tip || [[-this.dim[0] / 2, s.cg[1], 0], [this.dim[0] / 2, s.cg[1], 0]]; this.tail = x.tail || [0, s.cg[1], hi[2]]; this.pilot = new Pilot(p, ht); this.judge = new Judge(p, ends); this.judge.flown = () => this.up > 4 && this.way > 160;
    const has = (n: string) => v.m.names.has(n), hinge = (n: string, q: any, t: number[]): Hinge => { const o = v.origin(n); return { n, m: v.part(n), P: V(q.p), A: V(q.a).normalize(), O: V(o), t }; }; const T = MOVE[s.id] || {}; for (const n in T) if (has(n) && x.ctl?.[n]) this.hin.push(hinge(n, x.ctl[n], T[n])); for (const n in x.door || {}) if (has(n)) this.doors.push(hinge(n, x.door[n], []));
    if (x.leg) s.gear.forEach((_g, i) => { const id = s.gear[i].id, q = x.leg[id]; if (!q) return; this.legs.push({ i, id, P: V(q.p), A: V(q.a), d: q.d * D, U: V(q.u), H: V(q.h), b: q.b || 0, parts: ['u', 'd', 'w', 'v'].filter((k) => has(`g${id}${k}`)).map((k) => ({ k, n: `g${id}${k}`, m: v.part(`g${id}${k}`), O: V(v.origin(`g${id}${k}`)) })) }); });
    else if (x.wheel) s.gear.forEach((_g, i) => { const id = s.gear[i].id, q = x.wheel[id], n = `g${id}w`; if (q && has(n)) this.legs.push({ i, id, P: V(q), A: V([1, 0, 0]), d: 0, U: V([0, 1, 0]), H: V(q), b: 0, parts: [{ k: 'w', n, m: v.part(n), O: V(v.origin(n)) }] }); });
    if (x.prop && has('prop')) this.prop = { m: v.part('prop'), P: V(x.prop), O: V(v.origin('prop')), r: x.prop[3], a: 0 };
  }
  private tk = false;
  get still() { return this.idle && (this.p.wow || this.p.wreck) && this.b.speed < .06 && !(this.wake > 0); }
  put(x: number, y: number, z: number, yaw: number) { this.p.place(x, y, z, yaw); this.lev = 0; this.clean(); }
  /** stands there again as new, with the fuel that was left */ mend(x: number, y: number, z: number, yaw: number) { const f = this.p.fuel; this.p.place(x, y, z, yaw); this.p.fuel = Math.max(f, this.s.fmax * .02); this.lev = 0; this.clean(); this.p.gearDn = true; this.p.gear = 1; }
  /** anything that a mechanic would have to look at */ get hurt() { const p = this.p, H = p.hurt; return Math.max(H.wl, H.wr, H.t, H.n, H.l, H.r, H.body * .8, p.e.some((e) => e.dead) && p.fuel > 0 ? .5 : 0); }
  /** in flight, trimmed; v true airspeed */
  air(x: number, y: number, z: number, yaw: number, v?: number) { const s = this.s; this.p.place(x, y, z, yaw, v ?? (s.cls === 'prop' ? 52 : s.cls === 'jet' ? 215 : s.cls === 'fast' ? 210 : 150)); this.lev = this.p.thr; this.clean(); }
  private clean() { this.save(); this.st = [0, 0, 0]; this.pilot.off(); this.judge.reset(); this.dead = 0; this.up = this.way = 0; this.hand = 0; this.pump = 0; this.warn = ''; this.lim = 1; this.p.law = this.set.law; for (const l of this.legs) for (const q of l.parts) this.v.hide.delete(q.n); }
  private save() { const b = this.b, p = this.p0; p[0] = b.px; p[1] = b.py; p[2] = b.pz; p[3] = b.qx; p[4] = b.qy; p[5] = b.qz; p[6] = b.qw; }
  p1() { this.save(); }
  // ---------------------------------------------------------------- the player's hands
  control(dt: number, i: Input) {
    const c = i.fly(), p = this.p, s = this.s, S = this.set, st = this.st, easy = S.law === 'easy'; p.law = S.law; this.t += dt; if (this.hand > 0) this.hand -= dt;
    const f = (k: number, want: number) => { if (c.analog) { const w = Math.sign(want) * Math.abs(want) ** 1.3 * S.sens; st[k] += (clamp(w, -1, 1) - st[k]) * Math.min(1, dt / .04); } else { const r = Math.abs(want) < Math.abs(st[k]) || want * st[k] < 0 ? 5.5 : 2.6; st[k] += clamp(want * Math.min(1, S.sens) - st[k], -r * dt, r * dt); } if (Math.abs(st[k]) < .004 && !want) st[k] = 0; return st[k]; }; const P = f(0, c.pitch), R = f(1, c.roll), Y = f(2, c.yaw);
    if (c.set >= 0) this.lev += clamp(c.set - this.lev, -2.4 * dt, 2.4 * dt); else if (c.power) this.lev = clamp(this.lev + c.power * dt * .55, 0, 1);
    const A = this.pilot; if (A.mode !== 'off') { if (Math.abs(P) > .3 || Math.abs(R) > .3 || Math.abs(Y) > .5) { A.off(); this.say('AUTOPILOT OFF', true); this.lev = p.thr; } else if ((c.set >= 0 || c.power) && A.mode === 'land') { A.off(); this.say('AUTOLAND OFF', true); } }
    const bk = this.brk = Math.max(i.touch.brk, p.wow && i.keys.has('Space') ? 1 : 0); if (A.mode !== 'off') { p.stick.p = p.stick.r = p.stick.y = 0; p.brake = 0; p.park = false; A.step(dt); this.lev = p.thr; }
    else {
      let q = P; const over = Math.max(p.ias / s.vmo, p.mach / s.mmo); if (S.law !== 'real' && s.cls !== 'jet') { this.lim = clamp(this.lim + (1.002 - over) * dt * (over > 1 ? 9 : 2.5), 0, 1); if (over > 1.01) q = Math.max(q, clamp((over - 1.01) * 5, 0, .5)); } else this.lim = 1;
      /* beginners: at flying speed the nose comes up by itself and holds a gentle climb until the ground is well below */ if (easy && Math.abs(P) < .05) { if (p.wow && this.lev > .55 && p.gs > 8) this.tk = true; if (this.lev < .4 || p.agl > 70) this.tk = false; if (this.tk && p.ias > s.vr * 1.02) { const up = s.cls === 'prop' ? .12 : s.cls === 'jet' ? .2 : .18; q = clamp(((p.wow ? Math.min(.14, up) : up) - this.b.pitch) * 4.5 + .12, -.3, .7); } } else this.tk = false; p.stick.p = q; p.stick.r = R; p.stick.y = p.wow && p.gs < s.vr * .75 && Math.abs(Y) < .05 && easy ? R * .9 : Y; p.thr = this.lev * this.lim; const roll = easy && p.wow && this.lev < .03 && p.wowT > .7 && p.gs > .4; p.brake = Math.max(bk, roll ? (p.gs > 8 ? .5 : .3) : 0); p.park = p.wow && this.lev < .03 && p.gs < .5; if (S.auto) this.helper(dt);
    }
    this.wt += dt; if (this.wt > .2) { this.wt = 0; this.near = this.closest(); }
  }
  /** gear and flaps by themselves, unless the player has just moved them */
  private helper(_dt: number) {
    const p = this.p, s = this.s, b = this.b; if (this.hand > 0) return; if (!s.fixed && p.gearDn && !p.wow && p.agl > (s.cls === 'jet' ? 9 : 28) && b.vy > 2 && p.ias > s.vs * 1.15) { p.gearDn = false; this.say('GEAR UP'); } if (p.flapI && !p.wow && b.vy > 0 && p.agl > 90 && p.ias > s.vs * 1.5) { p.flapI--; this.hand = 1.5; }
    const e = this.near; if (e && !p.wow) { const r = Pilot.rel(p, e), on = r.s > -200 && r.s < 9000 && Math.abs(r.d) < .6 && Math.abs(r.l) < 700 + r.s * .3 && r.y < 900 && b.vy < 1; if (on && this.lev < .7) { if (!s.fixed && !p.gearDn && p.ias < s.vle * .95 && r.s < 6500) { p.gearDn = true; this.say('GEAR DOWN'); } const n = s.flaps.length - 1, w = p.ias < s.vref * 1.25 ? n : p.ias < s.vref * 1.6 ? Math.min(n, 1 + (n >> 1)) : p.flapI; if (w > p.flapI && p.ias < s.vfe * .95) { p.flapI++; this.hand = 1.2; } } }
  }
  private closest(): End | null { const p = this.p; let b = 1e12, r: End | null = null; for (const e of this.ends()) { const q = Pilot.rel(p, e), d = Math.hypot(q.s, q.l); if (q.s < -e.len * .6 || d > 40000) continue; const c = d * (1 + Math.abs(q.d) * 1.2) + Math.abs(q.l); if (c < b) { b = c; r = e; } } return r; }
  /** buttons */
  act(a: string): string | null {
    const p = this.p, s = this.s; this.hand = 45; switch (a) {
      case 'gear': if (s.fixed) return 'FIXED GEAR'; if (p.wow && p.gearDn) return 'GEAR LOCKED ON GROUND'; p.gearDn = !p.gearDn; return p.gearDn ? 'GEAR DOWN' : 'GEAR UP';
      case 'flap': case 'flapD': case 'flapU': { const n = s.flaps.length; if (n < 2) return 'NO FLAPS'; p.flapI = a === 'flap' ? (p.flapI + 1) % n : clamp(p.flapI + (a === 'flapD' ? 1 : -1), 0, n - 1); return `FLAPS ${this.flapName()}`; }
      case 'sbrk': if (!s.bd && !s.spoil) return 'NO SPEED BRAKE'; p.sb = !p.sb; return p.sb ? 'SPEED BRAKE OUT' : 'SPEED BRAKE IN'; case 'hook': if (!s.hook) return null; p.hookDn = !p.hookDn; return p.hookDn ? 'HOOK DOWN' : 'HOOK UP';
      case 'level': p.level = !p.level; return p.level ? 'AUTO LEVEL ON' : 'AUTO LEVEL OFF'; case 'lights': this.lights = this.lights ? 0 : 1; return this.lights ? 'NAV LIGHTS ON' : 'NAV LIGHTS OFF'; case 'ab': this.lev = this.lev > .95 ? .8 : 1; return null; case 'pbrk': p.park = !p.park; return null;
      case 'ap': { const A = this.pilot; if (A.mode !== 'off') { A.off(); this.lev = p.thr; return 'AUTOPILOT OFF'; } if (p.wow) return 'AUTOPILOT: AFTER TAKE-OFF'; A.hold(); return 'AUTOPILOT · ALT HDG SPD'; }
      case 'land': { const A = this.pilot; if (A.mode === 'land') { A.off(); this.lev = p.thr; return 'AUTOLAND OFF'; } if (p.wow) return 'AUTOLAND: AFTER TAKE-OFF'; const e = A.pick(this.ends()); if (!e) return 'NO RUNWAY IN REACH'; A.land(e); return `AUTOLAND · RWY ${e.name}`; } } return null;
  }
  flapName() { const p = this.p, n = this.s.flaps.length; return p.flapI === 0 ? 'UP' : p.flapI === n - 1 && n > 2 ? 'FULL' : n === 2 ? 'DOWN' : String(p.flapI); }
  // ---------------------------------------------------------------- physics
  step(h: number, W: WorldGround) { this.save(); const p = this.p; if (this.idle) { p.thr = 0; p.park = true; p.stick.p = p.stick.r = p.stick.y = 0; p.want = null; } p.step(h, W); if (p.agl < 640 && !this.still) strike(this, W); }
  /** once per picture: referee, warnings, wreck, fuel at the stand */
  private slow(dt: number) {
    const p = this.p; if (this.idle || !dt) return; if (p.wow) { if (p.wowT > 20 && !p.wreck) this.up = this.way = 0; } else if (!p.wreck) { this.up += dt; this.way += p.b.speed * dt; } const s = this.judge.step(dt); if (s) this.onScore?.(s); this.warn = warning(p, p.b.py - this.com[1] - p.agl); if (this.pump) { if (!p.wow || p.gs > 1 || p.wreck) this.pump = 0; else if (p.fuel >= this.pump - Math.max(.4, this.s.fmax * .0008)) { p.fuel = this.pump; this.pump = 0; this.say('REFUELED'); } else p.fuel = Math.min(this.pump, p.fuel + Math.max(this.s.fmax * .035, 6) * dt); } const gone = p.wreck || p.float > .3; this.dead = gone ? this.dead + dt : 0; if (this.dead > 2.6 && this.dead - dt <= 2.6) this.onWreck?.();
  }
  // ---------------------------------------------------------------- picture
  sync(a: number, dt: number) {
    const b = this.b, p0 = this.p0, v = this.v, q = v.q, p = this.p, s = this.s; q.set(p0[3], p0[4], p0[5], p0[6]); Q.set(b.qx, b.qy, b.qz, b.qw); q.slerp(Q, a); O.set(-this.com[0], -this.com[1], -this.com[2]).applyQuaternion(q); v.x = p0[0] + (b.px - p0[0]) * a + O.x; v.y = p0[1] + (b.py - p0[1]) * a + O.y; v.z = p0[2] + (b.pz - p0[2]) * a + O.z; this.speed = p.V; this.slow(dt); const c = p.c;
    for (const h of this.hin) { const t = h.t; put(h, (t[0] * c.f + t[1] * c.a + t[2] * c.e + t[3] * c.r) * D); }
    // doors first, then the legs swing, then the doors close behind them
    const g = p.gear, open = sstep(0, .3, g), fold = 1 - sstep(.22, .97, g), hid = g < .015; for (const d of this.doors) put(d, 92 * D * open); let gnd = 0;
    for (const L of this.legs) { const w = p.w[L.i], cU = L.d ? L.U.y : 1, ext = s.fixed || g > .9 ? w.c / Math.max(.4, cU) : -s.gear[L.i].dn * .2, brok = w.broken; gnd += w.on ? 0 : 1; R1.makeRotationAxis(L.A, L.d * fold); for (const k of L.parts) { if (hid || (brok && k.k !== 'u')) { v.hide.add(k.n); continue; } v.hide.delete(k.n); const m = k.m; if (k.k === 'u') { m.copy(R1); T1.copy(k.O).sub(L.P).applyMatrix4(R1).add(L.P); m.setPosition(T1); continue; } const spin = k.k === 'd' ? 0 : -w.ang, st = L.d ? w.steer : w.steer, off = k.k === 'v' ? L.b : k.k === 'w' && L.b ? -L.b : 0; R2.makeRotationAxis(L.U, -st * (1 - fold)); m.copy(R1).multiply(R2); T1.copy(L.H).sub(L.P).addScaledVector(L.U, ext).applyMatrix4(R1).add(L.P); T2.set(0, 0, off).applyMatrix4(R2).applyMatrix4(R1); T1.add(T2); if (spin) m.multiply(R2.makeRotationX(spin)); T2.copy(k.O).sub(L.H); T2.z -= off; T2.applyMatrix4(E1.copy(m)); m.setPosition(T1.add(T2)); } } v.gnd = p.gearDn ? gnd / Math.max(1, this.legs.length) : 1;
    if (this.prop) { const q = this.prop, r = p.e[0].rpm; q.a = (q.a + r * .10472 * dt) % 6.2832; q.m.makeRotationZ(-q.a); T1.copy(q.O).sub(q.P).applyMatrix4(q.m).add(q.P); q.m.setPosition(T1); if (r > 780) v.hide.add('prop'); else v.hide.delete('prop'); }
    const L = v.lamp, on = this.lights ? 1 : 0; L[LAMP.head] = on && p.gear > .9 ? 2 : 0; L[LAMP.nav] = L[LAMP.navr] = L[LAMP.navg] = on * 2; L[LAMP.tail] = on; L[LAMP.strobe] = on && this.flash() ? 3 : 0; L[LAMP.beacon] = !this.idle && this.t % 1.1 < .12 ? 3 : 0;
  }
  private flash() { const t = this.t % 1.35; return t < .05 || (t > .16 && t < .21); }
  /** position lights, strobes and the beacon as points: seen from miles away at night */
  glow(G: Glow) {
    const v = this.v; if (!v.visible || !this.lights || v.near > 9000) return; const at = (p: number[], r: number, g: number, b: number, s: number) => { v.toWorld(p, T1); G.add(T1.x - cam.x, T1.y - cam.y, T1.z - cam.z, r, g, b, s); }; const k = clamp(this.dim[0] / 30, .45, 1); if (v.inside) return; at(this.tips[0], 1, .05, .03, .5 * k); at(this.tips[1], .04, 1, .25, .5 * k); at(this.tail, 1, .95, .85, .38 * k); if (this.flash()) { at(this.tips[0], 5, 5, 5.4, 1.5 * k); at(this.tips[1], 5, 5, 5.4, 1.5 * k); } if (!this.idle && this.t % 1.1 < .1) at([0, this.dim[1] * .52, 0], 4, .2, .1, .9 * k); if (this.p.gear > .9 && this.legs.length) { const n = this.legs.find((l) => l.id === 'n'); if (n) at([n.H.x, n.H.y + .7, n.H.z - .15], 2.4, 2.3, 2.1, .55 * k); }
  }
  exit(): [number, number] { const R = this.b.R, d = this.dim[0] * .18 + 2; return [this.b.px - R[0] * d, this.b.pz - R[6] * d]; }
}
const Q = new THREE.Quaternion(), O = new THREE.Vector3(), T1 = new THREE.Vector3(), T2 = new THREE.Vector3(), R1 = new THREE.Matrix4(), R2 = new THREE.Matrix4(), E1 = new THREE.Matrix4();
/** turn a part about its hinge */
function put(h: Hinge, a: number) { h.m.makeRotationAxis(h.A, a); T1.copy(h.O).sub(h.P).applyMatrix4(h.m).add(h.P); h.m.setPosition(T1); }
void lerp;
