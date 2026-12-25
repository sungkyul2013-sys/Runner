import * as THREE from 'three';
import type { Engine } from '../core/engine';
import { U, cam } from '../core/shared';
import type { Airfields } from '../world/airfield';
import { Bumps } from '../world/bumps';
import type { Solids } from '../world/fix';
import type { Island } from '../world/island';
import type { Sites } from '../world/site';
import type { Vehicles } from '../veh/model';
import { Pit, hasPit } from '../veh/pit/pit';
import { SEATS } from '../veh/pit/seats';
import { CarPit, hasCab } from '../veh/pit/cabs';
import { S, clamp, sstep } from './body';
import type { Tune } from './car';
import { CAR } from './cars';
import { CarRide, type Ride } from './drive';
import { PlaneRide } from './fly';
import { PLANE } from './planes';
import { WorldGround } from './ground';
import { Input } from './input';
import { Rig } from './rig';
import { Cones } from './cones';
import { Fx } from './fx';
import { meet } from './clash';
import { OX, OZ } from '../world/island';
export const HZ = 240, H = 1 / HZ; const FP = [0, 0, 0], FV = new THREE.Vector3(), FA = new THREE.Vector3();
export class Game {
  W: WorldGround; input: Input; rig: Rig; rides: Ride[] = []; cones: Cones; fx: Fx; cur: Ride | null = null; /** where the player stands when not in a machine */ at: [number, number, number] = [0, 0, 0]; /** takes the camera away from the ride (menus, garage) */ director: ((dt: number) => void) | null = null; bumps: Bumps; private acc = 0; t = 0; paused = false; /** an opaque menu covers the picture: nothing is drawn */ blind = false; /** pictures to draw all the same: a strip of the world shows above the menu and something in it changed */ peek = 0; slow = 1; /** the wind the player asked for; activities bring their own and give this back */ breeze: [number, number, number] = [0, 0, 0]; /** frame cap, 0 = none */ fps = 0; onFrame: ((dt: number) => void)[] = []; onStep: ((h: number) => void)[] = []; /** the cockpit the player sits in, one at a time; where the instruments point */ pit: Pit | null = null; goal: { n: string; x: number; z: number } | null = null; /** the same for cars */ cab: CarPit | null = null; newCab = (id: string) => new CarPit(this.e, id, this.sites); newPit = (r: PlaneRide) => new Pit(this.e, r.id, r.v.m, () => this.air.ends);
  constructor(public e: Engine, public V: Vehicles, public sites: Sites, public air: Airfields, public isl: Island, solid: Solids, el: HTMLElement) { this.W = new WorldGround(e, sites, solid); this.input = new Input(el); this.rig = new Rig(e, this.W); this.bumps = new Bumps(e); this.cones = new Cones(e, this.W); this.fx = new Fx(e, V, this.rides); V.onGlow.push(() => { this.fx.sparks(); for (const r of this.rides) if (r.kind === 'plane') (r as PlaneRide).glow(V.glow); }); this.fx.boom = (d, k) => this.rig.bump(clamp(k * 26 / Math.max(12, d), 0, 1)); for (const [x, z] of isl.cones) this.cones.add(x + OX, z + OZ, 5); }
  /** ground height, looking down from a little above the terrain or from y */
  ground(x: number, z: number, y?: number) { return this.W.ground(x, z, y ?? Math.max(0, this.e.terrain.height(x, z)) + 3, G).y; }
  async car(id: string, x: number, z: number, yaw = 0, tune?: Tune, y?: number): Promise<CarRide> { const s = CAR[id], v = await this.V.spawn(s.pack), r = new CarRide(s, v, tune); r.put(x, this.ground(x, z, y), z, yaw * Math.PI / 180); r.aids(); r.sync(1, 0); this.rides.push(r); return r; }
  /** an aeroplane standing on its wheels at x, z — or in the air when y and v are given */
  async plane(id: string, x: number, z: number, yaw = 0, y?: number, v?: number): Promise<PlaneRide> { const s = PLANE[id], m = await this.V.spawn(s.pack), r = new PlaneRide(s, m, () => this.air.ends, (a, b) => Math.max(0, this.e.terrain.height(a, b))); if (v !== undefined) r.air(x, y!, z, yaw * Math.PI / 180, v); else r.put(x, this.ground(x, z, y), z, yaw * Math.PI / 180); r.sync(1, 0); this.rides.push(r); return r; }
  /** built while the way to the place is still being loaded */
  private fit(r: Ride) { const id = r.kind === 'car' ? (r as CarRide).spec.pack : ''; if (!hasCab(id)) { this.cab?.dispose(); this.cab = null; } else if (this.cab?.id !== id) { this.cab?.dispose(); this.cab = null; try { this.cab = this.newCab(id); } catch (x) { console.error('CAB', x); } } if (r.kind !== 'plane' || !hasPit(r.id)) { this.pit?.dispose(); this.pit = null; return; } if (this.pit?.id !== r.id) { this.pit?.dispose(); this.pit = null; try { this.pit = this.newPit(r as PlaneRide); } catch (x) { console.error('PIT', x); } } }
  private cabin(c: Ride | null, dt: number) { if (c?.kind === 'car') { const q = SEATS[(c as CarRide).spec.pack], on = !this.director && this.rig.view === 'cockpit'; this.rig.seat = q ?? null; c.v.cabin = on ? [...c.eye, 1.4] : null; c.v.fill = on ? q?.fill ?? .24 : 0; const p = this.cab; if (p) { for (const n of p.hide) on ? c.v.hide.add(n) : c.v.hide.delete(n); p.show(on); if (on) p.update(c as CarRide, this.paused ? 0 : dt); } return; } if (!c || c.kind !== 'plane') return; const r = c as PlaneRide, on = !this.director && this.rig.view === 'cockpit' && !!this.pit && this.pit.id === r.id; this.rig.seat = this.pit && this.pit.id === r.id ? this.pit.plan : null; const all = this.pit?.plan.deck === true; if (!on) { this.pit?.show(false); if (r.v.cabin) { if (all) for (const n of r.v.m.names) r.v.hide.delete(n); r.v.hide.delete('pit'); r.v.cabin = null; } return; } r.v.hide.add('pit'); if (all) for (const n of r.v.m.names) r.v.hide.add(n); r.v.cabin = [...r.eye, 1.5]; this.pit!.goal = this.goal; this.pit!.show(true); this.pit!.update(r, dt); }
  take(r: Ride) { this.fit(r); if (this.cur) { this.cur.idle = true; this.cur.v.inside = this.cur.v.hero = false; } this.cur = r; r.idle = false; this.input.mode = r.kind; this.rig.cut(); }
  /** parked and at rest */ private nap(r: Ride) { return r !== this.cur && r.idle && !((r.wake || 0) > 0) && (r.kind === 'car' ? (r as CarRide).car.still && r.b.speed < .05 : !!(r as any).still); }
  step(n: number) { const c = this.cur, R = this.rides; for (let i = 0; i < n; i++) { for (const r of R) { if (this.nap(r)) continue; if (r !== c && Math.hypot(r.b.px - cam.x, r.b.pz - cam.z) > 600) continue; if (r.wake) r.wake = Math.max(0, r.wake - H); r.step(H, this.W); } for (let a = 0; a < R.length; a++) for (let b = a + 1; b < R.length; b++) { if (this.nap(R[a]) && this.nap(R[b])) continue; if (meet(R[a], R[b])) R[a].wake = R[b].wake = .5; } this.cones.step(H, this.rides, c); for (const f of this.onStep) f(H); } }
  tick(dt: number) {
    this.t += dt; const i = this.input; i.poll(dt); const c = this.cur; if (c && !this.paused) c.control(dt, i); for (const r of this.rides) if (r.kind === 'car') (r as CarRide).sea = this.W.sea(r.b.px, r.b.pz);
    if (!this.paused) { this.acc += Math.min(dt, .1) * this.slow; const n = Math.min(26, Math.floor(this.acc / H)); this.acc = Math.min(this.acc - n * H, H * 2); this.step(n); } const a = Math.min(1, this.acc / H); for (const r of this.rides) if (!this.nap(r)) r.sync(a, dt); for (const f of this.onFrame) f(dt); if (this.director) { this.director(dt); this.e.speed = 0; } else if (c) { this.rig.follow(c, dt, i.look); this.e.speed = c.b.speed; } this.film(c); this.cave(c); this.cabin(c, dt); this.fx.update(Math.min(dt, .1) * this.slow, !this.paused); for (const r of this.rides) if (r.kind === 'car') (r as CarRide).hits.length = 0; else if (r.kind === 'plane') (r as PlaneRide).p.bangs.length = 0;
  }
  /** how deep the machine is in a tunnel, 0..1: light, reflections and echo follow it */ deep = 0;
  private cave(c: Ride | null) {
    const k = c && c.b.speed < 200 ? this.W.cave(c.b.px, c.b.pz, c.b.py + .4) : null; this.deep = k ? sstep(-1, 13, k.far) : 0; U.uCw.value.w = this.deep; if (!k) return;
    const a = (cam.x - c!.b.px) * k.dx + (cam.z - c!.b.pz) * k.dz, o = k.off - (cam.x - c!.b.px) * k.dz + (cam.z - c!.b.pz) * k.dx; U.uCv.value.set(k.dx, k.dz, o, k.y - cam.y); U.uCw.value.set((k.s + a) % 100, k.w, k.h, this.deep);
  }
  /** 0 none, 1 a real shutter of a sixtieth of a second */ blur = 1;
  /** a car on a stage whose road runs away under it, and how fast */ reel: CarRide | null = null; reelV = 0;
  private film(c: Ride | null) {
    const e = this.e, show = this.director ? this.reel : null; if (show) c = show; e.shutter = show ? this.blur / 60 : this.director || this.paused || !c ? 0 : this.blur * this.slow / 60; e.wheels.length = 0; if (!e.shutter || !c || c.kind !== 'car' || this.rig.view === 'cockpit') return; const v = c.v, k = (c as CarRide).car, W = v.m.p.x?.wheels as number[][]; if (!W) return; let w = .1;
    for (let i = 0; i < 4 && i < v.hubs.length; i++) { const E = v.hubs[i].elements, R = W[i]?.[3] || .33; w = Math.max(w, (W[i]?.[4] || .22) / 2 + .012); FP[0] = E[12]; FP[1] = E[13]; FP[2] = E[14]; v.toWorld(FP, FV); FA.set(E[0], E[1], E[2]).applyQuaternion(v.q); e.wheels.push({ x: FV.x, y: FV.y, z: FV.z, ax: FA.x, ay: FA.y, az: FA.z, R: R * 1.004, w: show ? this.reelV / R : k.w[i].w }); } e.wheelW = w;
  }
  /** the usual time from picture to picture, s */ dtA = .016;
  frame(dt: number) { this.dtA += (dt - this.dtA) * .08; this.tick(dt); if (!this.blind || this.peek > 0) { this.peek--; this.e.render(dt); } }
  /** test bench: runs the simulation without drawing, streaming the world as it goes */
  async sim(sec: number, f: (t: number) => boolean | void) { const c = this.cur!; for (let k = 0, n = Math.round(sec * HZ); k < n; k++) { if (k % 60 === 0) { cam.x = c.b.px; cam.y = c.b.py + 2; cam.z = c.b.pz; for (let q = 0; q < 200; q++) { this.e.terrain.update(.25, this.e.camera, 0); this.e.city.update(.25, this.e.camera, 0); if (this.e.terrain.ready === 0 && this.e.city.pending === 0) break; await new Promise((r) => setTimeout(r, 4)); } } if (f(k * H)) return k * H; this.step(1); } return sec; }
}
const G = { y: 0, nx: 0, ny: 1, nz: 0, s: S.asphalt as number, w: 0 };
