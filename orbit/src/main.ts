import * as THREE from 'three';
import { Engine, setTier } from './core/engine';
import { cam } from './core/shared';
import { BASE } from './world/loader';
const Q = new URLSearchParams((window as any).__Q ?? location.search);
(async () => {
  const idx = await (await fetch(BASE + 'idx.json')).json(); setTier((Q.get('tier') as any) || 'high'); const e = new Engine(document.getElementById('c') as HTMLCanvasElement, idx); await e.load(); if (Q.get('s')) { e.fixedScale = +Q.get('s')!; e.resize(); }
  const w = window as any; w.E = e; w.cam = cam; w.THREE_ = THREE; e.camera.rotation.order = 'YXZ'; let agl = -1, last = performance.now(); addEventListener('resize', () => e.resize());
  const ground = () => { if (agl >= 0) cam.y = Math.max(0, e.terrain.height(cam.x, cam.z)) + agl; };
  /** x,y,z,yaw,pitch,fov,time[,agl] */
  const view = async (q: string, frames = 0) => { const p = q.split(',').map(Number); cam.x = p[0]; cam.y = p[1]; cam.z = p[2]; e.camera.rotation.set((p[4] || 0) * Math.PI / 180, -(p[3] || 0) * Math.PI / 180, 0); e.camera.fov = p[5] || 60; e.time = p[6] || 10; agl = p[7] ?? -1; e.camera.updateMatrixWorld(true);
    e.terrain.instant = e.city.instant = true; const need = agl >= 0 ? cam.x : cam.x; void need; const t0 = performance.now(); for (let k = 0; k < 4000; k++) { e.terrain.update(9, e.camera, 0); ground(); e.city.update(9, e.camera, 0); if (e.terrain.ready === 0 && e.terrain.loaded && k > 2 && (e.city.pending === 0 || performance.now() - t0 > 25000)) break; await new Promise((r) => setTimeout(r, 15)); } const t1 = performance.now(); e.terrain.instant = e.city.instant = false; e.clouds.fresh = true;
    for (let k = 0; k < frames; k++) { ground(); e.render(k < 3 ? 1.5 : .05); await new Promise((r) => setTimeout(r, 0)); } return [Math.round(t1 - t0), Math.round(performance.now() - t1)]; };
  w.__view = view; await view(Q.get('p') || '-1500,300,1500,20,-8,60,10'); w.__ready = 1; if (Q.get('manual')) return;
  const loop = () => { const n = performance.now(); const dt = Math.min(.1, (n - last) / 1000); last = n; ground(); e.render(dt); w.__f = e.frame; requestAnimationFrame(loop); }; loop();
})().catch((x) => { console.error('BOOT', x?.stack || x); });
