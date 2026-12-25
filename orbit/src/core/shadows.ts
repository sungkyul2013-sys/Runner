import * as THREE from 'three';
import { U, cam, tier } from './shared';
/** three cascades plus a tight one around the machine that fills the picture, packed 2x2 */
export class Shadows {
  rt!: THREE.WebGLRenderTarget; scene = new THREE.Scene(); cams = [0, 1, 2, 3].map(() => new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1)); private mats = [0, 1, 2, 3].map(() => new THREE.Matrix4()); /** the hero machine: centre in the world and radius */ hero = { x: 0, y: 0, z: 0, R: 4, on: false }; private at = [0, 1, 2, 3].map(() => ({ x: 0, y: 0, z: 0 })); private n = 0; size = 0; far = [46, 190, 900]; on = true;
  constructor() { this.scene.matrixWorldAutoUpdate = true; this.alloc(tier.shadow); }
  alloc(s: number) {
    if (s === this.size) return; this.rt?.dispose(); this.size = s; const dt = new THREE.DepthTexture(s * 2, s * 2, THREE.UnsignedInt248Type); dt.format = THREE.DepthStencilFormat; dt.compareFunction = THREE.LessEqualCompare; dt.minFilter = dt.magFilter = THREE.LinearFilter;
    this.rt = new THREE.WebGLRenderTarget(s * 2, s * 2, { format: THREE.RedFormat, type: THREE.UnsignedByteType, depthTexture: dt, stencilBuffer: true }); U.uShadow.value = dt; U.uShadowS.value.set(this.far[0], this.far[1], this.far[2], 1 / (s * 2)); this.n = 0;
  }
  /** all of them anew with the next picture */ again() { this.n = 0; }
  update(r: THREE.WebGLRenderer, sun: THREE.Vector3, fwd: THREE.Vector3, before: (c: number, cam: THREE.OrthographicCamera, R: number) => void) {
    const k = this.n++, H = this.hero; const list = !this.on ? [] : k < 3 ? (H.on ? [0, 1, 2, 3] : [0, 1, 2]) : H.on ? (k % 8 === 7 ? [2, 3] : k % 2 ? [1, 3] : [0, 3]) : k % 2 ? [0, 1] : k % 8 === 0 ? [0, 2] : [0]; const S = this.size, up = Math.abs(sun.y) > .98 ? new THREE.Vector3(1, 0, 0) : new THREE.Vector3(0, 1, 0);
    for (const c of list) {
      const h3 = c === 3, R = h3 ? H.R : this.far[c] * (c === 0 ? .62 : .66), cx = h3 ? H.x - cam.x : fwd.x * this.far[c] * .42, cy = h3 ? H.y - cam.y : 0, cz = h3 ? H.z - cam.z : fwd.z * this.far[c] * .42, C = this.cams[c]; const depth = c === 2 ? 1600 : 700;
      const z = sun.clone(), x = new THREE.Vector3().crossVectors(up, z).normalize(), y = new THREE.Vector3().crossVectors(z, x); const px = 2 * R / S; const w = [cam.x + cx, cam.y + cy, cam.z + cz]; // snap in world space
      const sx = w[0] * x.x + w[1] * x.y + w[2] * x.z, sy = w[0] * y.x + w[1] * y.y + w[2] * y.z, ox = Math.round(sx / px) * px - sx, oy = Math.round(sy / px) * px - sy;
      C.left = -R; C.right = R; C.top = R; C.bottom = -R; C.near = 0; C.far = depth * 2; C.position.set(cx + x.x * ox + y.x * oy + z.x * depth, cy + x.y * ox + y.y * oy + z.y * depth, cz + x.z * ox + y.z * oy + z.z * depth); C.matrixAutoUpdate = false; C.matrix.makeBasis(x, y, z).setPosition(C.position); C.matrixWorld.copy(C.matrix); C.matrixWorldInverse.copy(C.matrix).invert(); C.matrixWorldAutoUpdate = false; C.updateProjectionMatrix(); before(c, C, R);
      const vx = (c & 1) * S, vy = (c >> 1) * S; this.rt.viewport.set(vx, vy, S, S); this.rt.scissor.set(vx, vy, S, S); this.rt.scissorTest = true; r.setRenderTarget(this.rt); r.clear(true, true, false); r.render(this.scene, C);
      const B = new THREE.Matrix4().set(.25, 0, 0, .25 + (c & 1) * .5, 0, .25, 0, .25 + (c >> 1) * .5, 0, 0, .5, .5, 0, 0, 0, 1); this.mats[c].copy(B).multiply(C.projectionMatrix).multiply(C.matrixWorldInverse); this.at[c] = { ...cam };
    }
    const m = new THREE.Matrix4(); U.uShadowH.value.set(this.on && H.on ? 1 : 0, 2 * H.R / S); for (let c = 0; c < 4; c++) { const a = this.at[c]; U.uShadowM.value[c].copy(this.mats[c]).multiply(m.makeTranslation(cam.x - a.x, cam.y - a.y, cam.z - a.z)); }
  }
}
