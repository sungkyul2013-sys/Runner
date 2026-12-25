import { clear, h, icon, swipe } from './dom';
import { BASE } from '../world/loader';
import { REGIONS, STARTS, START, type Region, type Start } from '../game/starts';
import { CATS, MACH, MACHINES, isPlane } from '../game/machines';
import { PLANE } from '../game/planes';
import { D, S, keep } from '../game/store';
import { placeAt } from '../game/places';
import type { App, Dest } from './app';
const hm = (t: number) => { const m = Math.round(t * 60) % 1440; return `${String(Math.floor(m / 60)).padStart(2, '0')}:${String(m % 60).padStart(2, '0')}`; };
/** "Where to": leaning pictures of real places from edge to edge. One of them stands out; beside the start button waits the machine that will go there, and both can be changed here, sky or road alike. */
export class Where {
  el: HTMLElement; on = false; private rail = h('div.whs') as HTMLElement; private view = h('div.whv') as HTMLElement; private regs = h('div.cats.rg', { role: 'tablist', 'aria-label': '지역' }); private kinds = h('div.cats.kd', { role: 'tablist', 'aria-label': '하늘과 도로' }); private mach = h('button.whm', { 'aria-label': '탈것 바꾸기', onclick: () => this.shelf() }) as HTMLElement; private shelfE = h('div.whk.off') as HTMLElement; private reg: Region = 'seoul'; private sel = ''; private done: (() => void) | null = null; private goB: HTMLElement;
  constructor(private app: App) {
    this.goB = h('button.go.whg', { onclick: () => { const s = START[this.sel]; if (s) this.go(s); } }, h('i.s1'), h('i.s2'), h('i.pl'), h('i.hz'), h('b', null, 'START'), h('span.tri2')); this.view.append(this.rail);
    this.el = h('div.whr.off', { role: 'dialog', 'aria-label': '출발지' }, this.view, h('header', null, h('div.gt', null, h('b', null, 'WHERE TO'), h('small', null, '어디서 출발할까요')), this.kinds, h('button.ib', { 'aria-label': '닫기', onclick: () => this.close() }, icon('close')), this.regs), h('footer', null, this.mach, this.goB), this.shelfE);
    this.view.addEventListener('scroll', () => this.drift(), { passive: true }); this.view.addEventListener('wheel', (e: WheelEvent) => { if (this.port) return; this.view.scrollLeft += Math.abs(e.deltaY) > Math.abs(e.deltaX) ? e.deltaY : e.deltaX; }, { passive: true }); swipe(this.view, (d) => { if (this.port) this.turn(-d); }); addEventListener('resize', () => { if (this.on) requestAnimationFrame(() => this.drift()); });
  }
  private get port() { return this.app.root.classList.contains('port-t'); }
  /** every place this machine can start from */
  private list(g?: Region) { const id = D.ride, air = isPlane(id), s = PLANE[id], need = !s ? 0 : s.cls === 'air' ? 1700 : s.cls === 'fast' ? 2300 : s.cls === 'jet' ? 1000 : 400; return STARTS.filter((q) => (q.k === 'air') === air && (!g || q.g === g) && !(q.end && (this.app.G.air.ends.find((e) => `${e.field}:${e.name}` === q.end)?.len || 0) < need)); }
  /** the place shown beside the start button */
  static last(): Start { const k = isPlane(D.ride) ? 'air' : 'road', s = START[D.from[k]]; return s && s.k === k ? s : STARTS.find((q) => q.k === k)!; }
  open(done?: () => void) { this.done = done || null; this.on = true; const l = Where.last(); this.reg = l.g; this.sel = l.id; this.shelfE.classList.add('off'); this.draw(true); this.el.classList.remove('off', 'gone'); this.app.G.blind = true; }
  close(back = true) { if (!this.on) return; if (back && !this.shelfE.classList.contains('off')) { this.shelfE.classList.add('off'); this.app.snd('back'); return; } this.on = false; this.el.classList.add('off'); if (back) { this.app.G.blind = false; this.app.snd('back'); this.done?.(); } }
  /** the next region to one side */
  private turn(d: number) { const R = REGIONS.filter(([g]) => this.list(g).length).map(([g]) => g), t = R[R.indexOf(this.reg) + d]; if (t) { this.app.snd('tick'); this.region(t); } }
  private region(g: Region) { this.reg = g; const L = this.list(g); if (!L.some((s) => s.id === this.sel)) this.sel = L[0]?.id || ''; this.draw(true); }
  /** the pictures move a little against their frames while the row is pushed */
  private drift() { const p = this.port, v = this.view.getBoundingClientRect(), c = p ? v.top + v.height / 2 : v.left + v.width / 2; for (const e of Array.from(this.rail.children) as HTMLElement[]) { if (!e.classList.contains('wh')) continue; const q = e.getBoundingClientRect(), d = (p ? q.top + q.height / 2 : q.left + q.width / 2) - c; e.style.setProperty('--pa', (-d * .09).toFixed(1) + 'px'); } }
  private pick(s: Start, b: HTMLElement) { if (this.sel === s.id) { this.go(s); return; } this.sel = s.id; this.app.snd('tick'); for (const e of Array.from(this.rail.children) as HTMLElement[]) e.classList.toggle('on', e === b); setTimeout(() => { b.scrollIntoView({ block: 'nearest', inline: 'nearest', behavior: 'smooth' }); this.drift(); }, 180); }
  private draw(top = false) {
    const A = this.app, R = REGIONS.filter(([g]) => this.list(g).length), m = MACH[D.ride]; if (!R.some(([g]) => g === this.reg)) this.reg = R[0][0]; const L = this.list(this.reg); if (!L.some((s) => s.id === this.sel)) this.sel = L[0].id;
    clear(this.kinds).append(...CATS.map((c) => h('button', { role: 'tab', 'data-c': c.id, 'aria-selected': String(m.cat === c.id), onclick: () => { if (m.cat === c.id) return; A.snd('tick'); A.choose(D.last[c.id]); const l = Where.last(); this.reg = l.g; this.sel = l.id; this.shelfE.classList.add('off'); this.draw(true); } }, c.w, h('small', null, c.n)))); clear(this.regs).append(...R.map(([g, w, n]) => h('button', { role: 'tab', 'aria-selected': String(g === this.reg), 'data-r': g, onclick: () => { if (this.reg === g) return; A.snd('tick'); this.region(g); } }, w, h('small', null, n))));
    clear(this.rail).append(...L.map((s, i) => { const im = h('i'); im.style.backgroundImage = `url(${BASE}st_${s.pic || s.id}.webp)`; const b = h('button.wh' + (s.id === this.sel ? '.on' : ''), { 'data-id': s.id, onclick: () => this.pick(s, b) }, im, h('span', null, h('b', null, s.n), h('small', null, s.s), h('u', null, s.end ? s.end.split(':')[1] : s.y && s.k === 'air' ? `${Math.round(s.y / 10) * 10} m` : '', h('em', null, hm(S.hour < 0 ? s.hour : S.hour))))); b.style.setProperty('--i', String(i)); return b; }));
    const p = !isPlane(D.ride) && D.at ? placeAt(D.at[0], D.at[1]) : null, x = h('div.whx', null, p && h('button', { onclick: (e: any) => this.leave(e.currentTarget, () => { const [x, z, yaw, y] = D.at!; void A.travel({ x, z, yaw, y, label: p.n }); }) }, icon('go'), h('b', null, '이어서'), h('small', null, p.n)), h('button', { onclick: () => { this.close(false); A.G.blind = false; A.open('map'); } }, icon('map'), h('b', null, '지도'), h('small', null, '원하는 곳 고르기'))); x.style.setProperty('--i', String(L.length)); this.rail.append(x);
    clear(this.mach).append(h('img', { alt: '', src: `${BASE}th_${m.pack}.webp` }), h('div', null, h('small', null, m.cls), h('b', null, m.w)), h('span', null, '바꾸기')); if (top) this.view.scrollTop = this.view.scrollLeft = 0; this.rail.style.setProperty('--c', String(L.length)); requestAnimationFrame(() => this.drift());
  }
  /** every machine of this kind on a shelf over the pictures */
  private shelf() {
    const A = this.app, S0 = this.shelfE; if (!S0.classList.contains('off')) { S0.classList.add('off'); A.snd('back'); return; } A.snd('tick'); const cat = MACH[D.ride].cat, rail = h('div.swr', null, MACHINES.filter((m) => m.cat === cat).map((m) => h('button.sc' + (m.id === D.ride ? '.on' : ''), { 'data-id': m.id, onclick: () => { if (m.id === D.ride) { S0.classList.add('off'); return; } A.snd('go'); A.choose(m.id); S0.classList.add('off'); this.draw(); } }, h('img', { alt: '', decoding: 'async', src: `${BASE}th_${m.pack}.webp` }), h('b', null, m.w), h('small', null, m.cls)))) as HTMLElement;
    rail.addEventListener('wheel', (e: WheelEvent) => { rail.scrollLeft += e.deltaY + e.deltaX; }, { passive: true }); clear(S0).append(h('div.gt', null, h('b', null, cat === 'air' ? 'AIRCRAFT' : 'CARS'), h('small', null, '무엇을 타고 갈까요')), rail); S0.classList.remove('off'); const e = rail.querySelector('.on') as HTMLElement | null; if (e) requestAnimationFrame(() => { rail.scrollLeft = e.offsetLeft - (rail.clientWidth - e.offsetWidth) / 2; });
  }
  /** the chosen picture flashes, the others leave, the curtain does the rest */
  private leave(b: HTMLElement, f: () => void) { if (!this.on || this.el.classList.contains('gone')) return; this.el.classList.add('gone'); b.classList.add('hit'); this.app.snd('go'); setTimeout(() => { this.app.G.blind = false; f(); setTimeout(() => this.close(false), 460); }, 240); }
  private go(s: Start) { const b = this.rail.querySelector(`[data-id=${s.id}]`) as HTMLElement || this.goB; this.goB.classList.add('hit'); setTimeout(() => this.goB.classList.remove('hit'), 700); this.leave(b, () => { D.from[s.k] = s.id; keep(); void this.app.travel(this.dest(s)); }); }
  /** turns a start into a destination for the machine in hand */
  dest(s: Start, id = D.ride): Dest {
    const A = this.app, base: Partial<Dest> = { word: s.w, label: s.n, id }; if (S.hour < 0) base.hour = s.hour; if (s.end) { D.field = s.end; return { ...A.runway(id, s.end), ...base }; } if (s.spot) { const q = A.G.isl.spots.find((v) => v.id === s.spot)!; return { x: q.x, z: q.z, y: 7, yaw: q.yaw * Math.PI / 180, ...base }; }
    const yaw = s.yaw * Math.PI / 180; return s.k === 'air' ? { x: s.x, z: s.z, yaw, y: PLANE[id]?.cls === 'prop' ? Math.min(s.y!, 700) : s.y, v: 0, ...base } : { x: s.x, z: s.z, yaw, y: s.y, road: true, ...base };
  }
}
