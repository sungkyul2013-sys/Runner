"use strict";

// test/lanes.ts
var import_fs = require("fs");

// ../node_modules/fflate/esm/index.mjs
var import_module = require("module");
var require2 = (0, import_module.createRequire)("/");
var _a;
var Worker;
var isMarkedAsUntransferable;
try {
  _a = require2("worker_threads"), Worker = _a.Worker, isMarkedAsUntransferable = _a.isMarkedAsUntransferable;
} catch (e) {
}
var u8 = Uint8Array;
var u16 = Uint16Array;
var i32 = Int32Array;
var fleb = new u8([
  0,
  0,
  0,
  0,
  0,
  0,
  0,
  0,
  1,
  1,
  1,
  1,
  2,
  2,
  2,
  2,
  3,
  3,
  3,
  3,
  4,
  4,
  4,
  4,
  5,
  5,
  5,
  5,
  0,
  /* unused */
  0,
  0,
  /* impossible */
  0
]);
var fdeb = new u8([
  0,
  0,
  0,
  0,
  1,
  1,
  2,
  2,
  3,
  3,
  4,
  4,
  5,
  5,
  6,
  6,
  7,
  7,
  8,
  8,
  9,
  9,
  10,
  10,
  11,
  11,
  12,
  12,
  13,
  13,
  /* unused */
  0,
  0
]);
var clim = new u8([16, 17, 18, 0, 8, 7, 9, 6, 10, 5, 11, 4, 12, 3, 13, 2, 14, 1, 15]);
var freb = function(eb, start) {
  var b2 = new u16(31);
  for (var i = 0; i < 31; ++i) {
    b2[i] = start += 1 << eb[i - 1];
  }
  var r = new i32(b2[30]);
  for (var i = 1; i < 30; ++i) {
    for (var j = b2[i]; j < b2[i + 1]; ++j) {
      r[j] = j - b2[i] << 5 | i;
    }
  }
  return { b: b2, r };
};
var _a = freb(fleb, 2);
var fl = _a.b;
var revfl = _a.r;
fl[28] = 258, revfl[258] = 28;
var _b = freb(fdeb, 0);
var fd = _b.b;
var revfd = _b.r;
var rev = new u16(32768);
for (i = 0; i < 32768; ++i) {
  x = (i & 43690) >> 1 | (i & 21845) << 1;
  x = (x & 52428) >> 2 | (x & 13107) << 2;
  x = (x & 61680) >> 4 | (x & 3855) << 4;
  rev[i] = ((x & 65280) >> 8 | (x & 255) << 8) >> 1;
}
var x;
var i;
var hMap = function(cd, mb, r) {
  var s = cd.length;
  var i = 0;
  var l = new u16(mb);
  for (; i < s; ++i) {
    if (cd[i])
      ++l[cd[i] - 1];
  }
  var le = new u16(mb);
  for (i = 1; i < mb; ++i) {
    le[i] = le[i - 1] + l[i - 1] << 1;
  }
  var co;
  if (r) {
    co = new u16(1 << mb);
    var rvb = 15 - mb;
    for (i = 0; i < s; ++i) {
      if (cd[i]) {
        var sv = i << 4 | cd[i];
        var r_1 = mb - cd[i];
        var v = le[cd[i] - 1]++ << r_1;
        for (var m = v | (1 << r_1) - 1; v <= m; ++v) {
          co[rev[v] >> rvb] = sv;
        }
      }
    }
  } else {
    co = new u16(s);
    for (i = 0; i < s; ++i) {
      if (cd[i]) {
        co[i] = rev[le[cd[i] - 1]++] >> 15 - cd[i];
      }
    }
  }
  return co;
};
var flt = new u8(288);
for (i = 0; i < 144; ++i)
  flt[i] = 8;
var i;
for (i = 144; i < 256; ++i)
  flt[i] = 9;
var i;
for (i = 256; i < 280; ++i)
  flt[i] = 7;
var i;
for (i = 280; i < 288; ++i)
  flt[i] = 8;
var i;
var fdt = new u8(32);
for (i = 0; i < 32; ++i)
  fdt[i] = 5;
var i;
var flrm = /* @__PURE__ */ hMap(flt, 9, 1);
var fdrm = /* @__PURE__ */ hMap(fdt, 5, 1);
var max = function(a) {
  var m = a[0];
  for (var i = 1; i < a.length; ++i) {
    if (a[i] > m)
      m = a[i];
  }
  return m;
};
var bits = function(d, p, m) {
  var o = p / 8 | 0;
  return (d[o] | d[o + 1] << 8) >> (p & 7) & m;
};
var bits16 = function(d, p) {
  var o = p / 8 | 0;
  return (d[o] | d[o + 1] << 8 | d[o + 2] << 16) >> (p & 7);
};
var shft = function(p) {
  return (p + 7) / 8 | 0;
};
var slc = function(v, s, e) {
  if (s == null || s < 0)
    s = 0;
  if (e == null || e > v.length)
    e = v.length;
  return new u8(v.subarray(s, e));
};
var ec = [
  "unexpected EOF",
  "invalid block type",
  "invalid length/literal",
  "invalid distance",
  "stream finished",
  "no stream handler",
  ,
  // determined by compression function
  "no callback",
  "invalid UTF-8 data",
  "extra field too long",
  "date not in range 1980-2099",
  "filename too long",
  "stream finishing",
  "invalid zip data"
  // determined by unknown compression method
];
var err = function(ind, msg, nt) {
  var e = new Error(msg || ec[ind]);
  e.code = ind;
  if (Error.captureStackTrace)
    Error.captureStackTrace(e, err);
  if (!nt)
    throw e;
  return e;
};
var inflt = function(dat, st2, buf, dict) {
  var sl = dat.length, dl = dict ? dict.length : 0;
  if (!sl || st2.f && !st2.l)
    return buf || new u8(0);
  var noBuf = !buf;
  var resize = noBuf || st2.i != 2;
  var noSt = st2.i;
  if (noBuf)
    buf = new u8(sl * 3);
  var cbuf = function(l2) {
    var bl = buf.length;
    if (l2 > bl) {
      var nbuf = new u8(Math.max(bl * 2, l2));
      nbuf.set(buf);
      buf = nbuf;
    }
  };
  var final = st2.f || 0, pos = st2.p || 0, bt = st2.b || 0, lm = st2.l, dm = st2.d, lbt = st2.m, dbt = st2.n;
  var tbts = sl * 8;
  do {
    if (!lm) {
      final = bits(dat, pos, 1);
      var type = bits(dat, pos + 1, 3);
      pos += 3;
      if (!type) {
        var s = shft(pos) + 4, l = dat[s - 4] | dat[s - 3] << 8, t = s + l;
        if (t > sl) {
          if (noSt)
            err(0);
          break;
        }
        if (resize)
          cbuf(bt + l);
        buf.set(dat.subarray(s, t), bt);
        st2.b = bt += l, st2.p = pos = t * 8, st2.f = final;
        continue;
      } else if (type == 1)
        lm = flrm, dm = fdrm, lbt = 9, dbt = 5;
      else if (type == 2) {
        var hLit = bits(dat, pos, 31) + 257, hcLen = bits(dat, pos + 10, 15) + 4;
        var tl = hLit + bits(dat, pos + 5, 31) + 1;
        pos += 14;
        var ldt = new u8(tl);
        var clt = new u8(19);
        for (var i = 0; i < hcLen; ++i) {
          clt[clim[i]] = bits(dat, pos + i * 3, 7);
        }
        pos += hcLen * 3;
        var clb = max(clt), clbmsk = (1 << clb) - 1;
        var clm = hMap(clt, clb, 1);
        for (var i = 0; i < tl; ) {
          var r = clm[bits(dat, pos, clbmsk)];
          pos += r & 15;
          var s = r >> 4;
          if (s < 16) {
            ldt[i++] = s;
          } else {
            var c = 0, n = 0;
            if (s == 16)
              n = 3 + bits(dat, pos, 3), pos += 2, c = ldt[i - 1];
            else if (s == 17)
              n = 3 + bits(dat, pos, 7), pos += 3;
            else if (s == 18)
              n = 11 + bits(dat, pos, 127), pos += 7;
            while (n--)
              ldt[i++] = c;
          }
        }
        var lt = ldt.subarray(0, hLit), dt = ldt.subarray(hLit);
        lbt = max(lt);
        dbt = max(dt);
        lm = hMap(lt, lbt, 1);
        dm = hMap(dt, dbt, 1);
      } else
        err(1);
      if (pos > tbts) {
        if (noSt)
          err(0);
        break;
      }
    }
    if (resize)
      cbuf(bt + 131072);
    var lms = (1 << lbt) - 1, dms = (1 << dbt) - 1;
    var lpos = pos;
    for (; ; lpos = pos) {
      var c = lm[bits16(dat, pos) & lms], sym = c >> 4;
      pos += c & 15;
      if (pos > tbts) {
        if (noSt)
          err(0);
        break;
      }
      if (!c)
        err(2);
      if (sym < 256)
        buf[bt++] = sym;
      else if (sym == 256) {
        lpos = pos, lm = null;
        break;
      } else {
        var add = sym - 254;
        if (sym > 264) {
          var i = sym - 257, b2 = fleb[i];
          add = bits(dat, pos, (1 << b2) - 1) + fl[i];
          pos += b2;
        }
        var d = dm[bits16(dat, pos) & dms], dsym = d >> 4;
        if (!d)
          err(3);
        pos += d & 15;
        var dt = fd[dsym];
        if (dsym > 3) {
          var b2 = fdeb[dsym];
          dt += bits16(dat, pos) & (1 << b2) - 1, pos += b2;
        }
        if (pos > tbts) {
          if (noSt)
            err(0);
          break;
        }
        if (resize)
          cbuf(bt + 131072);
        var end = bt + add;
        if (bt < dt) {
          var shift = dl - dt, dend = Math.min(dt, end);
          if (shift + bt < 0)
            err(3);
          for (; bt < dend; ++bt)
            buf[bt] = dict[shift + bt];
        }
        for (; bt < end; ++bt)
          buf[bt] = buf[bt - dt];
      }
    }
    st2.l = lm, st2.p = lpos, st2.b = bt, st2.f = final;
    if (lm)
      final = 1, st2.m = lbt, st2.d = dm, st2.n = dbt;
  } while (!final);
  return bt != buf.length && noBuf ? slc(buf, 0, bt) : buf.subarray(0, bt);
};
var et = /* @__PURE__ */ new u8(0);
function inflateSync(data, opts) {
  return inflt(data, { i: 2 }, opts && opts.out, opts && opts.dictionary);
}
var td = typeof TextDecoder != "undefined" && /* @__PURE__ */ new TextDecoder();
var tds = 0;
try {
  td.decode(et, { stream: true });
  tds = 1;
} catch (e) {
}

// src/world/codec.ts
function b64(s) {
  const F = Uint8Array.fromBase64;
  if (F) return F.call(Uint8Array, s);
  const bin = atob(s), n = bin.length, a = new Uint8Array(n);
  for (let i = 0; i < n; i++) a[i] = bin.charCodeAt(i);
  return a;
}

// src/world/sunk.ts
var CEIL = [5.4, 5.4, 5.4, 5.2, 4.8, 4.4, 4.1];
var GUT = 0.55;
var REACH = 320;
var ways = /* @__PURE__ */ new WeakMap();
var len = (e) => {
  let L = 0;
  for (let i = 1; i < e.x.length; i++) L += Math.hypot(e.x[i] - e.x[i - 1], e.z[i] - e.z[i - 1]);
  return L;
};
function mouths(C) {
  const had = ways.get(C);
  if (had) return had;
  const D = new Float32Array(C.edges.length * 2).fill(1e9), Q = [];
  ways.set(C, D);
  const put = (a, d) => {
    if (d < D[a]) {
      D[a] = d;
      Q.push(a);
    }
  };
  for (const e of C.edges) if (e.f === 2) for (const q of [0, 1]) {
    const A = arms(C, e.id * 2 + q), out = A.filter((a) => C.edges[a >> 1].f !== 2);
    if (!out.length && A.length > 1) continue;
    put(e.id * 2 + q, 0);
    for (const a of out) put(a, 0);
  }
  while (Q.length) {
    let b2 = 0;
    for (let i = 1; i < Q.length; i++) if (D[Q[i]] < D[Q[b2]]) b2 = i;
    const a = Q[b2];
    Q[b2] = Q[Q.length - 1];
    Q.pop();
    const e = C.edges[a >> 1], d = D[a] + len(e), o = a ^ 1;
    if (d >= REACH || d >= D[o]) continue;
    D[o] = d;
    for (const c of arms(C, o)) if (c !== o && C.edges[c >> 1].f === 2 === (e.f === 2)) put(c, d);
  }
  return D;
}
var leads = (C, e) => {
  if (e.f === 2) return false;
  const D = mouths(C);
  return D[e.id * 2] < REACH || D[e.id * 2 + 1] < REACH;
};
var run = (l) => {
  const n = l.x.length, S = new Float32Array(n);
  for (let i = 1; i < n; i++) S[i] = S[i - 1] + Math.hypot(l.x[i] - l.x[i - 1], l.z[i] - l.z[i - 1]);
  return S;
};
var side = (l) => {
  const n = l.x.length, X = new Float32Array(n), Z = new Float32Array(n);
  for (let i = 0; i < n; i++) {
    const a = Math.max(0, i - 1), b2 = Math.min(n - 1, i + 1);
    let dx = l.x[b2] - l.x[a], dz = l.z[b2] - l.z[a];
    if (!i) {
      dx = l.t[0];
      dz = l.t[1];
    } else if (i === n - 1) {
      dx = l.t[2];
      dz = l.t[3];
    }
    const m = Math.hypot(dx, dz) || 1;
    X[i] = -dz / m;
    Z[i] = dx / m;
  }
  return [X, Z];
};
var Pieces = class {
  constructor() {
    this.G = /* @__PURE__ */ new Map();
    this.P = [];
    this.size = 0;
  }
  /** one straight piece: owner, half width, ends */
  add(id, w, ax, az, ay, bx, bz, by) {
    const o = this.P.length;
    this.P.push(id, w, ax, az, ay, bx - ax, bz - az, by - ay);
    this.size++;
    for (let j = Math.floor((Math.min(az, bz) - w) / 32); j <= Math.floor((Math.max(az, bz) + w) / 32); j++) for (let i = Math.floor((Math.min(ax, bx) - w) / 32); i <= Math.floor((Math.max(ax, bx) + w) / 32); i++) {
      const k = (j + 512) * 1024 + i + 512, l = this.G.get(k);
      if (l) l.push(o);
      else this.G.set(k, [o]);
    }
  }
  /** every piece that covers the point: owner and height there. Ends when f says so */
  at(x, z, f) {
    const l = this.G.get((Math.floor(z / 32) + 512) * 1024 + Math.floor(x / 32) + 512), P = this.P;
    if (l) for (const o of l) {
      const px = x - P[o + 2], pz = z - P[o + 3], dx = P[o + 5], dz = P[o + 6], t = Math.max(0, Math.min(1, (px * dx + pz * dz) / (dx * dx + dz * dz + 1e-9))), u = px - dx * t, v = pz - dz * t, w = P[o + 1];
      if (u * u + v * v <= w * w && f(P[o], P[o + 4] + P[o + 7] * t)) return;
    }
  }
};
var Deep = class {
  constructor(C) {
    this.C = C;
    this.P = new Pieces();
    /** the next pieces of the same road are not neighbours, even round a bend */
    this.of = -1;
    this.mate = [];
    this.up = 0;
  }
  road(id, l, w, on) {
    for (let q = 0; q < l.x.length - 1; q++) if (on(q) || on(q + 1)) this.P.add(id, w, l.x[q], l.z[q], l.y[q], l.x[q + 1], l.z[q + 1], l.y[q + 1]);
  }
  /** another road below ground at about this height? 0 none, 1 in an open cut, 2 in a tunnel */
  beside(x, z, y, own, lim = 2.4) {
    if (this.of !== own) {
      this.of = own;
      this.mate = [0, 1].map((q) => {
        const A = arms(this.C, own * 2 + q);
        return A.length === 2 ? (A[0] >> 1 === own ? A[1] : A[0]) >> 1 : -1;
      });
    }
    let r = 0, b2 = lim;
    this.P.at(x, z, (id, Y) => {
      if (id === own || id === this.mate[0] || id === this.mate[1] || Math.abs(Y - y) >= b2) return;
      b2 = Math.abs(Y - y);
      this.up = Y - y;
      r = this.C.edges[id].f === 2 ? 2 : 1;
    });
    return r;
  }
  /** how far from the edge of the carriageway the next road below ground begins, what it is and how much higher it lies */
  gap(x, z, nx, nz, w, y, own) {
    for (let d = 0.3; d < 4.6; d += 0.4) {
      const k = this.beside(x + nx * (w + d), z + nz * (w + d), y, own, 6);
      if (k) return [d, k, this.up];
    }
    return [9, 0, 0];
  }
};
function sunk(C, nigh, ox, oz, g, lots) {
  const D = mouths(C);
  let any = false;
  for (const id of nigh) if (C.edges[id].f === 2 || leads(C, C.edges[id])) {
    any = true;
    break;
  }
  if (!any) return null;
  const land = (x, z) => {
    const y = g.at(x, z), [h, a] = lots.at(x, z), t = a > 0.985 ? 1 : a * a * (3 - 2 * a);
    return a > 0 ? y + (h - y) * t : y;
  }, ras = new Deep(C), slots = /* @__PURE__ */ new Map(), hit = (x, z) => x > -90 && z > -90 && x < CH + 90 && z < CH + 90;
  const own = [], way = /* @__PURE__ */ new Map(), go = [];
  for (const id of nigh) {
    const e = C.edges[id], l = line(e, ox, oz, g, C), n = l.x.length, w = halfW(e.c, e.one, e.link);
    if (e.f === 2) {
      if (l.x.some((x, i) => hit(x, l.z[i]))) ras.road(id, l, w, () => true);
      continue;
    }
    if (!leads(C, e)) continue;
    const [nx, nz] = side(l), deep = (i) => {
      const o = w + GUT + 1.2;
      return Math.max(g.at(l.x[i] + nx[i] * o, l.z[i] + nz[i] * o), g.at(l.x[i] - nx[i] * o, l.z[i] - nz[i] * o)) - l.y[i];
    };
    way.set(id, { e, l, S: run(l), on: new Uint8Array(n), deep, w });
    for (const q of [0, 1]) if (D[id * 2 + q] === 0) go.push([id * 2 + q, 0]);
  }
  const seen = /* @__PURE__ */ new Set();
  while (go.length) {
    const [a, d0] = go.shift(), W = way.get(a >> 1);
    if (!W || seen.has(a)) continue;
    seen.add(a);
    const n = W.S.length, L = W.S[n - 1], q = a & 1, lim = W.e.f ? 14 : REACH;
    let end = true;
    for (let j = 0; j < n; j++) {
      const i = q ? n - 1 - j : j, d = d0 + (q ? L - W.S[i] : W.S[i]);
      if (d > lim || d > 5 && W.deep(i) < 0.35) {
        end = false;
        break;
      }
      W.on[i] = 1;
    }
    if (end) {
      for (const b2 of arms(C, a ^ 1)) if (b2 !== (a ^ 1) && C.edges[b2 >> 1].f !== 2) go.push([b2, d0 + L]);
    }
  }
  for (const [id, W] of way) {
    if (!W.on.includes(1) || !W.l.x.some((x, i) => hit(x, W.l.z[i]))) continue;
    own.push([W.e, W.l, W.on]);
    ras.road(id, W.l, W.w, (i) => W.on[i] === 1);
  }
  for (const [e, l, on] of own) {
    const n = l.x.length, w = halfW(e.c, e.one, e.link), [nx, nz] = side(l), s = { l: new Float32Array(n), r: new Float32Array(n), tl: new Float32Array(n).fill(NaN), tr: new Float32Array(n).fill(NaN), wl: new Float32Array(n), wr: new Float32Array(n) };
    slots.set(e.id, s);
    for (let i = 0; i < n; i++) if (on[i]) for (const sg of [-1, 1]) {
      const y = l.y[i] + l.k[i] * sg * w, [gap, k, up] = ras.gap(l.x[i], l.z[i], nx[i] * sg, nz[i] * sg, w, y, e.id), wx = w + Math.max(0.1, Math.min(GUT, (gap - 0.32) / 2));
      const c = k === 1 ? Math.max(wx + 0.2, w + gap / 2 + 0.25) : wx + 0.2, T = k === 1 ? up > 0.3 ? y + up + 0.15 : NaN : land(l.x[i] + nx[i] * sg * (w + GUT + 1.2), l.z[i] + nz[i] * sg * (w + GUT + 1.2));
      if (sg < 0) {
        s.l[i] = c;
        s.tl[i] = T;
        s.wl[i] = wx;
      } else {
        s.r[i] = c;
        s.tr[i] = T;
        s.wr[i] = wx;
      }
    }
  }
  return { slots, ras, land, D };
}
function walls(l, s, w, code, sd, put, I, wl) {
  const n = l.x.length, S = run(l), [nx, nz] = side(l);
  for (const sg of [-1, 1]) {
    const c = sg < 0 ? s.l : s.r, T = sg < 0 ? s.tl : s.tr, WX = sg < 0 ? s.wl : s.wr;
    let p = -1, pw = -1, ps = -1, q0 = null;
    for (let i = 0; i < n; i++) {
      if (!c[i]) {
        p = pw = ps = -1;
        q0 = null;
        continue;
      }
      const at2 = (o2) => [l.x[i] + nx[i] * sg * o2, l.z[i] + nz[i] * sg * o2], y = l.y[i] + l.k[i] * sg * w + 0.02, open = Number.isNaN(T[i]), wx = open ? c[i] + 0.1 : WX[i], a = at2(w), b2 = at2(wx), st2 = S[i] % 2e3;
      const v = put(a[0], y - 0.03, a[1], 0, 0, st2, 0, 205, code, 1, sd);
      put(a[0], y + 0.15, a[1], 0.15, 0, st2, 0, 205, code, 1, sd);
      put(b2[0], y + 0.15, b2[1], wx - w, 0, st2, 0, 205, code, 1, sd);
      if (p >= 0) for (let q = 0; q < 2; q++) I.push(p + q, v + q, v + q + 1, p + q, v + q + 1, p + q + 1);
      p = v;
      if (open) {
        q0 = null;
        const u2 = put(b2[0], y + 0.15, b2[1], 2.6, 9, st2, 0, 204, code, 1, sd);
        put(b2[0], y - 2.5, b2[1], 0, 9, st2, 0, 204, code, 1, sd);
        if (ps >= 0) I.push(ps, u2, u2 + 1, ps, u2 + 1, ps + 1);
        ps = u2;
        pw = -1;
        continue;
      }
      ps = -1;
      const dep = T[i] - y, ph = dep > 0.5 ? 0.25 + 0.8 * Math.min(1, (dep - 0.5) / 0.7) : 0.12, top = Math.max(T[i], y + 0.2) + ph, H2 = top - y, o = at2(wx + 0.32), u = put(b2[0], y + 0.1, b2[1], 0.1, H2, st2, ph, 204, code, 1, sd);
      put(b2[0], top, b2[1], H2, H2, st2, ph, 204, code, 1, sd);
      put(b2[0], top, b2[1], H2 + 0.02, H2, st2, ph, 204, code, 1, sd);
      put(o[0], top, o[1], H2 + 0.34, H2, st2, ph, 204, code, 1, sd);
      put(o[0], top, o[1], H2, H2, st2, ph, 204, code, 1, sd);
      put(o[0], Math.min(top - ph, T[i]) - 0.8, o[1], H2 - ph - 0.8, H2, st2, ph, 204, code, 1, sd);
      if (pw >= 0) for (const q of [0, 2, 4]) I.push(pw + q, u + q, u + q + 1, pw + q, u + q + 1, pw + q + 1);
      const m = at2(wx + 0.16);
      if (q0 && (dep > 0.3 || q0[3] > 0.3)) wl.push(q0[0], q0[1], m[0], m[1], Math.min(q0[2], y) - 0.5, Math.max(q0[4], top));
      q0 = [m[0], m[1], y, dep, top];
      pw = u;
    }
  }
}
function tube(C, e, l, K, over, code, sd, put, I, wl) {
  const w = halfW(e.c, e.one, e.link), W = w + 0.75, n = l.x.length, S = run(l), L = S[n - 1], [nx, nz] = side(l), D0 = K.D[e.id * 2], D1 = K.D[e.id * 2 + 1], H2 = new Float32Array(n).fill(CEIL[e.c]);
  for (let i = 0; i < n; i++) {
    const m = i < n - 1 ? Math.max(1, Math.ceil((S[i + 1] - S[i]) / 4)) : 1;
    for (let q = 0; q < m; q++) {
      const f = q / m, j = Math.min(n - 1, i + 1), x = l.x[i] + (l.x[j] - l.x[i]) * f, z = l.z[i] + (l.z[j] - l.z[i]) * f, y = l.y[i] + (l.y[j] - l.y[i]) * f;
      let r = 1e9;
      for (const o of [-W * 0.8, 0, W * 0.8]) {
        const X = x + nx[i] * o, Z = z + nz[i] * o;
        r = Math.min(r, K.land(X, Z) - y, over(X, Z, y + 2.2) - y);
      }
      r = Math.max(2.5, r - 0.4);
      if (f < 1) H2[i] = Math.min(H2[i], r);
      if (f > 0) H2[j] = Math.min(H2[j], r);
    }
  }
  const TH = [0, 0.32, 0.62, 0.9, 1.18], pw = 2 / 3;
  let p = -1, open0 = [false, false], q0 = null;
  const ends = [];
  for (let i = 0; i < n; i++) {
    let v02 = function(i2) {
      return (t, yy, u, v, kind) => {
        const a = put(l.x[i2] + nx[i2] * t, l.y[i2] + l.k[i2] * Math.max(-w, Math.min(w, t)) + yy, l.z[i2] + nz[i2] * t, u, v, S[i2] % 2e3, dm, kind, code, 0, sd);
        if (first < 0) first = a;
        return a;
      };
    };
    var v0 = v02;
    const Wd = [-1, 1].map((sg) => {
      const [gap, k] = K.ras.gap(l.x[i], l.z[i], nx[i] * sg, nz[i] * sg, w, l.y[i], e.id);
      return k ? w + Math.max(0.1, Math.min(0.75, (gap - 0.32) / 2)) : W;
    }), h = H2[i], y1 = h * 0.5, dm = Math.min(120, D0 + S[i], D1 + L - S[i]), st2 = S[i] % 2e3, y = l.y[i], base = v02(i);
    let first = -1;
    const open = [-1, 1].map((sg) => K.ras.beside(l.x[i] + nx[i] * sg * (W + 0.4), l.z[i] + nz[i] * sg * (W + 0.4), y, e.id) === 2);
    if (i === 0 || i === n - 1) ends.push(h, Wd[0], Wd[1]);
    for (const sg of [-1, 1]) {
      const W2 = Wd[sg < 0 ? 0 : 1];
      base(sg * w, -0.03, 0, 0, 205);
      base(sg * w, 0.18, 0.18, 0, 205);
      base(sg * W2, 0.18, 0.93, 0, 205);
      base(sg * W2, 0.16, 0.16, -sg, 208);
      base(sg * W2, y1, y1, -sg, 208);
      for (const t of TH) {
        const cx = Math.cos(t) ** pw, cy = Math.sin(t) ** pw, X = W2 * cx, Y = y1 + (h - y1) * cy, gx = Math.cos(t) ** (2 - pw) / W2, gy = Math.sin(t) ** (2 - pw) / (h - y1), m = Math.hypot(gx, gy) || 1;
        base(sg * X, Y, sg * cx * 10, -sg * gx / m, 206);
      }
      base(0, h, 0, 0, 206);
    }
    if (p >= 0) for (const s of [0, 1]) {
      const o = s * 11, shut = !(open[s] && open0[s]);
      for (const q of shut ? [0, 1, 3, 5, 6, 7, 8, 9] : [8, 9]) I.push(p + o + q, first + o + q, first + o + q + 1, p + o + q, first + o + q + 1, p + o + q + 1);
    }
    const at2 = [-1, 1].map((sg, s) => [l.x[i] + nx[i] * sg * (Wd[s] + 0.12), l.z[i] + nz[i] * sg * (Wd[s] + 0.12)]);
    if (q0) {
      for (const s of [0, 1]) if (!(open[s] && open0[s])) wl.push(q0[s * 2], q0[s * 2 + 1], at2[s][0], at2[s][1], Math.min(y, q0[4]) - 1, Math.max(y, q0[4]) + 4.5);
    }
    q0 = [at2[0][0], at2[0][1], at2[1][0], at2[1][1], y];
    open0 = open;
    p = first;
  }
  return ends;
}
function mouth(l, q, w, h, Wl, Wr, half, land, code, sd, put, I, out) {
  const n = l.x.length, i = q ? n - 1 : 0, dx = q ? -l.t[2] : l.t[0], dz = q ? -l.t[3] : l.t[1], rx = -dz, rz = dx, x = l.x[i], z = l.z[i], y = l.y[i], W = Math.max(Wl, Wr), k = l.k[i] * (q ? -1 : 1), y1 = h * 0.5;
  let T = y + h + 0.8;
  for (const o of [-W, 0, W]) T = Math.max(T, Math.min(land(x + dx * 2 + rx * o, z + dz * 2 + rz * o) + 1, y + h + 5));
  const yt = T - y;
  const P = [[-Wl, -0.4]], Q = [0, 0.32, 0.62, 0.9, 1.18].map((t) => [Math.cos(t) ** (2 / 3), y1 + (h - y1) * Math.sin(t) ** (2 / 3)]);
  for (const [c, s] of Q) P.push([-Wl * c, s]);
  P.push([0, h]);
  for (let j = Q.length - 1; j >= 0; j--) P.push([Wr * Q[j][0], Q[j][1]]);
  P.push([Wr, -0.4]);
  const v = (t, yy, d, e) => put(x + rx * t + dx * d, y + yy + k * Math.max(-w, Math.min(w, t)), z + rz * t + dz * d, e, yy, t, yt - yy, 207, code, 0, sd);
  const quad = (a, b2, c, d) => I.push(a, b2, c, a, c, d);
  const [A, B2] = [-Math.max(half[0], Wl + 0.3), Math.max(half[1], Wr + 0.3)];
  quad(v(A, -0.4, 0, -Wl - A), v(-Wl, -0.4, 0, 0), v(-Wl, yt, 0, 0), v(A, yt, 0, -Wl - A));
  quad(v(Wr, -0.4, 0, 0), v(B2, -0.4, 0, B2 - Wr), v(B2, yt, 0, B2 - Wr), v(Wr, yt, 0, 0));
  for (let j = 1; j < P.length - 2; j++) {
    const a = P[j], b2 = P[j + 1];
    quad(v(a[0], a[1], 0, 0), v(b2[0], b2[1], 0, 0), v(b2[0], yt, 0, yt - b2[1]), v(a[0], yt, 0, yt - a[1]));
  }
  quad(v(A, yt, 0, 9), v(B2, yt, 0, 9), v(B2, yt, 1.3, 9), v(A, yt, 1.3, 9));
  quad(v(A, yt, 1.3, 9), v(B2, yt, 1.3, 9), v(B2, yt - 2.2, 1.3, 9), v(A, yt - 2.2, 1.3, 9));
  for (const s of [A, B2]) quad(v(s, -0.4, 0, 9), v(s, yt, 0, 9), v(s, yt, 1.3, 9), v(s, -0.4, 1.3, 9));
  const j1 = q ? i - 1 : i + 1, gr = (l.y[j1] - y) / (Math.hypot(l.x[j1] - x, l.z[j1] - z) || 1);
  quad(v(-Wl - 0.1, -0.05 - gr * 0.6, -0.6, 0), v(Wr + 0.1, -0.05 - gr * 0.6, -0.6, 0), v(Wr + 0.1, -0.05 + gr * 0.6, 0.6, 0), v(-Wl - 0.1, -0.05 + gr * 0.6, 0.6, 0));
  for (const s of [-Wl - 0.1, Wr + 0.1]) quad(v(s, -0.4, -0.4, 0), v(s, 0.5, -0.4, 0), v(s, 0.5, 0.4, 0), v(s, -0.4, 0.4, 0));
  out.push(x, y, z, dx, dz, W, h, T);
}

// src/world/line.ts
var SG = [38, 38, 32, 26, 20, 13, 9];
var SD = [18, 16, 14, 12, 10, 8, 6];
var VD = [25, 23, 20, 16, 13, 9, 7];
var ONE = 3.5;
var nets = /* @__PURE__ */ new WeakMap();
var memos = /* @__PURE__ */ new WeakMap();
var kkey = (x, z) => (Math.round(x * 2) + 4e3) * 65536 + Math.round(z * 2) + 4e3;
var memo = (g) => {
  let m = memos.get(g);
  if (!m) memos.set(g, m = { p: /* @__PURE__ */ new Map(), k: /* @__PURE__ */ new Map(), l: /* @__PURE__ */ new Map() });
  return m;
};
var rank = (e) => e.c + (e.link ? 0.5 : 0);
var st = (t) => {
  t = Math.max(0, Math.min(1, t));
  return t * t * (3 - 2 * t);
};
function net(C) {
  const had = nets.get(C);
  if (had) return had;
  const at2 = /* @__PURE__ */ new Map(), mate = new Int32Array(C.edges.length * 2).fill(-1);
  for (const e of C.edges) for (const q of [0, 1]) {
    const i = q ? e.x.length - 1 : 0, k = kkey(e.x[i], e.z[i]), l = at2.get(k);
    if (l) l.push(e.id * 2 + q);
    else at2.set(k, [e.id * 2 + q]);
  }
  const dir = (m) => {
    const e = C.edges[m >> 1], n = e.x.length, s = m & 1 ? -1 : 1;
    let i = m & 1 ? n - 1 : 0;
    const x = e.x[i], z = e.z[i];
    let X = 0, Z = 0;
    do {
      i += s;
      X = e.x[i] - x;
      Z = e.z[i] - z;
    } while (X * X + Z * Z < 100 && i + s >= 0 && i + s < n);
    const l = Math.hypot(X, Z) || 1;
    return [X / l, Z / l];
  };
  for (const A of at2.values()) {
    if (A.length < 2) continue;
    const D = A.map(dir), P = [];
    for (let i = 0; i < A.length; i++) for (let j = i + 1; j < A.length; j++) {
      const c = -(D[i][0] * D[j][0] + D[i][1] * D[j][1]), a = C.edges[A[i] >> 1], b2 = C.edges[A[j] >> 1];
      if (c > 0.64 && a.f !== 2 && b2.f !== 2) P.push([(1 - c) * 3 + Math.abs(rank(a) - rank(b2)) * 0.35, i, j]);
    }
    P.sort((a, b2) => a[0] - b2[0] || a[1] - b2[1] || a[2] - b2[2]);
    const used = /* @__PURE__ */ new Set();
    for (const [, i, j] of P) if (!used.has(i) && !used.has(j)) {
      used.add(i).add(j);
      mate[A[i]] = A[j];
      mate[A[j]] = A[i];
    }
  }
  const N = { at: at2, mate, bend: /* @__PURE__ */ new Map() };
  nets.set(C, N);
  return N;
}
var arms = (C, m) => {
  const e = C.edges[m >> 1], i = m & 1 ? e.x.length - 1 : 0;
  return net(C).at.get(kkey(e.x[i], e.z[i])) ?? [];
};
var DEV = [3, 3, 2.2, 1.9, 1.5, 1, 0.8];
var reach = (h, s, hw, c) => s < 2e-3 ? Math.min(h, 1) : Math.min(h, Math.max(2 * DEV[c] / s, (hw + 2.5) * s / Math.sqrt(Math.max(1e-4, 1 - s * s))));
function bendAt(C, m) {
  const N = net(C), e = C.edges[m >> 1], i0 = m & 1 ? e.x.length - 1 : 0, vx = e.x[i0], vz = e.z[i0], K = kkey(vx, vz), had = N.bend.get(K);
  if (had) return had;
  const B2 = { x: vx, z: vz, t: /* @__PURE__ */ new Map() }, P = [];
  const out = (q) => {
    const r = C.edges[q >> 1], n = r.x.length, i = q & 1 ? n - 1 : 0, s = q & 1 ? -1 : 1, x = r.x[i + s] - vx, z = r.z[i + s] - vz, l = Math.hypot(x, z) || 1e-6;
    return [x / l, z / l, l];
  };
  for (const q of N.at.get(K) ?? []) {
    const o = N.mate[q];
    if (o <= q) continue;
    const a = C.edges[q >> 1], b2 = C.edges[o >> 1], u = out(q), v = out(o), s = Math.min(1, Math.hypot(u[0] + v[0], u[1] + v[1]) / 2), d = reach(Math.min(u[2], v[2]) / 2, s, Math.max(halfW(a.c, a.one, a.link), halfW(b2.c, b2.one, b2.link)), Math.min(a.c, b2.c));
    P.push([rank(a) + rank(b2) + s * 0.01, q, o, u[0], u[1], v[0], v[1], d, s]);
  }
  P.sort((a, b2) => a[0] - b2[0]);
  P.forEach(([, q, o, ux, uz, wx, wz, d], i) => {
    if (!i) {
      B2.x += (ux + wx) * d * 0.25;
      B2.z += (uz + wz) * d * 0.25;
    }
    const tx = ux - wx, tz = uz - wz, l = Math.hypot(tx, tz) || 1;
    B2.t.set(q, [tx / l, tz / l, d]);
    B2.t.set(o, [-tx / l, -tz / l, d]);
  });
  N.bend.set(K, B2);
  return B2;
}
var endY = (C, m, g, ox, oz) => {
  const e = C.edges[m >> 1], i = m & 1 ? e.x.length - 1 : 0;
  return e.y ? e.y[i] : g.at(e.x[i] - ox, e.z[i] - oz);
};
function run2(C, N, m, g, ox, oz, t, d, n, put) {
  let i = 0;
  for (let hop = 0; hop < 60 && i < n; hop++) {
    const e = C.edges[m >> 1], q = m & 1, M = e.x.length, s = q ? -1 : 1;
    let l = 0;
    for (let j = q ? M - 1 : 0, c = 0; c < M - 1 && i < n; c++, j += s) {
      const dx = e.x[j + s] - e.x[j], dz = e.z[j + s] - e.z[j], w = Math.hypot(dx, dz);
      while (i < n && t <= l + w + 1e-6) {
        const a = w ? (t - l) / w : 0;
        put(i++, e.y ? e.y[j] + (e.y[j + s] - e.y[j]) * a : g.at(e.x[j] + dx * a - ox, e.z[j] + dz * a - oz));
        t += d;
      }
      l += w;
    }
    if (i >= n) break;
    t -= l;
    const o = N.mate[m ^ 1];
    if (o < 0 || Math.abs(endY(C, m ^ 1, g, ox, oz) - endY(C, o, g, ox, oz)) > ONE) break;
    m = o;
  }
  return i;
}
function prof(C, e, g, ox, oz) {
  const P = memo(g).p, had = P.get(e.id);
  if (had) return had;
  const N = net(C), sg = (e.y ? SD : SG)[e.c] * (e.link ? 0.7 : 1);
  let L = 0;
  for (let i = 1; i < e.x.length; i++) L += Math.hypot(e.x[i] - e.x[i - 1], e.z[i] - e.z[i - 1]);
  const m = Math.max(1, Math.round(L / Math.max(3, Math.min(6, sg / 4)))), d = Math.max(L / m, 0.05), a = Math.min(60, Math.ceil(2.3 * sg / d)), o = a + 1, raw = new Float64Array(m + 1 + 2 * o);
  const id = e.id * 2;
  let c = run2(C, N, id, g, ox, oz, 0, d, m + 1, (i, h2) => {
    raw[o + i] = h2;
  });
  for (; c <= m; c++) raw[o + c] = endY(C, id + 1, g, ox, oz);
  for (const q of [0, 1]) {
    const M = N.mate[id + q], z = q ? o + m : o, s = q ? 1 : -1, n = M < 0 || Math.abs(endY(C, id + q, g, ox, oz) - endY(C, M, g, ox, oz)) > ONE ? 0 : run2(C, N, M, g, ox, oz, d, d, o, (i, h2) => {
      raw[z + s * (i + 1)] = h2;
    });
    for (let i = n + 1; i <= o; i++) {
      const b2 = z + s * n, f = b2 - s * (i - n);
      raw[z + s * i] = 2 * raw[b2] - raw[Math.max(0, Math.min(raw.length - 1, q ? Math.max(o, f) : Math.min(o + m, f)))];
    }
  }
  const w = new Float64Array(a + 1);
  let W = 0;
  for (let i = 0; i <= a; i++) {
    w[i] = Math.exp(-0.5 * (i * d / sg) ** 2);
    W += i ? 2 * w[i] : w[i];
  }
  const h = new Float64Array(m + 3);
  for (let i = 0; i < m + 3; i++) {
    const b2 = o - 1 + i;
    let v = w[0] * raw[b2];
    for (let j = 1; j <= a; j++) v += w[j] * (raw[Math.max(0, b2 - j)] + raw[Math.min(raw.length - 1, b2 + j)]);
    h[i] = v / W;
  }
  const p = { h, d };
  P.set(e.id, p);
  return p;
}
var at = (p, s) => {
  const u = Math.max(0, Math.min(p.h.length - 1.001, s / p.d + 1)), i = Math.floor(u), f = u - i, a = p.h[i], b2 = p.h[i + 1], c = i ? p.h[i - 1] : 2 * a - b2, e = i + 2 < p.h.length ? p.h[i + 2] : 2 * b2 - a;
  return a + f * ((b2 - c) / 2 + f * (c - 2.5 * a + 2 * b2 - 0.5 * e + f * ((e - c) / 2 + 1.5 * (a - b2))));
};
function knot(C, m, g, ox, oz) {
  const K = memo(g).k, had = K.get(m);
  if (had !== void 0) return had;
  const N = net(C), e = C.edges[m >> 1], i0 = m & 1 ? e.x.length - 1 : 0, x = e.x[i0], z = e.z[i0], all = N.at.get(kkey(x, z)), y1 = endY(C, m, g, ox, oz), A = all?.filter((q) => C.edges[q >> 1].f !== 2 && Math.abs(endY(C, q, g, ox, oz) - y1) < ONE) ?? [];
  if (A.length < 2 || !A.includes(m)) {
    K.set(m, null);
    return null;
  }
  let c0 = 9;
  for (const q of A) c0 = Math.min(c0, rank(C.edges[q >> 1]));
  const M = [0, 0, 0, 0, 0, 0], R = [0, 0, 0];
  let tx = 0, tz = 0, lead = 0, W = 0;
  for (const q of A) {
    const r = C.edges[q >> 1], n = r.x.length, s = q & 1 ? -1 : 1, D = Math.max(9, halfW(r.c, r.one, r.link) * 1.5), f2 = 5 ** (c0 - rank(r)), p = prof(C, r, g, ox, oz), len3 = (p.h.length - 3) * p.d;
    W += f2;
    const add = (X2, Z2, h2) => {
      M[0] += f2;
      M[1] += f2 * X2;
      M[2] += f2 * Z2;
      M[3] += f2 * X2 * X2;
      M[4] += f2 * X2 * Z2;
      M[5] += f2 * Z2 * Z2;
      R[0] += f2 * h2;
      R[1] += f2 * h2 * X2;
      R[2] += f2 * h2 * Z2;
    };
    let i = q & 1 ? n - 1 : 0, l = 0, X = 0, Z = 0;
    add(0, 0, at(p, q & 1 ? len3 : 0) - y1);
    for (const t of [D / 2, D]) {
      let done = false;
      while (!done) {
        if (i + s < 0 || i + s >= n) break;
        const dx = r.x[i + s] - r.x[i], dz = r.z[i + s] - r.z[i], w = Math.hypot(dx, dz) || 1e-6;
        if (l + w >= t) {
          const a2 = (t - l) / w;
          X = r.x[i] + dx * a2 - x;
          Z = r.z[i] + dz * a2 - z;
          add(X, Z, at(p, q & 1 ? len3 - t : t) - y1);
          done = true;
        } else {
          l += w;
          i += s;
        }
      }
      if (!done) {
        X = r.x[i] - x;
        Z = r.z[i] - z;
        if (l > 1) add(X, Z, at(p, q & 1 ? 0 : len3) - y1);
        break;
      }
    }
    l = Math.hypot(X, Z);
    if (l > 0.5 && f2 > 0.9) {
      X /= l;
      Z /= l;
      tx += X * X - Z * Z;
      tz += 2 * X * Z;
      lead++;
    }
  }
  const eps = 0.12 * W;
  M[3] += eps;
  M[5] += eps;
  const [a, b2, c, d, f, h] = M, A1 = d * h - f * f, A2 = c * f - b2 * h, A3 = b2 * f - c * d, det = a * A1 + b2 * A2 + c * A3, Y = (R[0] * A1 + R[1] * A2 + R[2] * A3) / det, gx = (R[0] * A2 + R[1] * (a * h - c * c) + R[2] * (b2 * c - a * f)) / det, gz = (R[0] * A3 + R[1] * (b2 * c - a * f) + R[2] * (a * d - b2 * b2)) / det;
  const th = Math.atan2(tz, tx) / 2, px = Math.cos(th), pz = Math.sin(th), lim = lead > 0 && Math.hypot(tx, tz) > lead * 0.6 ? 0.035 : 0.07, g1 = Math.max(-0.15, Math.min(0.15, gx * px + gz * pz)), g2 = Math.max(-lim, Math.min(lim, gz * px - gx * pz)), k = { y: y1 + Y, gx: g1 * px - g2 * pz, gz: g1 * pz + g2 * px, w: A.map((q) => [halfW(C.edges[q >> 1].c, C.edges[q >> 1].one, C.edges[q >> 1].link), q]).sort((p, q) => q[0] - p[0]), c0 };
  K.set(m, k);
  return k;
}
function line(e, ox, oz, g, C) {
  const MM = memo(g).l, had = MM.get(e.id);
  if (had) return had;
  const n = e.x.length, X = [], Z = [], Y = [], px = (i) => e.x[i] - ox, pz = (i) => e.z[i] - oz, main = e.c <= 4, pf = prof(C, e, g, ox, oz), hw = halfW(e.c, e.one, e.link);
  const ln = new Float64Array(n - 1), ux = new Float64Array(n - 1), uz = new Float64Array(n - 1), at0 = new Float64Array(n), D = new Float64Array(n), E = [bendAt(C, e.id * 2), bendAt(C, e.id * 2 + 1)], far0 = E.map((b2, q) => Math.hypot(b2.x - e.x[q ? n - 1 : 0], b2.z - e.z[q ? n - 1 : 0])), tn = E.map((b2, q) => b2.t.get(e.id * 2 + q)), step = main ? 7 : 6, gap = e.f === 2 ? 14 : leads(C, e) ? 9 : e.y ? 24 : 12;
  for (let i = 0; i < n - 1; i++) {
    const x = px(i + 1) - px(i), z = pz(i + 1) - pz(i), l = Math.hypot(x, z) || 1e-6;
    ln[i] = l;
    ux[i] = x / l;
    uz[i] = z / l;
    at0[i + 1] = at0[i] + l;
  }
  const run0 = at0[n - 1];
  for (let i = 1; i < n - 1; i++) {
    const s = Math.min(1, Math.hypot(ux[i] - ux[i - 1], uz[i] - uz[i - 1]) / 2);
    D[i] = s < 2e-3 ? 0 : reach(Math.min(ln[i - 1], ln[i]) / 2, s, hw, e.c);
  }
  for (const q of [0, 1]) {
    const h = ln[q ? n - 2 : 0] / 2;
    D[q ? n - 1 : 0] = tn[q] ? Math.min(h, tn[q][2]) : far0[q] > 0.02 ? Math.min(h, Math.max(6, far0[q] * 4)) : 0;
  }
  const add = (x, z, s) => {
    X.push(x);
    Z.push(z);
    Y.push(at(pf, s));
  }, dir = [ux[0], uz[0], ux[n - 2], uz[n - 2]];
  if (tn[0]) {
    dir[0] = tn[0][0];
    dir[1] = tn[0][1];
  }
  if (tn[1]) {
    dir[2] = -tn[1][0];
    dir[3] = -tn[1][1];
  }
  const sweep = (q) => {
    const v = q ? n - 1 : 0, i = q ? n - 2 : 0, d = D[v], sg = q ? -1 : 1, Px = E[q].x - ox, Pz = E[q].z - oz, ex = px(v) + sg * ux[i] * d, ez = pz(v) + sg * uz[i] * d, tx = q ? -dir[2] : dir[0], tz = q ? -dir[3] : dir[1], L = Math.hypot(ex - Px, ez - Pz) / 3, k = d < 0.4 ? 1 : Math.min(6, Math.max(1, Math.ceil(d / step), Math.ceil(Math.hypot(tx - sg * ux[i], tz - sg * uz[i]) / 0.09))), o2 = [];
    for (let j = 0; j < k; j++) {
      const t = j / k, a = (1 - t) ** 3, b2 = 3 * t * (1 - t) ** 2, c = 3 * t * t * (1 - t), f = t ** 3;
      o2.push([a * Px + b2 * (Px + tx * L) + c * (ex - sg * ux[i] * L) + f * ex, a * Pz + b2 * (Pz + tz * L) + c * (ez - sg * uz[i] * L) + f * ez, d * t]);
    }
    return o2;
  };
  for (const [x, z, s] of sweep(0)) add(x, z, s);
  for (let i = 0; i < n - 1; i++) {
    const a = D[i], w = ln[i] - a - D[i + 1], st2 = Math.max(1, Math.ceil(w / gap));
    if (w > 0.05) for (let q = 0; q < st2; q++) {
      const s = a + w * q / st2;
      if (q || !i || !D[i]) add(px(i) + ux[i] * s, pz(i) + uz[i] * s, at0[i] + s);
    }
    if (i === n - 2) {
      add(px(n - 1) - ux[i] * D[n - 1], pz(n - 1) - uz[i] * D[n - 1], run0 - D[n - 1]);
      break;
    }
    const d = D[i + 1];
    if (d < 0.05) continue;
    const v = i + 1, k = Math.min(12, Math.max(2, Math.ceil(2 * d / step), Math.ceil(Math.hypot(ux[v] - ux[i], uz[v] - uz[i]) / 0.12)));
    for (let j = 0; j <= k; j++) {
      const t = j / k, p = (1 - t) ** 2 * d, r = t * t * d;
      add(px(v) - ux[i] * p + ux[v] * r, pz(v) - uz[i] * p + uz[v] * r, at0[v] + (2 * t - 1) * d);
    }
  }
  if (D[n - 1] > 1e-6) for (const [x, z, s] of sweep(1).reverse()) add(x, z, run0 - s);
  {
    let j = 0;
    for (let i = 1; i < X.length; i++) if (Math.hypot(X[i] - X[j], Z[i] - Z[j]) > 0.04) {
      j++;
      X[j] = X[i];
      Z[j] = Z[i];
      Y[j] = Y[i];
    } else if (i === X.length - 1 && j) {
      X[j] = X[i];
      Z[j] = Z[i];
      Y[j] = Y[i];
    }
    if (!j) j = Math.min(1, X.length - 1);
    X.length = Z.length = Y.length = j + 1;
  }
  const m = X.length;
  const K = [knot(C, e.id * 2, g, ox, oz), knot(C, e.id * 2 + 1, g, ox, oz)], S = [0];
  for (let i = 1; i < m; i++) S.push(S[i - 1] + Math.hypot(X[i] - X[i - 1], Z[i] - Z[i - 1]));
  let o = { x: X, z: Z, y: Y, k: new Array(m).fill(0), t: dir };
  const RX = [px(0), px(n - 1)], RZ = [pz(0), pz(n - 1)];
  if (K[0] || K[1]) {
    const L = S[m - 1] || 1e-6, far = (q, r) => {
      const w = K[q].w.find((v) => v[1] !== e.id * 2 + q)[0];
      return (q ? e.f1 : e.f0) & 16 ? Math.min(2, L * 0.3) : Math.min(Math.max(w + 1, Math.min(r, 22)), L * 0.45);
    }, R = [K[0] ? far(0, e.r0) : 0, K[1] ? far(1, e.r1) : 0], V2 = (VD[e.c] * (e.link ? 0.72 : 1)) ** 2 / 1.5, off = (q, s) => {
      const n2 = K[q], S0 = q ? L - s : s;
      let i2 = 0;
      while (i2 < m - 2 && S[i2 + 1] < S0) i2++;
      const f = (S0 - S[i2]) / (S[i2 + 1] - S[i2] || 1);
      return at(pf, S0 / L * run0) - n2.y - n2.gx * (X[i2] + (X[i2 + 1] - X[i2]) * f - RX[q]) - n2.gz * (Z[i2] + (Z[i2 + 1] - Z[i2]) * f - RZ[q]);
    }, T = R.map((r, q) => {
      if (!K[q]) return 1;
      const lead = rank(e) <= K[q].c0, u = Math.min(r + 2, L), d0 = off(q, r), d1 = off(q, u), sl = Math.abs(d1 - d0) / Math.max(0.5, u - r);
      return Math.min(Math.max(lead ? 18 : 9, r * (lead ? 2.2 : 1.3), Math.hypot(Math.sqrt(6 * V2 * Math.abs(d0)), 3.5 * V2 * sl)), Math.max(9, L * 0.9));
    });
    const want = S.slice();
    for (const q of [0, 1]) if (K[q]) for (const t of [R[q] * 0.5, R[q], R[q] + T[q] * 0.25, R[q] + T[q] * 0.5, R[q] + T[q] * 0.75, R[q] + T[q]]) {
      const s = q ? L - t : t;
      if (s > 1 && s < L - 1 && want.every((v) => Math.abs(v - s) > 1.3)) want.push(s);
    }
    want.sort((a, b2) => a - b2);
    const a0 = Math.min(0.45, R[0] / L), a1 = Math.min(0.45, R[1] / L);
    o = { x: [], z: [], y: [], k: [], t: dir };
    let i = 0;
    for (const s of want) {
      while (i < m - 2 && S[i + 1] < s) i++;
      const f = Math.max(0, Math.min(1, (s - S[i]) / (S[i + 1] - S[i] || 1))), x = X[i] + (X[i + 1] - X[i]) * f, z = Z[i] + (Z[i + 1] - Z[i]) * f;
      let y = at(pf, s / L * run0), k = 0;
      const b2 = K[0] && K[1] ? st((s / L - a0) / Math.max(0.02, 1 - a0 - a1)) : K[1] ? 1 : 0, w = [K[0] ? (1 - st((s - R[0]) / T[0])) * (1 - b2) : 0, K[1] ? (1 - st((L - s - R[1]) / T[1])) * b2 : 0], raw = y, dx = X[i + 1] - X[i], dz = Z[i + 1] - Z[i], l = Math.hypot(dx, dz) || 1;
      for (const q of [0, 1]) if (w[q] > 0) {
        const n2 = K[q];
        y += w[q] * (n2.y + n2.gx * (x - RX[q]) + n2.gz * (z - RZ[q]) - raw);
        k += w[q] * (n2.gz * dx - n2.gx * dz) / l;
      }
      o.x.push(x);
      o.z.push(z);
      o.y.push(y);
      o.k.push(k);
    }
  }
  for (let r = 0; r < 2; r++) {
    const n2 = o.x.length, g2 = grades(o.x, o.y, o.z), p = { x: [], z: [], y: [], k: [], t: dir };
    for (let i = 0; i < n2; i++) {
      p.x.push(o.x[i]);
      p.z.push(o.z[i]);
      p.y.push(o.y[i]);
      p.k.push(o.k[i]);
      if (i < n2 - 1) {
        const l = Math.hypot(o.x[i + 1] - o.x[i], o.z[i + 1] - o.z[i]), c = l * (g2[i] - g2[i + 1]) / 8;
        if (l > 7 && Math.abs(c) > 7e-3) {
          p.x.push((o.x[i] + o.x[i + 1]) / 2);
          p.z.push((o.z[i] + o.z[i + 1]) / 2);
          p.y.push((o.y[i] + o.y[i + 1]) / 2 + c);
          p.k.push((o.k[i] + o.k[i + 1]) / 2);
        }
      }
    }
    if (p.x.length === n2) break;
    o = p;
  }
  MM.set(e.id, o);
  return o;
}
function grades(x, y, z) {
  const n = x.length, g = new Float32Array(n);
  let a = 0, s = 0;
  for (let i = 0; i < n; i++) {
    const l = i < n - 1 ? Math.hypot(x[i + 1] - x[i], z[i + 1] - z[i]) || 1e-6 : 0, t = l ? (y[i + 1] - y[i]) / l : s;
    g[i] = !i ? t : !l ? s : (s * l + t * a) / (a + l);
    a = l;
    s = t;
  }
  return g;
}

// src/world/build.ts
var CH = 1024;
var HALF = 131072;
var SPEC = [[4, 2, 3.5, 1.6], [4, 2, 3.4, 0.9], [4, 2, 3.3, 0.7], [2, 2, 3.25, 0.6], [2, 1, 3.1, 0.5], [2, 1, 2.7, 0.3], [1, 1, 4.4, 0.3]];
var LSPEC = [[2, 1, 3.6, 0.95], [2, 1, 3.6, 0.8], [2, 1, 3.4, 0.65], [2, 1, 3.3, 0.6], [2, 1, 3.2, 0.5]];
var lanesOf = (c, link) => link && c <= 4 ? LSPEC[c] : SPEC[c];
var halfW = (c, one, link = false) => {
  const s = lanesOf(c, link);
  return (one ? s[1] : s[0]) * s[2] / 2 + s[3];
};
var WALK = [0, 0, 2.6, 2.4, 1.9, 0, 0];
function around(C, k) {
  const cx = k & 7, cz = k >> 3, o = [];
  for (let b2 = -1; b2 <= 1; b2++) for (let a = -1; a <= 1; a++) if (cx + a >= 0 && cx + a < 8 && cz + b2 >= 0 && cz + b2 < 8) for (const id of C.byCh[(cz + b2) * 8 + cx + a]) o.push(id);
  if (cx === 0 || cx === 7 || cz === 0 || cz === 7) {
    const x0 = cx * CH - 80, z0 = cz * CH - 80, x1 = x0 + CH + 160, z1 = z0 + CH + 160;
    for (const id of C.guests) {
      const e = C.edges[id];
      let a = 1e9, b2 = -1e9, c = 1e9, d = -1e9;
      for (let i = 0; i < e.x.length; i++) {
        a = Math.min(a, e.x[i]);
        b2 = Math.max(b2, e.x[i]);
        c = Math.min(c, e.z[i]);
        d = Math.max(d, e.z[i]);
      }
      if (b2 > x0 && a < x1 && d > z0 && c < z1) o.push(id);
    }
  }
  return o;
}
var un = (a, o, n) => {
  const r = new Int32Array(n);
  for (let i = 0; i < n; i++) {
    const z = a[o + i] << 8 | a[o + n + i];
    r[i] = z >>> 1 ^ -(z & 1);
  }
  return r;
};
var turn = (e, w) => {
  const n = e.x.length, a = w ? n - 1 : 0, b2 = w ? n - 2 : 1;
  return Math.atan2(e.x[b2] - e.x[a], e.z[b2] - e.z[a]);
};
function decodeRoads(s, ci, cj) {
  const byCh = Array.from({ length: 64 }, () => []);
  const edges = [], guests = [], disc = /* @__PURE__ */ new Map();
  if (!s) return { edges, byCh, guests, disc };
  const a = b64(s), v = new DataView(a.buffer, a.byteOffset), ne = v.getUint32(0, true), nv = v.getUint32(4, true), ny = v.getUint32(8, true), q = inflateSync(a.subarray(16));
  let o = 0;
  const at2 = q.subarray(0, ne * 6);
  o = ne * 6;
  const cnt = new Uint16Array(ne);
  for (let i = 0; i < ne; i++) cnt[i] = q[o + i] << 8 | q[o + ne + i];
  o += ne * 2;
  const dx = un(q, o, nv);
  o += nv * 2;
  const dz = un(q, o, nv);
  o += nv * 2;
  const dy = un(q, o, ny);
  let p = 0, k = 0;
  const PX = new Float32Array(nv), PZ = new Float32Array(nv), PY = new Float32Array(ny);
  for (let i = 0; i < ne; i++) {
    const n = cnt[i], A = at2[i], B2 = at2[ne + i], x = PX.subarray(p, p + n), z = PZ.subarray(p, p + n), hy = A & 128, y = hy ? PY.subarray(k, k + n) : null;
    let X = 0, Z = 0, Y = 0;
    for (let j = 0; j < n; j++, p++) {
      X += dx[p];
      Z += dz[p];
      x[j] = X / 4 + 4096;
      z[j] = Z / 4 + 4096;
      if (y) {
        Y += dy[k++];
        y[j] = Y / 16 + (B2 & 64 ? 2048 : 0);
      }
    }
    const m = n >> 1, cx = Math.min(7, Math.max(0, Math.floor((x[m] + x[m - 1]) / 2 / CH))), cz = Math.min(7, Math.max(0, Math.floor((z[m] + z[m - 1]) / 2 / CH))), ch = cz * 8 + cx;
    const e = { c: A & 7, link: !!(A & 8), one: !!(A & 16), f: A >> 5 & 3, lev: (B2 & 15) - 8, pc: B2 >> 4 & 3, r0: at2[2 * ne + i] / 4, r1: at2[3 * ne + i] / 4, f0: at2[4 * ne + i], f1: at2[5 * ne + i], x, z, y, ch, id: i, guest: !!(B2 & 128) };
    edges.push(e);
    if (e.guest) guests.push(i);
    else byCh[ch].push(i);
    for (const w of [0, 1]) if ((w ? e.f1 : e.f0) & 32) {
      const t = w ? n - 1 : 0, key = Math.round(x[t] * 4) * 65536 + Math.round(z[t] * 4) + (e.f ? 0.5 : 0), hw = halfW(e.c, e.one, e.link), cur = disc.get(key), o2 = cur === void 0 ? null : edges[cur >> 1], d = o2 ? hw - halfW(o2.c, o2.one, o2.link) : 1;
      if (d > 1e-4 || d > -1e-4 && turn(e, w) > turn(o2, cur & 1)) disc.set(key, i * 2 + w);
    }
  }
  return { edges, byCh, guests, disc };
}
function decodeCell(rs, bs, ci, cj) {
  const R = decodeRoads(rs, ci, cj);
  const boff = [0], poff = [0];
  let box = { n: new Uint16Array(128), d: new Uint8Array(0), N: 0, off: new Array(65).fill(0) }, poly = { off: new Array(65).fill(0), cnt: new Uint8Array(0), h: new Uint8Array(0), st: new Uint8Array(0), p: new Int16Array(0), po: new Uint32Array(1) };
  if (bs) {
    const a = b64(bs), v = new DataView(a.buffer, a.byteOffset), nb = v.getUint32(0, true), np = v.getUint32(4, true), nv = v.getUint32(8, true), q = inflateSync(a.subarray(16)), n = new Uint16Array(q.slice(0, 256).buffer);
    let o = 256;
    const d = q.subarray(o, o + nb * 8);
    o += nb * 8;
    const cnt = q.subarray(o, o + np);
    o += np;
    const h = q.subarray(o, o + np);
    o += np;
    const st2 = q.subarray(o, o + np);
    o += np;
    const dx = un(q, o, nv);
    o += nv * 2;
    const dz = un(q, o, nv);
    for (let c = 0; c < 64; c++) {
      boff.push(boff[c] + n[c * 2]);
      poff.push(poff[c] + n[c * 2 + 1]);
    }
    const p = new Int16Array(nv * 2), po = new Uint32Array(np + 1);
    let k = 0;
    for (let i = 0; i < np; i++) {
      let X = 0, Z = 0;
      for (let j = 0; j < cnt[i]; j++, k++) {
        X += dx[k];
        Z += dz[k];
        p[k * 2] = X;
        p[k * 2 + 1] = Z;
      }
      po[i + 1] = k;
    }
    box = { n, d, N: nb, off: boff };
    poly = { off: poff, cnt, h, st: st2, p, po };
  }
  return { ci, cj, edges: R.edges, byCh: R.byCh, guests: R.guests, disc: R.disc, box, poly };
}
var hsh = (a, b2) => {
  let h = a * 374761393 + b2 * 668265263 | 0;
  h = Math.imul(h ^ h >>> 13, 1274126177);
  return ((h ^ h >>> 16) >>> 0) / 4294967296;
};
var HG = class {
  constructor(a, n = 67) {
    this.a = a;
    this.n = n;
  }
  at(x, z) {
    const u = Math.min(this.n - 3, Math.max(1, (x + 512) / 32)), v = Math.min(this.n - 3, Math.max(1, (z + 512) / 32)), i = Math.floor(u), j = Math.floor(v), f = u - i, t = v - j, n = this.n, h = this.a;
    let r = 0;
    const a0 = f * (-0.5 + f * (1 - 0.5 * f)), a1 = 1 + f * f * (-2.5 + 1.5 * f), a2 = f * (0.5 + f * (2 - 1.5 * f)), a3 = f * f * (-0.5 + 0.5 * f), b2 = [t * (-0.5 + t * (1 - 0.5 * t)), 1 + t * t * (-2.5 + 1.5 * t), t * (0.5 + t * (2 - 1.5 * t)), t * t * (-0.5 + 0.5 * t)];
    for (let q = 0; q < 4; q++) {
      const o = (j - 1 + q) * n + i;
      r += b2[q] * (a0 * h[o - 1] + a1 * h[o] + a2 * h[o + 1] + a3 * h[o + 2]);
    }
    return r;
  }
};
function ear(p, o, n, out, base) {
  const v = Array.from({ length: n }, (_, i) => i);
  let g = 0;
  const X = (i) => p[(o + v[(i + v.length) % v.length]) * 2], Z = (i) => p[(o + v[(i + v.length) % v.length]) * 2 + 1];
  while (v.length > 3 && g++ < 900) {
    let ok = false;
    for (let i = 0; i < v.length; i++) {
      const ax = X(i - 1), az = Z(i - 1), bx = X(i), bz = Z(i), cx = X(i + 1), cz = Z(i + 1), cr = (bx - ax) * (cz - az) - (cx - ax) * (bz - az);
      if (cr <= 0) {
        if (cr === 0) {
          v.splice(i, 1);
          ok = true;
          break;
        }
        continue;
      }
      let hit = false;
      for (let k = 0; k < v.length; k++) {
        if (k === i || k === (i + 1) % v.length || k === (i - 1 + v.length) % v.length) continue;
        const px = X(k), pz = Z(k);
        if ((bx - ax) * (pz - az) - (px - ax) * (bz - az) >= 0 && (cx - bx) * (pz - bz) - (px - bx) * (cz - bz) >= 0 && (ax - cx) * (pz - cz) - (px - cx) * (az - cz) >= 0) {
          hit = true;
          break;
        }
      }
      if (hit) continue;
      out.push(base + v[(i - 1 + v.length) % v.length], base + v[(i + 1) % v.length], base + v[i]);
      v.splice(i, 1);
      ok = true;
      break;
    }
    if (!ok) break;
  }
  if (v.length === 3) out.push(base + v[0], base + v[2], base + v[1]);
}
var C16 = (v) => v < 0 ? 0 : v > 65535 ? 65535 : v;
var H8 = (v) => 2.2 * Math.exp(v * 0.0212);
var BLEND = 12;
var Lots = class {
  constructor(C, k, g) {
    this.A = new Float32Array(134 * 134);
    this.B = new Float32Array(134 * 134);
    this.W = new Float32Array(134 * 134);
    const cx = k & 7, cz = k >> 3, ox = cx * CH, oz = cz * CH, N = 134;
    {
      for (const id of around(C, k)) {
        const e = C.edges[id];
        if (e.f) continue;
        let far = true;
        for (let i = 0; i < e.x.length && far; i++) {
          const x = e.x[i] - ox, z = e.z[i] - oz;
          if (x > -60 && x < CH + 60 && z > -60 && z < CH + 60) far = false;
        }
        if (far) continue;
        const l = line(e, ox, oz, g, C), w = halfW(e.c, e.one, e.link) + (e.link ? 0 : WALK[e.c]) + 0.5, R = w + BLEND, ld = leads(C, e) ? mouths(C) : null, S = ld && run(l);
        for (let q = 0; q < l.x.length - 1; q++) {
          if (ld) {
            const d = Math.min(ld[id * 2] + S[q], ld[id * 2 + 1] + S[S.length - 1] - S[q + 1]);
            if (d < 30 || d < 320 && g.at(l.x[q], l.z[q]) - l.y[q] > 0.35) continue;
          }
          const ax = l.x[q], az = l.z[q], dx = l.x[q + 1] - ax, dz = l.z[q + 1] - az, l2 = dx * dx + dz * dz + 1e-9, i0 = Math.max(0, Math.ceil((Math.min(ax, ax + dx) - R + 20) / 8)), i1 = Math.min(N - 1, Math.floor((Math.max(ax, ax + dx) + R + 20) / 8)), j0 = Math.max(0, Math.ceil((Math.min(az, az + dz) - R + 20) / 8)), j1 = Math.min(N - 1, Math.floor((Math.max(az, az + dz) + R + 20) / 8));
          for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) {
            const px = i * 8 - 20 - ax, pz = j * 8 - 20 - az, t = Math.max(0, Math.min(1, (px * dx + pz * dz) / l2)), d = Math.hypot(px - dx * t, pz - dz * t);
            if (d > R) continue;
            const a = d < w ? 1 : 1 - (d - w) / BLEND, a2 = (d < w ? 1e4 : a * a * a * a) * (7 - e.c), n = j * N + i;
            if (a > this.A[n]) this.A[n] = a;
            this.B[n] += (l.y[q] + (l.y[q + 1] - l.y[q]) * t + (l.k[q] + (l.k[q + 1] - l.k[q]) * t) * Math.max(-w, Math.min(w, (pz * dx - px * dz) / Math.sqrt(l2)))) * a2;
            this.W[n] += a2;
          }
        }
      }
    }
  }
  /** street height and how much it counts at a point */
  at(x, z) {
    const u = Math.max(0, Math.min(132.99, (x + 20) / 8)), v = Math.max(0, Math.min(132.99, (z + 20) / 8)), i = Math.floor(u), j = Math.floor(v), f = u - i, t = v - j;
    let a = 0, b2 = 0, w = 0;
    for (const [q, r, m] of [[0, 0, (1 - f) * (1 - t)], [1, 0, f * (1 - t)], [0, 1, (1 - f) * t], [1, 1, f * t]]) {
      const n = (j + r) * 134 + i + q;
      a += this.A[n] * m;
      b2 += this.B[n] * m;
      w += this.W[n] * m;
    }
    return [w > 1e-6 ? b2 / w : 0, a];
  }
};
var LOW = new Float32Array(1056 * 1056);
var Mask = class {
  constructor(C, k, g, K) {
    this.m = new Uint16Array(1056 * 1056);
    this.two = new Uint8Array(1056 * 1056);
    /** a road belongs to the square its middle lies in and runs on beyond it: out there the roads are asked one by one. Those in an open cut carry their number as -2 - id */
    this.L = [];
    this.P = null;
    if (K !== void 0) LOW.fill(1e9);
    const cx = k & 7, cz = k >> 3, N = 1056;
    {
      for (const id of around(C, k)) {
        const e = C.edges[id];
        if (e.f) continue;
        const w = halfW(e.c, e.one, e.link), l = line(e, cx * CH, cz * CH, g, C), sl = K?.slots.get(id);
        this.L.push({ id, w, l, sl });
        for (let q = 0; q < l.x.length - 1; q++) {
          const hy = K !== void 0 && !(sl && sl.l[q] && sl.l[q + 1]), y0 = l.y[q], dy = l.y[q + 1] - y0, ax = l.x[q] + 16, az = l.z[q] + 16, dx = l.x[q + 1] + 16 - ax, dz = l.z[q + 1] + 16 - az, l2 = dx * dx + dz * dz + 1e-9, i0 = Math.max(0, Math.floor(Math.min(ax, ax + dx) - w)), i1 = Math.min(N - 1, Math.ceil(Math.max(ax, ax + dx) + w)), j0 = Math.max(0, Math.floor(Math.min(az, az + dz) - w)), j1 = Math.min(N - 1, Math.ceil(Math.max(az, az + dz) + w));
          if (i0 > i1 || j0 > j1) continue;
          const L = Math.sqrt(l2), ux = dx / L, uz = dz / L;
          for (let j = j0; j <= j1; j++) {
            const pz = j + 0.5 - az;
            let x0 = i0, x1 = i1;
            if (Math.abs(uz) > 0.02) {
              const p = (pz * ux - w) / uz, r = (pz * ux + w) / uz;
              x0 = Math.max(i0, Math.floor(ax + Math.min(p, r) - 0.5));
              x1 = Math.min(i1, Math.ceil(ax + Math.max(p, r) - 0.5));
            }
            for (let i = x0; i <= x1; i++) {
              const px = i + 0.5 - ax, t = Math.max(0, Math.min(1, (px * dx + pz * dz) / l2)), u = px - dx * t, v = pz - dz * t;
              if (u * u + v * v > w * w) continue;
              const n = j * N + i, c = this.m[n];
              if (hy) {
                const y = y0 + dy * t;
                if (y < LOW[n]) LOW[n] = y;
              }
              if (!c) this.m[n] = id + 1;
              else if (c !== id + 1) this.two[n] = 1;
            }
          }
        }
      }
    }
  }
  /** height of the lowest road above ground at a point, 1e9 where there is none. Only of the mask made last */
  low(x, z) {
    const i = Math.floor(x) + 16, j = Math.floor(z) + 16;
    if (i < 0 || j < 0 || i >= 1056 || j >= 1056) {
      let v = 1e9;
      this.out().at(x, z, (id, y) => {
        if (id >= 0 && y < v) v = y;
      });
      return v;
    }
    return LOW[j * 1056 + i];
  }
  out() {
    if (this.P) return this.P;
    const P = this.P = new Pieces(), a = -16, b2 = CH + 16;
    for (const { id, w, l, sl } of this.L) for (let q = 0; q < l.x.length - 1; q++) if (Math.min(l.x[q], l.x[q + 1]) < a + w || Math.max(l.x[q], l.x[q + 1]) > b2 - w || Math.min(l.z[q], l.z[q + 1]) < a + w || Math.max(l.z[q], l.z[q + 1]) > b2 - w) P.add(sl && sl.l[q] && sl.l[q + 1] ? -2 - id : id, w, l.x[q], l.z[q], l.y[q], l.x[q + 1], l.z[q + 1], l.y[q + 1]);
    this.L = [];
    return P;
  }
  /** covered by a road other than `own` */
  on(x, z, own = -1) {
    const i = Math.floor(x + 16), j = Math.floor(z + 16);
    if (i < 0 || j < 0 || i >= 1056 || j >= 1056) {
      let hit = false;
      this.out().at(x, z, (id) => hit = (id < 0 ? -2 - id : id) !== own);
      return hit;
    }
    const n = j * 1056 + i, c = this.m[n];
    return c > 0 && (c !== own + 1 || this.two[n] > 0);
  }
};
var VERGE = [1.5, 1.2];
function buildings(C, k, g, kr, mk = null, lots = new Lots(C, k, g)) {
  const trim = (x, z, hx, hz, c, s) => {
    if (!mk) return [x, z, hx, hz];
    for (let it = 0; it < 9; it++) {
      let on = false;
      const t = (u, w) => mk.on(x + u * c - w * s, z + u * s + w * c);
      for (const q of [-1, 1]) {
        if (hx > 1.4 && (t(q * hx, 0) || t(q * hx, hz) || t(q * hx, -hz) || t(q * hx, hz * 0.5) || t(q * hx, -hz * 0.5)) && !(t(-q * hx, 0) && t(0, 0))) {
          hx -= 0.25;
          x -= q * 0.25 * c;
          z -= q * 0.25 * s;
          on = true;
        }
        if (hz > 1.4 && (t(0, q * hz) || t(hx, q * hz) || t(-hx, q * hz) || t(hx * 0.5, q * hz) || t(-hx * 0.5, q * hz)) && !(t(0, -q * hz) && t(0, 0))) {
          hz -= 0.25;
          x += q * 0.25 * s;
          z -= q * 0.25 * c;
          on = true;
        }
      }
      if (!on) break;
    }
    return [x, z, hx, hz];
  };
  const pull = (p, o, m) => {
    const Q = [];
    for (let q = 0; q < m * 2; q++) Q.push(p[o * 2 + q]);
    if (!mk) return Q;
    let A = 0;
    for (let q = 0; q < m; q++) {
      const r = (q + 1) % m;
      A += Q[q * 2] * Q[r * 2 + 1] - Q[r * 2] * Q[q * 2 + 1];
    }
    const w = A > 0 ? 1 : -1;
    for (let it = 0; it < 9; it++) {
      let on = false;
      for (let q = 0; q < m; q++) {
        const r = (q + 1) % m, ax = Q[q * 2] / 4, az = Q[q * 2 + 1] / 4, dx = Q[r * 2] / 4 - ax, dz = Q[r * 2 + 1] / 4 - az, L = Math.hypot(dx, dz);
        if (L < 0.6) continue;
        const n2 = Math.max(2, Math.ceil(L / 4));
        let c = 0;
        for (let j = 0; j <= n2; j++) if (mk.on(ax + dx * j / n2, az + dz * j / n2)) c++;
        if (!c) continue;
        on = true;
        const nx = -dz / L * w * 1.8, nz = dx / L * w * 1.8;
        Q[q * 2] += nx;
        Q[q * 2 + 1] += nz;
        Q[r * 2] += nx;
        Q[r * 2 + 1] += nz;
      }
      if (!on) break;
    }
    return Q;
  };
  const B2 = C.box, a = B2.off[k], b2 = B2.off[k + 1], n = b2 - a, N = B2.N, box = new Uint16Array(n * 8), ob = new Float32Array(n * 7);
  let lo = 1e9, hi = -1e9;
  for (let i = 0; i < n; i++) {
    const j = a + i, d = B2.d, xh = d[2 * N + j], an = d[5 * N + j] / 256 * Math.PI, h = H8(d[6 * N + j]), st2 = d[7 * N + j], c = Math.cos(an), s = Math.sin(an), [x, z, hx, hz] = trim((d[j] | (xh & 15) << 8) / 4 + 0.125, (d[N + j] | xh >> 4 << 8) / 4 + 0.125, d[3 * N + j] / 4, d[4 * N + j] / 4, c, s);
    let y = g.at(x, z);
    if (hx > 7) for (let q = 0; q < 4; q++) {
      const u = q & 1 ? hx : -hx, w = q & 2 ? hz : -hz;
      y = Math.min(y, g.at(x + u * c - w * s, z + u * s + w * c));
    }
    y -= 0.15;
    {
      let ba = 0, by = 0;
      for (const [u, w] of [[0, 0], [hx, 0], [-hx, 0], [0, hz], [0, -hz]]) {
        const [ry, a2] = lots.at(x + u * c - w * s, z + u * s + w * c);
        if (a2 > ba) {
          ba = a2;
          by = ry;
        }
      }
      if (ba > 0) {
        const t = Math.min(1, ba * 1.6), q = t * t * (3 - 2 * t);
        y += (by + 0.03 - y) * q;
      }
    }
    const seed = Math.floor(hsh(j, C.ci * 97 + C.cj) * 4096), o = i * 8;
    box[o] = x * 64;
    box[o + 1] = z * 64;
    box[o + 2] = Math.max(0, (y + 64) * 8);
    box[o + 3] = h * 16;
    box[o + 4] = hx * 64;
    box[o + 5] = hz * 64;
    box[o + 6] = an / Math.PI * 65535;
    box[o + 7] = st2 | seed << 4;
    ob.set([x, z, y, h, hx, hz, an], i * 7);
    lo = Math.min(lo, y);
    hi = Math.max(hi, y + h);
  }
  const P = C.poly, pa = P.off[k], pb = P.off[k + 1];
  let nv = 0;
  for (let i = pa; i < pb; i++) nv += P.cnt[i] * 5;
  const pP = new Uint16Array(nv * 8), pI = [];
  let v = 0;
  const po = [], pn = [];
  for (let i = pa; i < pb; i++) {
    const m = P.cnt[i], Q = pull(P.p, P.po[i], m), h = H8(P.h[i]), st2 = P.st[i], seed = Math.floor(hsh(i, C.cj * 89 + C.ci) * 4096);
    let y = 1e9;
    for (let q = 0; q < m; q++) y = Math.min(y, g.at(Q[q * 2] / 4, Q[q * 2 + 1] / 4));
    y -= 0.15;
    {
      let ba = 0, by = 0;
      for (let q = 0; q < m; q++) {
        const [ry, a2] = lots.at(Q[q * 2] / 4, Q[q * 2 + 1] / 4);
        if (a2 > ba) {
          ba = a2;
          by = ry;
        }
      }
      if (ba > 0) {
        const t = Math.min(1, ba * 1.6), v2 = t * t * (3 - 2 * t);
        y += (by + 0.03 - y) * v2;
      }
    }
    lo = Math.min(lo, y);
    hi = Math.max(hi, y + h);
    pn.push(m);
    po.push(y, h, st2);
    const Y0 = Math.max(0, (y + 64) * 8), Y1 = Y0 + h * 8, code = st2 | seed << 4;
    const cap = v;
    for (let q = 0; q < m; q++) {
      const x = Q[q * 2] / 4, z = Q[q * 2 + 1] / 4;
      po.push(x, z);
      pP.set([C16((x + 128) * 48), C16((z + 128) * 48), Y1, h * 16, C16(x * 16 + 8192), C16(z * 16 + 8192), 65535, code], v * 8);
      v++;
    }
    ear(Q, 0, m, pI, cap);
    for (let q = 0; q < m; q++) {
      const r = (q + 1) % m, x0 = Q[q * 2] / 4, z0 = Q[q * 2 + 1] / 4, x1 = Q[r * 2] / 4, z1 = Q[r * 2 + 1] / 4, L = Math.hypot(x1 - x0, z1 - z0), an = Math.atan2(-(x1 - x0), z1 - z0), A = (an / (2 * Math.PI) + 1) % 1 * 65e3;
      const w = v;
      for (const [x, z, Y, U] of [[x1, z1, Y0, 0], [x0, z0, Y0, L], [x0, z0, Y1, L], [x1, z1, Y1, 0]]) {
        pP.set([C16((x + 128) * 48), C16((z + 128) * 48), Y, h * 16 + (Y === Y0 ? 32768 : 0), C16(U * 32), C16(L * 32), A, code], v * 8);
        v++;
      }
      pI.push(w, w + 1, w + 2, w, w + 2, w + 3);
    }
  }
  return { box, nBox: n, pP: pP.slice(0, v * 8), pI: new Uint32Array(pI), ob, po: new Float32Array(po), pn: new Uint16Array(pn), lo, hi };
}
var PR = { LAMP: 1, POLE: 2, TREE: 3, SIGNAL: 4, PIER: 5, CAR: 6, VEND: 7, SIGN: 8, GANTRY: 9, RAIL: 10, HYDRANT: 11, BIN: 12, BENCH: 13 };
function roads(C, k, g, urban, far = false, own = null, K = null) {
  const tub = [], wl = [], mo = [];
  const ox = (k & 7) * CH, oz = (k >> 3) * CH, P = [], A = [], B2 = [], pr = [], eM = [], eP = [];
  const idx = Array.from({ length: 11 }, () => []);
  let v = 0;
  const put = (x, y, z, t, hw, d0, d1, kind, code, layer, sd) => {
    P.push(x, y, z);
    A.push(t * 64, hw * 64, Math.max(-32e3, Math.min(32e3, d0 * 16)), Math.max(-32e3, Math.min(32e3, d1 * 16)));
    B2.push(kind, code, layer, sd);
    return v++;
  };
  const mk = far ? null : own ?? new Mask(C, k, g);
  const decks = [];
  const nigh = around(C, k);
  {
    {
      for (const id of nigh) {
        const e = C.edges[id];
        if (e.f !== 1) continue;
        const l = line(e, ox, oz, g, C), hw = halfW(e.c, e.one, e.link);
        decks.push({ id, hw, l, a: Math.min(...l.x) - hw, b: Math.max(...l.x) + hw, c: Math.min(...l.z) - hw, d: Math.max(...l.z) + hw });
      }
    }
  }
  const covers = (d, x, z, y, in_ = -0.3, dy = 1.3) => {
    if (x < d.a - in_ || x > d.b + in_ || z < d.c - in_ || z > d.d + in_) return false;
    const { x: X, z: Z, y: Yy } = d.l;
    for (let i = 0; i < X.length - 1; i++) {
      const dx = X[i + 1] - X[i], dz = Z[i + 1] - Z[i], t = Math.max(0, Math.min(1, ((x - X[i]) * dx + (z - Z[i]) * dz) / (dx * dx + dz * dz + 1e-9)));
      if (Math.hypot(x - X[i] - dx * t, z - Z[i] - dz * t) < d.hw + in_ && Math.abs(Yy[i] + (Yy[i + 1] - Yy[i]) * t - y) < dy) return true;
    }
    return false;
  };
  const streets = /* @__PURE__ */ new Map(), street = (q) => {
    let d = streets.get(q);
    if (!d) {
      const e = C.edges[q], l = line(e, ox, oz, g, C), hw = halfW(e.c, e.one, e.link);
      streets.set(q, d = { id: q, hw, l, a: Math.min(...l.x) - hw, b: Math.max(...l.x) + hw, c: Math.min(...l.z) - hw, d: Math.max(...l.z) + hw });
    }
    return d;
  };
  const meets = (own2) => {
    const D = decks.filter((d) => d !== own2 && d.a < own2.b && d.b > own2.a && d.c < own2.d && d.d > own2.c), G = [];
    let lo = 1e9;
    for (const y of own2.l.y) lo = Math.min(lo, y);
    for (const q of nigh) {
      const e = C.edges[q];
      if (e.f) continue;
      const n = e.x.length - 1;
      let a = 1e9, b2 = -1e9, c = 1e9, d = -1e9;
      for (let i = 0; i <= n; i++) {
        const x = e.x[i] - ox, z = e.z[i] - oz;
        if (x < a) a = x;
        if (x > b2) b2 = x;
        if (z < c) c = z;
        if (z > d) d = z;
      }
      if (a - 14 > own2.b || b2 + 14 < own2.a || c - 14 > own2.d || d + 14 < own2.c) continue;
      let top = -1e9;
      for (const i of [0, n >> 1, n]) top = Math.max(top, e.y ? e.y[i] : g.at(e.x[i] - ox, e.z[i] - oz));
      if (lo - top > 5) continue;
      G.push(street(q));
    }
    return [D, G];
  };
  const under = (x, z, y0, y1, own2, r = 0.5) => {
    for (const d of decks) {
      if (d.id === own2 || x < d.a - r || x > d.b + r || z < d.c - r || z > d.d + r) continue;
      const { x: X, z: Z, y: Yy } = d.l;
      for (let i = 0; i < X.length - 1; i++) {
        const dx = X[i + 1] - X[i], dz = Z[i + 1] - Z[i], t = Math.max(0, Math.min(1, ((x - X[i]) * dx + (z - Z[i]) * dz) / (dx * dx + dz * dz + 1e-9)));
        if (Math.hypot(x - X[i] - dx * t, z - Z[i] - dz * t) < d.hw + 0.4 + r) {
          const y = Yy[i] + (Yy[i + 1] - Yy[i]) * t;
          if (y + 1 > y0 && y - 1.7 < y1) return true;
        }
      }
    }
    return false;
  };
  const free = (x, z, r, top, yd) => {
    let m = 1e9;
    for (const q of nigh) {
      const e = C.edges[q];
      if (e.f === 2) continue;
      const w = halfW(e.c, e.one, e.link) + (e.f ? 0.6 : WALK[e.c] ? 0.3 : 0), l = line(e, ox, oz, g, C);
      for (let i = 0; i < l.x.length - 1; i++) {
        const ax = l.x[i], az = l.z[i], dx = l.x[i + 1] - ax, dz = l.z[i + 1] - az, t = Math.max(0, Math.min(1, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz + 1e-9))), d = Math.hypot(x - ax - dx * t, z - az - dz * t);
        if (e.f && l.y[i] + (l.y[i + 1] - l.y[i]) * t > yd - 0.45) continue;
        m = Math.min(m, d - w);
        if (m < r) return false;
      }
    }
    return true;
  };
  const slab = (x, z, ax, az, a0, a1, d, y0, y1, b0, b1, code, sd) => {
    const fx = -az, fz = ax, C8 = [[a0, -d, y0], [a1, -d, y0], [a1, d, y0], [a0, d, y0], [b0, -d, y1], [b1, -d, y1], [b1, d, y1], [b0, d, y1]];
    const F = [[0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7], [3, 2, 1, 0]];
    for (const f of F) {
      const w = f.map((q, i) => put(x + ax * C8[q][0] + fx * C8[q][1], C8[q][2], z + az * C8[q][0] + fz * C8[q][1], 1 + (i > 1 ? 1 : 0), 0, (C8[q][0] + C8[q][1]) * 0.7 + 3, 0, 202, code, 9, sd));
      idx[10].push(w[0], w[1], w[2], w[0], w[2], w[3]);
    }
  };
  const pier = (x, gy, z, ax, az, top, yd, hw, code, sd) => {
    const cap = Math.min(1.7, (top - gy) * 0.3), W = Math.min(hw * 0.9, 9), r = hw > 6 ? 1.35 : 0.95;
    for (const o of [0, -1.6, 1.6, 3.2, -3.2]) if (Math.abs(o) < W * 0.5 && free(x + ax * o, z + az * o, r + 0.4, top, yd)) {
      pr.push(PR.PIER, x + ax * o, gy, z + az * o, Math.atan2(az, ax), r, r * 0.8, top);
      slab(x, z, ax, az, o - r, o + r, r * 0.8, gy - 1.5, top - cap, o - r, o + r, code, sd);
      slab(x, z, ax, az, o - r * 1.1, o + r * 1.1, r * 0.9, top - cap, top, -W, W, code, sd);
      return;
    }
    for (let o = 3; o < hw + 9; o += 1.5) if (free(x + ax * o, z + az * o, 1.2, top, yd) && free(x - ax * o, z - az * o, 1.2, top, yd)) {
      for (const g2 of [-o, o]) pr.push(PR.PIER, x + ax * g2, gy, z + az * g2, Math.atan2(az, ax), 0.85, 0.85, top);
      for (const g2 of [-o, o]) slab(x, z, ax, az, g2 - 0.85, g2 + 0.85, 0.85, gy - 1.5, top - 1.2, g2 - 0.85, g2 + 0.85, code, sd);
      const e = Math.max(W, o + 1);
      slab(x, z, ax, az, -e, e, 0.95, top - 1.3, top, -e, e, code, sd);
      return;
    }
  };
  const tubes = far ? [] : nigh.filter((q) => C.edges[q].f === 2).map(street), taken = (x, z, y, own2) => {
    for (const L of [decks, tubes]) for (const d of L) if (d.id !== own2 && covers(d, x, z, y, 0.25, 2.6)) return true;
    return false;
  };
  for (const id of C.byCh[k]) {
    const e = C.edges[id];
    if (far && e.f !== 1) continue;
    let rail = null;
    const hw = halfW(e.c, e.one, e.link), l = line(e, ox, oz, g, C), n = l.x.length, S = new Float32Array(n);
    for (let i = 1; i < n; i++) S[i] = S[i - 1] + Math.hypot(l.x[i] - l.x[i - 1], l.z[i] - l.z[i - 1]);
    const L = S[n - 1];
    if (L < 0.4) continue;
    const sl = K?.slots.get(id), tn = e.f === 2, pave = !far && e.f === 0 && !e.link && !sl && WALK[e.c] > 0 && urban(l.x[n >> 1], l.z[n >> 1]) > 0.35, mf = (q) => K && K.D[id * 2 + q] === 0 ? 64 : 0;
    eM.push(id, n, e.c | (e.link ? 8 : 0) | (e.one ? 16 : 0) | e.f << 5 | (pave ? 128 : 0), e.pc, e.lev, e.r0, e.r1, e.f0 | mf(0), e.f1 | mf(1), hw, L, K ? Math.min(999, K.D[id * 2]) : 999, K ? Math.min(999, K.D[id * 2 + 1]) : 999);
    for (let i = 0; i < n; i++) eP.push(l.x[i], l.z[i], l.y[i], l.k[i], sl ? sl.l[i] : 0, sl ? sl.r[i] : 0);
    const code = e.c | (e.link ? 8 : 0) | (e.one ? 16 : 0) | (e.pc === 2 ? 32 : 0) | (e.f0 & 1 || e.f1 & 1 ? 0 : 0) | (e.f === 1 ? 64 : 0) | (tn ? 128 : 0), sd = Math.floor(hsh(id, C.ci * 31 + C.cj) * 255), layer = 2 + (6 - e.c), zz = e.f0 & 7 | (e.f1 & 7) << 3;
    const nx = new Float32Array(n), nz = new Float32Array(n);
    for (let i = 0; i < n; i++) {
      const a = Math.max(0, i - 1), b2 = Math.min(n - 1, i + 1);
      let dx = l.x[b2] - l.x[a], dz = l.z[b2] - l.z[a];
      if (!i) {
        dx = l.t[0];
        dz = l.t[1];
      } else if (i === n - 1) {
        dx = l.t[2];
        dz = l.t[3];
      }
      const m = Math.hypot(dx, dz) || 1;
      dx /= m;
      dz /= m;
      nx[i] = -dz;
      nz[i] = dx;
    }
    const cy = 0.02;
    let pl = -1;
    const I = tn ? tub : idx[layer];
    for (let i = 0; i < n; i++) {
      const d0 = e.f0 & 16 ? 900 + S[i] : S[i] - e.r0, d1 = e.f1 & 16 ? 900 + L - S[i] : L - S[i] - e.r1, hu = tn && K ? 1 + 8 * Math.exp(-Math.min(K.D[id * 2] + S[i], K.D[id * 2 + 1] + L - S[i]) / 13) : hw;
      const a = put(l.x[i] - nx[i] * hw, l.y[i] - l.k[i] * hw + cy, l.z[i] - nz[i] * hw, -hw, hu, d0, d1, zz, code, layer, sd), b2 = put(l.x[i] + nx[i] * hw, l.y[i] + l.k[i] * hw + cy, l.z[i] + nz[i] * hw, hw, hu, d0, d1, zz, code, layer, sd);
      if (pl >= 0) I.push(pl, a, b2, pl, b2, pl + 1);
      pl = a;
    }
    const w = e.f === 0 && !e.link && !sl ? WALK[e.c] : 0, urb = w ? urban(l.x[n >> 1], l.z[n >> 1]) : 0;
    if (w && urb > 0.35) for (const sg of [-1, 1]) {
      let p = -1;
      for (let i = 0; i < n; i++) {
        const d0 = e.f0 & 16 ? 2e3 : S[i] - e.r0, d1 = e.f1 & 16 ? 2e3 : L - S[i] - e.r1, r = Math.max(0, Math.min(1, (Math.min(d0, d1) - 1) / 4)), y = l.y[i] + l.k[i] * sg * hw + 0.02, yf = y + l.k[i] * sg * w, kx = l.x[i] + nx[i] * sg * hw, kz = l.z[i] + nz[i] * sg * hw;
        if (mk.on(l.x[i] + nx[i] * sg * (hw + w * 0.55), l.z[i] + nz[i] * sg * (hw + w * 0.55), id)) {
          p = -1;
          continue;
        }
        const fx = l.x[i] + nx[i] * sg * (hw + w), fz = l.z[i] + nz[i] * sg * (hw + w);
        const a = put(kx, y - 0.03, kz, 0, w, S[i] % 2e3, 0, 201, code, 1, sd);
        put(kx, y + 0.15 * r, kz, 0, w, S[i] % 2e3, 0.2, 201, code, 1, sd);
        put(kx + nx[i] * sg * 1e-3, y + 0.15 * r, kz + nz[i] * sg * 1e-3, 0, w, S[i] % 2e3, 0, 200, code, 1, sd);
        put(fx, yf + 0.15 * r, fz, w, w, S[i] % 2e3, 0, 200, code, 1, sd);
        put(fx + nx[i] * sg * VERGE[0], yf - 0.13, fz + nz[i] * sg * VERGE[0], 1, w, S[i] % 2e3, 0, 203, code, 1, sd);
        put(fx, yf + 0.15 * r - 4e-3, fz, 0, w, S[i] % 2e3, 0, 203, code, 1, sd);
        if (p >= 0) for (const [u, q] of [[0, 1], [2, 3], [5, 4]]) {
          const a0 = p + u, b0 = p + q, a1 = a + u, b1 = a + q;
          if (sg > 0) idx[1].push(a0, a1, b1, a0, b1, b0);
          else idx[1].push(a0, b1, a1, a0, b0, b1);
        }
        p = a;
      }
    }
    if (!far && e.f === 0 && !(w && urb > 0.35)) for (const sg of [-1, 1]) {
      let p = -1;
      for (let i = 0; i < n; i++) {
        if (sl && (sg < 0 ? sl.l[i] : sl.r[i])) {
          p = -1;
          continue;
        }
        const qx = l.x[i] + nx[i] * sg * (hw + VERGE[1] * 0.5), qz = l.z[i] + nz[i] * sg * (hw + VERGE[1] * 0.5);
        if (mk.on(qx, qz, id)) {
          p = -1;
          continue;
        }
        const y = l.y[i] + l.k[i] * sg * hw + 0.02;
        const a = put(l.x[i] + nx[i] * sg * (hw - 0.03), y - 3e-3, l.z[i] + nz[i] * sg * (hw - 0.03), 0, 0, S[i] % 2e3, 0, 203, code, 1, sd);
        put(l.x[i] + nx[i] * sg * (hw + VERGE[1]), y - 0.16, l.z[i] + nz[i] * sg * (hw + VERGE[1]), 1, 0, S[i] % 2e3, 0, 203, code, 1, sd);
        if (p >= 0) {
          if (sg > 0) idx[1].push(p, a, a + 1, p, a + 1, p + 1);
          else idx[1].push(p, a + 1, a, p, p + 1, a + 1);
        }
        p = a;
      }
    }
    if (sl) walls(l, sl, hw, code, sd, put, idx[10], wl);
    if (tn && K && !far) {
      const hs = tube(C, e, l, K, (x, z, y) => {
        const v2 = mk.low(x, z);
        return v2 > y ? v2 : 1e9;
      }, code, sd, put, tub, wl);
      for (const q of [0, 1]) if (K.D[id * 2 + q] === 0) {
        const half = [0, 0];
        for (const a of arms(C, id * 2 + q)) {
          const s = K.slots.get(a >> 1);
          if (!s) continue;
          const i = a & 1 ? s.l.length - 1 : 0, A2 = a & 1 ? s.l[i] : s.r[i], B3 = a & 1 ? s.r[i] : s.l[i];
          half[0] = Math.max(half[0], A2);
          half[1] = Math.max(half[1], B3);
        }
        const o = q * 3;
        mouth(l, q, hw, hs[o], hs[o + (q ? 2 : 1)], hs[o + (q ? 1 : 2)], half, K.land, code, sd, put, idx[10], mo);
      }
    }
    if (!far && e.f === 0) {
      const out = hw + (w && urb > 0.35 ? w : 0);
      for (const sg of [-1, 1]) {
        let p = -1, b0 = null;
        for (let i = 0; i < n; i++) {
          if (sl && (sg < 0 ? sl.l[i] : sl.r[i])) {
            p = -1;
            b0 = null;
            continue;
          }
          const y = l.y[i] + l.k[i] * sg * out + 0.02, d0 = e.f0 & 16 ? 99 : S[i], d1 = e.f1 & 16 ? 99 : L - S[i], X = (o) => l.x[i] + nx[i] * sg * o, Z = (o) => l.z[i] + nz[i] * sg * o;
          let lo = 1e9;
          for (const d of [0.9, 2, 3.2, 4.6]) lo = Math.min(lo, mk.low(X(out + d), Z(out + d)));
          const dr = y - lo;
          if (dr < 0.5 || dr > 12 || mk.on(X(out + 0.15), Z(out + 0.15), id)) {
            p = -1;
            b0 = null;
            continue;
          }
          const near = Math.min(d0 - Math.min(e.r0, 12), d1 - Math.min(e.r1, 12)), ph = dr > 1.3 && near > 3 ? 0.92 * Math.min(1, (near - 3) / 4) : 0, H2 = dr + ph + 0.5, st2 = S[i] % 2e3, u = put(X(out - 0.02), y - 0.02, Z(out - 0.02), H2 - ph, H2, st2, ph, 204, code, 1, sd);
          put(X(out - 0.02), y + ph + 1e-3, Z(out - 0.02), H2, H2, st2, ph, 204, code, 1, sd);
          put(X(out - 0.02), y + ph + 1e-3, Z(out - 0.02), H2 + 0.02, H2, st2, ph, 204, code, 1, sd);
          put(X(out + 0.28), y + ph + 1e-3, Z(out + 0.28), H2 + 0.3, H2, st2, ph, 204, code, 1, sd);
          put(X(out + 0.28), y + ph + 1e-3, Z(out + 0.28), H2, H2, st2, ph, 204, code, 1, sd);
          put(X(out + 0.28), lo - 0.5, Z(out + 0.28), 0, H2, st2, ph, 204, code, 1, sd);
          if (p >= 0) for (const q of [0, 2, 4]) idx[10].push(p + q, u + q, u + q + 1, p + q, u + q + 1, p + q + 1);
          if (ph > 0.5) {
            if (b0) wl.push(b0[0], b0[1], X(out + 0.13), Z(out + 0.13), Math.min(b0[2], lo) - 0.3, Math.max(b0[3], y + ph));
            b0 = [X(out + 0.13), Z(out + 0.13), lo, y + ph];
          } else b0 = null;
          p = u;
        }
      }
    }
    if (e.f === 1) {
      const bh = e.c <= 1 ? 1.05 : 0.95, th = e.c <= 1 ? 1.7 : 1.2, W = hw + 0.35, me = decks.find((d) => d.id === id), low = [0, n - 1].map((i) => !decks.some((d) => d.id !== id && [0, d.l.x.length - 1].some((j) => Math.hypot(d.l.x[j] - l.x[i], d.l.z[j] - l.z[i]) < 1.6)));
      const pt = (s) => {
        let i = 1;
        while (i < n - 1 && S[i] < s) i++;
        const f = Math.max(0, Math.min(1, (s - S[i - 1]) / (S[i] - S[i - 1] || 1))), m = (A2) => A2[i - 1] + (A2[i] - A2[i - 1]) * f;
        return { x: m(l.x), z: m(l.z), y: m(l.y), k: m(l.k), nx: m(nx), nz: m(nz) };
      };
      const [mD, mG] = meets(me);
      const rl = rail = [-1, 1].map((sg) => {
        const open = (s) => {
          const p2 = pt(s), X = p2.x + p2.nx * sg * hw, Z = p2.z + p2.nz * sg * hw, y = p2.y + p2.k * sg * hw;
          for (const d of mD) if (covers(d, X, Z, y)) return 1;
          if (far) return 0;
          for (const d of mG) if (covers(d, X, Z, y)) return 2;
          return 0;
        };
        const R = [];
        if (!mD.length && !mG.length) R.push([0, L, low[0] ? 1 : 0, low[1] ? 1 : 0]);
        else {
          const m = Math.max(1, Math.ceil(L / (far ? 12 : 2.5)));
          let o = open(0), a = o ? -1 : 0, na = low[0] ? 1 : 0;
          for (let i = 1; i <= m; i++) {
            const s = L * i / m, p2 = open(s);
            if (!p2 !== !o) {
              let u2 = L * (i - 1) / m, v2 = s;
              for (let q = 0; q < 6; q++) {
                const w2 = (u2 + v2) / 2;
                if (!open(w2) === !o) u2 = w2;
                else v2 = w2;
              }
              if (p2) {
                if (a >= 0) R.push([a, u2 - (p2 === 2 ? 0.5 : 0), na, p2 === 2 ? 1 : 2]);
                a = -1;
              } else {
                a = v2 + (o === 2 ? 0.5 : 0);
                na = o === 2 ? 1 : 2;
              }
            }
            o = p2;
          }
          if (a >= 0) R.push([a, L, na, low[1] ? 1 : 0]);
        }
        return R.filter((r) => r[1] - r[0] > (r[2] === 1 && r[3] === 1 ? 5 : 1.2));
      });
      const T = [...S];
      for (const R of rl) for (const r of R) T.push(r[0], r[1]);
      T.sort((a, b2) => a - b2);
      let u = 0;
      for (let i = 1; i < T.length; i++) if (T[i] - T[u] > 0.04) T[++u] = T[i];
      T.length = u + 1;
      let p = -1;
      const has = [false, false], tp = [1, 1];
      for (let i = 0; i < T.length; i++) {
        const s = T[i], c = pt(s), mid = i ? (T[i - 1] + s) / 2 : -1;
        for (const q of [0, 1]) {
          const r = rl[q].find((r2) => mid > r2[0] && mid < r2[1]);
          has[q] = !!r;
          const w2 = r ?? rl[q].find((r2) => s > r2[0] - 0.05 && s < r2[1] + 0.05);
          tp[q] = w2 ? Math.min(w2[2] === 1 ? Math.min(1, 0.16 + (s - w2[0]) / 7) : 1, w2[3] === 1 ? Math.min(1, 0.16 + (w2[1] - s) / 7) : 1) : 1;
        }
        const y = c.y, cs = [[-hw, y, 0], [-hw - 0.12, y + bh * tp[0], 1], [-W, y + bh * tp[0], 1.3], [-W, y - 0.5, 2.8], [-W * 0.55, y - th, 5], [W * 0.55, y - th, 8], [W, y - 0.5, 10], [W, y + bh * tp[1], 11.5], [hw + 0.12, y + bh * tp[1], 11.8], [hw, y, 12.8]];
        let a = 0;
        cs.forEach(([t, yy, u2], q) => {
          const v2 = put(c.x + c.nx * t, yy + c.k * t, c.z + c.nz * t, u2, hw, s % 2e3, 0, 202, code, 9, sd);
          if (!q) a = v2;
        });
        if (p >= 0) for (let q = 0; q < 9; q++) {
          if (q < 3 && !has[0] || q > 5 && !has[1]) continue;
          idx[10].push(p + q, p + q + 1, a + q + 1, p + q, a + q + 1, a + q);
        }
        for (const q of [0, 1]) if (rl[q].some((r) => r[2] && Math.abs(r[0] - s) < 0.05 || r[3] && Math.abs(r[1] - s) < 0.05)) for (const [u2, v2, w2] of q ? [[9, 6, 7], [9, 7, 8]] : [[0, 1, 2], [0, 2, 3]]) idx[10].push(a + u2, a + v2, a + w2, a + u2, a + w2, a + v2);
        if (s < 0.05 && low[0] || s > L - 0.05 && low[1]) for (const [u2, v2, w2] of [[0, 3, 4], [0, 4, 5], [0, 5, 9], [9, 5, 6]]) idx[10].push(a + u2, a + v2, a + w2, a + u2, a + w2, a + v2);
        p = a;
      }
      const step = e.c <= 1 ? 34 : 26;
      for (let s = step * 0.5; s < L; s += step) {
        let i = 1;
        while (i < n - 1 && S[i] < s) i++;
        const t = (s - S[i - 1]) / (S[i] - S[i - 1] || 1), x = l.x[i - 1] + (l.x[i] - l.x[i - 1]) * t, z = l.z[i - 1] + (l.z[i] - l.z[i - 1]) * t, y = l.y[i - 1] + (l.y[i] - l.y[i - 1]) * t, gy = g.at(x, z);
        if (y - gy > 4.4) pier(x, gy, z, nx[i], nz[i], y - th + 0.1, y, hw, code, sd);
      }
    }
    if (e.f !== 2 && L > 12 && !far) {
      const along = (s, t) => {
        let i = 1;
        while (i < n - 1 && S[i] < s) i++;
        const f = (s - S[i - 1]) / (S[i] - S[i - 1] || 1);
        return [l.x[i - 1] + (l.x[i] - l.x[i - 1]) * f + nx[i] * t, l.y[i - 1] + (l.y[i] - l.y[i - 1]) * f + (l.k[i - 1] + (l.k[i] - l.k[i - 1]) * f) * t, l.z[i - 1] + (l.z[i] - l.z[i - 1]) * f + nz[i] * t, nx[i], nz[i], i];
      };
      const ok = (x, z, y, s = 0, sg = 0) => {
        if (rail && sg) {
          const R = rail[sg < 0 ? 0 : 1];
          if (!R.some((r) => s > r[0] + 1 && s < r[1] - 1)) return false;
        }
        return (e.f !== 0 || !mk.on(x, z, id)) && !taken(x, z, y, id);
      };
      const s0 = e.f0 & 16 ? 0 : e.r0 + 7, s1 = L - (e.f1 & 16 ? 0 : e.r1 + 7), u = urban(l.x[n >> 1], l.z[n >> 1]);
      if (e.c <= 4 && !(e.c <= 1 && u < 0.2)) {
        const sp = e.c <= 1 ? 42 : 33;
        let q = 0;
        for (let s = s0 + id % 7; s < s1; s += sp, q++) {
          const sg = q & 1 ? 1 : -1;
          const [x, y, z, a, b2] = along(s, sg * (hw + (e.f === 1 ? 0.1 : 0.55)));
          if (ok(x, z, y, s, sg) && !under(x, z, y, y + 8.6, id)) pr.push(PR.LAMP, x, y, z, Math.atan2(-a * sg, -b2 * sg), e.c <= 1 ? 1 : 0, sd, 0);
        }
      }
      if (w && u > 0.35) {
        const tree = hsh(id >> 2, 77) < 0.72, sp = 8 + id % 3 * 1.5;
        if (tree) for (const sg of [-1, 1]) for (let s = s0 + 2 + (sg > 0 ? sp / 2 : 0); s < s1; s += sp) {
          if (hsh(id * 31 + (s | 0), sg + 5) < 0.12) continue;
          const [x, y, z] = along(s, sg * (hw + 0.95));
          if (ok(x, z, y) && !under(x, z, y, y + 8, id, 1.6)) pr.push(PR.TREE, x, y + 0.1, z, hsh(s | 0, id) * 6.28, 0.8 + hsh(id, s | 0) * 0.5, 10 + (id >> 3) % 4, 0);
        }
        for (let s = s0 + 5 + hsh(id, 3) * 20; s < s1; s += 38 + hsh(id, s | 0) * 60) {
          const sg = hsh(s | 0, id + 1) < 0.5 ? -1 : 1, [x, y, z, a, b2] = along(s, sg * (hw + w - 0.55));
          if (ok(x, z, y) && !under(x, z, y, y + 2, id)) pr.push(hsh(id, s | 0) < 0.45 ? PR.VEND : hsh(id + 9, s | 0) < 0.5 ? PR.BIN : PR.BENCH, x, y + 0.16, z, Math.atan2(-a * sg, -b2 * sg), sd, 0, 0);
        }
      }
      if (e.c >= 5 && e.f === 0 && !sl && u > 0.18 && L > 24) {
        const sg = id & 1 ? 1 : -1;
        for (let s = 8 + id % 9; s < L - 5; s += 30) {
          const [x, y, z, a, b2] = along(s, sg * (hw + 0.35));
          if (ok(x, z, y) && !under(x, z, y - 1, y + 10.6, id, 1)) pr.push(PR.POLE, x, y, z, Math.atan2(-a * sg, -b2 * sg), 0, sd, s + 30 < L - 5 ? 1 : 0);
        }
        for (let s = 10; s < L - 8; s += 13) if (hsh(id * 7 + (s | 0), 3) < (e.c === 5 ? 0.12 : 0.07)) {
          const [x, y, z, a, b2] = along(s, -sg * (hw - 1.05));
          pr.push(PR.CAR, x, y + 0.03, z, Math.atan2(b2, -a), hsh(id, s | 0) * 1e3 | 0, 0, 0);
        }
      }
      for (const q of [0, 1]) if ((q ? e.f1 : e.f0) & 4 && !(e.one && !q)) {
        const r = q ? e.r1 : e.r0, s = q ? L - r - 0.8 : r + 0.8, rh = e.pc === 2 ? 1 : -1;
        if (s > 1 && s < L - 1) {
          const sd2 = q ? rh : -rh, [x, y, z, a, b2] = along(s, sd2 * (hw + 0.7));
          const fx = q ? b2 : -b2, fz = q ? -a : a;
          if (ok(x, z, y) && !under(x, z, y, y + 6.8, id)) pr.push(PR.SIGNAL, x, y + 0.1, z, Math.atan2(-fx, -fz), sd2 * (q ? 1 : -1), Math.abs(Math.round(Math.atan2(fz, fx) / (Math.PI / 2))) & 1, hw);
        }
      }
    }
  }
  const plates = [];
  if (!far) {
    const cx = k & 7, cz = k >> 3;
    for (const [, w] of C.disc) {
      const e = C.edges[w >> 1];
      if (e.f || Math.abs((e.ch & 7) - cx) > 1 || Math.abs((e.ch >> 3) - cz) > 1) continue;
      const b2 = bendAt(C, w);
      plates.push([b2.x - ox, b2.z - oz, halfW(e.c, e.one, e.link) * 1.12]);
    }
  }
  for (const [key, w] of C.disc) {
    const id = w >> 1, tn = C.edges[id].f === 2;
    if (C.edges[id].ch !== k || C.edges[id].guest || far && C.edges[id].f !== 1) continue;
    const e = C.edges[id], q = w & 1 ? e.x.length - 1 : 0, bd = bendAt(C, w), x = bd.x - ox, z = bd.z - oz, hw = halfW(e.c, e.one, e.link), kn = knot(C, e.id * 2 + (w & 1), g, ox, oz), y = kn ? kn.y + kn.gx * (bd.x - e.x[q]) + kn.gz * (bd.z - e.z[q]) : e.y ? e.y[q] : g.at(x, z);
    const R = hw * 1.12, lay = 2 + (6 - e.c), sd = id % 255, m = hw > 5 ? 20 : 12, u = e.c <= 4 && e.f === 0 && !e.link && WALK[e.c] && urban(x, z) > 0.35;
    const gx = kn?.gx || 0, gz = kn?.gz || 0, py = (a, b2) => y + gx * a + gz * b2;
    const fan = (r, dy, kind, I) => {
      const hu = tn && K ? 1 + 8 * Math.exp(-Math.min(K.D[id * 2 + (w & 1)], 400) / 13) : r, cd = e.c | (tn ? 128 : 0);
      const c = put(x, y + dy, z, 0, hu, -9, -9, kind, cd, kind === 200 ? 0 : lay, sd);
      for (let i = 0; i <= m; i++) {
        const a = i / m * Math.PI * 2;
        put(x + Math.cos(a) * r, py(Math.cos(a) * r, Math.sin(a) * r) + dy, z + Math.sin(a) * r, kind === 200 ? r : 0, hu, -9, -9, kind, cd, kind === 200 ? 0 : lay, sd);
        if (i) I.push(c, c + i + 1, c + i);
      }
    };
    fan(R, 0.02, 0, tn ? tub : idx[lay]);
    if (u) {
      const M = 40, RO = R + WALK[e.c] + 0.6, near = plates.filter((p) => {
        const d = Math.hypot(p[0] - x, p[1] - z);
        return d > 0.5 && d < RO + p[2];
      });
      let po = -1, pg = false;
      for (let i = 0; i <= M; i++) {
        const a = i / M * Math.PI * 2, c = Math.cos(a), s = Math.sin(a);
        let ri = R * 0.97;
        for (let r = R * 0.97; r <= RO; r += 0.4) if (mk.on(x + c * r, z + s * r) || near.some((p) => Math.hypot(x + c * r - p[0], z + s * r - p[1]) < p[2])) ri = r + 0.4;
        const gap = ri < RO - 0.25, r0 = Math.min(ri - 0.25, RO);
        const v0 = put(x + c * r0, py(c * r0, s * r0) + 6e-3, z + s * r0, r0, RO, -9, -9, 200, e.c, 0, sd);
        put(x + c * RO, py(c * RO, s * RO) + 0.012, z + s * RO, RO, RO, -9, -9, 200, e.c, 0, sd);
        if (po >= 0 && (gap || pg)) idx[0].push(po, v0 + 1, po + 1, po, v0, v0 + 1);
        po = v0;
        pg = gap;
      }
    }
  }
  const all = [];
  for (const i of [0, 1, 2, 3]) for (const q of idx[i]) all.push(q);
  const minor = all.length;
  for (const i of [4, 5, 6, 7, 8, 10]) for (const q of idx[i]) all.push(q);
  return { rP: new Float32Array(P), rA: new Int16Array(A), rB: new Uint8Array(B2), rI: new Uint32Array(all), rMain: minor, eM: new Float32Array(eM), eP: new Float32Array(eP), pr: new Float32Array(pr), tI: new Uint32Array(tub), wl: new Float32Array(wl), mo: new Float32Array(mo) };
}
var EMPTY = { rP: new Float32Array(0), rA: new Int16Array(0), rB: new Uint8Array(0), rI: new Uint32Array(0), rMain: 0, eM: new Float32Array(0), eP: new Float32Array(0), pr: new Float32Array(0), tI: new Uint32Array(0), wl: new Float32Array(0), mo: new Float32Array(0) };
function buildChunk(C, k, h, veg, full = true) {
  const g = new HG(h), u = (x, z) => {
    const i = Math.min(63, Math.max(0, Math.floor(x / 16))), j = Math.min(63, Math.max(0, Math.floor(z / 16)));
    let s = 0;
    for (let b2 = -2; b2 <= 2; b2 += 2) for (let a = -2; a <= 2; a += 2) s += veg[Math.min(63, Math.max(0, j + b2)) * 64 + Math.min(63, Math.max(0, i + a))];
    return 1 - s / 9 / 255;
  };
  const lots = new Lots(C, k, g), K = full ? sunk(C, around(C, k), (k & 7) * CH, (k >> 3) * CH, g, lots) : null, mk = full ? new Mask(C, k, g, K) : null, o = { ...buildings(C, k, g, false, mk, lots), ...full ? roads(C, k, g, u, false, mk, K) : C.byCh[k].some((i) => C.edges[i].f === 1) ? roads(C, k, g, u, true) : EMPTY };
  for (let i = 2; i < o.eP.length; i += 6) {
    const y = o.eP[i];
    if (y - 14 < o.lo) o.lo = y - 14;
    if (y + 12 > o.hi) o.hi = y + 12;
  }
  const bx = [0, 0, CH, CH], P = o.rP;
  for (let i = 0; i < P.length; i += 3) {
    const x = P[i], z = P[i + 2];
    if (x < bx[0]) bx[0] = x;
    if (z < bx[1]) bx[1] = z;
    if (x > bx[2]) bx[2] = x;
    if (z > bx[3]) bx[3] = z;
  }
  o.bx = bx;
  return o;
}
var CELLS = /* @__PURE__ */ new Map();
async function opCell(a) {
  const r = await fetch(a.u);
  if (!r.ok) throw new Error(a.u + " " + r.status);
  const t = await r.text(), q = [t.indexOf('"')];
  q.push(t.indexOf('"', q[0] + 1));
  q.push(t.indexOf('"', q[1] + 1));
  q.push(t.indexOf('"', q[2] + 1));
  CELLS.set(a.key, decodeCell(t.slice(q[0] + 1, q[1]), t.slice(q[2] + 1, q[3]), a.ci, a.cj));
  return true;
}

// test/lanes.ts
var B = process.env.DATA + "/";
var NX = 18 * 256;
var NZ = 11 * 256;
var X0 = -HALF + 7 * 8192;
var Z0 = -HALF + 12 * 8192;
var b = (0, import_fs.readFileSync)(process.argv[2]);
var H = new Float32Array(b.buffer, b.byteOffset, NX * NZ);
globalThis.fetch = async (u) => ({ ok: true, text: async () => (0, import_fs.readFileSync)(u, "latin1") });
var TYPE = ["", "lamp", "pole", "tree", "signal", "pier", "car", "vend", "sign", "gantry", "rail", "hydrant", "bin", "bench"];
var len2 = (e) => {
  let L = 0;
  for (let i = 1; i < e.x.length; i++) L += Math.hypot(e.x[i] - e.x[i - 1], e.z[i] - e.z[i - 1]);
  return Math.round(L);
};
var share = (a, b2) => {
  const P = (e) => [[e.x[0], e.z[0]], [e.x[e.x.length - 1], e.z[e.z.length - 1]]];
  return P(a).some((p) => P(b2).some((q) => Math.hypot(p[0] - q[0], p[1] - q[1]) < 1.2));
};
(async () => {
  const only = process.argv[3]?.split(","), files = (0, import_fs.readdirSync)(B).filter((f) => /^c_\d/.test(f)).map((f) => f.slice(2, -5)).filter((k) => !only || only.includes(k)), each = +(process.env.EACH || 1);
  const N = {}, bad = {};
  let km = 0;
  const say = (t, x, z, y, e, lane) => {
    const k = `${t} on c${e.c}f${e.f}`;
    N[k] = (N[k] || 0) + 1;
    const l = bad[t] = bad[t] || [];
    if (l.length < 4e3) l.push([Math.round(x * 10) / 10, Math.round(z * 10) / 10, "y" + y.toFixed(1), "c" + e.c + "f" + e.f, "lane " + lane.toFixed(1)]);
  };
  for (const key of files) {
    const [ci, cj] = key.split("_").map(Number);
    await opCell({ key, ci, cj, u: `${B}c_${key}.json` });
    const C = CELLS.get(key);
    for (let k = (ci * 3 + cj) % each; k < 64; k += each) {
      if (!C.byCh[k].length) continue;
      const i = ci * 8 + (k & 7), j = cj * 8 + (k >> 3), x0 = i * CH - HALF, z0 = j * CH - HALF, h = new Float32Array(67 * 67);
      for (let q = 0; q < 67; q++) for (let a = 0; a < 67; a++) h[q * 67 + a] = H[Math.max(0, Math.min(NZ - 1, (z0 - 512 - Z0) / 32 + q)) * NX + Math.max(0, Math.min(NX - 1, (x0 - 512 - X0) / 32 + a))];
      const D = buildChunk(C, k, h, new Uint8Array(4096), true), g = new HG(h), G = /* @__PURE__ */ new Map(), put = (x, z, r, v) => {
        for (let w = Math.floor((z - r) / 16); w <= Math.floor((z + r) / 16); w++) for (let u = Math.floor((x - r) / 16); u <= Math.floor((x + r) / 16); u++) {
          const q = w * 4096 + u;
          let l = G.get(q);
          if (!l) G.set(q, l = []);
          l.push(v);
        }
      };
      const pr = D.pr;
      for (let q = 0; q < pr.length; q += 8) if ([1, 2, 3, 4, 5, 6, 7].includes(pr[q])) put(pr[q + 1], pr[q + 3], 3, q / 8);
      const nb = pr.length / 8;
      for (let q = 0; q < D.nBox; q++) {
        const o = q * 7;
        put(D.ob[o], D.ob[o + 1], Math.hypot(D.ob[o + 4], D.ob[o + 5]) + 1.5, nb + q);
      }
      const near = [];
      for (const id of C.byCh[k]) {
        const e = C.edges[id];
        near.push({ e, l: line(e, (k & 7) * CH, (k >> 3) * CH, g, C) });
      }
      for (const { e, l } of near) {
        if (e.guest) continue;
        const sp = lanesOf(e.c, e.link), W = sp[2], n = e.one ? sp[1] : sp[0], off = [];
        for (let q = 0; q < n; q++) off.push((q - (n - 1) / 2) * W);
        for (const o of off) {
          const hit = /* @__PURE__ */ new Set();
          for (let q = 0; q < l.x.length - 1; q++) {
            const dx = l.x[q + 1] - l.x[q], dz = l.z[q + 1] - l.z[q], L = Math.hypot(dx, dz) || 1e-6, m = Math.max(1, Math.round(L / 1.5));
            for (let t = 0; t < m; t++) {
              const f = (t + 0.5) / m, x = l.x[q] + dx * f - dz / L * o, z = l.z[q] + dz * f + dx / L * o, y = l.y[q] + (l.y[q + 1] - l.y[q]) * f;
              if (x < 0 || z < 0 || x > CH || z > CH) continue;
              km += L / m / 1e3;
              for (const v of G.get(Math.floor(z / 16) * 4096 + Math.floor(x / 16)) || []) {
                if (v < nb) {
                  const p = v * 8, ty = pr[p], ex = x - pr[p + 1], ez = z - pr[p + 3];
                  if (ty === 5) {
                    if (y > pr[p + 7] - 0.3 || y + 1.5 < pr[p + 2] - 2) continue;
                    const c = Math.cos(pr[p + 4]), s = Math.sin(pr[p + 4]);
                    if (Math.abs(ex * c + ez * s) > pr[p + 5] + 0.85 || Math.abs(-ex * s + ez * c) > pr[p + 6] + 0.85) continue;
                  } else {
                    if (Math.abs(pr[p + 2] - y) > (ty === 1 ? 5 : 3) || Math.hypot(ex, ez) > (ty === 6 ? 1.7 : ty === 7 ? 1.3 : 1)) continue;
                  }
                  if (!hit.has("p" + v)) {
                    hit.add("p" + v);
                    say(TYPE[ty], x0 + x, z0 + z, y, e, o);
                  }
                } else {
                  const p = (v - nb) * 7, ob = D.ob, ex = x - ob[p], ez = z - ob[p + 1], c = Math.cos(ob[p + 6]), s = Math.sin(ob[p + 6]);
                  if (ob[p + 3] < 0.6 || y > ob[p + 2] + ob[p + 3] - 0.4 || y + 1.5 < ob[p + 2] - 3 || e.f === 2) continue;
                  if (Math.abs(ex * c + ez * s) < ob[p + 4] + 0.8 && Math.abs(-ex * s + ez * c) < ob[p + 5] + 0.8 && !hit.has("b" + v)) {
                    hit.add("b" + v);
                    say("house", x0 + x, z0 + z, y, e, o);
                  }
                }
              }
              if (t === 0 || t === m >> 1) for (const d of near) {
                if (d.e === e || d.e.f !== 1) continue;
                const X = d.l.x, Z = d.l.z, w = halfW(d.e.c, d.e.one, d.e.link);
                for (let r = 0; r < X.length - 1; r++) {
                  const ux = X[r + 1] - X[r], uz = Z[r + 1] - Z[r], uu = ux * ux + uz * uz || 1, tt = ((x - X[r]) * ux + (z - Z[r]) * uz) / uu;
                  if (tt < 0 || tt > 1) continue;
                  const dd = Math.hypot(x - X[r] - ux * tt, z - Z[r] - uz * tt), yy = d.l.y[r] + (d.l.y[r + 1] - d.l.y[r]) * tt;
                  if (dd > w + 0.35) continue;
                  const rise = yy - y;
                  if (rise > 0.35 && rise < 2.6 && !hit.has("d" + d.e.id)) {
                    hit.add("d" + d.e.id);
                    say(rise < 1.2 ? "step onto a deck" : "girder too low", x0 + x, z0 + z, y, e, o);
                    if (process.env.DETAIL) console.log("D", JSON.stringify({ x: Math.round(x0 + x), z: Math.round(z0 + z), y: +y.toFixed(1), up: +rise.toFixed(2), cos: +Math.abs((ux * dx + uz * dz) / Math.sqrt(uu) / L).toFixed(2), d: +dd.toFixed(1), at: [q, l.x.length], on: [r, X.length], share: share(e, d.e), lane: [e.c, e.link ? "L" : "", e.one ? 1 : 2, "f" + e.f, "l" + e.lev, len2(e)].join(" "), deck: [d.e.c, d.e.link ? "L" : "", d.e.one ? 1 : 2, "l" + d.e.lev, len2(d.e)].join(" ") }));
                  }
                }
              }
            }
          }
        }
      }
    }
    CELLS.delete(key);
  }
  console.log("lane km", km.toFixed(0));
  for (const [k, v] of Object.entries(N).sort((a, b2) => b2[1] - a[1])) console.log("  ", k.padEnd(28), v);
  const T = +(process.env.TOP || 5);
  for (const [k, l] of Object.entries(bad)) {
    const s = Math.max(1, Math.floor(l.length / T));
    console.log(k, l.length, l.filter((_, i) => i % s === 0).slice(0, T).map((v) => v.join(" ")).join(" | "));
  }
})();
