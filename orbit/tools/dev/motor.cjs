"use strict";

// test/motor.ts
var import_node_fs = require("node:fs");

// src/game/motor.ts
var even = (n) => Array.from({ length: n }, (_, i) => i / n);
var alt = (n) => Array.from({ length: n }, (_, i) => i & 1);
var X8 = [0, 1, 1, 0, 1, 0, 0, 1];
var VOICES = {
  v12: { fire: even(12), bank: alt(12), run: 0.42, pipe: 3.6, odd: 0.1, cross: 0.5, lp: [620, 260], res: [[62, 2.2, 0.9], [148, 2.4, 0.5]], edge: 0.55, hot: 0.5, rush: 0.18, inl: [0.16, 210], mech: 0.05, rough: 0.05, idle: 650, lim: 6e3, db: -7 },
  v8t: { fire: even(8), bank: X8, run: 0.34, pipe: 3.1, odd: 0.5, cross: 0.35, lp: [980, 360], res: [[74, 2, 1], [176, 2.2, 0.6]], edge: 0.7, hot: 1.1, rush: 0.3, inl: [0.2, 260], mech: 0.06, rough: 0.09, idle: 620, lim: 7e3, db: -3 },
  v8: { fire: even(8), bank: X8, run: 0.5, pipe: 3.4, odd: 0.9, cross: 0.12, lp: [820, 330], res: [[58, 2, 1.1], [128, 2, 0.7]], edge: 0.6, hot: 0.8, rush: 0.26, inl: [0.26, 190], mech: 0.12, rough: 0.16, idle: 700, lim: 5500, db: -3 },
  v8r: { fire: even(8), bank: X8, run: 0.9, pipe: 0.5, odd: 0.8, cross: 0.05, lp: [5200, 2100], res: [[92, 1.6, 0.9], [310, 1.5, 0.8]], edge: 1, hot: 2.6, rush: 0.55, inl: [0.3, 420], mech: 0.1, blow: [7.4, 0.2], rough: 0.16, idle: 1100, lim: 7600, db: 4 },
  flat6: { fire: even(6), bank: alt(6), run: 0.38, pipe: 1.5, odd: 0.45, cross: 0.3, lp: [2100, 700], res: [[118, 1.8, 0.8], [365, 2, 0.9]], edge: 0.85, hot: 1.5, rush: 0.4, inl: [0.36, 340], mech: 0.13, rough: 0.08, idle: 800, lim: 7200, db: 0 },
  v6t: { fire: even(6), bank: alt(6), run: 0.45, pipe: 0.9, odd: 0.2, cross: 0.3, lp: [4600, 1500], res: [[165, 1.6, 0.7], [520, 1.7, 0.8]], edge: 1, hot: 2.2, rush: 0.5, inl: [0.34, 520], mech: 0.1, rough: 0.07, idle: 2600, lim: 8900, db: 3 },
  f1: { fire: even(6), bank: alt(6), run: 0.36, pipe: 0.8, odd: 0.12, cross: 0.6, lp: [7800, 2600], res: [[240, 1.5, 0.6], [780, 1.6, 0.9]], edge: 1.1, hot: 2.8, rush: 0.6, inl: [0.3, 760], mech: 0.12, rough: 0.05, idle: 3400, lim: 12600, db: 4 },
  v10: { fire: even(10), bank: alt(10), run: 0.55, pipe: 1.2, odd: 0.3, cross: 0.25, lp: [3600, 1100], res: [[135, 1.7, 0.7], [440, 1.8, 1]], edge: 0.95, hot: 2, rush: 0.4, inl: [0.42, 460], mech: 0.12, rough: 0.06, idle: 950, lim: 9200, db: 3 },
  i4t: { fire: even(4), bank: [0, 0, 0, 0], run: 0.4, pipe: 2.6, odd: 0.25, cross: 0, lp: [1900, 620], res: [[96, 1.8, 1], [290, 2, 0.7]], edge: 0.85, hot: 1.5, rush: 0.42, inl: [0.34, 300], mech: 0.14, rough: 0.1, idle: 900, lim: 7600, db: 0 },
  i3: { fire: even(3), bank: [0, 0, 0], run: 0.36, pipe: 2.7, odd: 0.3, cross: 0, lp: [880, 380], res: [[88, 2, 0.9], [205, 2, 0.5]], edge: 0.6, hot: 0.7, rush: 0.24, inl: [0.32, 240], mech: 0.2, rough: 0.12, idle: 750, lim: 7e3, db: -5 },
  /** four big slow cylinders behind a propeller */
  fly4: { fire: even(4), bank: [0, 0, 1, 1], run: 0.5, pipe: 0.9, odd: 0.7, cross: 0.2, lp: [1500, 700], res: [[82, 1.6, 1], [240, 1.7, 0.6]], edge: 0.8, hot: 1.3, rush: 0.4, inl: [0.2, 200], mech: 0.16, rough: 0.13, idle: 650, lim: 2700, db: 0 }
};
var Bi = class {
  constructor(b0, b1, b2, a1, a2) {
    this.b0 = b0;
    this.b1 = b1;
    this.b2 = b2;
    this.a1 = a1;
    this.a2 = a2;
    this.x1 = 0;
    this.x2 = 0;
    this.y1 = 0;
    this.y2 = 0;
  }
  f(x) {
    const y = this.b0 * x + this.b1 * this.x1 + this.b2 * this.x2 - this.a1 * this.y1 - this.a2 * this.y2;
    this.x2 = this.x1;
    this.x1 = x;
    this.y2 = this.y1;
    this.y1 = y;
    return y;
  }
};
var lowp = (f, q, sr2) => {
  const w = 2 * Math.PI * Math.min(f, sr2 * 0.45) / sr2, a = Math.sin(w) / 2 / q, c = Math.cos(w), n = 1 + a;
  return new Bi((1 - c) / 2 / n, (1 - c) / n, (1 - c) / 2 / n, -2 * c / n, (1 - a) / n);
};
var band = (f, q, sr2) => {
  const w = 2 * Math.PI * Math.min(f, sr2 * 0.45) / sr2, a = Math.sin(w) / 2 / q, c = Math.cos(w), n = 1 + a;
  return new Bi(a / n, 0, -a / n, -2 * c / n, (1 - a) / n);
};
var rand = (s) => () => {
  s = s + 1831565813 | 0;
  let t = Math.imul(s ^ s >>> 15, 1 | s);
  t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
  return ((t ^ t >>> 14) >>> 0) / 4294967296;
};
function render(v, rpm, load, sr2, sec = 0.85) {
  const N = v.fire.length, cyc = 120 / rpm * sr2, n = Math.max(6, Math.round(sec * sr2 / cyc)), L = Math.round(n * cyc), warm = Math.min(L, Math.ceil(0.28 * sr2)), R = rand(Math.round(rpm) * 7 + (load > 0.5 ? 1 : 0));
  const sc = 1 + (1 - load) * 1.6, amp = new Float32Array(n * N), jit = new Float32Array(n * N);
  for (let i = 0; i < n * N; i++) {
    amp[i] = 1 + (R() + R() - 1) * v.rough * sc * 1.5;
    jit[i] = (R() - 0.5) * 4e-3 * sc * (rpm < 1500 ? 1.4 : 1);
  }
  const own = v.fire.map(() => 1 + (R() - 0.5) * 0.16), noise = new Float32Array(L);
  {
    let b = 0;
    for (let i = 0; i < L; i++) {
      const w = R() * 2 - 1;
      b += (w - b) * 0.55;
      noise[i] = b * 1.5;
    }
  }
  const c = 480 + 70 * load, dly = v.fire.map((_, i) => Math.max(2, Math.round(v.run * (1 + v.odd * (i * 37 % 11 / 11 - 0.5) * 0.9) / c * sr2))), max = Math.max(...dly) * 2 + 4, B = v.fire.map(() => new Float32Array(max)), lpR = new Float32Array(N);
  const D = Math.round(v.pipe / (c * 0.86) * sr2), P = [new Float32Array(D * 2 + 1), new Float32Array(D * 2 + 1)], pl = [0, 0];
  let ip = 0;
  const a = Math.max(lerp(0.016, 85e-4, load) / (0.55 + v.edge * 0.6), 22e-5 * sr2 / cyc), lev = 0.1 + 0.9 * Math.pow(load, 0.8), str = 0.16 + 0.1 * (1 - load), drive = v.hot * (0.25 + load * 0.9);
  const lpA = lowp(lerp(v.lp[1], v.lp[0], load) * (0.72 + 0.5 * rpm / v.lim), 0.8, sr2), lpB = lowp(lerp(v.lp[1], v.lp[0], load) * 1.7, 0.62, sr2), res = v.res.map(([f, q]) => band(f, q, sr2)), in1 = band(v.inl[1], 1.5, sr2), in2 = band(v.inl[1] * 2.6, 1.8, sr2), tick = band(3100, 5, sr2), tick2 = band(5200, 6, sr2), dc = [0, 0];
  const out2 = new Float32Array(L);
  const wb = v.blow ? 2 * Math.PI * v.blow[0] * 2 * n / L : 0, mTick = v.mech * (0.5 + 0.5 * rpm / v.lim);
  for (let t = -warm; t < L; t++) {
    const T = (t + L) % L, cy = T / L * n;
    let bk0 = 0, bk1 = 0, air = 0, tk = 0;
    const nz = noise[T];
    for (let k = 0; k < N; k++) {
      let x = cy - v.fire[k];
      const ev = (Math.floor(x) % n + n) % n * N + k;
      x -= Math.floor(x);
      x -= jit[ev];
      if (x < 0) x += 1;
      const A = amp[ev] * own[k];
      let u = 0;
      if (x < 0.34) {
        const q = x / a, bl = q < 14 ? q * Math.exp(1 - q) : 0, st = x < 0.28 ? Math.sin(Math.PI * x / 0.28) : 0;
        u = A * lev * (bl + str * st) + nz * v.rush * (bl * 0.8 + st * 0.32) * (0.25 + lev) * A;
      }
      const b = B[k], d = dly[k], i0 = (t + warm) % max, r = b[(i0 - 2 * d + max * 4) % max];
      lpR[k] += (r - lpR[k]) * 0.62;
      const y2 = u - lpR[k] * (x < 0.3 ? 0.34 : 0.58);
      b[i0] = y2;
      const o = b[(i0 - d + max * 4) % max];
      if (v.bank[k]) bk1 += o;
      else bk0 += o;
      let z = x + 0.5;
      if (z >= 1) z -= 1;
      if (z < 0.26) air += Math.sin(Math.PI * z / 0.26) * A;
      if (x < 4e-3) tk += A;
      if (z < 3e-3) tk += 0.7 * A;
    }
    const X = [bk0 + bk1 * v.cross, bk1 + bk0 * v.cross];
    let y = 0;
    for (let j = 0; j < 2; j++) {
      const p = P[j], q = p[(ip + 1) % p.length];
      pl[j] += (q - pl[j]) * 0.5;
      const w = X[j] - pl[j] * 0.52;
      p[ip] = w;
      y += w;
    }
    ip = (ip + 1) % P[0].length;
    dc[0] += (y - dc[0]) * 25e-4;
    y -= dc[0];
    if (drive > 0.01) y = Math.tanh(y * drive * 0.55) / (drive * 0.55);
    let s = lpB.f(lpA.f(y));
    const base = s;
    for (let j = 0; j < res.length; j++) s += res[j].f(y) * v.res[j][2];
    s = s * 0.86 + (base - dc[1]) * 0.5;
    dc[1] = base;
    const ai = air * (0.35 + 0.65 * load) * (1 + nz * 0.5);
    s += (in1.f(ai) * 1.4 + in2.f(ai) * 0.8) * v.inl[0] * (0.2 + load) * 2.2;
    s += (tick.f(tk * (1 + nz)) + tick2.f(tk * nz) * 0.8) * mTick * 5;
    if (wb) s += (Math.sin(wb * T) + 0.4 * Math.sin(2 * wb * T) + 0.2 * Math.sin(3 * wb * T)) * v.blow[1] * (0.2 + load * 0.8) * (0.6 + 0.4 * rpm / v.lim);
    if (t >= 0) out2[t] = s;
  }
  let m = 0;
  for (let i = 0; i < L; i++) m += out2[i];
  m /= L;
  let pk = 0;
  for (let i = 0; i < L; i++) {
    out2[i] -= m;
    pk = Math.max(pk, Math.abs(out2[i]));
  }
  const g = 0.9 / (pk || 1);
  for (let i = 0; i < L; i++) out2[i] *= g;
  return out2;
}
var lerp = (a, b, t) => a + (b - a) * t;
function loud(x, sr2) {
  let l1 = 0, l2 = 0, e = 0;
  const k1 = 1 - Math.exp(-2 * Math.PI * 130 / sr2), k2 = 1 - Math.exp(-2 * Math.PI * 500 / sr2);
  for (let i = 0; i < x.length; i++) {
    l1 += (x[i] - l1) * k1;
    const h = x[i] - l1 * 0.8;
    l2 += (h - l2) * k2;
    const w = h - l2 * 0.45;
    e += w * w;
  }
  return Math.sqrt(e / x.length);
}
function loops(id, sr2 = 32e3) {
  const v = VOICES[id], lo = v.idle * 0.92, hi = v.lim * 1.02, n = Math.max(5, Math.min(9, Math.round(Math.log(hi / lo) / Math.log(1.34)) + 1)), out2 = [];
  for (let i = 0; i < n; i++) {
    const rpm = lo * Math.pow(hi / lo, i / (n - 1)), on = render(v, rpm, 1, sr2), off = render(v, rpm, 0.06, sr2), q = (rpm - lo) / (hi - lo), tg = Math.pow(10, (v.db - 22 + 15 * Math.pow(q, 0.7)) / 20);
    out2.push({ rpm, on, off, gOn: tg / loud(on, sr2), gOff: tg * lerp(0.75, 0.4, Math.min(1, q * 2)) / loud(off, sr2) });
  }
  return out2;
}

// test/motor.ts
var wav = (x, sr2) => {
  const b = Buffer.alloc(44 + x.length * 2);
  b.write("RIFF", 0);
  b.writeUInt32LE(36 + x.length * 2, 4);
  b.write("WAVEfmt ", 8);
  b.writeUInt32LE(16, 16);
  b.writeUInt16LE(1, 20);
  b.writeUInt16LE(1, 22);
  b.writeUInt32LE(sr2, 24);
  b.writeUInt32LE(sr2 * 2, 28);
  b.writeUInt16LE(2, 32);
  b.writeUInt16LE(16, 34);
  b.write("data", 36);
  b.writeUInt32LE(x.length * 2, 40);
  for (let i = 0; i < x.length; i++) b.writeInt16LE(Math.round(Math.max(-1, Math.min(1, x[i])) * 32767), 44 + i * 2);
  return b;
};
var [, , out, ...ids] = process.argv;
var sr = 32e3;
for (const id of ids.length ? ids : Object.keys(VOICES)) {
  const t0 = performance.now(), L = loops(id, sr), ms = performance.now() - t0;
  const T = 9, n = T * sr, y = new Float32Array(n), ph = L.map(() => 0), v = VOICES[id];
  for (let i = 0; i < n; i++) {
    const t = i / sr, up = t < 6, q = up ? t / 6 : Math.max(0, 1 - (t - 6) / 2.6), rpm = v.idle + (v.lim - v.idle) * Math.pow(q, 1.15), ld = up ? Math.min(1, 0.15 + t * 2) : Math.max(0, 1 - (t - 6) * 8);
    let k = 0;
    while (k < L.length - 2 && rpm > L[k + 1].rpm) k++;
    const w = Math.max(0, Math.min(1, Math.log(rpm / L[k].rpm) / Math.log(L[k + 1].rpm / L[k].rpm)));
    for (let j = 0; j < L.length; j++) {
      ph[j] += rpm / L[j].rpm;
      const g = j === k ? 1 - w : j === k + 1 ? w : 0;
      if (!g) continue;
      const X = L[j], p = ph[j] % X.on.length, a = Math.floor(p), f = p - a, b = (a + 1) % X.on.length;
      const p2 = ph[j] % X.off.length, a2 = Math.floor(p2), f2 = p2 - a2, b2 = (a2 + 1) % X.off.length;
      y[i] += g * ((X.on[a] * (1 - f) + X.on[b] * f) * X.gOn * ld + (X.off[a2] * (1 - f2) + X.off[b2] * f2) * X.gOff * (1 - ld));
    }
  }
  (0, import_node_fs.writeFileSync)(`${out}/m_${id}.wav`, wav(y, sr));
  console.log(id, L.length, "speeds", ms.toFixed(0) + " ms", "same length on/off", L.every((q) => q.on.length === q.off.length), "peak", y.reduce((a, q) => Math.max(a, Math.abs(q)), 0).toFixed(2));
}
