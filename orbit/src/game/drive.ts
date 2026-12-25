import * as THREE from 'three';
import { LAMP, type VehInst } from '../veh/model';
import { U } from '../core/shared';
import { Body, type Ground, S, clamp, lerp, sstep } from './body';
import { Car, CarSpec, Tune } from './car';
import { WHEELS } from './cars';
import { Hands } from './hands';
import { Swim, WADE } from './swim';
import { SEATS } from '../veh/pit/seats';
import type { WorldGround } from './ground';
import type { Input } from './input';
/** Anything the player can board. Physics runs at a fixed 240 steps a second; pictures are blended between two steps. */
export interface Ride { kind: 'car' | 'plane' | 'heli' | 'boat'; id: string; name: string; sub: string; v: VehInst; b: Body; /** centre of mass in the model's frame */ com: [number, number, number]; /** width, height, length */ dim: [number, number, number]; eye: [number, number, number]; speed: number; idle: boolean; /** seconds a parked machine stays awake after it was touched */ wake?: number; control(dt: number, i: Input): void; step(h: number, W: WorldGround): void; sync(a: number, dt: number): void; put(x: number, y: number, z: number, yaw: number): void; exit(): [number, number] }
export interface DriveSet { abs: boolean; tcs: boolean; esc: boolean; /** nothing said: as the maker built it */ lsd?: boolean; /** steering that knows the speed and catches a slide */ assist: boolean; manual: boolean; drift: boolean; sens: number }
const slew = (a: number, b: number, up: number, dn: number, dt: number) => a + (b > a ? Math.min(b - a, up * dt) : Math.max(b - a, -dn * dt));
const gq: Ground = { y: 0, nx: 0, ny: 1, nz: 0, s: 0, w: 0 };
export interface Hit { v: number; x: number; y: number; z: number; soft: number }
/** turns of the steering wheel per turn of the front wheels */
export const RATIO: Record<string, number> = { ghost: 16.5, gls: 16, turbo: 14.1, rover: 16.4, monster: 12.5, ray: 15.5, kei: 18, kiri: 13.1, coupe: 13.4, goblin: 12, ranger: 18, formula: 8.2, formula2: 9 };
export class CarRide implements Ride {
  kind = 'car' as const; car: Car; b: Body; com: [number, number, number]; dim: [number, number, number]; eye: [number, number, number]; id: string; name: string; sub: string; speed = 0; idle = false; wake = 0; private p0 = new Float64Array(7); private wl: number[][]; hits: Hit[] = []; /** 0 off, 1 low beam (how every car starts), 2 high beam */ lights = 1; get beam() { return this.idle ? 0 : this.lights; } /** indicators: -1 left, 1 right, 2 hazard, 0 they follow the wheel in slow corners */ sig = 0; private ta = 0; private tt = 0; horn = false; hold = true; private hands = new Hands(); /** how far the steering wheel in the cabin is turned, rad; hands manage about two turns a second */ rim = 0; private pt = 0; private pb = 0; dry = [0, 0, 0, 0]; /** what the car does in water */ swim: Swim; dmg = 0; /** pedals and wheel as the driver holds them, for the gauges */ raw = { thr: 0, brk: 0, steer: 0, hb: 0 }; set: DriveSet = { abs: true, tcs: true, esc: true, assist: true, manual: false, drift: false, sens: 1 }; blink = 0; chassis = 1;
  constructor(public spec: CarSpec, public v: VehInst, tune?: Tune) {
    const w: number[][] = v.m.p.x?.wheels?.length === 4 ? v.m.p.x.wheels : WHEELS[spec.pack]; this.wl = w; this.car = new Car(spec, w, tune); this.b = this.car.b; this.swim = new Swim(spec.dim, this.car.comY, this.car.comZ, this.b.m, WADE[spec.pack] ?? .5); this.com = [0, this.car.comY, this.car.comZ]; this.dim = spec.dim; this.id = spec.id; this.name = spec.n; this.sub = spec.sub; const s = v.m.names.has('steer') ? v.origin('steer') : [-.36, spec.dim[1] * .62, -.35]; this.eye = SEATS[spec.pack]?.eye ?? [s[0], s[1] + .33, s[2] + .52];
  }
  put(x: number, y: number, z: number, yaw: number) { this.car.place(x, y, z, yaw); this.save(); this.hold = true; this.hands.reset(); this.rim = this.pt = this.pb = 0; this.car.gear = 1; this.car.we = 90; this.swim.reset(); this.crank = 0; }
  /** forget the last step: the next picture shows the state as it is */ p1() { this.save(); }
  private save() { const b = this.b, p = this.p0; p[0] = b.px; p[1] = b.py; p[2] = b.pz; p[3] = b.qx; p[4] = b.qy; p[5] = b.qz; p[6] = b.qw; }
  /** has the maker fitted a limited-slip differential to a driven axle? */ get lsd0() { const s = this.spec; return Math.max(s.drv === 1 ? 0 : s.lock[0], s.drv === 0 ? 0 : s.lock[1]) > .02; }
  aids() { const a = this.car.as, s = this.set; a.abs = s.abs ? 1 : 0; a.drift = s.drift; a.tc = s.tcs ? 1 : 0; a.esc = s.esc && !s.drift ? 1 : 0; a.steer = s.assist ? .86 : 0; a.lsd = s.lsd ?? this.lsd0; a.auto = !s.manual; }
  control(dt: number, i: Input) {
    this.horn = i.keys.has('KeyH') || i.touch.horn > 0; const c = i.car(), r = this.raw, k = this.car, v = this.b.fwd, V = Math.abs(v), sim = !this.set.assist; r.thr = c.thr; r.brk = c.brk; r.hb = c.hb;
    // a foot takes a fifth of a second to floor a pedal
    this.pt = slew(this.pt, c.thr, 5.5, 10, dt); this.pb = slew(this.pb, c.brk, 7, 12, dt); k.thr = this.pt; k.brk = this.pb; k.hb = c.hb; k.clutchIn = c.clutch;
    // stopped with both feet off: the car holds itself, on slopes too
    const any = c.thr > .04 || c.brk > .04 || c.hb > .5; if (any || V > 3 || !k.grounded) this.hold = false; else if (V < .3) this.hold = true; k.hold = this.hold ? .6 : 0;
    // a key turns the wheel at a hand's pace, slower at speed; a thumb is filtered for tremor and never jumps
    { const R = this.b.R; k.st = r.steer = this.hands.step(dt, c.steer, c.analog, v, -(R[1] * this.b.wx + R[4] * this.b.wy + R[7] * this.b.wz), this.b, { sens: this.set.sens, sim }); }
  }
  step(h: number, W: WorldGround) {
    this.save(); const k = this.car, b = this.b; if (this.idle) { if (k.still && b.speed < .05 && !(this.wake > 0)) { b.vx = b.vy = b.vz = b.wx = b.wy = b.wz = 0; return; } k.thr = k.brk = 0; k.hold = .6; }
    // the ground is above the roof line of the sills: whatever put it there, the car belongs on top of it
    if (++this.tick % 24 === 0) { W.ground(b.px, b.pz, b.py - .3, gq, true); const d = gq.y - (b.py - k.comY); if (d > .8) { b.py += d + .05; b.vy = Math.max(0, b.vy); for (const q of k.w) q.hb = 0; this.save(); this.dug++; } }
    k.step(h, W); const [w, H, L] = this.dim, cy = this.car.comY, cz = this.car.comZ; W.collide(b, w / 2 - .03, -L / 2 - cz + .06, L / 2 - cz - .06, -cy + .3, H - cy, h, (v, x, y, z, soft) => { this.hits.push({ v, x, y, z, soft }); });
    const s = this.swim; s.step(h, b, this.sea); if (s.dead && s.under < .05 && !this.idle && k.thr > .5) { /* out of the water a foot on the pedal cranks it until it catches */ if ((this.crank += h) > 1.3) this.start(); } else this.crank = 0; k.on = !s.dead;
  }
  /** seconds the starter has been turning */ crank = 0; start() { this.swim.dead = false; this.crank = 0; this.car.we = 90; }
  sea = -1e9; private tick = 0; /** times the car had to be lifted out of the ground */ dug = 0;
  sync(a: number, dt: number) {
    const b = this.b, p = this.p0, v = this.v, q = v.q; q.set(p[3], p[4], p[5], p[6]); Q.set(b.qx, b.qy, b.qz, b.qw); q.slerp(Q, a); O.set(-this.com[0], -this.com[1], -this.com[2]).applyQuaternion(q); v.x = p[0] + (b.px - p[0]) * a + O.x; v.y = p[1] + (b.py - p[1]) * a + O.y; v.z = p[2] + (b.pz - p[2]) * a + O.z; this.speed = b.fwd; const k = this.car;
    for (let i = 0; i < 4; i++) { const w = k.w[i], s = w.s; v.setWheel(i, s.x, s.y + w.c + this.com[1], s.z + this.com[2], w.steer, s.camber * (i % 2 ? 1 : 1) + w.lean * 0, w.ang); } { let g = 0; for (const w of k.w) g += Math.hypot(w.px - b.px - w.cx, w.py - b.py - w.cy, w.pz - b.pz - w.cz) / w.s.R - 1; v.gnd = clamp(g / 4 - .04, 0, 1); } { const t = k.delta * (RATIO[this.spec.pack] || 14.5); this.rim += clamp(t - this.rim, -13 * dt, 13 * dt); v.setSteer(this.rim); } this.blink += dt;
    const L = v.lamp, on = this.beam; L[LAMP.head] = on; L[LAMP.drl] = this.idle ? 0 : 1; const br = !this.idle && (k.gear < 0 ? this.raw.thr > .05 : this.raw.brk > .05); L[LAMP.brake] = br ? 3 : 0; L[LAMP.tail] = br && v.m.p.x?.bt ? 3 : on ? 1 : 0; L[LAMP.rev] = !this.idle && k.gear < 0 ? 2 : 0;
    // the indicators come on by themselves when the wheel is turned far in a slow corner, and go out a moment after it is straight again
    const V = Math.abs(b.fwd), st = this.raw.steer; if (V > .5 && V < 12.5 && Math.abs(st) > .5 && !this.set.drift) { this.tt += dt; if (this.tt > .3) this.ta = 1.1 * Math.sign(st); } else { this.tt = 0; if (Math.abs(st) < .2 || V > 15) this.ta = Math.abs(this.ta) > dt ? this.ta - Math.sign(this.ta) * dt : 0; }
    const w_ = this.sig || Math.sign(this.ta), all = this.sig === 2 || !this.idle && b.R[4] < .3, lit = this.blink % .72 < .4; L[LAMP.left] = !this.idle && lit && (all || w_ === -1) ? 3 : 0; L[LAMP.right] = !this.idle && lit && (all || w_ === 1) ? 3 : 0;
  }
  /** where the driver steps out */
  exit(): [number, number] { const R = this.b.R, s = this.eye[0] > .1 ? 1 : -1, d = this.dim[0] / 2 + .55; return [this.b.px + R[0] * d * s, this.b.pz + R[6] * d * s]; }
  get surface() { return this.car.w[2].on ? this.car.w[2].surf : S.asphalt; }
}
const Q = new THREE.Quaternion(), O = new THREE.Vector3();
