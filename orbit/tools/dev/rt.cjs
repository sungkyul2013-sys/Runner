"use strict";

// ../node_modules/fflate/esm/index.mjs
var import_module = require("module");
var require2 = (0, import_module.createRequire)("/");
var _a;
var Worker2;
var isMarkedAsUntransferable;
try {
  _a = require2("worker_threads"), Worker2 = _a.Worker, isMarkedAsUntransferable = _a.isMarkedAsUntransferable;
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
async function fetchPack(url) {
  const r = await fetch(url);
  if (!r.ok) throw new Error(url + " " + r.status);
  const t = await r.text();
  return b64(t.slice(t.indexOf('"') + 1, t.lastIndexOf('"')));
}

// src/world/loader.ts
var BASE = window.__ORBIT_BASE ?? "";
var worker = null;
var wait = /* @__PURE__ */ new Map();
try {
  worker = new Worker(URL.createObjectURL(new Blob([""], { type: "text/javascript" })));
  worker.onmessage = (e) => {
    const w = wait.get(e.data.id);
    if (!w) return;
    wait.delete(e.data.id);
    e.data.err ? w[1](new Error(e.data.err)) : w[0](e.data.r);
  };
  worker.onerror = () => {
    worker = null;
    for (const w of wait.values()) w[1](new Error("worker"));
    wait.clear();
  };
} catch {
  worker = null;
}
var Queue = class {
  constructor(max2) {
    this.max = max2;
    this.q = [];
    this.n = 0;
  }
  add(prio, fn) {
    return new Promise((res, rej) => {
      this.q.push({ p: prio, run: () => fn().then(res, rej) });
      this.pump();
    });
  }
  pump() {
    while (this.n < this.max && this.q.length) {
      let b = 0, bp = Infinity;
      this.q.forEach((e2, i) => {
        const p = e2.p();
        if (p < bp) {
          bp = p;
          b = i;
        }
      });
      const e = this.q.splice(b, 1)[0];
      this.n++;
      e.run().finally(() => {
        this.n--;
        this.pump();
      });
    }
  }
  get busy() {
    return this.n + this.q.length;
  }
};
var net = new Queue(5);
var dec = new Queue(4);

// src/game/roads.ts
var Roads = class _Roads {
  constructor() {
    this.n = 0;
    this.m = 0;
    this.grid = /* @__PURE__ */ new Map();
  }
  static {
    this.one = null;
  }
  static get() {
    return _Roads.one ||= new _Roads().load();
  }
  async load() {
    const raw = await fetchPack(new URL(BASE + "graph.json", location.href).href), v = new DataView(raw.buffer, raw.byteOffset, raw.byteLength), n = this.n = v.getUint32(0, true), m = this.m = v.getUint32(4, true), k = v.getUint32(8, true), d = inflateSync(raw.subarray(16));
    let p = 0;
    const z32 = (c, sum) => {
      const r = new Int32Array(c);
      let s = 0;
      for (let i = 0; i < c; i++) {
        const u = d[p + i] << 16 | d[p + c + i] << 8 | d[p + 2 * c + i], q = u >>> 1 ^ -(u & 1);
        r[i] = sum ? s += q : q;
      }
      p += c * 3;
      return r;
    };
    this.nx = z32(n, true);
    this.nz = z32(n, true);
    this.a = z32(m, true);
    const e1 = z32(m, false);
    this.b = this.a.map((q, i) => q + e1[i]);
    this.f = d.slice(p, p + m);
    p += m;
    const cnt = d.subarray(p, p + m);
    p += m;
    const z16 = () => {
      const r = new Int32Array(k);
      for (let i = 0; i < k; i++) {
        const u = d[p + i] << 8 | d[p + k + i];
        r[i] = u >>> 1 ^ -(u & 1);
      }
      p += k * 2;
      return r;
    };
    this.px = z16();
    this.pz = z16();
    this.o = new Uint32Array(m + 1);
    this.len = new Float32Array(m);
    this.box = new Int32Array(m * 4);
    const deg = new Uint32Array(n + 1);
    for (let i = 0; i < m; i++) {
      const s = (this.o[i + 1] = this.o[i] + cnt[i]) - cnt[i];
      let x = this.nx[this.a[i]], z = this.nz[this.a[i]], L = 0, x0 = x, x1 = x, z0 = z, z1 = z;
      for (let j = s; j < s + cnt[i]; j++) {
        const X2 = this.px[j] += x, Z2 = this.pz[j] += z;
        L += Math.hypot(X2 - x, Z2 - z);
        x = X2;
        z = Z2;
        x0 = Math.min(x0, x);
        x1 = Math.max(x1, x);
        z0 = Math.min(z0, z);
        z1 = Math.max(z1, z);
      }
      const X = this.nx[this.b[i]], Z = this.nz[this.b[i]];
      this.len[i] = L + Math.hypot(X - x, Z - z);
      this.box.set([Math.min(x0, X), Math.min(z0, Z), Math.max(x1, X), Math.max(z1, Z)], i * 4);
      deg[this.a[i]]++;
      deg[this.b[i]]++;
    }
    const at = this.at = new Uint32Array(n + 1);
    for (let i = 0; i < n; i++) at[i + 1] = at[i] + deg[i];
    const fill = at.slice(), adj = this.adj = new Uint32Array(at[n]);
    for (let i = 0; i < m; i++) {
      adj[fill[this.a[i]]++] = i;
      adj[fill[this.b[i]]++] = i;
    }
    for (let i = 0; i < n; i++) {
      const c = this.cell(this.nx[i], this.nz[i]);
      let g = this.grid.get(c);
      if (!g) this.grid.set(c, g = []);
      g.push(i);
    }
    return this;
  }
  cell(x, z) {
    return Math.floor((x + 262144) / 1024) * 1024 + Math.floor((z + 262144) / 1024);
  }
  /** closest junction */
  nearest(x, z, skipMotorway = false) {
    let b = -1, bd = 1e18;
    for (let r = 0; r < 14; r++) {
      const cx = Math.floor((x + 262144) / 1024), cz = Math.floor((z + 262144) / 1024);
      for (let i = -r; i <= r; i++) for (let j = -r; j <= r; j++) {
        if (Math.max(Math.abs(i), Math.abs(j)) !== r) continue;
        for (const q of this.grid.get((cx + i) * 1024 + cz + j) || []) {
          if (skipMotorway && this.onlyFast(q)) continue;
          const d = (this.nx[q] - x) ** 2 + (this.nz[q] - z) ** 2;
          if (d < bd) {
            bd = d;
            b = q;
          }
        }
      }
      if (b >= 0 && r * 1024 > Math.sqrt(bd)) break;
    }
    return b;
  }
  onlyFast(q) {
    for (let i = this.at[q]; i < this.at[q + 1]; i++) if ((this.f[this.adj[i]] & 7) > 0) return false;
    return true;
  }
  /** the road under a point, and the way along it (heading in radians) to the junction ahead */
  along(x, z, yaw) {
    const fx = Math.sin(yaw), fz = -Math.cos(yaw), B = this.box;
    let bs = 90, be = -1, bj = 0, bt = 0, bf = true, bo = 0;
    for (let i = 0; i < this.m; i++) {
      const q = i * 4;
      if (x < B[q] - 60 || x > B[q + 2] + 60 || z < B[q + 1] - 60 || z > B[q + 3] + 60) continue;
      const L2 = this.line(i);
      for (let j = 0; j + 3 < L2.length; j += 2) {
        const dx = L2[j + 2] - L2[j], dz = L2[j + 3] - L2[j + 1], l = Math.hypot(dx, dz) || 1, t = Math.max(0, Math.min(1, ((x - L2[j]) * dx + (z - L2[j + 1]) * dz) / (l * l))), d = Math.hypot(L2[j] + dx * t - x, L2[j + 1] + dz * t - z), c = (dx * fx + dz * fz) / l;
        if (this.f[i] & 16 && c < 0.2) continue;
        const sc = d + (1 - Math.abs(c)) * 40;
        if (sc < bs) {
          bs = sc;
          be = i;
          bj = j;
          bt = t;
          bf = c >= 0;
          bo = d;
        }
      }
    }
    if (be < 0) return null;
    const L = this.line(be), P = [L[bj] + (L[bj + 2] - L[bj]) * bt, L[bj + 1] + (L[bj + 3] - L[bj + 1]) * bt];
    if (bf) for (let j = bj + 2; j < L.length; j += 2) P.push(L[j], L[j + 1]);
    else for (let j = bj; j >= 0; j -= 2) P.push(L[j], L[j + 1]);
    let len = 0;
    for (let j = 2; j < P.length; j += 2) len += Math.hypot(P[j] - P[j - 2], P[j + 1] - P[j - 1]);
    return { node: bf ? this.b[be] : this.a[be], path: P, len, off: bo };
  }
  /** all points of edge i */
  line(i) {
    const L = [this.nx[this.a[i]], this.nz[this.a[i]]];
    for (let j = this.o[i]; j < this.o[i + 1]; j++) L.push(this.px[j], this.pz[j]);
    L.push(this.nx[this.b[i]], this.nz[this.b[i]]);
    return L;
  }
  /** the way for someone already on the road and facing along it */
  ahead(x0, z0, yaw, x1, z1) {
    const a = this.along(x0, z0, yaw);
    if (!a) return this.route(x0, z0, x1, z1);
    const r = this.route(this.nx[a.node], this.nz[a.node], x1, z1, a.node);
    return r && { path: [...a.path, ...r.path.slice(2)], len: r.len + a.len, time: r.time + a.len / 13 };
  }
  /** quickest way for a car as x,z pairs; motorways count as faster, one-way streets are respected */
  route(x0, z0, x1, z1, from0 = -1) {
    const s = from0 >= 0 ? from0 : this.nearest(x0, z0), t = this.nearest(x1, z1);
    if (s < 0 || t < 0) return null;
    const V = [27, 15, 13, 11, 9, 8, 7, 7], g = new Float32Array(this.n).fill(Infinity), from = new Int32Array(this.n).fill(-1), done = new Uint8Array(this.n), Q = new Heap();
    const X = this.nx[t], Z = this.nz[t], hh = (q2) => Math.hypot(this.nx[q2] - X, this.nz[q2] - Z) / 28;
    g[s] = 0;
    Q.push(s, hh(s));
    let found = false;
    while (Q.n) {
      const q2 = Q.pop();
      if (done[q2]) continue;
      done[q2] = 1;
      if (q2 === t) {
        found = true;
        break;
      }
      for (let i = this.at[q2]; i < this.at[q2 + 1]; i++) {
        const e = this.adj[i], fw = this.a[e] === q2;
        if (this.f[e] & 16 && !fw) continue;
        const r = fw ? this.b[e] : this.a[e];
        if (done[r]) continue;
        const c = g[q2] + this.len[e] / V[this.f[e] & 7] + (this.f[e] & 8 ? 3 : 1);
        if (c < g[r]) {
          g[r] = c;
          from[r] = e;
          Q.push(r, c + hh(r));
        }
      }
    }
    if (!found) return null;
    const seg = [];
    let q = t, L = 0;
    while (q !== s) {
      const e = from[q];
      seg.push(e);
      L += this.len[e];
      q = this.a[e] === q ? this.b[e] : this.a[e];
    }
    seg.reverse();
    const P = [this.nx[s], this.nz[s]];
    q = s;
    for (const e of seg) {
      const fw = this.a[e] === q, i0 = this.o[e], i1 = this.o[e + 1];
      if (fw) for (let j = i0; j < i1; j++) P.push(this.px[j], this.pz[j]);
      else for (let j = i1 - 1; j >= i0; j--) P.push(this.px[j], this.pz[j]);
      q = fw ? this.b[e] : this.a[e];
      P.push(this.nx[q], this.nz[q]);
    }
    return { path: P, len: L, time: g[t] };
  }
};
var Heap = class {
  constructor() {
    this.n = 0;
    this.k = [];
    this.v = [];
  }
  push(v, k) {
    let i = this.n++;
    while (i) {
      const p = i - 1 >> 1;
      if (this.k[p] <= k) break;
      this.k[i] = this.k[p];
      this.v[i] = this.v[p];
      i = p;
    }
    this.k[i] = k;
    this.v[i] = v;
  }
  pop() {
    const r = this.v[0], n = --this.n, k = this.k[n], v = this.v[n];
    let i = 0;
    for (; ; ) {
      let c = i * 2 + 1;
      if (c >= n) break;
      if (c + 1 < n && this.k[c + 1] < this.k[c]) c++;
      if (this.k[c] >= k) break;
      this.k[i] = this.k[c];
      this.v[i] = this.v[c];
      i = c;
    }
    this.k[i] = k;
    this.v[i] = v;
    return r;
  }
};

// test/_rt.ts
(async () => {
  const R = await Roads.get();
  const T = [
    ["banpo", 38853, 12499, -21, 37189, 6305, 900],
    ["teheran", 43523, 13721, 68, 47600, 12700, 1500],
    ["sejong", 37189, 6305, 3, 37300, 5300, 700],
    ["olympic", 35022, 12521, 109, 42e3, 11800, 3200],
    ["shibuya", -7945, -12488, -17, -8584, -15783, 1100],
    ["shinjuku", -8584, -15783, -92, -13e3, -15500, 1200],
    ["marunouchi", -2207, -14703, -3, -1200, -18500, 900],
    ["bay", 3876, 6023, 130, 8063, 9488, 2600],
    ["yamanaka", -46736, 13898, -87, -52e3, 13500, 1500],
    ["hakone", -26823, 35e3, 43, -26500, 34800, 300]
  ];
  for (const [n, x, z, yaw, X, Z, D] of T) {
    const r = R.ahead(x, z, yaw * Math.PI / 180, X, Z);
    if (!r) {
      console.log(n, "none");
      continue;
    }
    const p = r.path;
    const out = [];
    let l = 0, best = [0, 0, 0, 0], sm = 1e9;
    for (let i = 2; i + 3 < p.length; i += 2) {
      const dx = p[i] - p[i - 2], dz = p[i + 1] - p[i - 1], L = Math.hypot(dx, dz) || 1e-6;
      for (let q = 0; q < L; q += 20) {
        const s = l + q;
        if (Math.abs(s - D) > Math.max(400, D * 0.4)) continue;
        const sc = Math.abs(s - D) / 400 + 60 / Math.max(10, Math.min(L, 400));
        if (sc < sm) {
          sm = sc;
          best = [p[i - 2] + dx * q / L, p[i - 1] + dz * q / L, Math.atan2(dx, -dz) * 57.2958, s, L];
        }
      }
      l += L;
    }
    console.log(n, best.map((v) => Math.round(v)).join(","));
  }
})();
