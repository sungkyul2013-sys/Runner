/** 32 frames of looping ocean slopes, 128x128, RG8 pairs -> RGBA8 (slope x, slope z, height, crest) */
export function waves(seed: number): Uint8Array {
  const N = 128, F = 32, L = 64, T = 9.6, out = new Uint8Array(N * N * 4 * F); let q = seed | 0; const rnd = () => { q = (Math.imul(q, 1664525) + 1013904223) | 0; return (q >>> 0) / 4294967296; }; const gs = () => Math.sqrt(-2 * Math.log(rnd() + 1e-9)) * Math.cos(2 * Math.PI * rnd());
  const hr = new Float32Array(N * N), hi = new Float32Array(N * N), w = new Float32Array(N * N), kx = new Float32Array(N * N), kz = new Float32Array(N * N); const w0 = 2 * Math.PI / T;
  for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) { const a = (i < N / 2 ? i : i - N) * 2 * Math.PI / L, b = (j < N / 2 ? j : j - N) * 2 * Math.PI / L, k = Math.hypot(a, b), o = j * N + i; kx[o] = a; kz[o] = b; if (k < 1e-6 || i === N / 2 || j === N / 2) continue; const c = (a * .9 + b * .43) / k, V = 5.2, l = V * V / 9.81; const P = Math.exp(-1 / (k * l * k * l)) / k ** 4 * (c > 0 ? c * c : c * c * .12) * Math.exp(-k * k * .012); const s = Math.sqrt(P); hr[o] = gs() * s; hi[o] = gs() * s; w[o] = Math.max(1, Math.round(Math.sqrt(9.81 * k) / w0)) * w0; }
  const re = new Float32Array(N * N), im = new Float32Array(N * N), cs = new Float32Array(N / 2), sn = new Float32Array(N / 2); for (let i = 0; i < N / 2; i++) { cs[i] = Math.cos(2 * Math.PI * i / N); sn[i] = Math.sin(2 * Math.PI * i / N); }
  const fft = (R: Float32Array, I: Float32Array, o: number, st: number) => { for (let i = 1, j = 0; i < N; i++) { let b = N >> 1; for (; j & b; b >>= 1) j ^= b; j ^= b; if (i < j) { const a = o + i * st, c = o + j * st; let t = R[a]; R[a] = R[c]; R[c] = t; t = I[a]; I[a] = I[c]; I[c] = t; } } for (let l = 2; l <= N; l <<= 1) { const h = l >> 1, d = N / l; for (let i = 0; i < N; i += l) for (let k = 0; k < h; k++) { const a = o + (i + k) * st, b = a + h * st, c = cs[k * d], s = sn[k * d], x = R[b] * c - I[b] * s, y = R[b] * s + I[b] * c; R[b] = R[a] - x; I[b] = I[a] - y; R[a] += x; I[a] += y; } } };
  const run = () => { for (let j = 0; j < N; j++) fft(re, im, j * N, 1); for (let i = 0; i < N; i++) fft(re, im, i, N); }; let sc = 0, hs = 0; const hb = new Float32Array(N * N);
  for (let f = 0; f < F; f++) {
    const t = f / F * T, Ar = new Float32Array(N * N), Ai = new Float32Array(N * N); for (let o = 0; o < N * N; o++) { const c = Math.cos(-w[o] * t), s = Math.sin(-w[o] * t); Ar[o] = hr[o] * c - hi[o] * s; Ai[o] = hr[o] * s + hi[o] * c; }
    // Hermitian field so heights are real: H = A(k) + conj A(-k); slopes i*k*H packed as sx + i*sz
    const H = (o: number, n: number): [number, number] => [Ar[o] + Ar[n], Ai[o] - Ai[n]];
    for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) { const o = j * N + i, n = ((N - j) % N) * N + ((N - i) % N), [a, b] = H(o, n); const xr = -kx[o] * b, xi = kx[o] * a, zr = -kz[o] * b, zi = kz[o] * a; re[o] = xr - zi; im[o] = xi + zr; } run(); const sx = re.slice(), sz = im.slice();
    for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) { const o = j * N + i, n = ((N - j) % N) * N + ((N - i) % N), [a, b] = H(o, n); re[o] = a; im[o] = b; } run(); hb.set(re);
    if (!f) { let e = 0, g = 0; for (let o = 0; o < N * N; o++) { e += sx[o] * sx[o] + sz[o] * sz[o]; g += hb[o] * hb[o]; } sc = 127 / (3.1 * Math.sqrt(e / 2 / N / N)); hs = 127 / (3.1 * Math.sqrt(g / N / N)); }
    const b = f * N * N * 4; for (let o = 0; o < N * N; o++) { const c = (v: number) => Math.max(0, Math.min(255, v + 127.5)); out[b + o * 4] = c(sx[o] * sc); out[b + o * 4 + 1] = c(sz[o] * sc); out[b + o * 4 + 2] = c(hb[o] * hs); out[b + o * 4 + 3] = 255; }
  }
  return out;
}
