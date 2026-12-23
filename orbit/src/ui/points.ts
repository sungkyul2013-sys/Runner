import * as THREE from 'three';
import type { Game } from '../game/game';
import type { Free } from '../game/free';
import { cam } from '../core/shared';
import type { Mark } from './flight';
import { h } from './dom';
/** Names that stand over places in the picture, for everything that does not fly; and the running score of free driving and flying. */
const Q = new THREE.Quaternion(), V = new THREE.Vector3();
const far = (d: number) => (d >= 995 ? (d / 1000).toFixed(1) + ' km' : Math.round(d / 10) * 10 + ' m');
export class Points {
  el = h('div.pts'); private L = [0, 1, 2].map(() => { const t = h('span'), d = h('b'), e = h('div.wp', { hidden: true }, h('div', null, t, d)); this.el.append(e); return { e, t, d, T: '', D: '' }; });
  constructor(private G: Game) {}
  update(M: (Mark | null)[], port: boolean, k: number) {
    const G = this.G, C = G.e.camera, b = G.cur?.b, W = innerWidth, H = innerHeight; Q.copy(C.quaternion).invert(); const f = 1 / Math.tan(C.fov * Math.PI / 360), as = W / H; this.L.forEach((w, i) => {
      const m = M[i]; if (!m || !b) { if (!w.e.hidden) w.e.hidden = true; return; } V.set(m.x - cam.x, m.y - cam.y, m.z - cam.z).applyQuaternion(Q); const back = V.z > -.1; let x = back ? (V.x > 0 ? 1e5 : -1e5) : W / 2 * (1 + f / as * V.x / -V.z), y = back ? H * .34 : H / 2 * (1 - f * V.y / -V.z); const mx = (port ? 58 : 120) * k, y0 = (port ? 176 : 96) * k, y1 = H * (port ? .5 : .52), out = x < mx || x > W - mx; if (out && m.near === false) { w.e.hidden = true; return; } if (w.e.hidden) w.e.hidden = false; x = Math.max(mx, Math.min(W - mx, x)); y = Math.max(y0, Math.min(y1, y)); w.e.style.transform = `translate(${x.toFixed(1)}px,${y.toFixed(1)}px)`; w.e.style.opacity = out ? '.8' : '1'; w.e.style.setProperty('--c', m.c || 'var(--sky)');
      const t = (out && x < W / 2 ? '◀ ' : '') + m.n + (out && x >= W / 2 ? ' ▶' : ''), d = far(Math.hypot(m.x - b.px, m.z - b.pz)); if (w.T !== t) w.t.textContent = w.T = t; if (w.D !== d) w.d.textContent = w.D = d;
    });
  }
}
/** one line: what is being done, its points, the multiplier, and the time left to add something */
export class Chain {
  el = h('div.sk', { hidden: true }); private p = h('b'); private n = h('span'); private m = h('em'); private T = ''; private N = ''; private M = ''; private s = 0;
  constructor() { this.el.append(h('div', null, this.p, this.m), this.n, h('i')); }
  update(f: Free) {
    const on = f.live > 0 || f.pts > 0, b = f.bank; if (this.el.hidden !== !(on || b)) this.el.hidden = !(on || b); if (!on && !b) { this.s = 0; return; } const v = on ? f.pts + f.live : b!.p; this.s = on ? this.s + (v - this.s) * .3 : v; const t = b && !on && b.lost ? '놓쳤어요' : Math.round(on ? this.s : v).toLocaleString('en-US'), n = on ? [...f.names.filter((q) => q !== f.now).slice(-2), f.now].filter(Boolean).join(' · ') : b!.lost ? '' : `+${Math.round(b!.p / 18)} 마일`, m = on && f.mul > 1 ? '×' + f.mul.toFixed(1) : ''; if (t !== this.T) this.p.textContent = this.T = t; if (n !== this.N) this.n.textContent = this.N = n; if (m !== this.M) this.m.textContent = this.M = m; this.el.classList.toggle('got', !on && !b?.lost); this.el.classList.toggle('lost', !on && !!b?.lost); this.el.style.setProperty('--t', String(on ? Math.max(0, f.left) : 0));
  }
}
