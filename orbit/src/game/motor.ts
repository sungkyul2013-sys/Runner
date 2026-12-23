/** Engine notes from first principles. Every cylinder blows into its own runner, the runners join in a pipe, the pipe ends in a silencer; intake, valve gear and blower add their part.
 *  Rendered once per engine in the worker as short seamless loops at several speeds, on the throttle and off it. All loops of one engine are in step with each other, so they can be mixed freely. */
export interface Voice {
  /** firing moments within the four-stroke cycle, 0..1, and the exhaust bank each goes to */ fire: number[]; bank: number[];
  /** header, pipe and tail lengths in metres */ run: number; pipe: number; /** how unequal the headers are, 0..1 */ odd: number; /** how much one bank hears the other */ cross: number;
  /** silencer: cut-off on the throttle and off it, Hz; body resonances [Hz, q, gain] */ lp: [number, number]; res: [number, number, number][];
  /** sharpness of the exhaust pulse, distortion at full load, rush of gas */ edge: number; hot: number; rush: number;
  /** intake: level, resonance Hz */ inl: [number, number]; /** valve gear and injectors */ mech: number; /** blower: turns per crank turn times lobes, level */ blow?: [number, number];
  /** cycle-to-cycle scatter */ rough: number; idle: number; lim: number; /** loudness against the others, dB */ db: number;
}
const even = (n: number) => Array.from({ length: n }, (_, i) => i / n), alt = (n: number) => Array.from({ length: n }, (_, i) => i & 1);
/** a cross-plane V8 fires 1-8-4-3-6-5-7-2: each bank hears an uneven beat, the burble */
const X8 = [0, 1, 1, 0, 1, 0, 0, 1];
export const VOICES: Record<string, Voice> = {
  v12: { fire: even(12), bank: alt(12), run: .42, pipe: 3.6, odd: .16, cross: .5, lp: [900, 340], res: [[62, 2.2, .9], [148, 2.4, .5]], edge: .55, hot: .5, rush: .18, inl: [.16, 210], mech: .05, rough: .05, idle: 650, lim: 6000, db: -7 },
  v8t: { fire: even(8), bank: X8, run: .34, pipe: 3.1, odd: .5, cross: .35, lp: [1500, 520], res: [[74, 2, 1], [176, 2.2, .6]], edge: .7, hot: 1.1, rush: .3, inl: [.2, 260], mech: .06, rough: .09, idle: 620, lim: 7000, db: -3 },
  v8: { fire: even(8), bank: X8, run: .5, pipe: 3.4, odd: .9, cross: .12, lp: [1250, 460], res: [[58, 2, 1.1], [128, 2, .7]], edge: .6, hot: .8, rush: .26, inl: [.26, 190], mech: .12, rough: .16, idle: 700, lim: 5500, db: -3 },
  v8r: { fire: even(8), bank: X8, run: .9, pipe: .5, odd: .8, cross: .05, lp: [5200, 2100], res: [[92, 1.6, .9], [310, 1.5, .8]], edge: 1, hot: 2.6, rush: .55, inl: [.3, 420], mech: .1, blow: [7.4, .2], rough: .16, idle: 1100, lim: 7600, db: 4 },
  flat6: { fire: even(6), bank: alt(6), run: .38, pipe: 1.5, odd: .45, cross: .3, lp: [3300, 1000], res: [[118, 1.8, .8], [365, 2, .9]], edge: .85, hot: 1.5, rush: .4, inl: [.36, 340], mech: .13, rough: .08, idle: 800, lim: 7200, db: 0 },
  v6t: { fire: even(6), bank: alt(6), run: .45, pipe: .9, odd: .2, cross: .3, lp: [4600, 1500], res: [[165, 1.6, .7], [520, 1.7, .8]], edge: 1, hot: 2.2, rush: .5, inl: [.34, 520], mech: .1, rough: .07, idle: 2600, lim: 8900, db: 3 },
  f1: { fire: even(6), bank: alt(6), run: .36, pipe: .8, odd: .12, cross: .6, lp: [7800, 2600], res: [[240, 1.5, .6], [780, 1.6, .9]], edge: 1.1, hot: 2.8, rush: .6, inl: [.3, 760], mech: .12, rough: .05, idle: 3400, lim: 12600, db: 4 },
  v10: { fire: even(10), bank: alt(10), run: .55, pipe: 1.2, odd: .3, cross: .25, lp: [3600, 1100], res: [[135, 1.7, .7], [440, 1.8, 1]], edge: .95, hot: 2, rush: .4, inl: [.42, 460], mech: .12, rough: .06, idle: 950, lim: 9200, db: 3 },
  i4t: { fire: even(4), bank: [0, 0, 0, 0], run: .4, pipe: 2.6, odd: .25, cross: 0, lp: [2700, 860], res: [[96, 1.8, 1], [290, 2, .7]], edge: .85, hot: 1.5, rush: .42, inl: [.34, 300], mech: .14, rough: .1, idle: 900, lim: 7600, db: 0 },
  i3: { fire: even(3), bank: [0, 0, 0], run: .36, pipe: 2.7, odd: .3, cross: 0, lp: [1350, 520], res: [[88, 2, .9], [205, 2, .5]], edge: .6, hot: .7, rush: .24, inl: [.32, 240], mech: .2, rough: .12, idle: 750, lim: 7000, db: -5 },
  /** four big slow cylinders behind a propeller */ fly4: { fire: even(4), bank: [0, 0, 1, 1], run: .5, pipe: .9, odd: .7, cross: .2, lp: [1500, 700], res: [[82, 1.6, 1], [240, 1.7, .6]], edge: .8, hot: 1.3, rush: .4, inl: [.2, 200], mech: .16, rough: .13, idle: 650, lim: 2700, db: 0 },
};
export interface Loop { rpm: number; on: Float32Array; off: Float32Array; /** loudness-matched gains */ gOn: number; gOff: number }
/** two-pole filter, one call per sample */
class Bi { x1 = 0; x2 = 0; y1 = 0; y2 = 0; constructor(public b0: number, public b1: number, public b2: number, public a1: number, public a2: number) {} f(x: number) { const y = this.b0 * x + this.b1 * this.x1 + this.b2 * this.x2 - this.a1 * this.y1 - this.a2 * this.y2; this.x2 = this.x1; this.x1 = x; this.y2 = this.y1; this.y1 = y; return y; } }
const lowp = (f: number, q: number, sr: number) => { const w = 2 * Math.PI * Math.min(f, sr * .45) / sr, a = Math.sin(w) / 2 / q, c = Math.cos(w), n = 1 + a; return new Bi((1 - c) / 2 / n, (1 - c) / n, (1 - c) / 2 / n, -2 * c / n, (1 - a) / n); };
const band = (f: number, q: number, sr: number) => { const w = 2 * Math.PI * Math.min(f, sr * .45) / sr, a = Math.sin(w) / 2 / q, c = Math.cos(w), n = 1 + a; return new Bi(a / n, 0, -a / n, -2 * c / n, (1 - a) / n); };
const rand = (s: number) => () => { s = (s + 0x6D2B79F5) | 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
/** one seamless loop: a whole number of cycles, run in long enough for the pipes to settle */
export function render(v: Voice, rpm: number, load: number, sr: number, sec = .85): Float32Array {
  const N = v.fire.length, cyc = 120 / rpm * sr, n = Math.max(6, Math.round(sec * sr / cyc)), L = Math.round(n * cyc), warm = Math.min(L, Math.ceil(.28 * sr)), R = rand(Math.round(rpm) * 7 + (load > .5 ? 1 : 0));
  // scatter from firing to firing, the same in every pass of the loop
  const sc = 1 + (1 - load) * 1.6, amp = new Float32Array(n * N), jit = new Float32Array(n * N); for (let i = 0; i < n * N; i++) { amp[i] = 1 + (R() + R() - 1) * v.rough * sc * 1.5; jit[i] = (R() - .5) * .004 * sc * (rpm < 1500 ? 1.4 : 1); }
  const own = v.fire.map(() => 1 + (R() - .5) * .16), noise = new Float32Array(L); { let b = 0; for (let i = 0; i < L; i++) { const w = R() * 2 - 1; b += (w - b) * .55; noise[i] = b * 1.5; } }
  const c = 480 + 70 * load, dly = v.fire.map((_, i) => Math.max(2, Math.round(v.run * (1 + v.odd * (((i * 37) % 11) / 11 - .5) * .9) / c * sr))), max = Math.max(...dly) * 2 + 4, B = v.fire.map(() => new Float32Array(max)), lpR = new Float32Array(N);
  const D = Math.round(v.pipe / (c * .86) * sr), P = [new Float32Array(D * 2 + 1), new Float32Array(D * 2 + 1)], pl = [0, 0]; let ip = 0;
  // the blow-down: a steep front that cannot be shorter than the valve takes to open
  const a = Math.max(lerp(.016, .0085, load) / (.55 + v.edge * .6), .00022 * sr / cyc), lev = .1 + .9 * Math.pow(load, .8), str = .16 + .1 * (1 - load), drive = v.hot * (.25 + load * .9);
  const lpA = lowp(lerp(v.lp[1], v.lp[0], load) * (.72 + .5 * rpm / v.lim), .8, sr), lpB = lowp(lerp(v.lp[1], v.lp[0], load) * 1.7, .62, sr), res = v.res.map(([f, q]) => band(f, q, sr)), in1 = band(v.inl[1], 1.5, sr), in2 = band(v.inl[1] * 2.6, 1.8, sr), tick = band(3100, 5, sr), tick2 = band(5200, 6, sr), dc = [0, 0]; const out = new Float32Array(L); const wb = v.blow ? 2 * Math.PI * v.blow[0] * 2 * n / L : 0, mTick = v.mech * (.5 + .5 * rpm / v.lim);
  for (let t = -warm; t < L; t++) {
    const T = (t + L) % L, cy = T / L * n; let bk0 = 0, bk1 = 0, air = 0, tk = 0; const nz = noise[T];
    for (let k = 0; k < N; k++) {
      let x = cy - v.fire[k]; const ev = ((Math.floor(x) % n) + n) % n * N + k; x -= Math.floor(x); x -= jit[ev]; if (x < 0) x += 1; const A = amp[ev] * own[k]; let u = 0;
      if (x < .34) { const q = x / a, bl = q < 14 ? q * Math.exp(1 - q) : 0, st = x < .28 ? Math.sin(Math.PI * x / .28) : 0; u = A * lev * (bl + str * st) + nz * v.rush * (bl * .8 + st * .32) * (.25 + lev) * A; }
      // runner: closed at the valve, opening into the pipe
      const b = B[k], d = dly[k], i0 = (t + warm) % max, r = b[(i0 - 2 * d + max * 4) % max]; lpR[k] += (r - lpR[k]) * .62; const y = u - lpR[k] * (x < .3 ? .34 : .58); b[i0] = y; const o = b[(i0 - d + max * 4) % max]; if (v.bank[k]) bk1 += o; else bk0 += o;
      // intake stroke half a cycle later, valve gear at each closing
      let z = x + .5; if (z >= 1) z -= 1; if (z < .26) air += Math.sin(Math.PI * z / .26) * A; if (x < .004) tk += A; if (z < .003) tk += .7 * A;
    }
    const X = [bk0 + bk1 * v.cross, bk1 + bk0 * v.cross]; let y = 0; for (let j = 0; j < 2; j++) { const p = P[j], q = p[(ip + 1) % p.length]; pl[j] += (q - pl[j]) * .5; const w = X[j] - pl[j] * .52; p[ip] = w; y += w; } ip = (ip + 1) % P[0].length;
    dc[0] += (y - dc[0]) * .0025; y -= dc[0]; if (drive > .01) y = Math.tanh(y * drive * .55) / (drive * .55); let s = lpB.f(lpA.f(y)); const base = s; for (let j = 0; j < res.length; j++) s += res[j].f(y) * v.res[j][2]; s = s * .86 + (base - dc[1]) * .5; dc[1] = base;
    const ai = air * (.35 + .65 * load) * (1 + nz * .5); s += (in1.f(ai) * 1.4 + in2.f(ai) * .8) * v.inl[0] * (.2 + load) * 2.2; s += (tick.f(tk * (1 + nz)) + tick2.f(tk * nz) * .8) * mTick * 5; if (wb) s += (Math.sin(wb * T) + .4 * Math.sin(2 * wb * T) + .2 * Math.sin(3 * wb * T)) * v.blow![1] * (.2 + load * .8) * (.6 + .4 * rpm / v.lim);
    if (t >= 0) out[t] = s;
  }
  let m = 0; for (let i = 0; i < L; i++) m += out[i]; m /= L; let pk = 0; for (let i = 0; i < L; i++) { out[i] -= m; pk = Math.max(pk, Math.abs(out[i])); } const g = .9 / (pk || 1); for (let i = 0; i < L; i++) out[i] *= g; return out;
}
const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
/** how loud it seems: energy with the bass turned down, as the ear hears it */
export function loud(x: Float32Array, sr: number) { let l1 = 0, l2 = 0, e = 0; const k1 = 1 - Math.exp(-2 * Math.PI * 130 / sr), k2 = 1 - Math.exp(-2 * Math.PI * 500 / sr); for (let i = 0; i < x.length; i++) { l1 += (x[i] - l1) * k1; const h = x[i] - l1 * .8; l2 += (h - l2) * k2; const w = h - l2 * .45; e += w * w; } return Math.sqrt(e / x.length); }
export function loops(id: string, sr = 32000): Loop[] {
  const v = VOICES[id], lo = v.idle * .92, hi = v.lim * 1.02, n = Math.max(5, Math.min(9, Math.round(Math.log(hi / lo) / Math.log(1.34)) + 1)), out: Loop[] = [];
  for (let i = 0; i < n; i++) { const rpm = lo * Math.pow(hi / lo, i / (n - 1)), on = render(v, rpm, 1, sr), off = render(v, rpm, .06, sr), q = (rpm - lo) / (hi - lo), tg = Math.pow(10, (v.db - 22 + 15 * Math.pow(q, .7)) / 20); out.push({ rpm, on, off, gOn: tg / loud(on, sr), gOff: tg * lerp(.75, .4, Math.min(1, q * 2)) / loud(off, sr) }); } return out;
}
/** worker entry */
export const opMotor = (id: string) => loops(id);
