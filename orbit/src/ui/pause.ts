import { placeAt } from '../game/places';
import { MACH } from '../game/machines';
import { BASE } from '../world/loader';
import type { App, Tab } from './app';
import { TABS } from './app';
import { art } from './activities';
import { clear, h, icon } from './dom';
/** What the player finds after having been away: the world stands still in full view, RESUME and EXIT, and the four pages as leaning pictures on one shelf. */
export class Pause {
  el: HTMLElement; on = false; private top = h('div.pt'); private shelf = h('div.pcs');
  constructor(private app: App) {
    this.el = h('div.pau.off', { role: 'dialog', 'aria-label': '잠시 멈춤' }, this.top, h('div.pb', null, h('div.pr', null, h('button.go.pg', { onclick: (e: any) => this.hit(e.currentTarget, 260, () => this.close()) }, h('i.s1'), h('i.s2'), h('i.pl'), h('i.hz'), h('span.tri2'), h('b', null, 'RESUME')), h('button.btn.gh.ex', { onclick: (e: any) => this.hit(e.currentTarget, 200, () => { this.close(false); void app.toTitle(); }) }, h('b', null, 'EXIT'), h('small', null, '첫 화면'))), this.shelf));
  }
  private hit(b: HTMLElement, ms: number, f: () => void) { if (!this.on || b.classList.contains('hit')) return; b.classList.add('hit'); this.app.snd('go'); setTimeout(() => { b.classList.remove('hit'); if (this.on) f(); }, ms); }
  open() {
    const A = this.app, G = A.G, c = G.cur; if (this.on || A.state !== 'play' || !c) return; this.on = true; G.paused = true; G.input.mode = 'menu'; A.hud.show(false); const t = G.e.time, m = MACH[c.id], n = placeAt(c.b.px, c.b.pz)?.n || '';
    clear(this.top).append(h('small', null, n, n && h('i'), `${Math.floor(t)}:${String(Math.floor(t % 1 * 60)).padStart(2, '0')}`, h('i'), m.n), h('b.wd', null, 'PAUSED')); clear(this.shelf);
    for (const k of Object.keys(TABS) as Tab[]) { const p = h('i.pp') as HTMLElement; if (k === 'garage') p.append(h('img', { alt: '', src: `${BASE}th_${m.pack}.webp` }) as Node); else { const v = document.createElement('canvas'); v.width = 330; v.height = 186; const g = v.getContext('2d')!; if (k === 'map') { const q = A.hud.mini.c, s = Math.min(q.width, q.height); if (s > 4) g.drawImage(q, s * .1, s * .28, s * .8, s * .45, 0, 0, 330, 186); } else if (k === 'acts') { g.scale(330 / 232, 330 / 232); art(g, c.kind === 'plane' ? 'landing' : 'drift', 232, 131, A); } else { g.lineWidth = 6; for (let i = 0; i < 3; i++) { const y = 46 + i * 47, x = [212, 118, 248][i]; g.strokeStyle = 'rgba(244,241,234,.34)'; g.beginPath(); g.moveTo(46, y); g.lineTo(286, y); g.stroke(); g.strokeStyle = '#FF4B2B'; g.beginPath(); g.moveTo(46, y); g.lineTo(x, y); g.stroke(); g.fillStyle = '#F4F1EA'; g.beginPath(); g.moveTo(x - 6, y - 19); g.lineTo(x + 14, y - 19); g.lineTo(x + 6, y + 19); g.lineTo(x - 14, y + 19); g.fill(); } } p.append(v); }
      this.shelf.append(h('button.pcd', { 'data-t': k, onclick: (e: any) => this.hit(e.currentTarget, 170, () => { this.close(false); A.open(k); }) }, p, h('b', null, TABS[k][0]), h('small', null, TABS[k][1]), icon('right')) as Node); }
    this.el.classList.remove('off'); A.snd('tick');
  }
  close(back = true) { if (!this.on) return; this.on = false; this.el.classList.add('off'); if (back) void this.app.resume(); }
}
