import * as THREE from 'three';
import { Engine, setTier } from './core/engine';
import { cam } from './core/shared';
import { BASE } from './world/loader';
const Q = new URLSearchParams((window as any).__Q ?? location.search);
(async () => {
  const idx = await (await fetch(BASE + 'idx.json')).json(); setTier((Q.get('tier') as any) || 'high'); const T0 = performance.now(), tm: any = ((window as any).__t = {}); const mark = (k: string) => { tm[k] = Math.round(performance.now() - T0); }; const e = new Engine(document.getElementById('c') as HTMLCanvasElement, idx); mark('engine'); await e.load(); mark('load'); if (Q.get('s')) { e.fixedScale = +Q.get('s')!; e.resize(); }
  const w = window as any; w.E = e; w.cam = cam; w.THREE_ = THREE; e.camera.rotation.order = 'YXZ'; let agl = -1, last = performance.now(); addEventListener('resize', () => e.resize());
  const ground = () => { if (agl >= 0) cam.y = Math.max(0, e.terrain.height(cam.x, cam.z)) + agl; };
  /** x,y,z,yaw,pitch,fov,time[,agl] */
  const view = async (q: string, frames = 0): Promise<number[]> => { if (q[0] === '@') { const a = q.slice(1).split(','); await w.__road(...a.slice(0, 7).map(Number)); const [v, h] = w.__rv; return view(v.replace('H', `${a[7] || 3},${a[8] || 65},${a[9] || 10},${h}`), frames); } const p = q.split(',').map(Number); cam.x = p[0]; cam.y = p[1]; cam.z = p[2]; e.camera.rotation.set((p[4] || 0) * Math.PI / 180, -(p[3] || 0) * Math.PI / 180, 0); e.camera.fov = p[5] || 60; e.time = p[6] || 10; agl = p[7] ?? -1; e.camera.updateMatrixWorld(true);
    e.terrain.instant = e.city.instant = true; const need = agl >= 0 ? cam.x : cam.x; void need; const t0 = performance.now(); for (let k = 0; k < 4000; k++) { e.terrain.update(9, e.camera, 0); ground(); e.city.update(9, e.camera, 0); if (e.terrain.ready === 0 && e.terrain.loaded && k > 2 && (e.city.pending === 0 || performance.now() - t0 > 25000)) break; await new Promise((r) => setTimeout(r, 15)); } for (let k = 0; k < 500; k++) { (e.props as any).at.x = 1e9; e.props.update(9); (e.trees as any).tick = 0; e.trees.dirty = true; e.trees.update(9); if (!e.props.busy && !e.trees.busy && k > 3) break; await new Promise((r) => setTimeout(r, 15)); } const t1 = performance.now(); e.terrain.instant = e.city.instant = false; e.clouds.fresh = true;
    for (let k = 0; k < frames; k++) { ground(); e.render(k < 3 ? 1.5 : .05); await new Promise((r) => setTimeout(r, 0)); } return [Math.round(t1 - t0), Math.round(performance.now() - t1)]; };
  /** test camera on the nearest street: x, z, metres to the side, turn, highest class number */
  w.__road = async (x: number, z: number, side = 3, turn = 0, cls = 6, minC = 0, h = 1.7) => { await view(`${x},300,${z},0,-20,60,${e.time}`, 0); let b = 1e9, v = ''; e.city.near(x, z, 500, (q: any, s: number, d: number) => { if (q.c > cls || q.c < minC || q.f || d > b || q.L < 40) return; b = d; const dx = q.x[s + 1] - q.x[s], dz = q.z[s + 1] - q.z[s], L = Math.hypot(dx, dz); const X = q.ch.x0 + q.x[s] - dz / L * side, Z = q.ch.z0 + q.z[s] + dx / L * side; v = [X.toFixed(1), 0, Z.toFixed(1), (Math.atan2(dx, -dz) * 57.2958 + turn).toFixed(1)].join(',') + `,H`; }); w.__rv = [v, h]; return v; };
  w.__view = view; await view(Q.get('p') || '-1500,300,1500,20,-8,60,10'); mark('view'); w.__ready = 1; if (Q.get('manual')) return;
  const loop = () => { const n = performance.now(); const dt = Math.min(.1, (n - last) / 1000); last = n; ground(); e.render(dt); w.__f = e.frame; requestAnimationFrame(loop); }; loop();
})().catch((x) => { console.error('BOOT', x?.stack || x); });
