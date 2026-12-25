"use strict";

// test/roads.ts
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

// src/world/line.ts
var SG = [38, 38, 32, 26, 20, 13, 9];
var SD = [18, 16, 14, 12, 10, 8, 6];
var VD = [25, 23, 20, 16, 13, 9, 7];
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
    let X2 = 0, Z2 = 0;
    do {
      i += s;
      X2 = e.x[i] - x;
      Z2 = e.z[i] - z;
    } while (X2 * X2 + Z2 * Z2 < 100 && i + s >= 0 && i + s < n);
    const l = Math.hypot(X2, Z2) || 1;
    return [X2 / l, Z2 / l];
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
  const N = { at: at2, mate };
  nets.set(C, N);
  return N;
}
var endY = (C, m, g, ox, oz) => {
  const e = C.edges[m >> 1], i = m & 1 ? e.x.length - 1 : 0;
  return e.y ? e.y[i] : g.at(e.x[i] - ox, e.z[i] - oz);
};
function run(C, N, m, g, ox, oz, t, d, n, put) {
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
    if (o < 0 || Math.abs(endY(C, m ^ 1, g, ox, oz) - endY(C, o, g, ox, oz)) > 0.9) break;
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
  let c = run(C, N, id, g, ox, oz, 0, d, m + 1, (i, h2) => {
    raw[o + i] = h2;
  });
  for (; c <= m; c++) raw[o + c] = endY(C, id + 1, g, ox, oz);
  for (const q of [0, 1]) {
    const M = N.mate[id + q], z = q ? o + m : o, s = q ? 1 : -1, n = M < 0 || Math.abs(endY(C, id + q, g, ox, oz) - endY(C, M, g, ox, oz)) > 0.9 ? 0 : run(C, N, M, g, ox, oz, d, d, o, (i, h2) => {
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
  const N = net(C), e = C.edges[m >> 1], i0 = m & 1 ? e.x.length - 1 : 0, x = e.x[i0], z = e.z[i0], all = N.at.get(kkey(x, z)), y1 = endY(C, m, g, ox, oz), A = all?.filter((q) => C.edges[q >> 1].f !== 2 && Math.abs(endY(C, q, g, ox, oz) - y1) < 0.9) ?? [];
  if (A.length < 2 || !A.includes(m)) {
    K.set(m, null);
    return null;
  }
  let c0 = 9;
  for (const q of A) c0 = Math.min(c0, rank(C.edges[q >> 1]));
  const M = [0, 0, 0, 0, 0, 0], R = [0, 0, 0];
  let tx = 0, tz = 0, lead = 0, W = 0;
  for (const q of A) {
    const r = C.edges[q >> 1], n = r.x.length, s = q & 1 ? -1 : 1, D = Math.max(9, halfW(r.c, r.one) * 1.5), f2 = 5 ** (c0 - rank(r)), p = prof(C, r, g, ox, oz), len = (p.h.length - 3) * p.d;
    W += f2;
    const add = (X3, Z3, h2) => {
      M[0] += f2;
      M[1] += f2 * X3;
      M[2] += f2 * Z3;
      M[3] += f2 * X3 * X3;
      M[4] += f2 * X3 * Z3;
      M[5] += f2 * Z3 * Z3;
      R[0] += f2 * h2;
      R[1] += f2 * h2 * X3;
      R[2] += f2 * h2 * Z3;
    };
    let i = q & 1 ? n - 1 : 0, l = 0, X2 = 0, Z2 = 0;
    add(0, 0, at(p, q & 1 ? len : 0) - y1);
    for (const t of [D / 2, D]) {
      let done = false;
      while (!done) {
        if (i + s < 0 || i + s >= n) break;
        const dx = r.x[i + s] - r.x[i], dz = r.z[i + s] - r.z[i], w = Math.hypot(dx, dz) || 1e-6;
        if (l + w >= t) {
          const a2 = (t - l) / w;
          X2 = r.x[i] + dx * a2 - x;
          Z2 = r.z[i] + dz * a2 - z;
          add(X2, Z2, at(p, q & 1 ? len - t : t) - y1);
          done = true;
        } else {
          l += w;
          i += s;
        }
      }
      if (!done) {
        X2 = r.x[i] - x;
        Z2 = r.z[i] - z;
        if (l > 1) add(X2, Z2, at(p, q & 1 ? 0 : len) - y1);
        break;
      }
    }
    l = Math.hypot(X2, Z2);
    if (l > 0.5 && f2 > 0.9) {
      X2 /= l;
      Z2 /= l;
      tx += X2 * X2 - Z2 * Z2;
      tz += 2 * X2 * Z2;
      lead++;
    }
  }
  const eps = 0.12 * W;
  M[3] += eps;
  M[5] += eps;
  const [a, b2, c, d, f, h] = M, A1 = d * h - f * f, A2 = c * f - b2 * h, A3 = b2 * f - c * d, det = a * A1 + b2 * A2 + c * A3, Y = (R[0] * A1 + R[1] * A2 + R[2] * A3) / det, gx = (R[0] * A2 + R[1] * (a * h - c * c) + R[2] * (b2 * c - a * f)) / det, gz = (R[0] * A3 + R[1] * (b2 * c - a * f) + R[2] * (a * d - b2 * b2)) / det;
  const th = Math.atan2(tz, tx) / 2, px = Math.cos(th), pz = Math.sin(th), lim = lead > 0 && Math.hypot(tx, tz) > lead * 0.6 ? 0.035 : 0.07, g1 = Math.max(-0.15, Math.min(0.15, gx * px + gz * pz)), g2 = Math.max(-lim, Math.min(lim, gz * px - gx * pz)), k = { y: y1 + Y, gx: g1 * px - g2 * pz, gz: g1 * pz + g2 * px, w: A.map((q) => [halfW(C.edges[q >> 1].c, C.edges[q >> 1].one), q]).sort((p, q) => q[0] - p[0]), c0 };
  K.set(m, k);
  return k;
}
function line(e, ox, oz, g, C) {
  const MM = memo(g).l, had = MM.get(e.id);
  if (had) return had;
  const n = e.x.length, X2 = [], Z2 = [], Y = [], px = (i) => e.x[i] - ox, pz = (i) => e.z[i] - oz, main = e.c <= 4, pf = prof(C, e, g, ox, oz);
  let run0 = 0;
  for (let i = 0; i < n - 1; i++) {
    const x1 = px(i), z1 = pz(i), x2 = px(i + 1), z2 = pz(i + 1), L = Math.hypot(x2 - x1, z2 - z1), x0 = i ? px(i - 1) : 2 * x1 - x2, z0 = i ? pz(i - 1) : 2 * z1 - z2, x3 = i < n - 2 ? px(i + 2) : 2 * x2 - x1, z3 = i < n - 2 ? pz(i + 2) : 2 * z2 - z1;
    const l0 = Math.hypot(x1 - x0, z1 - z0) || 1, l3 = Math.hypot(x3 - x2, z3 - z2) || 1;
    const c0 = ((x1 - x0) * (x2 - x1) + (z1 - z0) * (z2 - z1)) / (l0 * L || 1), c1 = ((x2 - x1) * (x3 - x2) + (z2 - z1) * (z3 - z2)) / (L * l3 || 1), bend = Math.min(c0, c1) < 0.9992 && Math.min(c0, c1) > 0.3;
    const st2 = Math.max(1, Math.ceil(L / (bend ? main ? 7 : 6 : e.y ? 24 : 12)));
    const k = Math.min(1, 60 / L);
    const t1x = ((x2 - x1) / L * l0 + (x1 - x0) / l0 * L) / (l0 + L) * L, t1z = ((z2 - z1) / L * l0 + (z1 - z0) / l0 * L) / (l0 + L) * L, t2x = ((x3 - x2) / l3 * L + (x2 - x1) / L * l3) / (l3 + L) * L, t2z = ((z3 - z2) / l3 * L + (z2 - z1) / L * l3) / (l3 + L) * L;
    for (let q = 0; q < st2; q++) {
      const t = q / st2, a = t * t * (3 - 2 * t), b2 = t * (1 - t) * (1 - t), c = t * t * (t - 1);
      const u = bend ? 1 : 0, lx = x1 + (x2 - x1) * t, lz = z1 + (z2 - z1) * t, hx = x1 + (x2 - x1) * a + t1x * b2 + t2x * c, hz = z1 + (z2 - z1) * a + t1z * b2 + t2z * c;
      X2.push(lx + (hx - lx) * u * (k > 0.2 ? 1 : 0));
      Z2.push(lz + (hz - lz) * u * (k > 0.2 ? 1 : 0));
      Y.push(at(pf, run0 + L * t));
    }
    run0 += L;
  }
  X2.push(px(n - 1));
  Z2.push(pz(n - 1));
  Y.push(at(pf, run0));
  const m = X2.length;
  const K = [knot(C, e.id * 2, g, ox, oz), knot(C, e.id * 2 + 1, g, ox, oz)], S = [0];
  for (let i = 1; i < m; i++) S.push(S[i - 1] + Math.hypot(X2[i] - X2[i - 1], Z2[i] - Z2[i - 1]));
  let o = { x: X2, z: Z2, y: Y, k: new Array(m).fill(0) };
  if (K[0] || K[1]) {
    const L = S[m - 1] || 1e-6, far = (q, r) => {
      const w = K[q].w.find((v) => v[1] !== e.id * 2 + q)[0];
      return (q ? e.f1 : e.f0) & 16 ? Math.min(2, L * 0.3) : Math.min(Math.max(w + 1, Math.min(r, 22)), L * 0.45);
    }, R = [K[0] ? far(0, e.r0) : 0, K[1] ? far(1, e.r1) : 0], V2 = (VD[e.c] * (e.link ? 0.72 : 1)) ** 2 / 1.5, off = (q, s) => {
      const n2 = K[q], e0 = q ? m - 1 : 0, S0 = q ? L - s : s;
      let i2 = 0;
      while (i2 < m - 2 && S[i2 + 1] < S0) i2++;
      const f = (S0 - S[i2]) / (S[i2 + 1] - S[i2] || 1);
      return at(pf, S0 / L * run0) - n2.y - n2.gx * (X2[i2] + (X2[i2 + 1] - X2[i2]) * f - X2[e0]) - n2.gz * (Z2[i2] + (Z2[i2 + 1] - Z2[i2]) * f - Z2[e0]);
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
    o = { x: [], z: [], y: [], k: [] };
    let i = 0;
    for (const s of want) {
      while (i < m - 2 && S[i + 1] < s) i++;
      const f = Math.max(0, Math.min(1, (s - S[i]) / (S[i + 1] - S[i] || 1))), x = X2[i] + (X2[i + 1] - X2[i]) * f, z = Z2[i] + (Z2[i + 1] - Z2[i]) * f;
      let y = at(pf, s / L * run0), k = 0;
      const b2 = K[0] && K[1] ? st((s / L - a0) / Math.max(0.02, 1 - a0 - a1)) : K[1] ? 1 : 0, w = [K[0] ? (1 - st((s - R[0]) / T[0])) * (1 - b2) : 0, K[1] ? (1 - st((L - s - R[1]) / T[1])) * b2 : 0], raw = y, dx = X2[i + 1] - X2[i], dz = Z2[i + 1] - Z2[i], l = Math.hypot(dx, dz) || 1;
      for (const q of [0, 1]) if (w[q] > 0) {
        const n2 = K[q], e0 = q ? m - 1 : 0;
        y += w[q] * (n2.y + n2.gx * (x - X2[e0]) + n2.gz * (z - Z2[e0]) - raw);
        k += w[q] * (n2.gz * dx - n2.gx * dz) / l;
      }
      o.x.push(x);
      o.z.push(z);
      o.y.push(y);
      o.k.push(k);
    }
  }
  for (let r = 0; r < 2; r++) {
    const n2 = o.x.length, g2 = grades(o.x, o.y, o.z), p = { x: [], z: [], y: [], k: [] };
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
var halfW = (c, one) => {
  const s = SPEC[c];
  return (one ? s[1] : s[0]) * s[2] / 2 + s[3];
};
var WALK = [0, 0, 2.6, 2.4, 1.9, 0, 0];
var un = (a, o, n) => {
  const r = new Int32Array(n);
  for (let i = 0; i < n; i++) {
    const z = a[o + i] << 8 | a[o + n + i];
    r[i] = z >>> 1 ^ -(z & 1);
  }
  return r;
};
function decodeRoads(s, ci, cj) {
  const byCh = Array.from({ length: 64 }, () => []);
  const edges = [], disc = /* @__PURE__ */ new Map();
  if (!s) return { edges, byCh, disc };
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
  for (let i = 0; i < ne; i++) {
    const n = cnt[i], A = at2[i], B2 = at2[ne + i], x = new Float32Array(n), z = new Float32Array(n), hy = A & 128, y = hy ? new Float32Array(n) : null;
    let X2 = 0, Z2 = 0, Y = 0;
    for (let j = 0; j < n; j++, p++) {
      X2 += dx[p];
      Z2 += dz[p];
      x[j] = X2 / 4 + 4096;
      z[j] = Z2 / 4 + 4096;
      if (y) {
        Y += dy[k++];
        y[j] = Y / 16;
      }
    }
    const m = n >> 1, cx = Math.min(7, Math.max(0, Math.floor((x[m] + x[m - 1]) / 2 / CH))), cz = Math.min(7, Math.max(0, Math.floor((z[m] + z[m - 1]) / 2 / CH))), ch = cz * 8 + cx;
    const e = { c: A & 7, link: !!(A & 8), one: !!(A & 16), f: A >> 5 & 3, lev: (B2 & 15) - 8, pc: B2 >> 4 & 3, r0: at2[2 * ne + i] / 4, r1: at2[3 * ne + i] / 4, f0: at2[4 * ne + i], f1: at2[5 * ne + i], x, z, y, ch, id: i };
    edges.push(e);
    byCh[ch].push(i);
    for (const w of [0, 1]) if ((w ? e.f1 : e.f0) & 32) {
      const t = w ? n - 1 : 0, key = Math.round(x[t] * 4) * 65536 + Math.round(z[t] * 4) + (e.f ? 0.5 : 0), hw = halfW(e.c, e.one), cur = disc.get(key);
      if (cur === void 0 || halfW(edges[cur >> 1].c, edges[cur >> 1].one) < hw) disc.set(key, i * 2 + w);
    }
  }
  return { edges, byCh, disc };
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
      let X2 = 0, Z2 = 0;
      for (let j = 0; j < cnt[i]; j++, k++) {
        X2 += dx[k];
        Z2 += dz[k];
        p[k * 2] = X2;
        p[k * 2 + 1] = Z2;
      }
      po[i + 1] = k;
    }
    box = { n, d, N: nb, off: boff };
    poly = { off: poff, cnt, h, st: st2, p, po };
  }
  return { ci, cj, edges: R.edges, byCh: R.byCh, disc: R.disc, box, poly };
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
  const X2 = (i) => p[(o + v[(i + v.length) % v.length]) * 2], Z2 = (i) => p[(o + v[(i + v.length) % v.length]) * 2 + 1];
  while (v.length > 3 && g++ < 900) {
    let ok = false;
    for (let i = 0; i < v.length; i++) {
      const ax = X2(i - 1), az = Z2(i - 1), bx = X2(i), bz = Z2(i), cx = X2(i + 1), cz = Z2(i + 1), cr = (bx - ax) * (cz - az) - (cx - ax) * (bz - az);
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
        const px = X2(k), pz = Z2(k);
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
    for (let b2 = -1; b2 <= 1; b2++) for (let a = -1; a <= 1; a++) {
      if (cx + a < 0 || cx + a > 7 || cz + b2 < 0 || cz + b2 > 7) continue;
      for (const id of C.byCh[(cz + b2) * 8 + cx + a]) {
        const e = C.edges[id];
        if (e.f) continue;
        let far = true;
        for (let i = 0; i < e.x.length && far; i++) {
          const x = e.x[i] - ox, z = e.z[i] - oz;
          if (x > -60 && x < CH + 60 && z > -60 && z < CH + 60) far = false;
        }
        if (far) continue;
        const l = line(e, ox, oz, g, C), w = halfW(e.c, e.one) + (e.link ? 0 : WALK[e.c]) + 0.5, R = w + BLEND;
        for (let q = 0; q < l.x.length - 1; q++) {
          const ax = l.x[q], az = l.z[q], dx = l.x[q + 1] - ax, dz = l.z[q + 1] - az, l2 = dx * dx + dz * dz + 1e-9, i0 = Math.max(0, Math.ceil((Math.min(ax, ax + dx) - R + 20) / 8)), i1 = Math.min(N - 1, Math.floor((Math.max(ax, ax + dx) + R + 20) / 8)), j0 = Math.max(0, Math.ceil((Math.min(az, az + dz) - R + 20) / 8)), j1 = Math.min(N - 1, Math.floor((Math.max(az, az + dz) + R + 20) / 8));
          for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) {
            const px = i * 8 - 20 - ax, pz = j * 8 - 20 - az, t = Math.max(0, Math.min(1, (px * dx + pz * dz) / l2)), d = Math.hypot(px - dx * t, pz - dz * t);
            if (d > R) continue;
            const a2 = d < w ? 1 : 1 - (d - w) / BLEND, a22 = (d < w ? 1e4 : a2 * a2 * a2 * a2) * (7 - e.c), n = j * N + i;
            if (a2 > this.A[n]) this.A[n] = a2;
            this.B[n] += (l.y[q] + (l.y[q + 1] - l.y[q]) * t + (l.k[q] + (l.k[q + 1] - l.k[q]) * t) * Math.max(-w, Math.min(w, (pz * dx - px * dz) / Math.sqrt(l2)))) * a22;
            this.W[n] += a22;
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
var Mask = class {
  constructor(C, k) {
    this.m = new Uint16Array(1056 * 1056);
    this.two = new Uint8Array(1056 * 1056);
    const cx = k & 7, cz = k >> 3, ox = cx * CH - 16, oz = cz * CH - 16, N = 1056;
    for (let b2 = -1; b2 <= 1; b2++) for (let a = -1; a <= 1; a++) {
      if (cx + a < 0 || cx + a > 7 || cz + b2 < 0 || cz + b2 > 7) continue;
      for (const id of C.byCh[(cz + b2) * 8 + cx + a]) {
        const e = C.edges[id];
        if (e.f) continue;
        const w = halfW(e.c, e.one);
        for (let q = 0; q < e.x.length - 1; q++) {
          const ax = e.x[q] - ox, az = e.z[q] - oz, dx = e.x[q + 1] - ox - ax, dz = e.z[q + 1] - oz - az, l2 = dx * dx + dz * dz + 1e-9, i0 = Math.max(0, Math.floor(Math.min(ax, ax + dx) - w)), i1 = Math.min(N - 1, Math.ceil(Math.max(ax, ax + dx) + w)), j0 = Math.max(0, Math.floor(Math.min(az, az + dz) - w)), j1 = Math.min(N - 1, Math.ceil(Math.max(az, az + dz) + w));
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
              if (!c) this.m[n] = id + 1;
              else if (c !== id + 1) this.two[n] = 1;
            }
          }
        }
      }
    }
  }
  /** covered by a road other than `own` */
  on(x, z, own = -1) {
    const i = Math.floor(x + 16), j = Math.floor(z + 16);
    if (i < 0 || j < 0 || i >= 1056 || j >= 1056) return false;
    const n = j * 1056 + i, c = this.m[n];
    return c > 0 && (c !== own + 1 || this.two[n] > 0);
  }
};
function buildings(C, k, g, kr) {
  const lots = new Lots(C, k, g);
  const B2 = C.box, a = B2.off[k], b2 = B2.off[k + 1], n = b2 - a, N = B2.N, box = new Uint16Array(n * 8), ob = new Float32Array(n * 7);
  let lo = 1e9, hi = -1e9;
  for (let i = 0; i < n; i++) {
    const j = a + i, d = B2.d, xh = d[2 * N + j], x = (d[j] | (xh & 15) << 8) / 4 + 0.125, z = (d[N + j] | xh >> 4 << 8) / 4 + 0.125, hx = d[3 * N + j] / 4, hz = d[4 * N + j] / 4, an = d[5 * N + j] / 256 * Math.PI, h = H8(d[6 * N + j]), st2 = d[7 * N + j], c = Math.cos(an), s = Math.sin(an);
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
    const o = P.po[i], m = P.cnt[i], h = H8(P.h[i]), st2 = P.st[i], seed = Math.floor(hsh(i, C.cj * 89 + C.ci) * 4096);
    let y = 1e9;
    for (let q = 0; q < m; q++) y = Math.min(y, g.at(P.p[(o + q) * 2] / 4, P.p[(o + q) * 2 + 1] / 4));
    y -= 0.15;
    {
      let ba = 0, by = 0;
      for (let q = 0; q < m; q++) {
        const [ry, a2] = lots.at(P.p[(o + q) * 2] / 4, P.p[(o + q) * 2 + 1] / 4);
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
      const x = P.p[(o + q) * 2] / 4, z = P.p[(o + q) * 2 + 1] / 4;
      po.push(x, z);
      pP.set([C16((x + 128) * 48), C16((z + 128) * 48), Y1, h * 16, C16(x * 16 + 8192), C16(z * 16 + 8192), 65535, code], v * 8);
      v++;
    }
    ear(P.p, o, m, pI, cap);
    for (let q = 0; q < m; q++) {
      const r = (q + 1) % m, x0 = P.p[(o + q) * 2] / 4, z0 = P.p[(o + q) * 2 + 1] / 4, x1 = P.p[(o + r) * 2] / 4, z1 = P.p[(o + r) * 2 + 1] / 4, L = Math.hypot(x1 - x0, z1 - z0), an = Math.atan2(-(x1 - x0), z1 - z0), A = (an / (2 * Math.PI) + 1) % 1 * 65e3;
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
function roads(C, k, g, urban) {
  const ox = (k & 7) * CH, oz = (k >> 3) * CH, P = [], A = [], B2 = [], pr = [], eM = [], eP = [];
  const idx = Array.from({ length: 11 }, () => []);
  let v = 0;
  const put = (x, y, z, t, hw, d0, d1, kind, code, layer, sd) => {
    P.push(x, y, z);
    A.push(t * 64, hw * 64, Math.max(-32e3, Math.min(32e3, d0 * 16)), Math.max(-32e3, Math.min(32e3, d1 * 16)));
    B2.push(kind, code, layer, sd);
    return v++;
  };
  const mk = new Mask(C, k);
  const decks = [];
  {
    const cx = k & 7, cz = k >> 3;
    for (let b2 = -1; b2 <= 1; b2++) for (let a = -1; a <= 1; a++) {
      if (cx + a < 0 || cx + a > 7 || cz + b2 < 0 || cz + b2 > 7) continue;
      for (const id of C.byCh[(cz + b2) * 8 + cx + a]) {
        const e = C.edges[id];
        if (e.f !== 1) continue;
        const l = line(e, ox, oz, g, C), hw = halfW(e.c, e.one);
        decks.push({ id, hw, l, a: Math.min(...l.x) - hw, b: Math.max(...l.x) + hw, c: Math.min(...l.z) - hw, d: Math.max(...l.z) + hw });
      }
    }
  }
  const joins = (x, z, y, own) => {
    for (const d of decks) {
      if (d.id === own || x < d.a || x > d.b || z < d.c || z > d.d) continue;
      const { x: X2, z: Z2, y: Yy } = d.l;
      for (let i = 0; i < X2.length - 1; i++) {
        const dx = X2[i + 1] - X2[i], dz = Z2[i + 1] - Z2[i], t = Math.max(0, Math.min(1, ((x - X2[i]) * dx + (z - Z2[i]) * dz) / (dx * dx + dz * dz + 1e-9)));
        if (Math.hypot(x - X2[i] - dx * t, z - Z2[i] - dz * t) < d.hw - 0.3 && Math.abs(Yy[i] + (Yy[i + 1] - Yy[i]) * t - y) < 1.3) return true;
      }
    }
    return false;
  };
  const free = (x, z, r) => {
    let m = 1e9;
    for (const q of C.byCh[k]) {
      const e = C.edges[q];
      if (e.f) continue;
      const w = halfW(e.c, e.one) + (WALK[e.c] ? 0.3 : 0);
      for (let i = 0; i < e.x.length - 1; i++) {
        const ax = e.x[i] - ox, az = e.z[i] - oz, dx = e.x[i + 1] - ox - ax, dz = e.z[i + 1] - oz - az, t = Math.max(0, Math.min(1, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz + 1e-9))), d = Math.hypot(x - ax - dx * t, z - az - dz * t);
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
  const pier = (x, gy, z, ax, az, top, hw, code, sd) => {
    const cap = Math.min(1.7, (top - gy) * 0.3), W = Math.min(hw * 0.9, 9), r = hw > 6 ? 1.35 : 0.95;
    for (const o of [0, -1.6, 1.6, 3.2, -3.2]) if (Math.abs(o) < W * 0.5 && free(x + ax * o, z + az * o, r + 0.4)) {
      pr.push(PR.PIER, x + ax * o, gy, z + az * o, Math.atan2(az, ax), r, r * 0.8, top);
      slab(x, z, ax, az, o - r, o + r, r * 0.8, gy - 1.5, top - cap, o - r, o + r, code, sd);
      slab(x, z, ax, az, o - r * 1.1, o + r * 1.1, r * 0.9, top - cap, top, -W, W, code, sd);
      return;
    }
    for (let o = 3; o < hw + 9; o += 1.5) if (free(x + ax * o, z + az * o, 1.2) && free(x - ax * o, z - az * o, 1.2)) {
      for (const g2 of [-o, o]) pr.push(PR.PIER, x + ax * g2, gy, z + az * g2, Math.atan2(az, ax), 0.85, 0.85, top);
      for (const g2 of [-o, o]) slab(x, z, ax, az, g2 - 0.85, g2 + 0.85, 0.85, gy - 1.5, top - 1.2, g2 - 0.85, g2 + 0.85, code, sd);
      const e = Math.max(W, o + 1);
      slab(x, z, ax, az, -e, e, 0.95, top - 1.3, top, -e, e, code, sd);
      return;
    }
  };
  for (const id of C.byCh[k]) {
    const e = C.edges[id], hw = halfW(e.c, e.one), l = line(e, ox, oz, g, C), n = l.x.length, S = new Float32Array(n);
    for (let i = 1; i < n; i++) S[i] = S[i - 1] + Math.hypot(l.x[i] - l.x[i - 1], l.z[i] - l.z[i - 1]);
    const L = S[n - 1];
    if (L < 0.4) continue;
    eM.push(id, n, e.c | (e.link ? 8 : 0) | (e.one ? 16 : 0) | e.f << 5, e.pc, e.lev, e.r0, e.r1, e.f0, e.f1, hw, L);
    for (let i = 0; i < n; i++) eP.push(l.x[i], l.z[i], l.y[i], l.k[i]);
    const code = e.c | (e.link ? 8 : 0) | (e.one ? 16 : 0) | (e.pc === 2 ? 32 : 0) | (e.f0 & 1 || e.f1 & 1 ? 0 : 0) | (e.f === 1 ? 64 : 0), sd = Math.floor(hsh(id, C.ci * 31 + C.cj) * 255), layer = 2 + (6 - e.c), zz = e.f0 & 7 | (e.f1 & 7) << 3;
    const nx = new Float32Array(n), nz = new Float32Array(n);
    for (let i = 0; i < n; i++) {
      const a = Math.max(0, i - 1), b2 = Math.min(n - 1, i + 1);
      let dx = l.x[b2] - l.x[a], dz = l.z[b2] - l.z[a];
      const m = Math.hypot(dx, dz) || 1;
      dx /= m;
      dz /= m;
      nx[i] = -dz;
      nz[i] = dx;
    }
    const cy = e.f === 2 ? 0 : 0.02;
    let pl = -1;
    const I = idx[layer];
    for (let i = 0; i < n; i++) {
      const d0 = e.f0 & 16 ? 900 + S[i] : S[i] - e.r0, d1 = e.f1 & 16 ? 900 + L - S[i] : L - S[i] - e.r1;
      const a = put(l.x[i] - nx[i] * hw, l.y[i] - l.k[i] * hw + cy, l.z[i] - nz[i] * hw, -hw, hw, d0, d1, zz, code, layer, sd), b2 = put(l.x[i] + nx[i] * hw, l.y[i] + l.k[i] * hw + cy, l.z[i] + nz[i] * hw, hw, hw, d0, d1, zz, code, layer, sd);
      if (pl >= 0) I.push(pl, a, b2, pl, b2, pl + 1);
      pl = a;
    }
    const w = e.f === 0 && !e.link ? WALK[e.c] : 0, urb = w ? urban(l.x[n >> 1], l.z[n >> 1]) : 0;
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
        put(fx, yf - 0.5, fz, w, w, S[i] % 2e3, 0, 201, code, 1, sd);
        if (p >= 0) for (const [u, q] of [[0, 1], [2, 3], [3, 4]]) {
          const a0 = p + u, b0 = p + q, a1 = a + u, b1 = a + q;
          if (sg > 0) idx[1].push(a0, a1, b1, a0, b1, b0);
          else idx[1].push(a0, b1, a1, a0, b0, b1);
        }
        p = a;
      }
    }
    if (e.f === 1) {
      const bh = e.c <= 1 ? 1.05 : 0.95, th = e.c <= 1 ? 1.7 : 1.2, W = hw + 0.35, low = [0, n - 1].map((i) => !decks.some((d) => d.id !== id && [0, d.l.x.length - 1].some((j) => Math.hypot(d.l.x[j] - l.x[i], d.l.z[j] - l.z[i]) < 1.6)));
      let p = -1, oL = false, oR = false;
      for (let i = 0; i < n; i++) {
        const X2 = (s2) => l.x[i] + nx[i] * s2, Z2 = (s2) => l.z[i] + nz[i] * s2, y = l.y[i], s = S[i] % 2e3, tp = Math.min(low[0] ? Math.min(1, 0.16 + S[i] / 9) : 1, low[1] ? Math.min(1, 0.16 + (L - S[i]) / 9) : 1);
        const cs = [[-hw, y, 0], [-hw - 0.12, y + bh * tp, 1], [-W, y + bh * tp, 1.3], [-W, y - 0.5, 2.8], [-W * 0.55, y - th, 5], [W * 0.55, y - th, 8], [W, y - 0.5, 10], [W, y + bh * tp, 11.5], [hw + 0.12, y + bh * tp, 11.8], [hw, y, 12.8]];
        let a = 0;
        cs.forEach(([t, yy, u], q) => {
          const c = put(X2(t), yy + l.k[i] * t, Z2(t), u, hw, s, 0, 202, code, 9, sd);
          if (!q) a = c;
        });
        const jl = joins(X2(-hw), Z2(-hw), y, id), jr = joins(X2(hw), Z2(hw), y, id);
        if (p >= 0) for (let q = 0; q < 9; q++) {
          if (q < 3 && (jl || oL) || q > 5 && (jr || oR)) continue;
          idx[10].push(p + q, p + q + 1, a + q + 1, p + q, a + q + 1, a + q);
        }
        if (i === 0 && low[0] || i === n - 1 && low[1]) for (const [u, w2, q] of [[0, 1, 2], [0, 2, 3], [0, 3, 4], [0, 4, 5], [0, 5, 9], [9, 5, 6], [9, 6, 7], [9, 7, 8]]) idx[10].push(a + u, a + w2, a + q, a + u, a + q, a + w2);
        oL = jl;
        oR = jr;
        p = a;
      }
      const step = e.c <= 1 ? 34 : 26;
      for (let s = step * 0.5; s < L; s += step) {
        let i = 1;
        while (i < n - 1 && S[i] < s) i++;
        const t = (s - S[i - 1]) / (S[i] - S[i - 1] || 1), x = l.x[i - 1] + (l.x[i] - l.x[i - 1]) * t, z = l.z[i - 1] + (l.z[i] - l.z[i - 1]) * t, y = l.y[i - 1] + (l.y[i] - l.y[i - 1]) * t, gy = g.at(x, z);
        if (y - gy > 4.4) pier(x, gy, z, nx[i], nz[i], y - th + 0.1, hw, code, sd);
      }
    }
    if (e.f !== 2 && L > 12) {
      const along = (s, t) => {
        let i = 1;
        while (i < n - 1 && S[i] < s) i++;
        const f = (s - S[i - 1]) / (S[i] - S[i - 1] || 1);
        return [l.x[i - 1] + (l.x[i] - l.x[i - 1]) * f + nx[i] * t, l.y[i - 1] + (l.y[i] - l.y[i - 1]) * f + (l.k[i - 1] + (l.k[i] - l.k[i - 1]) * f) * t, l.z[i - 1] + (l.z[i] - l.z[i - 1]) * f + nz[i] * t, nx[i], nz[i], i];
      };
      const ok = (x, z) => e.f !== 0 || !mk.on(x, z, id);
      const s0 = e.f0 & 16 ? 0 : e.r0 + 7, s1 = L - (e.f1 & 16 ? 0 : e.r1 + 7), u = urban(l.x[n >> 1], l.z[n >> 1]);
      if (e.c <= 4 && !(e.c <= 1 && u < 0.2)) {
        const sp = e.c <= 1 ? 42 : 33;
        let q = 0;
        for (let s = s0 + id % 7; s < s1; s += sp, q++) {
          const sg = q & 1 ? 1 : -1;
          const [x, y, z, a, b2] = along(s, sg * (hw + (e.f === 1 ? 0.1 : 0.55)));
          if (ok(x, z)) pr.push(PR.LAMP, x, y, z, Math.atan2(-a * sg, -b2 * sg), e.c <= 1 ? 1 : 0, sd, 0);
        }
      }
      if (w && u > 0.35) {
        const tree = hsh(id >> 2, 77) < 0.72, sp = 8 + id % 3 * 1.5;
        if (tree) for (const sg of [-1, 1]) for (let s = s0 + 2 + (sg > 0 ? sp / 2 : 0); s < s1; s += sp) {
          if (hsh(id * 31 + (s | 0), sg + 5) < 0.12) continue;
          const [x, y, z] = along(s, sg * (hw + 0.95));
          if (ok(x, z)) pr.push(PR.TREE, x, y + 0.1, z, hsh(s | 0, id) * 6.28, 0.8 + hsh(id, s | 0) * 0.5, 10 + (id >> 3) % 4, 0);
        }
        for (let s = s0 + 5 + hsh(id, 3) * 20; s < s1; s += 38 + hsh(id, s | 0) * 60) {
          const sg = hsh(s | 0, id + 1) < 0.5 ? -1 : 1, [x, y, z, a, b2] = along(s, sg * (hw + w - 0.55));
          if (ok(x, z)) pr.push(hsh(id, s | 0) < 0.45 ? PR.VEND : hsh(id + 9, s | 0) < 0.5 ? PR.BIN : PR.BENCH, x, y + 0.16, z, Math.atan2(-a * sg, -b2 * sg), sd, 0, 0);
        }
      }
      if (e.c >= 5 && e.f === 0 && u > 0.18 && L > 24) {
        const sg = id & 1 ? 1 : -1;
        for (let s = 8 + id % 9; s < L - 5; s += 30) {
          const [x, y, z, a, b2] = along(s, sg * (hw + 0.35));
          if (ok(x, z)) pr.push(PR.POLE, x, y, z, Math.atan2(-a * sg, -b2 * sg), 0, sd, s + 30 < L - 5 ? 1 : 0);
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
          if (ok(x, z)) pr.push(PR.SIGNAL, x, y + 0.1, z, Math.atan2(-fx, -fz), sd2 * (q ? 1 : -1), Math.abs(Math.round(Math.atan2(fz, fx) / (Math.PI / 2))) & 1, hw);
        }
      }
    }
  }
  const plates = [];
  {
    const cx = k & 7, cz = k >> 3;
    for (const [, w] of C.disc) {
      const e = C.edges[w >> 1];
      if (e.f || Math.abs((e.ch & 7) - cx) > 1 || Math.abs((e.ch >> 3) - cz) > 1) continue;
      const q = w & 1 ? e.x.length - 1 : 0;
      plates.push([e.x[q] - ox, e.z[q] - oz, halfW(e.c, e.one) * 1.12]);
    }
  }
  for (const [key, w] of C.disc) {
    const id = w >> 1;
    if (C.edges[id].ch !== k) continue;
    const e = C.edges[id], q = w & 1 ? e.x.length - 1 : 0, x = e.x[q] - ox, z = e.z[q] - oz, hw = halfW(e.c, e.one), kn = knot(C, e.id * 2 + (w & 1), g, ox, oz), y = kn ? kn.y : e.y ? e.y[q] : g.at(x, z);
    const R = hw * 1.12, lay = 2 + (6 - e.c), sd = id % 255, m = hw > 5 ? 20 : 12, u = e.c <= 4 && e.f === 0 && !e.link && WALK[e.c] && urban(x, z) > 0.35;
    const gx = kn?.gx || 0, gz = kn?.gz || 0, py = (a, b2) => y + gx * a + gz * b2;
    const fan = (r, dy, kind, I) => {
      const c = put(x, y + dy, z, 0, r, -9, -9, kind, e.c, kind === 200 ? 0 : lay, sd);
      for (let i = 0; i <= m; i++) {
        const a = i / m * Math.PI * 2;
        put(x + Math.cos(a) * r, py(Math.cos(a) * r, Math.sin(a) * r) + dy, z + Math.sin(a) * r, kind === 200 ? r : 0, r, -9, -9, kind, e.c, kind === 200 ? 0 : lay, sd);
        if (i) I.push(c, c + i + 1, c + i);
      }
    };
    fan(R, 0.02, 0, idx[lay]);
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
  return { rP: new Float32Array(P), rA: new Int16Array(A), rB: new Uint8Array(B2), rI: new Uint32Array(all), rMain: minor, eM: new Float32Array(eM), eP: new Float32Array(eP), pr: new Float32Array(pr) };
}
var EMPTY = { rP: new Float32Array(0), rA: new Int16Array(0), rB: new Uint8Array(0), rI: new Uint32Array(0), rMain: 0, eM: new Float32Array(0), eP: new Float32Array(0), pr: new Float32Array(0) };
function buildChunk(C, k, h, veg, full = true) {
  const g = new HG(h), u = (x, z) => {
    const i = Math.min(63, Math.max(0, Math.floor(x / 16))), j = Math.min(63, Math.max(0, Math.floor(z / 16)));
    let s = 0;
    for (let b2 = -2; b2 <= 2; b2 += 2) for (let a = -2; a <= 2; a += 2) s += veg[Math.min(63, Math.max(0, j + b2)) * 64 + Math.min(63, Math.max(0, i + a))];
    return 1 - s / 9 / 255;
  };
  return { ...buildings(C, k, g, false), ...full ? roads(C, k, g, u) : EMPTY };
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
function opChunk(a) {
  const C = CELLS.get(a.key);
  if (!C) throw new Error("cell gone");
  return buildChunk(C, a.k, a.h, a.veg, a.full);
}

// test/roads.ts
var [X, Z, NN] = process.argv.slice(3).map(Number);
var B = "http://127.0.0.1:8123/";
var NX = 18 * 256;
var NZ = 11 * 256;
var X0 = -HALF + 7 * 8192;
var Z0 = -HALF + 12 * 8192;
var b = (0, import_fs.readFileSync)(process.argv[2]);
var H = new Float32Array(b.buffer, b.byteOffset, NX * NZ);
(async () => {
  const gx = Math.floor((X + HALF) / CH), gz = Math.floor((Z + HALF) / CH), n = NN || 0;
  let ms = 0, cnt = 0;
  const far = [], st2 = [], jolt = [], R = Array.from({ length: 7 }, () => [0, 0, 0]);
  for (let j = gz - n; j <= gz + n; j++) for (let i = gx - n; i <= gx + n; i++) {
    const ci = i >> 3, cj = j >> 3, key = ci + "_" + cj;
    try {
      await opCell({ key, ci, cj, u: `${B}c_${key}.json` });
    } catch {
      continue;
    }
    const h = new Float32Array(67 * 67), veg = new Uint8Array(64 * 64), x0 = i * CH - HALF, z0 = j * CH - HALF;
    for (let q = 0; q < 67; q++) for (let a = 0; a < 67; a++) h[q * 67 + a] = H[Math.max(0, Math.min(NZ - 1, (z0 - 512 - Z0) / 32 + q)) * NX + Math.max(0, Math.min(NX - 1, (x0 - 512 - X0) / 32 + a))];
    const g = new HG(h.slice()), t = performance.now();
    let m;
    try {
      m = await opChunk({ key, k: (j & 7) << 3 | i & 7, h, veg, full: true });
    } catch (e) {
      console.log(i, j, "ERR", e.stack.split("\n").slice(0, 5).join("\n"));
      continue;
    }
    ms += performance.now() - t;
    cnt++;
    const M = m.eM, P = m.eP;
    let p = 0;
    if (P.some((v) => !isFinite(v))) console.log(i, j, "NOT FINITE");
    for (let q = 0; q < M.length; q += 11) {
      const n2 = M[q + 1], c = M[q + 2] & 7, f = M[q + 2] >> 5, x = [], y = [], z = [];
      for (let r = 0; r < n2; r++, p += 4) {
        x.push(P[p]);
        z.push(P[p + 1]);
        y.push(P[p + 2]);
        const d = P[p + 2] - g.at(P[p], P[p + 1]);
        if (!f && !CELLS.get(key).edges[M[q]].y && Math.abs(d) > 1.5) far.push([+d.toFixed(1), Math.round(x0 + P[p]), Math.round(z0 + P[p + 1]), "c" + c, "id" + M[q], r + "/" + n2, "L" + Math.round(M[q + 10])]);
      }
      if (process.env.SHOW && process.env.SHOW.split(",").includes(key + ":" + M[q])) {
        const E = CELLS.get(key), e = E.edges[M[q]];
        let S = 0;
        console.log("edge", key, M[q], "c" + c, "link", e.link, "one", e.one, "f", f, "lev", e.lev, "own", !!e.y, "r", e.r0, e.r1, "flags", e.f0, e.f1);
        console.log(x.map((_, r) => {
          if (r) S += Math.hypot(x[r] - x[r - 1], z[r] - z[r - 1]);
          return `${S.toFixed(0)}:${y[r].toFixed(2)}(${g.at(x[r], z[r]).toFixed(1)})`;
        }).slice(0, 40).join(" "));
        if (e.y) console.log("own", Array.from(e.y).slice(0, 24).map((v2) => v2.toFixed(1)).join(" "));
        for (const w of [0, 1]) {
          const a = w ? e.x.length - 1 : 0;
          console.log(w ? "end" : "start", E.edges.filter((o) => [0, o.x.length - 1].some((t2) => Math.hypot(o.x[t2] - e.x[a], o.z[t2] - e.z[a]) < 0.6)).map((o) => {
            const t2 = Math.hypot(o.x[0] - e.x[a], o.z[0] - e.z[a]) < 0.6 ? 0 : o.x.length - 1;
            return `${o.id}:c${o.c}${o.link ? "L" : ""}f${o.f}${o.y ? " y" + o.y[t2].toFixed(2) : ""}`;
          }).join("  "));
        }
      }
      const s = grades(x, y, z), v = [30, 28, 22, 17, 14, 9, 7][c];
      for (let r = 0; r < n2 - 1; r++) {
        const l = Math.hypot(x[r + 1] - x[r], z[r + 1] - z[r]) || 1, k = (s[r + 1] - s[r]) / l, sl = Math.abs(y[r + 1] - y[r]) / l, a = v * v * k;
        if (sl > 0.2) st2.push([+sl.toFixed(2), Math.round(x0 + x[r]), Math.round(z0 + z[r]), "c" + c, "f" + f, "L" + Math.round(M[q + 10])]);
        R[c][0] += a * a * l;
        R[c][1] += l;
        R[c][2] = Math.max(R[c][2], Math.abs(a));
        if (Math.abs(a) > 3) jolt.push([+a.toFixed(1), Math.round(x0 + x[r]), Math.round(z0 + z[r]), key + ":" + M[q], "c" + c, "f" + f, "L" + Math.round(M[q + 10]), r + "/" + n2]);
      }
    }
  }
  const top = (l) => l.sort((a, b2) => Math.abs(b2[0]) - Math.abs(a[0])).slice(0, 10).map((v) => JSON.stringify(v)).join(" ");
  console.log("chunks", cnt, "ms", (ms / Math.max(1, cnt)).toFixed(0));
  console.log("off the land > 1.5 m:", far.length, top(far));
  console.log("steeper than 20 %:", st2.length, top(st2));
  console.log("bends over 3 m/s2:", jolt.length, top(jolt));
  R.forEach((r, c) => r[1] > 1 && console.log("class", c, "km", (r[1] / 1e3).toFixed(1), "rms m/s2", Math.sqrt(r[0] / r[1]).toFixed(2), "max", r[2].toFixed(1)));
})();
