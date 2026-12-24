import { type Body, clamp } from './body';
/** how deep each car may wade before its engine draws water, m above the ground */
export const WADE: Record<string, number> = { ghost: .56, gls: .62, turbo: .42, rover: .9, monster: 1.9, ray: .46, kei: .5, kiri: .4, coupe: .45, goblin: .42, ranger: .92, formula: .3, formula2: .3 };
const N = 18, G = 9.81;
/** A closed body in water. It floats on the air inside, high at first; water comes in through doors and vents, and when a good two thirds are full it goes down, engine first. Drag and lift act at eighteen points spread through the hull, so it pitches, rolls and settles by itself. */
export class Swim {
  /** share of the air space filled with water */ flood = 0; /** share of the hull below the surface */ under = 0; /** the engine has swallowed water */ dead = false; private gulp = 0; /** seconds since it was lost */ lost = 0;
  /** water thrown up since the last picture: place, speed of the blow, strength */ hits: { x: number; y: number; z: number; v: number; k: number }[] = []; private was = new Float32Array(N); private pts: number[][] = []; private rest = 0;
  constructor(private dim: [number, number, number], private cy: number, private cz: number, private mass: number, private wade: number, /** how many times its own weight it could carry before it is flooded */ private lift = 2.05) { this.shape(); }
  private shape() { const [w, H, L] = this.dim, y0 = Math.min(.3, H * .14), h = H * .72 - y0; for (let k = 0; k < 3; k++) for (let j = 0; j < 3; j++) for (const s of [-1, 1]) this.pts.push([s * w * .29, y0 + h * (k + .5) / 3 - this.cy, (j - 1) * L * .31 - this.cz, h / 6 + .08, j === 0 ? .82 : j === 2 ? 1.16 : 1.02]); }
  reset() { this.flood = this.under = this.lost = this.gulp = 0; this.dead = false; this.was.fill(0); this.hits.length = 0; }
  /** level: how high the water stands here, or far below for dry land. Returns true while the hull is wet */
  step(h: number, b: Body, level: number) {
    const [w, H, L] = this.dim, R = b.R; if (level < -1e8 || b.py - this.cy > level + .1) { this.under = 0; this.rest = 0; if (this.flood) this.flood = Math.max(0, this.flood - h * .16); this.gulp = Math.max(0, this.gulp - h); this.lost = 0; this.was.fill(0); return false; }
    const m = this.mass, mp = m / N, V = this.lift * m / 1000 / N, kx = 520 * L * H * .6 / m, ky = 640 * L * w * .8 / m, kz = 260 * w * H * .72 / m, air = 1 - this.flood * .74; let s0 = 0, sx = 0, sy = 0, sz = 0, sk = 0, sv = 0;
    for (let i = 0; i < N; i++) {
      const p = this.pts[i], rx = R[0] * p[0] + R[1] * p[1] + R[2] * p[2], ry = R[3] * p[0] + R[4] * p[1] + R[5] * p[2], rz = R[6] * p[0] + R[7] * p[1] + R[8] * p[2], s = clamp((level - b.py - ry) / (2 * p[3]) + .5, 0, 1), old = this.was[i]; this.was[i] = s; if (s <= 0) continue; s0 += s;
      const vx = b.vx + b.wy * rz - b.wz * ry, vy = b.vy + b.wz * rx - b.wx * rz, vz = b.vz + b.wx * ry - b.wy * rx, u = R[0] * vx + R[3] * vy + R[6] * vz, v = R[1] * vx + R[4] * vy + R[7] * vz, q = R[2] * vx + R[5] * vy + R[8] * vz, sp = Math.hypot(u, v, q), f = (k: number) => { const d = (k * sp + .55) * s * h; return -mp * d / (1 + d); };
      const ju = u * f(kx), jv = v * f(ky), jq = q * f(kz), jy = 1000 * G * V * p[4] * s * air * h; b.hit(R[0] * ju + R[1] * jv + R[2] * jq, R[3] * ju + R[4] * jv + R[5] * jq + jy, R[6] * ju + R[7] * jv + R[8] * jq, rx, ry, rz);
      if (s > old && sp > 1.4) { const k = (s - old) * sp; sk += k; sx += (b.px + rx) * k; sz += (b.pz + rz) * k; sv = Math.max(sv, sp); }
    }
    this.under = s0 / N; void sy; if (sk > .02) { const l = this.hits[this.hits.length - 1]; if (l && this.rest > 0) { l.v = Math.max(l.v, sv); l.k += sk; } else if (this.hits.length < 6) { this.hits.push({ x: sx / sk, y: level, z: sz / sk, v: sv, k: sk }); this.rest = .05; } } this.rest -= h;
    this.flood = Math.min(1, this.flood + h * this.under * (this.under > .3 ? .055 : .012)); // some twenty seconds until it goes down
    const iy = this.wade - this.cy, iz = -L * .33 - this.cz, y = b.py + R[4] * iy + R[5] * iz; this.gulp = y < level - .04 ? this.gulp + h : Math.max(0, this.gulp - h); if (this.gulp > .8) this.dead = true;
    this.lost = this.under > .8 || this.flood > .62 ? this.lost + h : 0; return true;
  }
}
