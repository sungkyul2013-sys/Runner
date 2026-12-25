"use strict";

// test/reach.ts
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
  var b = new u16(31);
  for (var i = 0; i < 31; ++i) {
    b[i] = start += 1 << eb[i - 1];
  }
  var r = new i32(b[30]);
  for (var i = 1; i < 30; ++i) {
    for (var j = b[i]; j < b[i + 1]; ++j) {
      r[j] = j - b[i] << 5 | i;
    }
  }
  return { b, r };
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
var inflt = function(dat, st, buf, dict) {
  var sl = dat.length, dl = dict ? dict.length : 0;
  if (!sl || st.f && !st.l)
    return buf || new u8(0);
  var noBuf = !buf;
  var resize = noBuf || st.i != 2;
  var noSt = st.i;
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
  var final = st.f || 0, pos = st.p || 0, bt = st.b || 0, lm = st.l, dm = st.d, lbt = st.m, dbt = st.n;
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
        st.b = bt += l, st.p = pos = t * 8, st.f = final;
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
          var i = sym - 257, b = fleb[i];
          add = bits(dat, pos, (1 << b) - 1) + fl[i];
          pos += b;
        }
        var d = dm[bits16(dat, pos) & dms], dsym = d >> 4;
        if (!d)
          err(3);
        pos += d & 15;
        var dt = fd[dsym];
        if (dsym > 3) {
          var b = fdeb[dsym];
          dt += bits16(dat, pos) & (1 << b) - 1, pos += b;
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
    st.l = lm, st.p = lpos, st.b = bt, st.f = final;
    if (lm)
      final = 1, st.m = lbt, st.d = dm, st.n = dbt;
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
var un = (a, o, n) => {
  const r = new Int32Array(n);
  for (let i = 0; i < n; i++) {
    const z = a[o + i] << 8 | a[o + n + i];
    r[i] = z >>> 1 ^ -(z & 1);
  }
  return r;
};
var turn = (e, w) => {
  const n = e.x.length, a = w ? n - 1 : 0, b = w ? n - 2 : 1;
  return Math.atan2(e.x[b] - e.x[a], e.z[b] - e.z[a]);
};
function decodeRoads(s, ci, cj) {
  const byCh = Array.from({ length: 64 }, () => []);
  const edges = [], guests = [], disc = /* @__PURE__ */ new Map();
  if (!s) return { edges, byCh, guests, disc };
  const a = b64(s), v = new DataView(a.buffer, a.byteOffset), ne = v.getUint32(0, true), nv = v.getUint32(4, true), ny = v.getUint32(8, true), q = inflateSync(a.subarray(16));
  let o = 0;
  const at = q.subarray(0, ne * 6);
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
    const n = cnt[i], A = at[i], B2 = at[ne + i], x = PX.subarray(p, p + n), z = PZ.subarray(p, p + n), hy = A & 128, y = hy ? PY.subarray(k, k + n) : null;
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
    const e = { c: A & 7, link: !!(A & 8), one: !!(A & 16), f: A >> 5 & 3, lev: (B2 & 15) - 8, pc: B2 >> 4 & 3, r0: at[2 * ne + i] / 4, r1: at[3 * ne + i] / 4, f0: at[4 * ne + i], f1: at[5 * ne + i], x, z, y, ch, id: i, guest: !!(B2 & 128) };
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
    const st = q.subarray(o, o + np);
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
    poly = { off: poff, cnt, h, st, p, po };
  }
  return { ci, cj, edges: R.edges, byCh: R.byCh, guests: R.guests, disc: R.disc, box, poly };
}
var LOW = new Float32Array(1056 * 1056);
var EMPTY = { rP: new Float32Array(0), rA: new Int16Array(0), rB: new Uint8Array(0), rI: new Uint32Array(0), rMain: 0, eM: new Float32Array(0), eP: new Float32Array(0), pr: new Float32Array(0), tI: new Uint32Array(0), wl: new Float32Array(0), mo: new Float32Array(0) };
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

// test/reach.ts
var B = process.env.DATA + "/";
globalThis.fetch = async (u) => ({ ok: true, text: async () => (0, import_fs.readFileSync)(u, "latin1") });
(async () => {
  const only = process.argv[2]?.split(","), files = (0, import_fs.readdirSync)(B).filter((f) => /^c_\d/.test(f)).map((f) => f.slice(2, -5)).filter((k) => !only || only.includes(k));
  const H = [0, 0, 0, 0, 0, 0], T = [];
  let km = 0, out = 0;
  for (const key of files) {
    const [ci, cj] = key.split("_").map(Number);
    await opCell({ key, ci, cj, u: `${B}c_${key}.json` });
    const C = CELLS.get(key);
    for (let k = 0; k < 64; k++) {
      const ox = (k & 7) * CH, oz = (k >> 3) * CH;
      let m = 0, at = [0, 0, 0];
      for (const id of C.byCh[k]) {
        const e = C.edges[id];
        if (e.guest) continue;
        const X = e.x, Z = e.z;
        for (let i = 0; i < X.length; i++) {
          const x = X[i] - ox, z = Z[i] - oz, r = Math.max(-x, x - CH, -z, z - CH);
          if (i) {
            const L = Math.hypot(X[i] - X[i - 1], Z[i] - Z[i - 1]) / 1e3;
            km += L;
            if (r > 60) out += L;
          }
          if (r > m) {
            m = r;
            at = [ci * 8192 - HALF + X[i], cj * 8192 - HALF + Z[i], e.c];
          }
        }
      }
      if (C.byCh[k].length) {
        H[m > 640 ? 5 : m > 320 ? 4 : m > 160 ? 3 : m > 60 ? 2 : m > 20 ? 1 : 0]++;
        T.push([m, at[0], at[1], at[2], 0]);
      }
    }
    CELLS.delete(key);
  }
  T.sort((a, b) => b[0] - a[0]);
  console.log("squares with roads", T.length, "reach <20", H[0], "<60", H[1], "<160", H[2], "<320", H[3], "<640", H[4], "more", H[5]);
  console.log("road km", km.toFixed(0), "beyond the old margin", out.toFixed(0));
  console.log(T.slice(0, 12).map((t) => t[0].toFixed(0) + " m at " + t[1].toFixed(0) + "," + t[2].toFixed(0) + " class " + t[3]).join("\n"));
})();
