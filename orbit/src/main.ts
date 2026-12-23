import { START } from './game/starts';
import * as THREE from 'three';
import { Engine, setTier } from './core/engine';
import { cam, tier } from './core/shared';
import { BASE } from './world/loader';
import { Vehicles } from './veh/model';
import { Sites } from './world/site';
import { Solids } from './world/fix';
import { Airfields } from './world/airfield';
import { Island } from './world/island';
import { Game } from './game/game';
import { bench } from './game/bench';
import { App, bootFail, mountBoot, progress } from './ui/app';
import { Sound } from './game/audio';
import { S, touchy, D } from './game/store';
const Q = new URLSearchParams((window as any).__Q ?? location.search), DEV = !!(Q.get('p') || Q.get('manual'));
/** what this machine can probably carry; the player can override it */
const guess = () => { const n = navigator as any; if (touchy()) return (n.deviceMemory && n.deviceMemory < 4) || (n.hardwareConcurrency || 4) < 6 ? 'low' : 'mid'; return 'high'; };
(async () => {
  if (!DEV) mountBoot(); /** what an older version of this page handed over while someone was playing */ const hot = (window as any).claude?.hot, kept: Promise<any> = new Promise((ok) => { if (hot?.ready) { try { hot.ready((d: any) => ok(d || {})); } catch { ok({}); } setTimeout(() => ok({}), 2500); } else ok(hot?.data ?? {}); }); const P = (p: number, t?: string) => { if (!DEV) progress(p, t); }; P(.03, '지도를 읽는 중'); const idx = await (await fetch(BASE + 'idx.json')).json(); setTier((Q.get('tier') as any) || (S.gfx === 'auto' ? guess() : S.gfx)); if (Q.get('fq')) (tier as any).fq = +Q.get('fq')!; const T0 = performance.now(), tm: any = ((window as any).__t = {}); const mark = (k: string) => { tm[k] = Math.round(performance.now() - T0); }; const e = new Engine(document.getElementById('c') as HTMLCanvasElement, idx); mark('engine'); P(.12, '하늘을 켜는 중'); await new Promise((r) => setTimeout(r, 30)); const sites = new Sites(e), solid = new Solids(), air = new Airfields(e, sites, solid), isl = new Island(e, sites, solid); e.terrain.runs = air.ends.map((q) => { const a = q.hdg * Math.PI / 180; return [q.x, q.z, q.x + Math.sin(a) * q.len, q.z - Math.cos(a) * q.len]; }); await air.prep(); isl.prep(); P(.2, '땅을 펼치는 중'); { const n = [0, 7]; const bump = setInterval(() => { n[0] = Math.min(n[0] + 1, 60); P(.2 + .42 * (1 - Math.exp(-n[0] / 18))); }, 260); try { await e.load(); } finally { clearInterval(bump); } } mark('load'); P(.64, '활주로와 시험장을 까는 중'); await new Promise((r) => setTimeout(r, 0)); if (Q.get('s')) { e.fixedScale = +Q.get('s')!; e.resize(); }
  const w = window as any; w.E = e; w.SET = S; const V = (w.V = new Vehicles(e)); e.onUpdate.push(() => V.update()); w.cam = cam; await air.load(); isl.build(); sites.extra.push((f, s) => { air.view(f, s); isl.view(f, s); }); w.isl = isl; w.sites = sites; w.air = air; mark('sites'); P(.8, '기체를 꺼내는 중'); const G = (w.G = new Game(e, V, sites, air, isl, solid, e.canvas)); bench(G); w.THREE_ = THREE; e.camera.rotation.order = 'YXZ'; let agl = -1, last = performance.now(); addEventListener('resize', () => e.resize());
  if (!DEV) {
    const app = (w.APP = new App(G)); /** music goes on while the way to a place is loaded */ let md = 0; const snd = (w.SND = new Sound(G, () => app.state === 'play' || (app.state === 'move' && !!G.cur), () => (md = app.state === 'title' ? 1 : app.state === 'hub' ? 2 : app.state === 'move' ? md : 0))); app.snd = (n) => snd.ui(n); app.onVol = () => snd.vol(); let lf = 0, slow = 0; const loop = () => { requestAnimationFrame(loop); if (w.__idle) return; const n = performance.now(); if (G.fps && n - lf < 1000 / G.fps - 2) return; lf = n; const dt = Math.min(.1, (n - last) / 1000); last = n; G.frame(dt); w.__f = e.frame; void slow; };
    { try { hot?.snapshot?.(() => app.snap()); } catch { /* not in this viewer */ } const d = (await kept).d; if (d && Number.isFinite(d.x) && Number.isFinite(d.z)) { loop(); document.querySelector('.boot')?.remove(); void app.travel({ ...d, word: 'BACK', label: '하던 곳으로' }); w.__ready = 1; return; } const go = Q.get('go')?.split(','); if (go) { loop(); document.querySelector('.boot')?.remove(); void app.travel(app.where.dest(START[go[0]], go[1] || D.ride)); w.__ready = 1; return; } }
    // the sky and the clouds need a moment; keep the curtain closed until the first good picture
    const first = app.toTitleReady(); loop(); await first; P(1, '준비됐어요'); mark('view'); w.__ready = 1; return;
  }
  const ground = () => { if (G.cur) return; if (agl >= 0) cam.y = Math.max(0, e.terrain.height(cam.x, cam.z)) + agl; };
  /** x,y,z,yaw,pitch,fov,time[,agl] */
  const view = async (q: string, frames = 0): Promise<number[]> => { if (q[0] === '@') { const a = q.slice(1).split(','); await w.__road(...a.slice(0, 7).map(Number)); const [v, h] = w.__rv; return view(v.replace('H', `${a[7] || 3},${a[8] || 65},${a[9] || 10},${h}`), frames); } const p = q.split(',').map(Number); cam.x = p[0]; cam.y = p[1]; cam.z = p[2]; e.camera.rotation.set((p[4] || 0) * Math.PI / 180, -(p[3] || 0) * Math.PI / 180, 0); e.camera.fov = p[5] || 60; e.time = p[6] || 10; agl = p[7] ?? -1; e.camera.updateMatrixWorld(true);
    e.terrain.instant = e.city.instant = true; const need = agl >= 0 ? cam.x : cam.x; void need; const t0 = performance.now(); for (let k = 0; k < 4000; k++) { e.terrain.update(9, e.camera, 0); ground(); e.city.update(9, e.camera, 0); if (e.terrain.ready === 0 && e.terrain.loaded && k > 2 && (e.city.pending === 0 || performance.now() - t0 > 25000)) break; await new Promise((r) => setTimeout(r, 15)); } for (let k = 0; k < 500; k++) { (e.props as any).at.x = 1e9; e.props.update(9); (e.trees as any).tick = 0; e.trees.dirty = true; e.trees.update(9); if (!e.props.busy && !e.trees.busy && k > 3) break; await new Promise((r) => setTimeout(r, 15)); } const t1 = performance.now(); e.terrain.instant = e.city.instant = false; e.clouds.fresh = true;
    for (let k = 0; k < frames; k++) { ground(); e.render(k < 3 ? 1.5 : .05); await new Promise((r) => setTimeout(r, 0)); } return [Math.round(t1 - t0), Math.round(performance.now() - t1)]; };
  /** test camera on the nearest street: x, z, metres to the side, turn, highest class number */
  w.__road = async (x: number, z: number, side = 3, turn = 0, cls = 6, minC = 0, h = 1.7) => { await view(`${x},300,${z},0,-20,60,${e.time}`, 0); let b = 1e9, v = ''; e.city.near(x, z, 500, (q: any, s: number, d: number) => { if (q.c > cls || q.c < minC || q.f || d > b || q.L < 40) return; b = d; const dx = q.x[s + 1] - q.x[s], dz = q.z[s + 1] - q.z[s], L = Math.hypot(dx, dz); const X = q.ch.x0 + q.x[s] - dz / L * side, Z = q.ch.z0 + q.z[s] + dx / L * side; v = [X.toFixed(1), 0, Z.toFixed(1), (Math.atan2(dx, -dz) * 57.2958 + turn).toFixed(1)].join(',') + `,H`; }); w.__rv = [v, h]; return v; };
  /** test line-up of vehicles on open ground */
  w.__park = async (x: number, z: number, names: string, yaw = 0, gap = 3.2, dx = 1, dz = 0) => { let i = 0; for (const n of names.split(' ')) { const [m, c, f] = n.split(':'); const v = await V.spawn(m); const X = x + dx * gap * i, Z = z + dz * gap * i; v.x = X; v.z = Z; v.y = e.terrain.height(X, Z); v.q.setFromAxisAngle(new THREE.Vector3(0, 1, 0), -yaw * Math.PI / 180); if (c) v.col[0] = parseInt(c, 16); v.finish = f ? +f : 1; i++; } };
  w.__view = view; await view(Q.get('p') || '-1500,300,1500,20,-8,60,10'); mark('view'); w.__ready = 1; if (Q.get('manual')) return;
  const loop = () => { const n = performance.now(); const dt = Math.min(.1, (n - last) / 1000); last = n; ground(); if (G.cur) G.frame(dt); else e.render(dt); w.__f = e.frame; requestAnimationFrame(loop); }; loop();
})().catch((x) => { console.error('BOOT', x?.stack || x); bootFail(/webgl/i.test(String(x)) ? '이 브라우저에서는 WebGL 2를 쓸 수 없어요' : '불러오지 못했어요. 새로 고침해 주세요'); });
