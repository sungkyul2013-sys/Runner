import * as THREE from 'three';
import { U, cam, tier, isTouch } from './shared';
import { Atmosphere } from '../sky/atmosphere';
import { Clouds, CLOUD_U } from '../sky/clouds';
import { SkyDome, SunMask, Probe } from '../sky/sky';
import { Shadows } from './shadows';
import { Post } from './post';
import { Terrain } from '../world/terrain';
import { Lamps } from './lamps';
import { Occ } from './occ';
import { City } from '../world/city';
import { Textures } from '../world/textures';
import { Props } from '../world/props';
import { Spans } from '../world/spans';
import { Trees } from '../world/trees';

export const TIERS = {
  low: { msaa: 0, cloudScale: .22, cloudSteps: 18, shadow: 1024, terrainHalf: true, buildingR: 900, treeR: 420, scale: .72 },
  mid: { msaa: 2, cloudScale: .28, cloudSteps: 24, shadow: 1024, terrainHalf: false, buildingR: 1300, treeR: 700, scale: .85 },
  high: { msaa: 4, cloudScale: .33, cloudSteps: 32, shadow: 1536, terrainHalf: false, buildingR: 1700, treeR: 1000, scale: 1 },
  ultra: { msaa: 4, cloudScale: .5, cloudSteps: 44, shadow: 2048, terrainHalf: false, buildingR: 2300, treeR: 1500, scale: 1 },
};
const V0 = new THREE.Vector3();
export function setTier(n: keyof typeof TIERS) { Object.assign(tier, TIERS[n], { name: n }); }
/** takes some weight off after the page has been cut off for want of memory */
export function slim(n: number) { if (n < 1) return; const t = tier as any, k = n > 1 ? .72 : .86; t.scale *= n > 1 ? .8 : .9; t.cloudScale *= k; t.treeR *= k; t.buildingR *= k; if (n > 1) t.msaa = 0; }

export class Engine {
  r: THREE.WebGLRenderer; scene = new THREE.Scene(); fx = new THREE.Scene(); /** the machine around the player's head: drawn last with its own depth range */ cockpit = new THREE.Scene(); private ccam = new THREE.PerspectiveCamera(60, 1, .02, 90); camera = new THREE.PerspectiveCamera(60, 1, .3, 400000); hdr!: THREE.WebGLRenderTarget; atmo: Atmosphere; clouds: Clouds; sky: SkyDome; mask: SunMask; probe: Probe; shadows: Shadows; post: Post; terrain: Terrain; lamps = new Lamps(); city: City; occ: Occ; props: Props; trees: Trees; tex: Textures; onLamps: ((l: Lamps) => void)[] = []; onUpdate: ((dt: number) => void)[] = []; /** extra pictures needed by the main one, drawn just before it */ onPre: ((r: THREE.WebGLRenderer) => void)[] = [];
  w = 0; h = 0; dpr = 1; dyn = 1; time = 10.5; dayRate = 0; deep = { value: new THREE.Vector3(.004, .017, .026) }; realSun = new THREE.Vector3(); moon = new THREE.Vector3(); frame = 0; onShadow: ((c: number, cam: THREE.OrthographicCamera, R: number) => void)[] = []; speed = 0; private lastT = -9; private ft = 16; private hold = 0; fixedScale = 0; maxPx = 0; /** the player's resolution choice */ resScale = 1;
  constructor(public canvas: HTMLCanvasElement, idx: any) {
    const r = (this.r = new THREE.WebGLRenderer({ canvas, antialias: false, alpha: false, depth: false, stencil: false, powerPreference: 'high-performance', preserveDrawingBuffer: !!(window as any).__SHOT }));
    r.autoClear = false; r.toneMapping = THREE.NoToneMapping; r.outputColorSpace = THREE.LinearSRGBColorSpace; r.info.autoReset = false; r.shadowMap.enabled = false; THREE.ColorManagement.enabled = false; r.getContext().getExtension('EXT_color_buffer_float'); r.getContext().getExtension('OES_texture_float_linear');
    this.scene.matrixWorldAutoUpdate = true; this.camera.matrixAutoUpdate = true;
    this.atmo = new Atmosphere(); this.clouds = new Clouds(r); this.shadows = new Shadows(); this.terrain = new Terrain(r, idx); this.terrain.u.uDeep = this.deep; this.terrain.mat.uniforms.uDeep = this.deep; this.sky = new SkyDome(this.deep); this.mask = new SunMask(this.terrain.hTex.tex); this.probe = new Probe(r); this.post = new Post(); this.scene.add(this.terrain.mesh, this.sky.mesh); this.city = new City(this, idx); this.occ = new Occ((x, z) => this.terrain.height(x, z), (q, c, b, x, z, h) => this.city.heights(q, c, b, x, z, h)); this.city.onChunk.push((c, add) => { this.occ.dirty = true; if (add && c.full) this.terrain.touch(c.x0 + Math.min(0, c.bb[0]) - 24, c.z0 + Math.min(0, c.bb[1]) - 24, c.x0 + Math.max(1024, c.bb[2]) + 24, c.z0 + Math.max(1024, c.bb[3]) + 24); }); this.props = new Props(this); this.trees = new Trees(this); new Spans(this); this.tex = new Textures(r); this.resize();
  }
  async load() { const t = this.tex; const tm = (window as any).__t || {}, t0 = performance.now(); await Promise.all([t.load().then(() => { tm.tex = Math.round(performance.now() - t0); }), this.trees.load().then(() => { tm.trees = Math.round(performance.now() - t0); })]); U.uFa.value = t.fa.tex; U.uFn.value = t.fn.tex; U.uDet.value = t.det.tex; this.props.pa.value = t.pics.tex; this.props.det.value = t.det.tex; t.fac.m.slice(0, 28).forEach((m: any, i: number) => (this.city.mats.u.uFw.value as Float32Array).set(m.w || [.4, .4, .4], i * 3)); this.terrain.mat.uniforms.uWave.value = t.wave.tex; this.terrain.mat.uniforms.uDetOn.value = 1; }
  resize() {
    const cw = Math.max(1, this.canvas.clientWidth || innerWidth), ch = Math.max(1, this.canvas.clientHeight || innerHeight); const want = Math.min(devicePixelRatio || 1, isTouch ? 2.2 : 2) * tier.scale * this.dyn * this.resScale; const cap = Math.sqrt((this.maxPx || (isTouch ? 1.9e6 : 3.2e6)) / (cw * ch)); this.dpr = this.fixedScale || Math.min(want, cap);
    const w = Math.max(16, Math.round(cw * this.dpr / 2) * 2), h = Math.max(16, Math.round(ch * this.dpr / 2) * 2); this.camera.aspect = cw / ch; if (w === this.w && h === this.h) return; this.w = w; this.h = h; this.r.setPixelRatio(1); this.r.setSize(w, h, false); this.hdr?.dispose();
    this.hdr = new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, samples: tier.msaa, depthBuffer: true, stencilBuffer: false, magFilter: THREE.LinearFilter, minFilter: THREE.LinearFilter }); this.clouds.size(Math.round(w * tier.cloudScale), Math.round(h * tier.cloudScale)); this.post.size(w, h);
  }
  /** hours 0..24 -> sun, moon, light levels */
  light() {
    const la = 35.5 * Math.PI / 180, de = 9 * Math.PI / 180, ha = (this.time - 11.75) / 12 * Math.PI, s = this.realSun; const sy = Math.sin(la) * Math.sin(de) + Math.cos(la) * Math.cos(de) * Math.cos(ha), sx = -Math.cos(de) * Math.sin(ha), sz = Math.cos(la) * Math.sin(de) - Math.sin(la) * Math.cos(de) * Math.cos(ha); s.set(sx, sy, -sz).normalize();
    const hm = ha + Math.PI * .93, dm = -4 * Math.PI / 180; this.moon.set(-Math.cos(dm) * Math.sin(hm), Math.sin(la) * Math.sin(dm) + Math.cos(la) * Math.cos(dm) * Math.cos(hm), -(Math.cos(la) * Math.sin(dm) - Math.sin(la) * Math.cos(dm) * Math.cos(hm))).normalize();
    const elev = Math.asin(s.y) * 57.3, night = THREE.MathUtils.smoothstep(-elev, 1.5, 9); U.uNight.value = THREE.MathUtils.smoothstep(-elev, -1.2, 5.5); /* lamps come on while the sky is still bright; the eye adapts later */ const useMoon = elev < -11; const m = U.uSunDir.value; if (useMoon) { m.copy(this.moon); if (m.y < .12) { m.y = .12; m.normalize(); } } else m.copy(s); const st = CLOUD_U.uStorm.value;
    if (useMoon) { const k = THREE.MathUtils.smoothstep(-elev, 11, 15) * .035; U.uSunE.value.set(.62 * k, .78 * k, 1.05 * k); } else U.uSunE.value.set(24, 23.2, 22.2).multiplyScalar(1 - st * .35);
    this.atmo.u.uMoonAmb.value.set(.0022, .0031, .0052).multiplyScalar(night); this.sky.u.uMoonDir.value.copy(this.moon); this.sky.u.uRealSun.value.copy(s); const alt = U.uCamAlt.value; this.sky.u.uStars.value = Math.max(THREE.MathUtils.smoothstep(-elev, 5, 13), THREE.MathUtils.smoothstep(alt, 26000, 70000)) * .16 * THREE.MathUtils.lerp(1 / (1 + (this.props?.near.length || 0) / 14), 1, THREE.MathUtils.smoothstep(alt, 900, 7000)); { const g = U.uNight.value * (1 - Math.exp(-(this.props?.near.length || 0) / 60)) * Math.exp(-Math.max(0, alt) / 2600) * .02; this.sky.u.uGlow.value.set(1.0 * g, .62 * g, .42 * g); } this.sky.u.uSunDisc.value = useMoon ? 0 : 1; const a = ha; (this.sky.u.uStarR.value as THREE.Matrix3).set(Math.cos(a), 0, Math.sin(a), 0, 1, 0, -Math.sin(a), 0, Math.cos(a));
    const cc = CLOUD_U.uCov.value, w = THREE.MathUtils.smoothstep(cc, .35, .95); const up = Math.max(m.y, .02) * U.uSunE.value.x / Math.PI * .24; this.atmo.u.uCloudAmb.value.set(up, up * 1.0, up * 1.02, w * .85);
    this.post.ex.mat.uniforms.uMin.value = .03; this.post.ex.mat.uniforms.uMax.value = 9; this.post.ex.mat.uniforms.uBias.value = THREE.MathUtils.lerp(this.grade.bias, this.grade.night, night); { /* a camera half adapts to the colour of the light, so grey stays grey at a low sun */ const mu = Math.max(m.y, .02), am = 1 / (mu + .5057 * Math.pow(6.08 + Math.asin(mu) * 57.3, -1.6364)), k = useMoon ? 0 : .85 * THREE.MathUtils.smoothstep(elev, 2, 12) * Math.exp(-Math.max(0, alt) / 12000), r = Math.exp(-.075 * am) * 1, g = Math.exp(-.125 * am), b = Math.exp(-.255 * am), S = mu / (mu + .11), R = r * S + .55 * (1 - S), Gr = g * S + .78 * (1 - S), B = b * S + 1.15 * (1 - S), L = R * .2126 + Gr * .7152 + B * .0722; this.post.u.uGain.value.set(Math.pow(L / R, k), Math.pow(L / Gr, k), Math.pow(L / B, k)); } this.post.u.uSat.value = THREE.MathUtils.lerp(this.grade.sat, .96, U.uNight.value); this.post.u.uCon.value = this.grade.con;
  }
  /** behind a closed curtain nothing is drawn: the whole machine is there for loading */ dark = false; /** pictures really drawn */ drawn = 0;
  render(dt: number) {
    const r = this.r, C = this.camera; this.frame++; U.uTime.value += dt; this.time = (this.time + this.dayRate * dt + 24) % 24; if (!this.dark) this.adapt(dt); r.info.reset();
    C.position.set(0, 0, 0); C.updateMatrixWorld(true); C.updateProjectionMatrix(); const m4 = C.matrixWorldInverse.elements; U.uViewR.value.set(m4[0], m4[4], m4[8], m4[1], m4[5], m4[9], m4[2], m4[6], m4[10]); const t = Math.tan(C.fov * Math.PI / 360); U.uProjT.value.set(t * C.aspect, t);
    U.uCamW.value.set(((cam.x % 4096) + 4096) % 4096, cam.y, ((cam.z % 4096) + 4096) % 4096); U.uCamAlt.value = Math.max(cam.y, .5); this.light(); this.clouds.drift(dt); this.atmo.update(r); this.terrain.update(dt, C, this.speed); this.city.update(dt, C, this.speed); this.onUpdate.forEach((f) => f(dt)); if (this.dark) return; this.drawn++; if (U.uNight.value > .02) { this.lamps.begin(); this.onLamps.forEach((f) => f(this.lamps)); this.lamps.render(r, this.terrain.height(cam.x, cam.z)); } this.mask.update(r, cam, dt, this.frame < 4); this.occ.update(r, dt, Math.max(0, cam.y - this.terrain.height(cam.x, cam.z))); const jumpT = Math.abs(this.time - this.lastT) > .2 && Math.abs(this.time - this.lastT) < 23; this.lastT = this.time; this.probe.update(this.frame < 3 || jumpT);
    const f = C.getWorldDirection(new THREE.Vector3()); this.shadows.update(r, U.uSunDir.value, f, (c, k, R) => this.onShadow.forEach((q) => q(c, k, R)));
    this.onPre.forEach((f) => f(r)); r.setRenderTarget(this.hdr); r.clear(true, true, false); r.render(this.scene, C); if (this.fx.children.length) r.render(this.fx, C); if (this.cockpit.children.some((o) => o.visible)) { const K = this.ccam; K.fov = C.fov; K.aspect = C.aspect; K.rotation.copy(C.rotation); K.quaternion.copy(C.quaternion); K.updateMatrixWorld(true); K.updateProjectionMatrix(); r.clear(false, true, false); r.render(this.cockpit, K); } this.clouds.render(r, this.hdr.texture);
    // sun position for flares
    const s = this.realSun.clone().applyMatrix3(U.uViewR.value); const S = this.post.u.uSunS.value as THREE.Vector3; if (s.z < -.1) { S.set(s.x / -s.z / U.uProjT.value.x * .5 + .5, s.y / -s.z / U.uProjT.value.y * .5 + .5, 0); const e = Math.max(Math.abs(S.x - .5), Math.abs(S.y - .5)); S.z = this.flare * THREE.MathUtils.smoothstep(.62 - e, 0, .15) * Math.max(0, Math.min(1, this.realSun.y * 8)) * 5; } else S.z = 0;
    this.film(dt); this.post.render(r, this.hdr.texture, this.clouds.tex, this.out, dt);
  }
  /** what the camera did since the last picture, for the streaks of a film exposure */
  private mv = { x: 0, y: 0, z: 0, q: new THREE.Quaternion(), dq: new THREE.Quaternion(), v: new THREE.Vector3(), w: new THREE.Vector3(), n: 0 }; /** shutter time in seconds, 0 = no streaks; wheels: centre and axle in the world, radius, turn per second */ shutter = 0; wheels: { x: number; y: number; z: number; ax: number; ay: number; az: number; R: number; w: number }[] = []; wheelW = .16;
  private film(dt: number) {
    const M = this.mv, C = this.camera, u = this.post.u, dx = cam.x - M.x, dy = cam.y - M.y, dz = cam.z - M.z, d = Math.hypot(dx, dy, dz), cut = dt < .002 || d > 8 + this.speed * dt * 3 || Math.abs(C.quaternion.dot(M.q)) < .94; M.dq.copy(M.q).invert().multiply(C.quaternion); if (M.dq.w < 0) M.dq.set(-M.dq.x, -M.dq.y, -M.dq.z, -M.dq.w); M.x = cam.x; M.y = cam.y; M.z = cam.z; M.q.copy(C.quaternion);
    if (cut) { M.n = 0; u.uMvS.value.x = 0; return; } const k = M.n++ ? .6 : 1, a = 2 / dt; M.v.lerp(V0.set(dx / dt, dy / dt, dz / dt).applyMatrix3(U.uViewR.value), k); M.w.lerp(V0.set(M.dq.x * a, M.dq.y * a, M.dq.z * a), k); (u.uMvV.value as THREE.Vector3).copy(M.v); (u.uMvW.value as THREE.Vector3).copy(M.w); (u.uMvS.value as THREE.Vector4).set(M.n > 1 ? this.shutter : 0, .35, this.h * .15, this.wheelW);
    for (let i = 0; i < 4; i++) { const w = this.wheels[i], c = u.uWhC.value[i] as THREE.Vector4, A = u.uWhA.value[i] as THREE.Vector4; if (!w) { c.w = 0; continue; } V0.set(w.x - cam.x, w.y - cam.y, w.z - cam.z).applyMatrix3(U.uViewR.value); c.set(V0.x, V0.y, V0.z, w.R); V0.set(w.ax, w.ay, w.az).applyMatrix3(U.uViewR.value); A.set(V0.x, V0.y, V0.z, Math.max(-1.7, Math.min(1.7, w.w * this.shutter))); }
  }
  grade = { bias: 1.5, night: .55, sat: 1.26, con: 1.24 }; flare = .6; out: THREE.WebGLRenderTarget | null = null;
  private adapt(dt: number) { // resolution follows the frame time, slowly and in small steps
    if (this.fixedScale || document.hidden) return; const ms = dt * 1000; if (ms > 250) return; this.ft += (ms - this.ft) * .04; this.hold -= dt; if (this.hold > 0) return; const goal = 1000 / 58;
    if (this.ft > goal * 1.28 && this.dyn > .55) { this.dyn = Math.max(.55, this.dyn - .06); this.hold = 1.6; this.resize(); } else if (this.ft < goal * 1.03 && this.dyn < 1) { this.dyn = Math.min(1, this.dyn + .04); this.hold = 5; this.resize(); }
  }
}
