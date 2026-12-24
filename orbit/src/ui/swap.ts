import { BASE } from '../world/loader';
import { CATS, MACH, MACHINES, isPlane, type Cat } from '../game/machines';
import { PLANE } from '../game/planes';
import { Roads } from '../game/roads';
import { D } from '../game/store';
import type { PlaneRide } from '../game/fly';
import type { App, Dest } from './app';
import { clear, h, icon } from './dom';
/** Change machines without leaving the place: every craft and car as a picture on one shelf, and one or two ways to go on in it. */
const FIELD: Record<string, string> = { haneda: '하네다', gimpo: '김포', seoulab: '서울공항', oshima: '오시마' };
const km = (d: number) => (d >= 950 ? (d / 1000).toFixed(1) + ' km' : Math.max(10, Math.round(d / 10) * 10) + ' m');
export class Swap {
  el: HTMLElement; on = false; private cats = h('div.cats', { role: 'tablist', 'aria-label': '탈것 종류' }); private rail = h('div.swr'); private foot = h('div.swf'); private cat: Cat = 'air'; private id = ''; private road: { x: number; z: number; yaw: number; d: number } | null = null;
  constructor(private app: App) { this.el = h('div.swp.off', { role: 'dialog', 'aria-label': '탈것 바꾸기', onclick: (e: any) => { if (e.target === this.el) this.close(); } }, h('div.swb', null, h('header', null, h('div.gt', null, h('b', null, 'SWITCH'), h('small', null, '무엇으로 갈아탈까요')), this.cats, h('button.ib', { 'aria-label': '닫기', onclick: () => this.close() }, icon('close'))), this.rail, this.foot)); }
  open() {
    const A = this.app, c = A.G.cur; if (this.on || !c || A.state !== 'play') return; this.on = true; this.id = c.id; this.cat = MACH[c.id].cat; A.G.paused = true; A.G.input.mode = 'menu'; A.hud.show(false); this.road = null; this.draw(true); this.el.classList.remove('off'); A.snd('tick');
    void Roads.get().then((r) => { this.road = r.lane(c.b.px, c.b.pz, c.b.yaw); if (this.on) this.ways(); }).catch(() => {});
  }
  close(back = true) { if (!this.on) return; this.on = false; this.el.classList.add('off'); if (back) { this.app.snd('back'); this.app.resume(); } }
  private draw(scroll = false) {
    const A = this.app; clear(this.cats).append(...CATS.map((c) => h('button', { role: 'tab', 'data-c': c.id, 'aria-selected': String(c.id === this.cat), onclick: () => { if (this.cat === c.id) return; this.cat = c.id; this.id = D.last[c.id]; A.snd('tick'); this.draw(true); } }, c.w, h('small', null, c.n))));
    clear(this.rail).append(...MACHINES.filter((m) => m.cat === this.cat).map((m) => { const im = h('img', { alt: '', loading: 'lazy', decoding: 'async', src: `${BASE}th_${m.pack}.webp` }); return h('button.sc' + (m.id === this.id ? '.on' : ''), { 'data-id': m.id, onclick: () => { if (this.id === m.id) return; this.id = m.id; A.snd('tick'); for (const b of Array.from(this.rail.children) as HTMLElement[]) b.classList.toggle('on', b.dataset.id === m.id); this.ways(); } }, im, h('b', null, m.w), h('small', null, m.cls)); })); if (scroll) { const e = this.rail.querySelector('.on') as HTMLElement | null; if (e) requestAnimationFrame(() => { this.rail.scrollLeft = e.offsetLeft - (this.rail.clientWidth - e.offsetWidth) / 2; }); } this.ways();
  }
  /** how to go on with the chosen one */
  private ways() {
    const A = this.app, G = A.G, c = G.cur!, b = c.b, m = MACH[this.id], p = isPlane(this.id), go = (e: any, f: () => void) => { e.currentTarget.classList.add('hit'); A.snd('go'); setTimeout(() => { this.close(false); f(); }, 200); }, btn = (cls: string, ic: string, t: string, s: string, f: () => void) => h('button.btn' + cls, { onclick: (e: any) => go(e, f) }, icon(ic), t, s && h('small', null, s)); const B: (HTMLElement | null)[] = [], base = { id: this.id, label: m.n, word: m.w }, same = this.id === c.id;
    const up = c.kind === 'plane' ? (c as PlaneRide) : null, fly = !!up && !up.p.wow && up.p.agl > 6, lost = !!up && (up.p.wreck || up.p.float > .02); if (p) { const s = PLANE[this.id], need = s.cls === 'air' ? 1700 : s.cls === 'fast' ? 2300 : s.cls === 'jet' ? 1000 : 400, prop = s.cls === 'prop'; let e = null as any, d = 1e9; for (const q of G.air.ends) { const l = Math.hypot(q.x - b.px, q.z - b.pz); if (q.len >= need && l < d) { d = l; e = q; } }
      if (!same && !lost && (fly || A.spot(this.id))) B.push(btn('.or', 'plane', fly ? '이대로 이어서 비행' : '바로 여기서', '', () => void A.here(this.id))); if (!fly || same) B.push(btn(B.length ? '.gh' : '.or', 'plane', '여기 하늘에서', '', () => void A.travel({ ...base, x: b.px, z: b.pz, yaw: b.yaw, y: 0, agl: Math.max(prop ? 380 : 800, up ? Math.min(up.p.agl, 9000) : 0), v: 0 }))); if (e) B.push(btn('.gh', 'go', `${FIELD[e.field] || e.field} ${e.name}`, km(d), () => { const r = A.runway(this.id, `${e.field}:${e.name}`); D.field = `${e.field}:${e.name}`; void A.travel({ ...r, word: m.w }); })); }
    else { const r = this.road, here = !fly && !lost && (up || !same); if (here) B.push(btn('.or', 'car', up ? '비행기 옆에서' : '바로 여기서', '', () => void A.here(this.id))); if (r && !(here && r.d < 40)) B.push(btn(here ? '.gh' : '.or', here ? 'go' : 'car', '가까운 길에서', km(r.d), () => { const d: Dest = { ...base, x: r.x, z: r.z, yaw: r.yaw }; void A.travel(d); })); if (!B.length) B.push(h('p', null, same ? '지금 타고 있는 차예요' : '가까운 길을 찾는 중이에요')); }
    clear(this.foot).append(h('div', null, h('b', null, m.n), h('small', null, m.fig.map(([n, v, u]) => `${n} ${v}${u ? ' ' + u : ''}`).join('  ·  '))), h('div.swg', null, B));
  }
}
