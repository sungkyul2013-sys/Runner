import type { Body } from './body';
import { clamp, lerp, sstep } from './body';
/** The driver's hands: turns what a key, a thumb or a tilted phone asks for into the position of the steering wheel, -1..1. */
export class Hands {
  /** position of the wheel */ cs = 0; private sm = 0;
  reset() { this.cs = this.sm = 0; }
  step(dt: number, steer: number, analog: boolean, V: number, wy: number, _b: Body, o: { sens: number; sim: boolean }) {
    const want = clamp(steer * o.sens, -1, 1);
    // at walking pace the wheel goes round almost twice from the middle to the stop, and hands need their time for that; at speed the same key is a few degrees
    const fast = sstep(6, 22, V), counter = V > 4 && want * wy < 0 && Math.abs(wy) > .3;
    if (analog) { const w = Math.sign(want) * Math.pow(Math.abs(want), lerp(1.2, 1.08, fast)); this.sm += (w - this.sm) * Math.min(1, dt / lerp(.075, .045, fast)); const d = this.sm - this.cs, f = counter ? 6 : lerp(2.8, 6, fast); this.cs += Math.sign(d) * Math.min(Math.abs(d), f * dt); }
    else { const back = Math.abs(want) < Math.abs(this.cs) || want * this.cs < 0, f = counter ? 6 : back ? lerp(2.7, 4.4, fast) : lerp(1.9, 1.75, fast) * (o.sim ? 1.1 : 1); this.cs += clamp(want - this.cs, -f * dt, f * dt); this.sm = this.cs; }
    return this.cs;
  }
}
