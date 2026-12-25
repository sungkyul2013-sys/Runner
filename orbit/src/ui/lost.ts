import type { Ride } from '../game/drive';
import type { PlaneRide } from '../game/fly';
import { cam } from '../core/shared';
import type { App } from './app';
import { clear, h } from './dom';
/** The end of a flight, told like a film: the world runs on in slow motion while the camera walks around what is left, the picture loses its colour, two words cut across it, and the ways to go on wait below. */
export interface Loss { tag: string; /** one or two big words */ word: string[]; cause: string; gloss: string; facts: [string, string, string][]; /** what is broken, for the drawing */ hurt?: PlaneRide; ways: [string, string, () => void][] }
const B = '#F4F1EA', V = '#FF4B2B', A = '#FFB23D';
/** the machine from above, broken parts in the warm colours */
function plan(r: PlaneRide): string {
  const H = r.p.hurt, c = (x: number) => x > .45 ? V : x > .12 ? A : B, o = (x: number) => x > .95 ? '.28' : '1', q = (d: string, x: number) => `<path d="${d}" fill="${c(x)}" fill-opacity="${o(x)}"/>`, k = r.s.cls, gear = (x: number, y: number, v: number) => `<circle cx="${x}" cy="${y}" r="3" fill="none" stroke="${c(v)}" stroke-width="1.6"/>`;
  const body = Math.max(H.body, r.p.wreck ? .7 : 0), t = k === 'jet' ? q('M60 6l5 16 3 26v46l-4 8h-8l-4-8V48l3-26z', body) + q('M51 40L51 88 14 86 14 78z', H.wl) + q('M69 40L69 88 106 86 106 78z', H.wr) + q('M51 92L51 106 32 110 33 103zM69 92L69 106 88 110 87 103z', H.t) : k === 'prop' ? q('M60 12c5 0 7 5 7 13l-2 38-2 40h-6l-2-40-2-38c0-8 2-13 7-13z', body) + q('M53 34L53 50 6 48 6 38z', H.wl) + q('M67 34L67 50 114 48 114 38z', H.wr) + q('M57 94L57 104 40 104 41 97zM63 94L63 104 80 104 79 97z', H.t) : q('M60 4c5 0 7 7 7 16v66l-4 24h-6l-4-24V20c0-9 2-16 7-16z', body) + q('M53 42L53 62 6 84 6 78z', H.wl) + q('M67 42L67 62 114 84 114 78z', H.wr) + q('M56 98L56 107 37 114 38 109zM64 98L64 107 83 114 82 109z', H.t);
  return `<svg viewBox="0 0 120 120" aria-hidden="true">${t}${gear(60, 27, H.n)}${gear(48, 70, H.l)}${gear(72, 70, H.r)}</svg>`;
}
export class Lost {
  el: HTMLElement; on = false; private a = 0; private d = 0; private t = 0; private r: Ride | null = null; private was: [number, number] | null = null;
  constructor(private app: App) { this.el = h('div.lost.off', { role: 'dialog', 'aria-live': 'assertive' }); }
  open(r: Ride, l: Loss) {
    const X = this.app, G = X.G, e = G.e, port = X.root.classList.contains('port-t'); if (this.on) return; this.on = true; this.r = r; this.t = 0; G.input.mode = 'menu'; X.hud.show(false); G.paused = false; G.slow = .3; this.was = [e.grade.sat, e.grade.con]; const L = Math.max(r.dim[0], r.dim[2]); this.a = Math.atan2(cam.x - r.b.px, cam.z - r.b.pz); this.d = Math.min(L * 4 + 20, Math.max(L * 1.6, Math.hypot(cam.x - r.b.px, cam.y - r.b.py, cam.z - r.b.pz)));
    G.director = (dt) => { this.t += dt; this.a += dt * .13; this.d += (L * (port ? 1.9 : 1.5) + 7 - this.d) * (1 - Math.exp(-dt * .9)); const k = Math.min(1, this.t / 1.6); e.grade.sat = this.was![0] * (1 - .62 * k); e.grade.con = this.was![1] * (1 + .06 * k); G.rig.orbit(r.b.px, Math.max(r.b.py, G.ground(r.b.px, r.b.pz, r.b.py + 2)) + r.dim[1] * .1, r.b.pz, this.a, .27, this.d, 44, dt * .55, port ? 0 : -.18, port ? .3 : .04); const g = G.ground(cam.x, cam.z, cam.y + 2) + 1.1, w = G.W.sea(cam.x, cam.z) + 1.1; if (cam.y < Math.max(g, w)) cam.y = Math.max(g, w); };
    const go = (b: HTMLElement, f: () => void) => { if (!this.on || this.el.classList.contains('gone')) return; b.classList.add('hit'); this.el.classList.add('gone'); X.snd('go'); setTimeout(() => { this.close(); f(); }, 260); };
    clear(this.el).append(h('i.lb1'), h('i.lb2'), h('i.lfl'), h('div.lin', null, h('div.ltg', null, h('u'), l.tag), h('div.lwd', { style: `--n:${Math.max(...l.word.map((w) => w.length))}` }, l.word.map((w) => h('b.wd', null, h('span', null, w)))), h('div.lca', null, h('b', null, l.cause), h('small', null, l.gloss)), h('div.lfa', null, l.hurt && h('i.lpl', { svg: plan(l.hurt) }), h('div', null, l.facts.map(([n, v, u]) => h('p', null, h('small', null, n), h('b', null, v, h('small', null, u)))))), h('div.lwy', null, l.ways.map(([w, n, f], i) => h('button.btn' + (i ? '.gh' : '.or'), { onclick: (v: any) => go(v.currentTarget, f) }, w, h('small', null, n)))))); this.el.classList.remove('off', 'gone');
  }
  close() { if (!this.on) return; this.on = false; const G = this.app.G; G.director = null; G.slow = 1; if (this.was) { G.e.grade.sat = this.was[0]; G.e.grade.con = this.was[1]; } this.r = null; G.rig.cut(); this.el.classList.add('off'); }
}
