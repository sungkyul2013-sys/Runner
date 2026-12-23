import type { Game } from '../game/game';
import { H } from '../game/game';
import { CarRide } from '../game/drive';
import type { Ground, World } from '../game/body';
import { CAR } from '../game/cars';
import { LAMP } from '../veh/model';
import type { Tune } from '../game/car';
import { D } from '../game/store';
import { Deck } from '../world/deck';
/** The machine on the deck. It stands on its real springs, so ride height, camber and weight changes are seen at once. */
export class Show {
  deck: Deck; ride: CarRide | null = null; yaw = 2.5; pitch = .13; private vy = 0; zoom = 1; auto = true; ox = 0; oy = 0; private seq = 0; busy = false; private acc = 0; private W: World; private dr: number[] | null = null; on = false; private Y = 0; fov = 34; steer = 0; private t = 0; at = [2600, 3350, 9200]; private hour = -1; cut = true;
  constructor(private G: Game) {
    this.deck = new Deck(G.e, G.V); const s = this; this.W = { rho: 1.2, wind: [0, 0, 0], wet: 0, temp: 22, ground(_x, _z, _y, o: Ground) { o.y = s.Y; o.nx = 0; o.ny = 1; o.nz = 0; o.s = 0; o.w = 0; return o; } };
    const el = G.e.canvas; el.addEventListener('pointerdown', (e) => { if (this.on) { this.dr = [e.clientX, e.clientY]; this.vy = 0; } }); addEventListener('pointermove', (e) => { if (!this.on || !this.dr) return; const k = 5 / Math.max(360, Math.min(innerWidth, 900)); this.vy = -(e.clientX - this.dr[0]) * k; this.yaw += this.vy; this.pitch = Math.max(-.02, Math.min(1.1, this.pitch + (e.clientY - this.dr[1]) * k * .6)); this.dr = [e.clientX, e.clientY]; this.t = 0; }); addEventListener('pointerup', () => { this.dr = null; }); el.addEventListener('wheel', (e) => { if (this.on) this.zoom = Math.max(.62, Math.min(1.7, this.zoom * (1 + e.deltaY * .001))); }, { passive: true });
  }
  open() { if (this.on) return; this.on = true; this.hour = this.G.e.time; this.G.e.time = 16.35; this.G.director = (dt) => this.frame(dt); this.G.rig.cut(); this.deck.on = true; this.cut = true; if (this.ride) this.ride.v.visible = true; }
  close() { if (!this.on) return; this.on = false; this.deck.on = false; this.G.director = null; if (this.ride) this.ride.v.visible = false; this.G.rig.cut(); if (this.hour >= 0) this.G.e.time = this.hour; }
  /** paint [body, second, leather, leather 2, rims, calipers, finish] */
  static dress(r: CarRide, id = r.id) { const p = D.paint[id]; if (!p) return; for (let i = 0; i < 6; i++) r.v.col[i] = p[i] ?? -1; r.v.finish = p[6] ?? 1; }
  async car(id: string) { if (this.ride?.id === id) return; const n = ++this.seq; this.busy = true; try { const s = CAR[id], v = await this.G.V.spawn(s.pack); if (n !== this.seq) { this.G.V.free(v); return; } if (this.ride) this.G.V.free(this.ride.v); const r = new CarRide(s, v, D.tune[id]); v.hero = true; r.idle = true; const [x, y, z] = this.at; this.Y = y; r.put(x, y, z, 0); r.lights = 0; Show.dress(r); this.ride = r; v.visible = this.on; const R = Math.max(4.4, Math.hypot(s.dim[0], s.dim[2]) * .5 + 1.9); this.deck.place(x, y, z, R); this.acc = 0; for (let i = 0; i < 90; i++) r.car.step(H, this.W); this.zoom = 1; } finally { if (n === this.seq) this.busy = false; } }
  /** new settings on the car that is standing there */
  tune(t: Tune) { this.ride?.car.apply(t); }
  frame(dt: number) {
    const r = this.ride, [x, y, z] = this.at; this.t += dt; if (!this.dr) { this.vy *= Math.exp(-dt * 3); this.yaw += this.vy * .6 + (this.auto && this.t > 1.2 ? dt * .11 : 0); } if (r) { this.acc = Math.min(this.acc + dt, .05); while (this.acc > H) { this.acc -= H; r.car.hold = 1; r.car.thr = 0; r.car.st += (this.steer - r.car.st) * .02; r.car.step(H, this.W); } const b = r.b; b.px += (x - b.px) * .02; b.pz += (z - b.pz) * .02; r.p1(); r.sync(1, dt); const l = r.v.lamp; l[LAMP.drl] = l[LAMP.tail] = l[LAMP.head] = 1; }
    const L = r ? r.dim[2] : 4.8, hh = r ? r.dim[1] : 1.5, A = this.G.e.camera.aspect, d = (L * .62 + 3.6) * this.zoom * (A < 1 ? 1.32 : A < 2 ? 1.14 : 1); this.G.rig.orbit(x, y + hh * .42, z, this.yaw, this.pitch, d, A < 1 ? 40 : this.fov, this.cut ? 9 : dt, this.ox, this.oy); this.cut = false; this.G.e.speed = 0;
  }
}
