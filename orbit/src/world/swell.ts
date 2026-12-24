import * as THREE from 'three';
/** Four long waves of the wind sea. The picture bends its surface with them and everything that floats rides on the same ones. */
const LEN = [67, 41, 27, 18], DIR = [205, 236, 186, 255], AMP = [.13, .1, .07, .045], D = Math.PI / 180;
const K = LEN.map((l) => 2 * Math.PI / l), KX = K.map((k, i) => k * Math.sin(DIR[i] * D)), KZ = K.map((k, i) => -k * Math.cos(DIR[i] * D)), OM = K.map((k) => Math.sqrt(9.81 * k));
export class Swell {
  t = 0; /** what the wind makes of it: 1 a fresh breeze over the bay */ wind = 1; private g = [0, .3, 0]; private T = 0;
  u = { uSwX: { value: new THREE.Vector4(...KX) }, uSwZ: { value: new THREE.Vector4(...KZ) }, uSwP: { value: new THREE.Vector4(0, 0, 0, 0) }, uSwA: { value: new THREE.Vector4(0, 0, 0, 0) }, /** chop, ripples, clearness */ uSea: { value: new THREE.Vector3(.3, .8, 0) }, uWvT: { value: new THREE.Vector4(0, 0, 0, 0) } };
  /** height of the surface above its still level; depth fades it out at the shore */
  at(x: number, z: number, depth = 9) { const A = this.u.uSwA.value, a = [A.x, A.y, A.z, A.w]; let y = 0; for (let i = 0; i < 4; i++) y += a[i] * Math.sin(KX[i] * x + KZ[i] * z - OM[i] * this.t); return y * Math.max(0, Math.min(1, depth * .5)); }
  /** look: finds out what water lies around the eye (0 river, 1 bay, 2 ocean; how far the shore is) */
  update(dt: number, x: number, z: number, look: () => { kind: number; open: number } | null) {
    this.t += dt; if ((this.T -= dt) < 0) { this.T = .6; const w = look(); if (w) { const o = Math.max(0, Math.min(1, (w.open - 120) / 600)); this.g = w.kind === 0 ? [.07 + .08 * o, .3 + .15 * o, 0] : w.kind === 1 ? [.3 + .7 * o, .55 + .45 * o, .35] : [1.1 + 1.1 * o, 1.15 + .2 * o, 1]; } }
    const k = this.now ? 1 : Math.min(1, dt * .8), s = this.u.uSea.value, q = this.wind; this.amp += (this.g[0] - this.amp) * k; this.u.uSwA.value.set(AMP[0], AMP[1], AMP[2], AMP[3]).multiplyScalar(this.amp * q); s.x += (this.g[1] * Math.min(1.5, .4 + .6 * q) - s.x) * k; s.y += ((this.g[0] < .2 ? .8 : 1) * Math.min(1.35, .55 + .45 * q) - s.y) * k; s.z += (this.g[2] - s.z) * k;
    const P = [0, 1, 2, 3].map((i) => (KX[i] * x + KZ[i] * z - OM[i] * this.t) % (2 * Math.PI)); this.now = false; this.u.uSwP.value.set(P[0], P[1], P[2], P[3]); /* the ripple films run at the pace their size asks for */ this.u.uWvT.value.set(this.t / 17.4 % 1 * 32, this.t / 9.6 % 1 * 32, this.t / 4.95 % 1 * 32, this.t / 2.43 % 1 * 32);
  }
  private amp = .1; /** straight to the state of this place, after a journey */ snap() { this.T = 0; this.now = true; } private now = true;
}
export const swell = new Swell();
