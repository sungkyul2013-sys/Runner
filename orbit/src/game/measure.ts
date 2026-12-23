import type { Ground, World } from './body';
import { Car, CarSpec, Tune } from './car';
/** A quick virtual test day on flat asphalt with the very same physics: what a tuning change is really worth. Runs in small slices between frames. */
export const FLAT: World = { rho: 1.2, wind: [0, 0, 0], wet: 0, temp: 22, ground(_x, _z, _y, o: Ground) { o.y = 0; o.nx = 0; o.ny = 1; o.nz = 0; o.s = 0; o.w = 0; return o; } };
export interface Numbers { t100: number; t400: number; v400: number; brake: number; lat: number; vmax: number; ps: number; nm: number; kg: number }
const H = 1 / 240;
export function power(s: CarSpec, tune?: Tune): [number, number] { const k = 1 + .07 * (tune?.power || 0); let p = 0, t = 0; for (let i = 0; i < s.tq.length - 1; i++) for (let j = 0; j <= 8; j++) { const r = s.tq[i][0] + (s.tq[i + 1][0] - s.tq[i][0]) * j / 8, q = s.tq[i][1] + (s.tq[i + 1][1] - s.tq[i][1]) * j / 8; t = Math.max(t, q); p = Math.max(p, q * r); } return [p * k * Math.PI / 30 / 735.5, t * k]; }
export class Measure {
  out: Numbers; done = false; private it: Generator<void>;
  constructor(private s: CarSpec, private w: number[][], private t?: Tune) { const [ps, nm] = power(s, t); this.out = { t100: 0, t400: 0, v400: 0, brake: 0, lat: 0, vmax: 0, ps, nm, kg: s.mass * (1 - .04 * (t?.weight || 0)) }; this.it = this.go(); }
  run(ms: number) { const e = performance.now() + ms; while (!this.done && performance.now() < e) this.done = !!this.it.next().done; return this.done; }
  private make() { const c = new Car(this.s, this.w, this.t); c.place(0, 0, 0, 0); return c; }
  private *go(): Generator<void> {
    const o = this.out; let c = this.make(), n = 0; const st = () => { c.step(H, FLAT); return ++n % 24 === 0; }; for (let i = 0; i < 160; i++) { c.hold = 1; if (st()) yield; } c.hold = 0; const z0 = c.b.pz; let t = 0; while (t < 38) { c.thr = 1; if (st()) yield; t += H; const v = c.b.fwd * 3.6; o.vmax = Math.max(o.vmax, v); if (!o.t100 && v >= 100) o.t100 = t; if (!o.t400 && z0 - c.b.pz >= 402.3) { o.t400 = t; o.v400 = v; } if (o.t100 && o.t400) break; }
    // drag limit: where the engine's best pull in any gear meets the air
    { const s = this.s, V = (v: number) => { let F = 0; for (const g of c.ratios) { const r = v / c.w[2].s.R * g * c.fin * 30 / Math.PI; if (r > c.limRpm) continue; let q = 0; for (let i = 0; i < s.tq.length - 1; i++) if (r >= s.tq[i][0] && r <= s.tq[i + 1][0]) q = s.tq[i][1] + (s.tq[i + 1][1] - s.tq[i][1]) * (r - s.tq[i][0]) / (s.tq[i + 1][0] - s.tq[i][0]); F = Math.max(F, q * c.tqMul * g * c.fin * s.eff / c.w[2].s.R); } return F; }; let v = 15; const cd = s.cda * (1 + ((c.tune.wf + c.tune.wr) / 2 - 100) / 100 * .12); while (v < 130 && V(v) > .6 * cd * v * v + o.kg * 9.81 * (.011 + .00006 * v)) v += .25; o.vmax = Math.max(o.vmax, v * 3.6); if (s.vmax) o.vmax = Math.min(o.vmax, s.vmax); } yield;
    c = this.make(); for (let i = 0; i < 90; i++) if (st()) yield; c.b.vz = -100 / 3.6; for (const w of c.w) w.w = 100 / 3.6 / w.s.R; c.gear = Math.min(4, c.ratios.length); c.we = 200; const zb = c.b.pz; t = 0; while (t < 9 && c.b.fwd > .3) { c.brk = 1; c.thr = 0; if (st()) yield; t += H; } o.brake = zb - c.b.pz;
    c = this.make(); c.as.esc = 0; const R = this.s.cls === '포뮬러' ? 60 : 45, b = c.b; t = 0; while (t < 34) { const V = Math.max(1, b.fwd), g = Math.min(7 + t * 1.1, 60), r = Math.hypot(b.px - R, b.pz); c.thr = Math.max(0, Math.min(1, (g - V) * .6 + .15)); c.brk = 0; c.st = Math.max(-1, Math.min(1, (r - R) * .3 + (V / R + b.wy) * 1.2 + .3)); if (st()) yield; t += H; if (t > 4 && r < R * 1.12 && r > R * .9 && Math.abs(b.vx * b.R[0] + b.vz * b.R[6]) < V * .2) o.lat = Math.max(o.lat, V * V / r / 9.81); if (t > 6 && r > R * 1.3) break; }
  }
}
