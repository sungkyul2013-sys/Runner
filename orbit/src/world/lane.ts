import type { City } from './city';
import { lanesOf } from './build';
export interface Lane { x: number; z: number; /** radians, clockwise from north */ yaw: number; /** height of the carriageway */ y: number; /** how far it is from the wanted place */ d: number; /** class of road, 0 motorway to 6 lane */ c: number }
/** The lane closest to a wanted place, measured on the road as it really stands here, so that nobody is set down beside a street, on the wrong side of it, or under a bridge.
 *  y: rough height, which tells a bridge from the street beneath it */
export function laneAt(C: City, x: number, z: number, yaw: number, y?: number, R = 30): Lane | null {
  let b = 1e9, out: Lane | null = null; const fx = Math.sin(yaw), fz = -Math.cos(yaw);
  C.near(x, z, R + 14, (e, s, _d, X, Z) => {
    if (e.f === 2) return; const ax = e.x[s], az = e.z[s], bx = e.x[s + 1], bz = e.z[s + 1], L = Math.hypot(bx - ax, bz - az) || 1; let tx = (bx - ax) / L, tz = (bz - az) / L, k = tx * fx + tz * fz; if (k < 0) { if (e.one) return; tx = -tx; tz = -tz; k = -k; } if (k < .82) return;
    const t = Math.min(1, Math.max(0, Math.hypot(X - e.ch.x0 - ax, Z - e.ch.z0 - az) / L)), yy = e.y[s] + (e.y[s + 1] - e.y[s]) * t, side = X > 17500 && Z < 45000 ? 1 : -1, sp = lanesOf(e.c, e.link), W = sp[2], n = e.one ? sp[1] : Math.max(1, sp[0] / 2);
    for (let i = 0; i < n; i++) { const o = e.one ? (i - (n - 1) / 2) * W : sp[0] < 2 ? 0 : side * (i + .5) * W, px = X - tz * o, pz = Z + tx * o, d = Math.hypot(px - x, pz - z); if (d > R) continue; const w = d + (1 - k) * 25 + (y === undefined ? 0 : Math.abs(yy - y) * 3); if (w < b) { b = w; out = { x: px, z: pz, yaw: Math.atan2(tx, -tz), y: yy, d, c: e.c }; } }
  });
  return out;
}
