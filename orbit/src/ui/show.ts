import type { Game } from '../game/game';
import { H } from '../game/game';
import { CarRide } from '../game/drive';
import { PlaneRide, tuned, type PlaneTune } from '../game/fly';
import { clamp, type Ground, type World } from '../game/body';
import { CAR } from '../game/cars';
import { PLANE } from '../game/planes';
import { MACH, isPlane } from '../game/machines';
import { LAMP } from '../veh/model';
import type { Tune } from '../game/car';
import { D, S, type RoadShow } from '../game/store';
import { h } from './dom';
import { cam } from '../core/shared';
import { laneAt } from '../world/lane';
import { Deck } from '../world/deck';
import { STAGES, Stage, type StageId } from '../world/stage';
/** a place on a real road where the car stands while the first screen shows */
export interface Stand { x: number; z: number; yaw: number; y?: number; hour: number }
type Scene = 'deck' | 'road';
interface Move { to: Scene; spot: Stand | null; /** 0 leaving, 1 inside the cloud, 2 arriving */ k: 0 | 1 | 2; t: number; a: [number, number, number]; quick: number; frames: number; lit: boolean; hit: boolean; n0: number; ready: boolean }
const ez = (u: number, p: number) => 1 - Math.pow(1 - clamp(u, 0, 1), p), sm = (a: number, b: number, v: number) => { const t = clamp((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
/** the deck with the world set aside: only sky and clouds around it */
const ALOFT = { sky: true, y: 0 };
/** The machine on show: aeroplanes on a deck above the clouds, cars on the stage the player picked or on a real road. It stands on its real springs or legs, so ride height, camber, fuel and weight changes are seen at once; an aeroplane greets with a full check of its surfaces. */
export class Show {
  deck: Deck; stage: Stage; ride: CarRide | PlaneRide | null = null; yaw = 2.5; pitch = .13; private vy = 0; zoom = 1; auto = true; ox = 0; oy = 0; private seq = 0; busy = false; private acc = 0; private W: World; private dr: number[] | null = null; on = false; private Y = 0; steer = 0; private t = 0; at = [2600, 3350, 9200]; private hour = -1; cut = true; private age = 0; private size = 5; scene: Scene = 'deck'; /** what the road scene is just now */ kind: Exclude<RoadShow, 'same'> | 'deck' = 'deck'; /** opened over a running game: the world waits as it is */ private live = false; private mv: Move | null = null; private stand: Stand | null = null; private base = 0; private sw = 0; /** the cloud the camera falls or climbs through */ veil = h('div.vap', { 'aria-hidden': 'true' }, h('i'), h('i'), h('i'), h('i')) as HTMLElement; private va = 0; onRush: (d: number) => void = () => {}; onLand: () => void = () => {}; private drop = 0;
  constructor(private G: Game) {
    this.deck = new Deck(G.e, G.V); this.stage = new Stage(G.e, G.V); const s = this; this.W = { rho: 1, wind: [0, 0, 0], wet: 0, temp: 22, ground(_x, z, _y, o: Ground) { const run = s.stage.def?.run; o.y = s.Y; if (run) { const q = z - s.stage.run; /* the road is not a sheet of glass */ o.y += .0035 * Math.sin(q * .83) + .0022 * Math.sin(q * 1.9 + _x * 2.1) + .0045 * Math.sin(q * .21 + 1); } o.nx = 0; o.ny = 1; o.nz = 0; o.s = 0; o.w = 0; return o; } };
    const el = G.e.canvas; el.addEventListener('pointerdown', (e) => { if (this.on) { this.dr = [e.clientX, e.clientY]; this.vy = 0; } }); addEventListener('pointermove', (e) => { if (!this.on || !this.dr) return; const k = 5 / Math.max(360, Math.min(innerWidth, 900)); this.vy = -(e.clientX - this.dr[0]) * k; this.yaw += this.vy; this.pitch = clamp(this.pitch + (e.clientY - this.dr[1]) * k * .6, -.02, 1.1); this.dr = [e.clientX, e.clientY]; this.t = 0; }); addEventListener('pointerup', () => { this.dr = null; }); el.addEventListener('wheel', (e) => { if (this.on) this.zoom = clamp(this.zoom * (1 + e.deltaY * .001), .62, 1.7); }, { passive: true });
  }
  /** the hour of the running game behind the show */ get clock() { return this.on && this.hour >= 0 ? this.hour : this.G.e.time; }
  /** the stage a car would stand on now */
  private pickKind(spot: Stand | null): Exclude<RoadShow, 'same'> { return S.road !== 'real' && S.road !== 'same' ? S.road : spot ? 'real' : 'hex'; }
  /** the player may want no change at all: then cars stand on the deck in the sky like the aeroplanes */
  private where(to: Scene): Scene { return S.road === 'same' ? 'deck' : to; }
  private fits(id: string, to: Scene) { return to === 'deck' ? isPlane(id) || S.road === 'same' : !isPlane(id); }
  /** the deck in the sky, or a road, and the way between them */
  go(to: Scene, spot: Stand | null = null) {
    if (!this.on) return; to = this.where(to); if (to === 'deck') spot = null; const want = to === 'deck' ? 'deck' : this.pickKind(spot), m = this.mv; if (m ? m.to === to && (m.k === 0 || this.kind === want) : this.scene === to && this.kind === want) return; if (m && m.k === 1) { m.to = to; m.spot = spot; m.frames = 0; m.ready = false; this.enter(to, spot); this.hold(m); return; }
    const slow = this.G.dtA > .045 || matchMedia('(prefers-reduced-motion:reduce)').matches; this.mv = { to, spot, k: 0, t: 0, a: [cam.x, cam.y, cam.z], quick: slow ? .5 : 1, frames: 0, lit: false, hit: false, n0: performance.now(), ready: false }; if (to === 'road') { const k = this.pickKind(spot); if (k !== 'real') void this.stage.prep(k); } this.onRush(to === 'road' ? -1 : 1);
  }
  /** already there, without the way */
  setAt(to: Scene, spot: Stand | null = null) { if (!this.on) return; to = this.where(to); if (to === 'deck') spot = null; this.endMove(); this.enter(to, spot); if (this.kind !== 'deck' && this.kind !== 'real') { void this.stage.prep(this.kind); this.yaw = this.base; } else if (this.stand) this.yaw = this.base; this.cut = true; const r = this.ride; if (r && this.fits(r.id, to)) this.seat(r, 0); }
  /** another stage was picked meanwhile; a real road first has to be fetched, that takes the way through the cloud */ restage(spot: Stand | null) { const k = S.road === 'same' ? 'deck' : this.pickKind(spot); if (k === this.kind) return; if (k === 'real' || (k === 'deck' && this.kind === 'real')) this.go('road', spot); else { this.setAt('road', spot); this.stage.strike(0); } }
  private endMove() { this.mv = null; this.put1(0); const e = this.G.e; e.terrain.instant = e.city.instant = false; }
  private put1(a: number) { if (Math.abs(a - this.va) < .004 && a !== 0 && a !== 1) return; this.va = a; this.veil.style.opacity = a.toFixed(3); this.veil.classList.toggle('on', a > 0); }
  /** the ground the machine stands on just now */
  private get w(): World { return this.kind === 'real' ? this.G.W : this.W; }
  private get spot(): [number, number, number, number] { const s = this.stand, d = this.stage.def; return s ? [s.x, this.G.ground(s.x, s.z, s.y === undefined ? undefined : s.y + .6), s.z, s.yaw] : d ? [d.at[0], d.at[1], d.at[2], 0] : [this.at[0], this.at[1], this.at[2], 0]; }
  private ring(r: CarRide | PlaneRide, x: number, y: number, z: number) { if (this.scene === 'deck') this.deck.place(x, y, z, Math.max(4.4, Math.hypot(r.dim[0], r.dim[2]) * .5 + 1.9)); if (r.kind === 'car') { this.stage.size(r.dim[0], r.dim[2], r.dim[1]); const W = r.v.m.p.x?.wheels as number[][] | undefined; for (let i = 0; i < 4; i++) { const w = W?.[i], s = r.car.w[i]?.s; this.stage.wheels[i].set(w ? w[0] : s?.x || 0, w ? w[2] : s?.z || 0, 0, 0); } } }
  private seat(r: CarRide | PlaneRide, up: number) { const [x, y, z, a] = this.spot; this.Y = y; r.put(x, y + up, z, a); r.idle = true; this.drop = up; if (r.kind === 'plane') { r.p.park = true; for (let i = 0; i < 120; i++) r.p.step(H, this.w); } else { r.lights = 0; if (!up) for (let i = 0; i < 60; i++) r.car.step(H, this.w); } r.p1(); r.sync(1, .01); this.ring(r, x, y, z); }
  /** everything is moved to the other place at once */
  private enter(to: Scene, spot: Stand | null) {
    const e = this.G.e; this.scene = to; this.kind = to === 'deck' ? 'deck' : this.pickKind(spot); const st = this.kind !== 'deck' && this.kind !== 'real' ? this.kind as StageId : null; this.stand = this.kind === 'real' ? spot : null; this.deck.on = to === 'deck'; this.stage.show(st); if (!st) e.stage = this.live && to === 'deck' ? ALOFT : null; ALOFT.y = this.at[1];
    const d = this.stage.def; this.base = this.stand ? Math.PI - this.stand.yaw : d ? d.yaw : 0; this.yaw = this.stand ? this.base + .34 : d ? this.base + d.sway * .5 : 2.5; this.pitch = d ? d.pitch : .13; this.vy = 0; this.sw = 0; this.t = 0; e.time = this.stand ? this.stand.hour : d ? d.hour : 16.35; e.clouds.fresh = true;
  }
  /** inside the cloud the land is fetched, if there is any */
  private hold(m: Move) { const e = this.G.e; e.terrain.instant = e.city.instant = this.kind === 'real' || (this.kind === 'deck' && !this.live); m.n0 = performance.now(); m.frames = 0; m.ready = false; const k = this.kind; if (k === 'deck' || k === 'real') m.ready = true; else void this.stage.prep(k).then(() => { m.ready = true; }); }
  open(live = false, to: Scene = 'deck', spot: Stand | null = null) { if (this.on) return; to = this.where(to); if (to === 'deck') spot = null; this.on = true; this.live = live; this.hour = this.G.e.time; this.G.director = (dt) => this.frame(dt); this.G.rig.cut(); this.enter(to, spot); if (this.kind !== 'deck' && this.kind !== 'real') void this.stage.prep(this.kind); this.cut = true; if (this.ride) { this.ride.v.visible = true; if (this.fits(this.ride.id, to)) this.seat(this.ride, 0); } }
  close() { if (!this.on) return; this.endMove(); this.on = false; this.deck.on = false; this.stage.show(null); this.G.e.stage = null; this.G.reel = null; this.G.director = null; if (this.ride) this.ride.v.visible = false; this.G.rig.cut(); if (this.hour >= 0) this.G.e.time = this.hour; }
  /** the other places are got ready while the eye rests on this one */
  async warm(id: string) { const k = this.pickKind(null); await this.stage.warm(S.road === 'real' || S.road === 'same' ? null : k as StageId); await this.G.V.model(MACH[id].pack); }
  /** paint [body, second, leather, leather 2, rims, calipers, finish] */
  static dress(r: CarRide | PlaneRide, id = r.id) { const p = D.paint[id]; for (let i = 0; i < 6; i++) r.v.col[i] = p?.[i] ?? -1; r.v.finish = p?.[6] ?? 1; }
  async put(id: string) {
    if (this.ride?.id === id) return; const n = ++this.seq; this.busy = true; try {
      const m = MACH[id], v = await this.G.V.spawn(m.pack); v.visible = false; while (this.mv && this.mv.k === 0 && n === this.seq) await new Promise((q) => setTimeout(q, 16)); if (n !== this.seq) { this.G.V.free(v); return; } if (this.ride) this.G.V.free(this.ride.v); const [x, y, z, yw] = this.spot; this.Y = y; let r: CarRide | PlaneRide; if (m.kind === 'plane') { const p = new PlaneRide(tuned(PLANE[id], D.ptune[id]), v, () => [], () => -1e5); p.put(x, y, z, yw); p.p.park = true; p.p.law = 'std'; r = p; this.size = Math.hypot(p.dim[0], p.dim[2]) / 2; for (let i = 0; i < 200; i++) p.p.step(H, this.w); } else { const s = CAR[id], c = new CarRide(s, v, D.tune[id]); const up = this.scene === 'road' && !this.mv && !this.stage.def?.run ? .16 : 0; c.put(x, y + up, z, yw); c.lights = 0; r = c; this.size = 0; if (!up) for (let i = 0; i < 90; i++) c.car.step(H, this.w); }
      r.idle = true; v.hero = true; Show.dress(r); this.ride = r; v.visible = this.on; this.ring(r, x, y, z); if (this.scene === 'road' && !this.mv) this.stage.strike(.35); this.acc = 0; this.age = 0; this.zoom = 1; this.cut = true;
    } finally { if (n === this.seq) this.busy = false; }
  }
  /** new settings on the machine that is standing there */
  tune(t: Tune) { if (this.ride?.kind === 'car') this.ride.car.apply(t); }
  /** an aeroplane is rebuilt around the same model, so its weight really changes on the legs */
  ptune(id: string, t: PlaneTune | undefined) { const o = this.ride; if (!o || o.kind !== 'plane' || o.id !== id) return; const [x, y, z] = this.at, p = new PlaneRide(tuned(PLANE[id], t), o.v, () => [], () => -1e5); p.put(x, y, z, 0); p.p.park = true; p.p.law = 'std'; p.idle = true; for (let i = 0; i < 40; i++) p.p.step(H, this.W); this.ride = p; }
  frame(dt: number) {
    if (this.G.blind && this.mv) return; const r = this.ride, [x, y, z] = this.spot, m = this.mv, sd = this.stage.def; this.t += dt; this.age += dt; if (!this.dr) { this.vy *= Math.exp(-dt * 3); if (this.scene === 'road') { this.sw += dt; const w = sd ? sd.sway : .4, g = this.base + Math.sin(this.sw * .26 + .5) * w; this.yaw += this.vy * .6 + (this.t > 1.2 ? (g - this.yaw) * (1 - Math.exp(-dt * .9)) : 0); if (sd && this.t > 1.2) this.pitch += (sd.pitch - this.pitch) * (1 - Math.exp(-dt * .5)); } else this.yaw += this.vy * .6 + (this.auto && this.t > 1.2 ? dt * (this.size ? .085 : .11) : 0); }
    const held = !!m && (m.k === 1 || (m.k === 2 && this.drop > 0 && m.t < this.fall(m))); if (r && !held) { this.acc = Math.min(this.acc + dt, .05); const b = r.b; if (r.kind === 'car') { while (this.acc > H) { this.acc -= H; r.car.hold = 1; r.car.thr = 0; r.car.st += (this.steer - r.car.st) * .02; r.car.step(H, this.w); } if (sd?.run) for (const w of r.car.w) w.ang += sd.run / w.s.R * Math.min(dt, .1); } else { // surfaces: pitch, roll, yaw, flaps, brake, one after another
        const p = r.p, a = this.age - .7, w = (t0: number, d: number) => (a > t0 && a < t0 + d ? Math.sin((a - t0) / d * 6.2832) : 0); p.stick.p = w(0, 1.5); p.stick.r = w(1.3, 1.5); p.stick.y = w(2.5, 1.5); if (a > 0) { p.flapI = a > 3.4 && a < 7.5 ? 0 : p.toFlap(); p.sb = a > 4.4 && a < 6; } while (this.acc > H) { this.acc -= H; p.step(H, this.w); p.c.r += (p.stick.y - p.c.r) * .03; } p.bangs.length = 0; }
      b.px += (x - b.px) * .02; b.pz += (z - b.pz) * .02; } if (r) { r.p1(); r.sync(1, dt); const l = r.v.lamp; if (r.kind === 'car') l[LAMP.drl] = l[LAMP.tail] = l[LAMP.head] = m && !m.lit ? 0 : 1; }
    this.G.reel = r && r.kind === 'car' && sd?.run && !m ? r : null; this.G.reelV = sd?.run || 0;
    const L = r ? r.dim[2] : 4.8, hh = r ? r.dim[1] : 1.5, A = this.G.e.camera.aspect, tall = A < 1; let d = this.size ? (this.size * (tall ? 1.93 : A < 2 ? 1.95 : 1.86) + 2) * this.zoom : (L * .62 + 3.6) * this.zoom * (tall ? sd ? 1.14 : 1.32 : A < 2 ? 1.14 : 1) * (sd ? sd.dist : 1); const cy = y + hh * (this.size ? .4 : .42), wd = A > 1.9 ? sd?.wide : undefined, pi = this.pitch + (this.size ? .03 : 0) + (wd && sd ? wd[0] - sd.pitch : 0), fv = sd ? wd ? wd[1] : sd.fov + (tall ? 5 : 0) : tall ? 40 : 34; if (sd) d = Math.min(d, this.stage.room(this.yaw, pi, cy - y)); this.G.e.speed = 0; if (m) { this.step(m, dt, x, cy, z, d, pi, fv); return; } this.G.rig.orbit(x, cy, z, this.yaw, pi, d, fv, this.cut ? 9 : dt, this.ox, this.oy); this.cut = false;
  }
  /** when the car is let go on arrival, s */
  private fall(m: Move) { return (this.kind === 'real' ? .4 : .2) * m.quick; }
  /** Down: off the rim, into the cloud, and out of it where the car waits; it lands on its springs and its lamps come on. Up: the road falls away, and the deck rises out of the cloud. */
  private step(m: Move, dt: number, x: number, cy: number, z: number, d: number, pi: number, fv: number) {
    const R = this.G.rig, e = this.G.e, c = Math.cos(pi), fx = x + Math.sin(this.yaw) * d * c, fy = cy + Math.sin(pi) * d, fz = z + Math.cos(this.yaw) * d * c, down = m.to === 'road'; m.t += dt; m.frames++;
    if (m.k === 0) { const T = .36 * m.quick, u = clamp(m.t / T, 0, 1), q = u * u * u, ux = m.a[0] - x, uz = m.a[2] - z, l = Math.hypot(ux, uz) || 1, box = this.stage.def && !this.stage.def.sky; if (down) R.pose(m.a[0] + ux / l * 30 * u, m.a[1] - 520 * q, m.a[2] + uz / l * 30 * u, x + ux * q * .9, cy - 900 * q, z + uz * q * .9, fv + 26 * u, this.ox * (1 - u), this.oy * (1 - u)); else if (box) { const [px, py, pz, pf] = this.stage.way(q, fx - x, fy - cy, fz - z); R.pose(x + px, cy + py, z + pz, x, cy, z, fv + pf, this.ox * (1 - u), this.oy * (1 - u)); } else R.pose(m.a[0] + ux * 2 * q, m.a[1] + 420 * q, m.a[2] + uz * 2 * q, x, cy, z, fv + 16 * u, this.ox * (1 - u), this.oy * (1 - u)); this.put1(sm(.2, .92, u)); if (u < 1) return; m.k = 1; m.t = 0; this.put1(1); this.enter(m.to, m.spot); this.hold(m); return; }
    if (m.k === 1) { const T = e.terrain, C = e.city, w = performance.now() - m.n0; if (this.kind === 'real') R.pose(x - Math.sin(this.yaw) * 60, cy + 560, z - Math.cos(this.yaw) * 60, x, cy, z, fv + 20); else if (this.kind === 'deck') R.pose(fx, fy - 150, fz, x, cy, z, fv + 8); else R.pose(fx, fy, fz, x, cy, z, fv + 10); const there = this.kind === 'real' ? m.frames > 7 && T.loaded && T.ready === 0 && C.pending === 0 && w > 180 : this.kind === 'deck' ? m.frames > (this.live ? 2 : 4) && (this.live || (T.loaded && T.ready === 0)) : m.frames > 2 && m.ready; if (!((there && !this.busy) || w > 16000)) return;
      if (this.kind === 'real' && m.spot && !m.hit) { const l = laneAt(C, m.spot.x, m.spot.z, m.spot.yaw, m.spot.y, 40); if (l) { this.stand = { ...m.spot, x: l.x, z: l.z, yaw: l.yaw, y: l.y }; this.base = Math.PI - l.yaw; this.yaw = this.base + .34; } m.hit = true; m.frames = 5; return; } if (this.ride) { this.seat(this.ride, down ? this.stage.def ? this.stage.def.drop : 1.05 : 0); this.ride.v.visible = true; } m.k = 2; m.t = 0; m.hit = false; this.age = 0; this.stage.strike(0); e.terrain.instant = e.city.instant = false; return; }
    const T = (this.stage.def ? .72 : .85) * m.quick, u = clamp(m.t / T, 0, 1), q = ez(u, 3.4), k = 1 - q; if (this.stage.def) { const [px, py, pz, pf] = this.stage.way(k, fx - x, fy - cy, fz - z); R.pose(x + px, cy + py, z + pz, x, cy, z, fv + pf, this.ox * q, this.oy * q); } else if (down) R.pose(fx - Math.sin(this.yaw) * 60 * k, fy + 560 * k, fz - Math.cos(this.yaw) * 60 * k, x, cy, z, fv + 22 * k, this.ox * q, this.oy * q); else R.pose(fx, fy - 120 * k, fz, x, cy + 20 * k * k, z, fv + 10 * k, this.ox * q, this.oy * q); this.put1(1 - sm(.0, .4, u));
    if (down) { const r = this.ride; if (!m.hit && r?.kind === 'car' && m.t >= this.fall(m) && (this.drop <= 0 || r.car.grounded)) { m.hit = true; m.n0 = performance.now(); this.onLand(); if (this.kind === 'mirror') this.stage.strike(0); } if (m.hit && !m.lit && performance.now() - m.n0 > 130) m.lit = true; } else m.lit = true; if (u >= 1 && (m.lit || m.t > 2.2)) { this.endMove(); this.drop = 0; }
  }
}
export { STAGES };
