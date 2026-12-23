import * as THREE from 'three';
import type { Engine } from '../core/engine';
import { cam } from '../core/shared';
import type { Ride } from './drive';
import type { WorldGround } from './ground';
import { clamp, lerp, sstep } from './body';
/** Cameras. Chase follows with a spring in place and heading, leans on acceleration and looks where a slide is going; hood, nose and driver's seat ride with the body. */
export type View = 'chase' | 'far' | 'hood' | 'nose' | 'cockpit' | 'orbit';
export const VIEWS: Record<string, View[]> = { car: ['chase', 'far', 'cockpit', 'hood', 'nose'], plane: ['chase', 'far', 'cockpit', 'nose'], heli: ['chase', 'far', 'cockpit'], boat: ['chase', 'far', 'cockpit'] };
export const VIEW_N: Record<View, string> = { chase: '추적', far: '멀리', hood: '보닛', nose: '범퍼', cockpit: '운전석', orbit: '자유' };
const E = new THREE.Euler(0, 0, 0, 'YXZ'), Q = new THREE.Quaternion(), Q2 = new THREE.Quaternion(), V = new THREE.Vector3(), W = new THREE.Vector3(), M = new THREE.Matrix4();
const wrap = (a: number) => Math.atan2(Math.sin(a), Math.cos(a));
export class Rig {
  view: View = 'chase'; x = 0; y = 0; z = 0; private yaw = 0; private pit = 0; private lx = 0; private ly = 0; private zoom = 1; private roll = 0; private ga = 0; private gl = 0; private fov = 58; private hy = 0; private hv = 0; private hx = 0; private hz = 0; private shake = 0; private fresh = true; /** landscape field of view */ base = 58; /** lifts the machine in the picture, as a share of the height (chase views) */ lift = 0; aspect = 1.6; kick = 0; private ay = 0; private groundY = -1e9; private far = 0;
  constructor(private e: Engine, private W: WorldGround) {}
  cut() { this.fresh = true; this.lx = this.ly = 0; }
  bump(v: number) { this.shake = Math.min(1, this.shake + v); }
  /** vertical field of view that keeps the scene wide enough on a tall screen */
  private setFov(f: number) { const A = this.e.camera.aspect; const h = Math.atan(Math.tan(f * Math.PI / 360) * Math.min(A, 1.78)) * 2, need = 50 * Math.PI / 180; if (A < 1 && h < need) f = Math.min(88, 2 * Math.atan(Math.tan(need / 2) / A) * 57.2958); this.e.camera.fov += (f - this.e.camera.fov) * (this.fresh ? 1 : .3); }
  look(i: { x: number; y: number; zoom: number; idle: number }, dt: number, back = 1.6) { const k = this.view === 'cockpit' ? .0032 : .0052; this.lx += i.x * k; this.ly = clamp(this.ly + i.y * k * .8, -1.1, 1.25); this.zoom = clamp(this.zoom * (1 + i.zoom), .5, 2.6); i.x = i.y = i.zoom = 0; if (i.idle > back) { const q = Math.exp(-dt * 3.2); this.lx = wrap(this.lx) * q; this.ly *= q; } }
  follow(r: Ride, dt: number, i: { x: number; y: number; zoom: number; idle: number }) {
    const C = this.e.camera, v = r.v, b = r.b, car = r.kind === 'car', L = r.dim[2], H = r.dim[1], sp = b.speed; this.look(i, dt, car ? 1.6 : 2.4); v.inside = this.view === 'cockpit'; v.hero = true; const R = b.R, fx = -R[2], fz = -R[8]; const al = -(b.ax * R[2] + b.ay * R[5] + b.az * R[8]), at = b.ax * R[0] + b.ay * R[3] + b.az * R[6]; this.gl += (clamp(al, -30, 30) - this.gl) * Math.min(1, dt * 5); this.ga += (clamp(at, -30, 30) - this.ga) * Math.min(1, dt * 5); this.shake *= Math.exp(-dt * 6); const t = performance.now() / 1000, sh = this.shake;
    if (this.view === 'cockpit') {
      // the head is a mass on a neck: it lags the body a little and is thrown by bumps
      const ax = -this.ga * .0022, az = this.gl * .0026, a = b.ay; this.hv += (-(this.hy) * 190 - this.hv * 17 - clamp(a, -25, 25) * .55) * Math.min(dt, .033); this.hy = clamp(this.hy + this.hv * Math.min(dt, .033), -.035, .03); this.hx += (ax - this.hx) * Math.min(1, dt * 9); this.hz += (az - this.hz) * Math.min(1, dt * 9); const e = r.eye; v.toWorld([e[0] + this.hx, e[1] + this.hy, e[2] + this.hz], V); this.x = V.x; this.y = V.y; this.z = V.z; const st = car ? (r as any).car.delta * .42 : 0; E.set(clamp(this.ly * -1, -1, .9) - (car ? .055 : .03), -(clamp(this.lx, -2.5, 2.5) + st), -clamp(this.ga * .0022, -.03, .03), 'YXZ'); C.quaternion.copy(v.q).multiply(Q.setFromEuler(E)); this.setFov(car ? 62 : 66); this.groundY = -1e9;
    } else if (this.view === 'hood' || this.view === 'nose') { const p = this.view === 'hood' ? [0, H * .82, -L * .13] : [0, Math.max(.45, H * .36), -L / 2 - .1]; v.toWorld(p, V); this.x = V.x; this.y = V.y; this.z = V.z; E.set(-this.ly * .7 - .03, -this.lx, 0, 'YXZ'); C.quaternion.copy(v.q).multiply(Q.setFromEuler(E)); this.setFov(this.view === 'nose' ? 66 : 62); this.groundY = -1e9; }
    else {
      const far = this.view === 'far'; this.far += ((far ? 1 : 0) - this.far) * Math.min(1, dt * 6); const D = (car ? 2.55 + L * .68 : 4 + L * .95) * lerp(1, 1.65, this.far) * this.zoom + Math.min(sp, 90) * (car ? .013 : .03), hgt = (car ? .62 + H * .72 : 1.1 + H * .55) * lerp(1, 1.5, this.far) * lerp(1, this.zoom, .8);
      // heading: mostly the nose, partly the way it is really going, so a slide opens the view into the corner
      let hd = Math.atan2(fx, -fz); const flat = Math.hypot(b.vx, b.vz); if (flat > 4 && b.fwd > 0) { const vd = Math.atan2(b.vx, -b.vz), d = wrap(vd - hd); hd += clamp(d, -.9, .9) * (car ? .42 : .15) * sstep(4, 12, flat); } if (flat > 1.5 && b.fwd < -1.5 && car) hd += Math.PI * 0; if (this.fresh) { this.yaw = hd; } const rate = car ? lerp(3.2, 5.4, sstep(5, 40, flat)) : 3; this.yaw = wrap(this.yaw + wrap(hd - this.yaw) * (1 - Math.exp(-dt * rate))); const pt = car ? Math.asin(clamp(-R[5], -1, 1)) * .55 : Math.asin(clamp(-R[5], -1, 1)); this.pit += (pt - this.pit) * (this.fresh ? 1 : 1 - Math.exp(-dt * 4)); const ya = this.yaw + this.lx, pi = this.pit - this.ly * .9;
      const cp = Math.cos(pi), lx = Math.sin(ya), lz = -Math.cos(ya), px = v.x, py = v.y + (car ? H * .5 : 0), pz = v.z, back = D + clamp(this.gl, -14, 10) * .035, X = px - lx * back * cp, Y = py + hgt - Math.sin(pi) * back, Z = pz - lz * back * cp, k = this.fresh ? 1 : 1 - Math.exp(-dt * 16); if (this.fresh) { this.ay = Y; } this.ay += (Y - this.ay) * (this.fresh ? 1 : 1 - Math.exp(-dt * 11)); this.x = X; this.z = Z; void k; let y = this.ay;
      const g = this.W.ground(X, Z, Math.max(y, py) + 1, G, true).y + (car ? .55 : 1.4); if (y < g) y = g; this.y = y; if (this.fresh) this.ay = y; const tx = px + lx * (car ? 3.2 + sp * .03 : L * .8), ty = py + (car ? .5 + H * .12 : H * .4) + Math.sin(pi) * 3, tz = pz + lz * (car ? 3.2 + sp * .03 : L * .8); const dx = tx - X, dy = ty - y, dz = tz - Z, h = Math.hypot(dx, dz); this.roll += ((car ? -clamp(this.ga, -14, 14) * .0026 : Math.atan2(-R[3], R[4]) * .18) - this.roll) * Math.min(1, dt * 4);
      E.set(Math.atan2(dy, h) - Math.atan(this.lift * 2 * Math.tan(C.fov * Math.PI / 360)), -Math.atan2(dx, -dz), this.roll, 'YXZ'); C.quaternion.setFromEuler(E); this.setFov(this.base - (car ? 3 : 0) + (car ? 17 : 12) * (1 - Math.exp(-sp / (car ? 46 : 160))) + this.kick);
    }
    if (sh > .002) { Q2.setFromEuler(E.set(sh * .018 * Math.sin(t * 47), sh * .014 * Math.sin(t * 39 + 1), sh * .016 * Math.sin(t * 53 + 2), 'YXZ')); C.quaternion.multiply(Q2); } this.apply(); this.fresh = false; this.kick *= Math.exp(-dt * 5);
  }
  /** turntable for the garage, menus and photographs */
  orbit(x: number, y: number, z: number, yaw: number, pitch: number, dist: number, fov = 40, dt = 1, ox = 0, oy = 0) { const c = Math.cos(pitch); const k = this.fresh ? 1 : 1 - Math.exp(-dt * 7); const X = x + Math.sin(yaw) * dist * c, Y = y + Math.sin(pitch) * dist, Z = z + Math.cos(yaw) * dist * c; this.x += (X - this.x) * k; this.y += (Y - this.y) * k; this.z += (Z - this.z) * k; M.lookAt(V.set(this.x, this.y, this.z), W.set(x, y, z), UP); this.e.camera.quaternion.setFromRotationMatrix(M); this.setFov(fov); const ty = Math.tan(this.e.camera.fov * Math.PI / 360); if (ox || oy) this.e.camera.quaternion.multiply(Q.setFromEuler(E.set(-Math.atan(oy * ty), Math.atan(ox * ty * this.e.camera.aspect), 0, 'YXZ'))); this.fresh = false; this.apply(); }
  private apply() { cam.x = this.x; cam.y = this.y; cam.z = this.z; }
  get heading() { return this.yaw + this.lx; }
}
const G = { y: 0, nx: 0, ny: 1, nz: 0, s: 0, w: 0 }, UP = new THREE.Vector3(0, 1, 0);
