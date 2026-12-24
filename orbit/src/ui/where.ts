import { clear, h, icon } from './dom';
import { BASE } from '../world/loader';
import { REGIONS, STARTS, START, type Region, type Start } from '../game/starts';
import { MACH, isPlane } from '../game/machines';
import { PLANE } from '../game/planes';
import { D, S, keep } from '../game/store';
import { placeAt } from '../game/places';
import type { App, Dest } from './app';
const hm = (t: number) => { const m = Math.round(t * 60) % 1440; return `${String(Math.floor(m / 60)).padStart(2, '0')}:${String(m % 60).padStart(2, '0')}`; };
/** "Where to": leaning pictures of real places fill the screen, one tap and the machine is there */
export class Where {
  el: HTMLElement; private rail = h('div.whs'); private regs = h('div.cats', { role: 'tablist', 'aria-label': '지역' }); private sub = h('small'); private reg: Region = 'seoul'; private done: (() => void) | null = null; on = false;
  constructor(private app: App) { this.el = h('div.whr.off', { role: 'dialog', 'aria-label': '출발지' }, this.rail, h('header', null, h('div.gt', null, h('b', null, 'WHERE TO'), this.sub), this.regs, h('button.ib', { 'aria-label': '닫기', onclick: () => this.close() }, icon('close')))); }
  /** every place this machine can start from */
  private list(g?: Region) { const id = D.ride, air = isPlane(id), s = PLANE[id], need = !s ? 0 : s.cls === 'air' ? 1700 : s.cls === 'fast' ? 2300 : s.cls === 'jet' ? 1000 : 400; return STARTS.filter((q) => (q.k === 'air') === air && (!g || q.g === g) && !(q.end && (this.app.G.air.ends.find((e) => `${e.field}:${e.name}` === q.end)?.len || 0) < need)); }
  /** the place shown beside the start button */
  static last(): Start { const k = isPlane(D.ride) ? 'air' : 'road', s = START[D.from[k]]; return s && s.k === k ? s : STARTS.find((q) => q.k === k)!; }
  open(done?: () => void) { this.done = done || null; this.on = true; this.reg = Where.last().g; this.sub.textContent = `${MACH[D.ride].n}, 어디서 출발할까요`; this.draw(); this.el.classList.remove('off', 'gone'); this.app.G.blind = true; }
  close(back = true) { if (!this.on) return; this.on = false; this.el.classList.add('off'); if (back) { this.app.G.blind = false; this.app.snd('back'); this.done?.(); } }
  private draw() {
    const A = this.app, R = REGIONS.filter(([g]) => this.list(g).length), last = Where.last(); if (!R.some(([g]) => g === this.reg)) this.reg = R[0][0]; clear(this.regs).append(...R.map(([g, w, n]) => h('button', { role: 'tab', 'aria-selected': String(g === this.reg), 'data-r': g, onclick: () => { if (this.reg === g) return; this.reg = g; A.snd('tick'); this.draw(); } }, w, h('small', null, n)))); const L = this.list(this.reg);
    clear(this.rail).append(...L.map((s, i) => { const im = h('i'); im.style.backgroundImage = `url(${BASE}st_${s.id}.webp)`; const b = h('button.wh' + (s.id === last.id ? '.on' : ''), { 'data-id': s.id, onclick: () => this.go(s, b) }, im, h('span', null, h('b', null, s.n), h('small', null, s.s), h('u', null, s.end ? s.end.split(':')[1] : s.y && s.k === 'air' ? `${Math.round(s.y / 10) * 10} m` : '', h('em', null, hm(S.hour < 0 ? s.hour : S.hour))))); b.style.setProperty('--i', String(i)); return b; }));
    const p = !isPlane(D.ride) && D.at ? placeAt(D.at[0], D.at[1]) : null, x = h('div.whx', null, p && h('button', { onclick: (e: any) => this.leave(e.currentTarget, () => { const [x, z, yaw, y] = D.at!; void A.travel({ x, z, yaw, y, label: p.n }); }) }, icon('go'), h('b', null, '이어서'), h('small', null, p.n)), h('button', { onclick: () => { this.close(false); A.G.blind = false; A.open('map'); } }, icon('map'), h('b', null, '지도'), h('small', null, '원하는 곳 고르기'))); x.style.setProperty('--i', String(L.length)); this.rail.append(x);
  }
  /** the chosen picture flashes, the others leave, the curtain does the rest */
  private leave(b: HTMLElement, f: () => void) { if (!this.on || this.el.classList.contains('gone')) return; this.el.classList.add('gone'); b.classList.add('hit'); this.app.snd('go'); setTimeout(() => { this.app.G.blind = false; f(); setTimeout(() => this.close(false), 460); }, 240); }
  private go(s: Start, b: HTMLElement) { this.leave(b, () => { D.from[s.k] = s.id; keep(); void this.app.travel(this.dest(s)); }); }
  /** turns a start into a destination for the machine in hand */
  dest(s: Start, id = D.ride): Dest {
    const A = this.app, base: Partial<Dest> = { word: s.w, label: s.n, id }; if (S.hour < 0) base.hour = s.hour; if (s.end) { D.field = s.end; return { ...A.runway(id, s.end), ...base }; } if (s.spot) { const q = A.G.isl.spots.find((v) => v.id === s.spot)!; return { x: q.x, z: q.z, y: 7, yaw: q.yaw * Math.PI / 180, ...base }; }
    const yaw = s.yaw * Math.PI / 180; return s.k === 'air' ? { x: s.x, z: s.z, yaw, y: PLANE[id]?.cls === 'prop' ? Math.min(s.y!, 700) : s.y, v: 0, ...base } : { x: s.x, z: s.z, yaw, y: s.y, road: true, ...base };
  }
}
