import type { Game } from '../game/game';
import { H } from '../game/game';
import { CarRide } from '../game/drive';
import { PlaneRide, tuned, type PlaneTune } from '../game/fly';
import { clamp, type Ground, type World } from '../game/body';
import { CAR } from '../game/cars';
import { PLANE } from '../game/planes';
import { MACH } from '../game/machines';
import { LAMP } from '../veh/model';
import type { Tune } from '../game/car';
import { D } from '../game/store';
import { Deck } from '../world/deck';
/** The machine on the deck. It stands on its real springs or legs, so ride height, camber, fuel and weight changes are seen at once; an aeroplane greets with a full check of its surfaces. */
export class Show {
  deck: Deck; ride: CarRide | PlaneRide | null = null; yaw = 2.5; pitch = .13; private vy = 0; zoom = 1; auto = true; ox = 0; oy = 0; private seq = 0; busy = false; private acc = 0; private W: World; private dr: number[] | null = null; on = false; private Y = 0; steer = 0; private t = 0; at = [2600, 3350, 9200]; private hour = -1; cut = true; private age = 0; private size = 5;
  constructor(private G: Game) {
    this.deck = new Deck(G.e, G.V); const s = this; this.W = { rho: 1, wind: [0, 0, 0], wet: 0, temp: 22, ground(_x, _z, _y, o: Ground) { o.y = s.Y; o.nx = 0; o.ny = 1; o.nz = 0; o.s = 0; o.w = 0; return o; } };
    const el = G.e.canvas; el.addEventListener('pointerdown', (e) => { if (this.on) { this.dr = [e.clientX, e.clientY]; this.vy = 0; } }); addEventListener('pointermove', (e) => { if (!this.on || !this.dr) return; const k = 5 / Math.max(360, Math.min(innerWidth, 900)); this.vy = -(e.clientX - this.dr[0]) * k; this.yaw += this.vy; this.pitch = clamp(this.pitch + (e.clientY - this.dr[1]) * k * .6, -.02, 1.1); this.dr = [e.clientX, e.clientY]; this.t = 0; }); addEventListener('pointerup', () => { this.dr = null; }); el.addEventListener('wheel', (e) => { if (this.on) this.zoom = clamp(this.zoom * (1 + e.deltaY * .001), .62, 1.7); }, { passive: true });
  }
  open() { if (this.on) return; this.on = true; this.hour = this.G.e.time; this.G.e.time = 16.35; this.G.director = (dt) => this.frame(dt); this.G.rig.cut(); this.deck.on = true; this.cut = true; if (this.ride) this.ride.v.visible = true; }
  close() { if (!this.on) return; this.on = false; this.deck.on = false; this.G.director = null; if (this.ride) this.ride.v.visible = false; this.G.rig.cut(); if (this.hour >= 0) this.G.e.time = this.hour; }
  /** paint [body, second, leather, leather 2, rims, calipers, finish] */
  static dress(r: CarRide | PlaneRide, id = r.id) { const p = D.paint[id]; for (let i = 0; i < 6; i++) r.v.col[i] = p?.[i] ?? -1; r.v.finish = p?.[6] ?? 1; }
  async put(id: string) {
    if (this.ride?.id === id) return; const n = ++this.seq; this.busy = true; try {
      const m = MACH[id], v = await this.G.V.spawn(m.pack); if (n !== this.seq) { this.G.V.free(v); return; } if (this.ride) this.G.V.free(this.ride.v); const [x, y, z] = this.at; this.Y = y; let r: CarRide | PlaneRide; if (m.kind === 'plane') { const p = new PlaneRide(tuned(PLANE[id], D.ptune[id]), v, () => [], () => -1e5); p.put(x, y, z, 0); p.p.park = true; p.p.law = 'std'; r = p; this.size = Math.hypot(p.dim[0], p.dim[2]) / 2; for (let i = 0; i < 200; i++) p.p.step(H, this.W); } else { const s = CAR[id], c = new CarRide(s, v, D.tune[id]); c.put(x, y, z, 0); c.lights = 0; r = c; this.size = 0; for (let i = 0; i < 90; i++) c.car.step(H, this.W); }
      r.idle = true; v.hero = true; Show.dress(r); this.ride = r; v.visible = this.on; this.deck.place(x, y, z, Math.max(4.4, Math.hypot(r.dim[0], r.dim[2]) * .5 + 1.9)); this.acc = 0; this.age = 0; this.zoom = 1; this.cut = true;
    } finally { if (n === this.seq) this.busy = false; }
  }
  /** new settings on the machine that is standing there */
  tune(t: Tune) { if (this.ride?.kind === 'car') this.ride.car.apply(t); }
  /** an aeroplane is rebuilt around the same model, so its weight really changes on the legs */
  ptune(id: string, t: PlaneTune | undefined) { const o = this.ride; if (!o || o.kind !== 'plane' || o.id !== id) return; const [x, y, z] = this.at, p = new PlaneRide(tuned(PLANE[id], t), o.v, () => [], () => -1e5); p.put(x, y, z, 0); p.p.park = true; p.p.law = 'std'; p.idle = true; for (let i = 0; i < 40; i++) p.p.step(H, this.W); this.ride = p; }
  frame(dt: number) {
    const r = this.ride, [x, y, z] = this.at; this.t += dt; this.age += dt; if (!this.dr) { this.vy *= Math.exp(-dt * 3); this.yaw += this.vy * .6 + (this.auto && this.t > 1.2 ? dt * (this.size ? .085 : .11) : 0); }
    if (r) { this.acc = Math.min(this.acc + dt, .05); const b = r.b; if (r.kind === 'car') { while (this.acc > H) { this.acc -= H; r.car.hold = 1; r.car.thr = 0; r.car.st += (this.steer - r.car.st) * .02; r.car.step(H, this.W); } } else { // surfaces: pitch, roll, yaw, flaps, brake, one after another
        const p = r.p, a = this.age - .7, w = (t0: number, d: number) => (a > t0 && a < t0 + d ? Math.sin((a - t0) / d * 6.2832) : 0); p.stick.p = w(0, 1.5); p.stick.r = w(1.3, 1.5); p.stick.y = w(2.5, 1.5); if (a > 0) { p.flapI = a > 3.4 && a < 7.5 ? 0 : p.toFlap(); p.sb = a > 4.4 && a < 6; } while (this.acc > H) { this.acc -= H; p.step(H, this.W); p.c.r += (p.stick.y - p.c.r) * .03; } p.bangs.length = 0; }
      b.px += (x - b.px) * .02; b.pz += (z - b.pz) * .02; r.p1(); r.sync(1, dt); const l = r.v.lamp; if (r.kind === 'car') l[LAMP.drl] = l[LAMP.tail] = l[LAMP.head] = 1; }
    const L = r ? r.dim[2] : 4.8, hh = r ? r.dim[1] : 1.5, A = this.G.e.camera.aspect, tall = A < 1, d = this.size ? (this.size * (tall ? 1.93 : A < 2 ? 1.95 : 1.86) + 2) * this.zoom : (L * .62 + 3.6) * this.zoom * (tall ? 1.32 : A < 2 ? 1.14 : 1); this.G.rig.orbit(x, y + hh * (this.size ? .4 : .42), z, this.yaw, this.pitch + (this.size ? .03 : 0), d, tall ? 40 : 34, this.cut ? 9 : dt, this.ox, this.oy); this.cut = false; this.G.e.speed = 0;
  }
}
