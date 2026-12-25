import css from './ui.css';
import f500 from './font/pre500.woff2';
import f700 from './font/pre700.woff2';
import f900 from './font/pre900.woff2';
import s600 from './font/sai600.woff2';
import s800 from './font/sai800.woff2';
import type { Game } from '../game/game';
import { CarRide, type Ride } from '../game/drive';
import { PlaneRide, pstock, tuned } from '../game/fly';
import { Pilot, type Score } from '../game/pilot';
import { Acts, type Result } from '../game/acts';
import { landRows } from '../game/flights';
import { Gates, type Gate } from '../game/gates';
import type { End } from '../world/airfield';
import { CAR } from '../game/cars';
import { PLANE } from '../game/planes';
import { room, wings } from '../game/clash';
import { Roads } from '../game/roads';
import { clamp } from '../game/body';
import { CATS, MACH, MACHINES, isPlane, type Cat } from '../game/machines';
import { VIEWS, viewName, type View } from '../game/rig';
import { D, S, keep, touchy, type Dials } from '../game/store';
import { placeAt } from '../game/places';
import { cam } from '../core/shared';
import { laneAt } from '../world/lane';
import type { Act } from '../game/input';
import { clear, h, icon, swipe } from './dom';
import { Hud, type Shape } from './hud';
import { OPTS, type OptAct, chooser, optOf } from './opt';
import { DIAL_N, ROADS, designer } from './design';
import { Show, type Stand } from './show';
import { Where } from './where';
import { Swap } from './swap';
import { Trail } from '../game/trail';
import { Free, TRAPS, level, need, nextAct, rank } from '../game/free';
import type { Act as Deed } from '../game/acts';
import { Garage } from './garage';
import { ActPane } from './activities';
import { SetPane, applySet } from './settings';
import { Pause } from './pause';
import { Lost } from './lost';
import { MapPane } from './worldmap';
import { bone } from './ink';
/** The whole interface: loading, the title over the sky deck, play with its instruments, and one hub with four words that pauses the world. */
export type Tab = 'map' | 'garage' | 'acts' | 'set';
export interface Pane { el: HTMLElement; /** one step back inside the page; true when there was one */ back?(): boolean; /** 3D stays visible behind it */ clear?: boolean; open(): void; close(): void; update?(dt: number): void; layout?(): void }
/** a place to begin: on the ground, or in the air when a speed is given */
export interface Dest { x: number; z: number; /** radians, clockwise from north */ yaw: number; y?: number; v?: number; /** height above whatever is there, for places that are still far away */ agl?: number; /** time of day it must be */ hour?: number; /** a car belongs into the nearest lane there */ road?: boolean; word?: string; label?: string; id?: string }
export const TABS: Record<Tab, [string, string]> = { map: ['MAP', '지도'], garage: ['HANGAR', '격납고'], acts: ['EVENTS', '활동'], set: ['SETUP', '설정'] };
export const FIELD: Record<string, string> = { haneda: '하네다', gimpo: '김포', seoulab: '서울공항', oshima: '오시마' };
const root: HTMLElement = h('div', { id: 'ui' }), boot = h('div.boot'), bar = h('i'), bt = h('span', null, '준비하는 중'), bp = h('b', null, '0%');
const svg = (t: string) => h('span', { svg: t }).firstChild as Element;
const logo = () => h('div.logo', null, h('span', null, 'ZERO TO'), 'ORBIT', svg('<svg class="arc" viewBox="0 0 310 162" aria-hidden="true"><path d="M2 160C70 152 190 118 290 14"/><circle cx="290" cy="14" r="6"/></svg>'));
/** first thing on the page: the loading screen, before the engine exists */
export function mountBoot() {
  const st = document.createElement('style'); st.textContent = css.replace(/FONT_(\w+)/g, (_, k) => ({ pre500: f500, pre700: f700, pre900: f900, sai600: s600, sai800: s800 } as any)[k]); document.head.append(st); boot.append(h('div.bw', null, logo(), h('div.bar', null, bar), h('div.bt', null, bt, bp))); root.append(boot); document.body.append(root); scale();
}
let shown = 0, K = 1, touchSeen = false;
export function progress(p: number, text?: string) { shown = Math.max(shown, p); bar.style.width = shown * 100 + '%'; bp.textContent = Math.round(shown * 100) + '%'; if (text) bt.textContent = text; }
export function bootFail(m: string) { bt.textContent = m; bar.style.background = '#fff'; }
/** the loading screen again, over everything, while the page starts over */
export function curtain(m: string) { shown = 0; bar.style.width = '0'; bp.textContent = ''; bt.textContent = m; boot.classList.remove('gone'); root.append(boot); }
/** one scale for the whole interface, from the short side of the screen */
function scale(): Shape {
  const w = innerWidth, hh = innerHeight, t = touchy() || touchSeen, port = w < hh; let k = t ? (port ? Math.min(w / 390, hh / 760) : Math.min(hh / 390, w / 800)) : Math.min(hh / 800, w / 1080); k = t ? Math.max(.82, Math.min(k, 1.5)) : Math.max(.78, Math.min(k, 1.7)); K = +k.toFixed(3); root.style.setProperty('--k', String(K)); const pt = port && (w < 760 || t); root.classList.toggle('port-t', pt); root.classList.toggle('touch', t); return t ? (port ? 'port' : 'land') : 'wide';
}
const until = (f: () => boolean, ms: number) => new Promise<boolean>((ok) => { const t0 = performance.now(); const go = () => { if (f()) ok(true); else if (performance.now() - t0 > ms) ok(false); else setTimeout(go, 30); }; go(); });
const wait = (ms: number) => new Promise<void>((r) => setTimeout(r, ms));
const HOURS: [number, string][] = [[-1, '추천'], [5.5, '새벽'], [9, '아침'], [12.5, '한낮'], [15.6, '오후'], [18.2, '노을'], [22, '밤']];
export class App {
  root = root; hud: Hud; show: Show; acts: Acts; gates: Gates; state: 'title' | 'play' | 'hub' | 'move' = 'title'; panes: Record<Tab, Pane>; tab: Tab = 'map'; from: 'title' | 'play' = 'title'; shape: Shape = 'wide'; gar: Garage; map: MapPane; where: Where; swapper: Swap; pauser: Pause; lost: Lost; private sets: SetPane; free: Free; trail: Trail; snd: (n: string) => void = () => {}; /** air rushing past, and the car setting down */ rush: (d: number) => void = () => {}; thud: () => void = () => {}; /** loads the page again and comes back here */ restart: () => void = () => location.reload(); onVol: (() => void) | null = null; /** where the present trip began */ last: Dest | null = null;
  private title: HTMLElement; private hub: HTMLElement; private main: HTMLElement; private tabs: HTMLElement; private wp = h('div.wipe'); private ww = h('b'); private wl = h('span'); private cats!: HTMLElement; private scn!: HTMLButtonElement; private mw = h('div.mw'); private tk = h('div.tk'); private note = h('small'); private quick = h('div.quick'); private byeT = 0; private first: Dest | null = null; private lift0 = 0; private safe: number[][] = []; private sT = 0; private oT = 0; private res: HTMLElement | null = null; private bare = false; private titleTime = true; sb!: HTMLElement;
  constructor(public G: Game) {
    this.show = new Show(G); root.prepend(this.show.veil); this.show.onRush = (d) => this.rush(d); this.show.onLand = () => this.thud(); this.gates = new Gates(G.e); G.e.onUpdate.push((dt) => this.gates.update(dt)); this.acts = new Acts(G); this.acts.say = (t, w) => this.hud.say(t, w); this.acts.onDone = (r, a) => this.result(r, a); this.acts.snd = (n) => this.snd(n); this.trail = new Trail(G.e, (x, z, y) => G.ground(x, z, y)); this.free = new Free(G, () => !!this.acts.cur || this.state !== 'play'); this.free.say = (t, w) => this.hud.say(t, w, 3200); this.free.snd = (n) => this.snd(n); this.hud = new Hud(G, (t, near) => { this.map.near = !!near; this.open((t as Tab) || 'set'); this.map.near = false; }); this.hud.free = this.free; this.hud.touch.onOpt = (a, d) => this.opt(a, d); this.hud.endTask = () => this.acts.stop(); this.gar = new Garage(this); this.map = new MapPane(this); this.where = new Where(this); this.swapper = new Swap(this); this.pauser = new Pause(this); this.lost = new Lost(this); this.sets = new SetPane(this); this.panes = { map: this.map, garage: this.gar, acts: new ActPane(this), set: this.sets }; this.hud.helpers = SetPane.helpers(this).slice(0, 4);
    this.title = this.mkTitle(); this.tabs = h('div.tabs', { role: 'tablist' }, (Object.keys(TABS) as Tab[]).map((t) => h('button', { role: 'tab', id: 'tab-' + t, 'aria-selected': 'false', onclick: () => { this.snd('tick'); this.open(t); } }, h('b', null, TABS[t][0]), h('small', null, TABS[t][1])))); this.main = h('main', null, Object.values(this.panes).map((p) => p.el)); this.hub = h('div.hub.off', { role: 'dialog', 'aria-label': '메뉴' }, h('div.hbg'), h('header', null, this.tabs, h('button.btn.or.rs', { onclick: () => this.leave() }, h('span.tri'), 'RESUME'), h('button.ib', { 'aria-label': '닫기', onclick: () => this.leave() }, icon('close'))), this.main); for (const p of Object.values(this.panes)) p.el.hidden = true;
    this.wp.append(h('i'), h('i'), h('i'), h('div', null, this.ww, this.wl, h('u'))); root.append(this.hud.el, this.title, this.where.el, this.swapper.el, this.pauser.el, this.lost.el, this.hub, this.hud.out, this.wp); G.onFrame.push((dt) => this.update(dt)); this.relayout(); addEventListener('resize', () => this.relayout()); addEventListener('orientationchange', () => setTimeout(() => this.relayout(), 120)); this.gestures(G.e.canvas); applySet(this); document.addEventListener('visibilitychange', () => { if (document.hidden && this.state === 'play' && !this.res && !this.lost.on && !this.swapper.on) this.pauser.open(); }); swipe(this.tabs, (d) => this.turn(-d as 1 | -1)); swipe(this.panes.acts.el, (d) => this.turn(-d as 1 | -1));
  }
  get k() { return K; }
  /** where the player is, so that a newer version of the page can put them straight back */
  snap(): { d?: Dest & { id: string } } { const c = this.G.cur; if (!c || this.acts.cur || !(this.state === 'play' || (this.state === 'hub' && this.from === 'play'))) return {}; const b = c.b, up = c.kind === 'plane' && !(c as PlaneRide).p.wow; return { d: { id: c.id, x: b.px, z: b.pz, y: b.py, yaw: b.yaw, hour: this.G.e.time, ...(up ? { v: b.speed } : {}) } }; }
  relayout() { this.shape = scale(); this.lift0 = this.shape === 'land' ? .1 : this.shape === 'port' ? .08 : 0; if (this.state !== 'hub') this.G.rig.lift = this.lift0; this.G.e.resize(); this.hud.layout(this.shape, K); for (const p of Object.values(this.panes)) p.layout?.(); this.frameShow(); }
  /** shifts the machine on the deck out from under the words */
  frameShow() { const s = this.show, p = root.classList.contains('port-t'); if (this.state === 'title') { s.ox = p ? 0 : innerWidth > innerHeight * 2 ? .15 : .16; s.oy = p ? .2 : this.shape === 'land' ? .1 : .02; } else if (this.state === 'hub' && this.tab === 'garage') { s.ox = p ? 0 : -this.gar.wide(); s.oy = p ? .5 : -.04; } else if (this.state === 'hub' && this.tab === 'set') { s.ox = 0; s.oy = p ? .76 : .72; this.G.peek = 60; } }
  // ---------------------------------------------------------------- touch on the picture turns the camera, two fingers zoom
  private gestures(el: HTMLElement) {
    const P = new Map<number, [number, number]>(); let d0 = 0; el.addEventListener('pointerdown', (e) => { if (e.pointerType !== 'mouse' && !touchSeen) { touchSeen = true; this.relayout(); } if (e.pointerType === 'mouse') return; P.set(e.pointerId, [e.clientX, e.clientY]); d0 = 0; }); addEventListener('pointermove', (e) => { const p = P.get(e.pointerId); if (!p) return; const k = 1000 / Math.max(500, Math.min(innerWidth, innerHeight * 1.8)); if (P.size === 1 && this.state === 'play') this.G.input.drag((e.clientX - p[0]) * k, (e.clientY - p[1]) * k); p[0] = e.clientX; p[1] = e.clientY; if (P.size === 2) { const [a, b] = [...P.values()], d = Math.hypot(a[0] - b[0], a[1] - b[1]); if (d0) this.G.input.look.zoom += (d0 - d) * .004; d0 = d; if (this.show.on) this.show.zoom = Math.max(.62, Math.min(1.7, this.show.zoom * (1 + this.G.input.look.zoom))); } }); const up = (e: PointerEvent) => { P.delete(e.pointerId); d0 = 0; }; addEventListener('pointerup', up); addEventListener('pointercancel', up);
  }
  // ---------------------------------------------------------------- title
  private mkTitle() {
    const act = (b: HTMLElement, ms: number, snd: string, f: () => void) => { if (this.state !== 'title') return; b.classList.add('hit'); this.snd(snd); setTimeout(() => { b.classList.remove('hit'); if (this.state === 'title') f(); }, ms); };
    this.cats = h('div.cats', { role: 'tablist', 'aria-label': '탈것 종류' }, CATS.map((c) => h('button', { role: 'tab', 'data-c': c.id, onclick: () => { if (MACH[D.ride].cat !== c.id) { this.snd('tick'); this.choose(D.last[c.id], c.id === 'road' ? 1 : -1); } } }, c.w, h('small', null, c.n)))); this.scn = h('button.scn', { 'aria-label': '도로 배경 바꾸기', onclick: () => { if (this.state === 'title') this.nextRoad(); } });
    let z = ''; for (let j = 0; j < 8; j++) z += `<path d="M-40 ${22 + j * 15}${'l40 -30l40 30'.repeat(9)}"/>`; const go = h('button.go', { onclick: (e: any) => act(e.currentTarget, 330, 'go', () => this.play()) }, h('span.zg', { svg: `<svg viewBox="0 0 640 132" preserveAspectRatio="none">${z}</svg>` }), h('i.s1'), h('i.s2'), h('i.pl'), h('i.hz'), svg('<svg class="cv" viewBox="0 0 74 30" aria-hidden="true"><path d="M3 3l14 12L3 27"/><path d="M27 3l14 12-14 12"/><path d="M51 3l14 12-14 12"/></svg>'), svg('<svg class="tri" viewBox="0 0 17 19" aria-hidden="true"><path d="M0 0l17 9.5L0 19z"/></svg>'), h('b', null, 'PLAY'), this.note);
    const words = h('div.words', null, (['map', 'garage', 'acts'] as Tab[]).map((t) => h('button', { onclick: (e: any) => act(e.currentTarget, 230, 'tick', () => this.open(t)) }, h('b', null, TABS[t][0]), h('small', null, TABS[t][1])))); const full = h('button.ib', { 'aria-label': '전체 화면', onclick: () => this.fullscreen() }, icon('full')); if (!document.documentElement.requestFullscreen) full.hidden = true; this.sb = h('button.ib', { 'aria-label': '소리', 'aria-pressed': 'true', onclick: () => { S.vol = S.vol > 0 ? 0 : .8; keep(); applySet(this); } }, icon('sound'));
    const arw = (c: string, ic: string, n: string, d: number) => h('button.arw.' + c, { 'aria-label': n, onclick: () => this.next(d) }, icon(ic));
    return h('div.title.off', null, h('div.lw', null, logo()), h('div.tt', null, this.sb, full, h('button.ib', { 'aria-label': '설정', onclick: () => this.open('set') }, icon('set'))), arw('a', 'left', '이전 기체', -1), arw('z', 'right', '다음 기체', 1), h('div.tm', null, h('div.crw', null, this.cats, this.scn), this.mw, this.tk, go, this.quick), words);
  }
  private fullscreen() { if (document.fullscreenElement) void document.exitFullscreen(); else document.documentElement.requestFullscreen?.().then(() => { try { (screen.orientation as any)?.lock?.('landscape').catch(() => {}); } catch { /* not allowed here */ } }).catch(() => this.hud.say('이 화면에서는 전체 화면을 쓸 수 없어요', true)); }
  /** the machine before or after this one, within its kind */
  private next(d: number) { if (this.state !== 'title') return; const L = MACHINES.filter((m) => m.cat === MACH[D.ride].cat), i = L.findIndex((m) => m.id === D.ride); this.snd('tick'); this.choose(L[(i + d + L.length) % L.length].id, d); }
  /** aeroplanes stand on the deck in the sky, cars on the stage or road the player picked */
  scenery(id = D.ride) { if (this.state !== 'title' && this.state !== 'hub') return; if (isPlane(id)) this.show.go('deck'); else this.show.go('road', this.stand()); }
  /** the real place a car can be shown at: where it waits in the running game, or where the next drive begins */
  private stand(): Stand | null { if (this.state === 'hub' && this.from === 'play') return this.lies(this.G.cur); const d = this.where.dest(Where.last()); return { x: d.x, z: d.z, yaw: d.yaw, y: d.y, hour: d.hour ?? (S.hour < 0 ? 16.35 : S.hour) }; }
  /** another road stage was picked: the car stands there at once */ restage() { if (this.show.on && this.show.ride?.kind === 'car') this.show.restage(this.stand()); }
  /** the next background for cars, straight from the first screen */
  private nextRoad() { const i = ROADS.findIndex((q) => q.v === S.road); S.road = ROADS[(i + 1) % ROADS.length].v; keep(); this.snd('tick'); this.blink(); this.restage(); this.sceneName(); }
  private sceneName() { const i = Math.max(0, ROADS.findIndex((q) => q.v === S.road)); clear(this.scn).append(h('small', null, `배경 ${i + 1}/${ROADS.length}`), h('b.en', null, ROADS[i].w), icon('right')); this.scn.hidden = isPlane(D.ride); }
  private lies(c: Ride | null): Stand | null { return c && c.kind === 'car' && c.b.R[4] > .9 && c.b.speed < 60 && this.G.W.sea(c.b.px, c.b.pz) < c.b.py - .2 ? { x: c.b.px, z: c.b.pz, yaw: c.b.yaw, y: c.b.py - (c as CarRide).car.comY, hour: this.show.clock } : null; }
  /** the machines of the running game step out of the picture while the hangar shows its own */ private hid: Ride[] = [];
  private enterHangar() { const c = this.G.cur, car = c?.kind === 'car'; if (this.show.on) return; this.hid = this.G.rides.filter((r) => r.v.visible); for (const r of this.hid) r.v.visible = false; this.show.open(true, car ? 'road' : 'deck', car ? this.lies(c) : null); }
  private leaveHangar() { this.show.close(); for (const r of this.hid) if (this.G.rides.includes(r)) r.v.visible = true; this.hid = []; }
  /** a cut from one place to another, softened by a short dark */
  private blink() { const b = h('div.blink'); root.append(b); setTimeout(() => b.remove(), 520); }
  choose(id: string, d = 1) { const m = MACH[id]; if (!m) return; D.ride = id; D.last[m.cat] = id; keep(); this.caption(d); this.scenery(); void this.show.put(id).then(() => { if (this.state === 'title') this.caption(0); }); }
  /** the words that describe a machine: used by the title and the hangar */
  static named(id: string) { const m = MACH[id], f = (t: string) => t.toUpperCase().replace(/[^A-Z0-9]/g, ''); return f(m.n) === f(m.w) || !/[가-힣]/.test(m.n) ? m.sub : m.n; }
  static word(e: HTMLElement, id: string, d = 1) { const m = MACH[id]; clear(e); e.style.setProperty('--n', String(Math.max(5, m.w.length))); e.classList.toggle('rev', d < 0); e.append(h('span.wd', null, m.w), h('span.kn', null, App.named(id)), h('span.sp', null, m.fig.map(([n, v, u]) => `${n} ${v}${u ? (u === 'm' || u === 'km' || u === '초' ? ' ' + u : ' ' + u) : ''}`).join(' · '))); }
  private caption(d = 1) {
    const id = D.ride, m = MACH[id]; if (d) App.word(this.mw, id, d); for (const b of Array.from(this.cats.children) as HTMLElement[]) b.setAttribute('aria-selected', String(b.dataset.c === m.cat)); const L = MACHINES.filter((q) => q.cat === m.cat); clear(this.tk).append(...L.map((q) => h('i' + (q.id === id ? '.on' : '')))); clear(this.note); this.note.append(Where.last().n, h('br'), '출발지 고르기'); this.quicks(); this.sceneName();
  }
  /** four things worth changing before the first take-off; a tap goes to the next value */
  private quicks() {
    const p = isPlane(D.ride), tch = root.classList.contains('touch'), s: any = S; const it = (n: string, k: string, o: [any, string][], f?: () => void) => { let i = o.findIndex((q) => q[0] === s[k]); if (i < 0) { let b = 1e9; o.forEach((q, j) => { const d = Math.abs(+q[0] - +s[k]); if (d < b) { b = d; i = j; } }); } return h('button', { onclick: () => { s[k] = o[(i + 1) % o.length][0]; keep(); this.snd('tick'); applySet(this); f?.(); this.quicks(); } }, h('span.en', null, n), h('b', null, o[Math.max(0, i)][1])); };
    clear(this.quick).append(p ? it('도움', 'fly', [['easy', '쉬움'], ['std', '표준'], ['real', '실제']]) : it('조향 도움', 'sassist', [[true, '켬'], [false, '끔']]), p ? (tch ? it('조작', 'stick', [['stick', '원형'], ['split', '십자'], ['tilt', '기울기']]) : it('조종간', 'invP', [[false, '당기면 상승'], [true, '반전']])) : (tch ? it('조작', 'steer', [['slider', '슬라이더'], ['buttons', '버튼'], ['wheel', '운전대'], ['tilt', '기울기']]) : it('변속', 'manual', [[false, '자동'], [true, '수동']])), it('시각', 'hour', HOURS), it('그래픽', 'gfx', [['auto', '자동'], ['low', '낮음'], ['mid', '중간'], ['high', '높음'], ['ultra', '최고']], () => this.hud.say('그래픽은 게임을 다시 열 때 바뀌어요')));
  }
  async toTitle() { if (this.state === 'move') return; this.state = 'move'; this.closeRes(); this.lost.close(); this.pauser.close(false); this.hud.show(false); await this.wipe(true, 'ORBIT', '첫 화면'); this.acts.stop(true); this.panes[this.tab].close(); this.panes[this.tab].el.hidden = true; this.hub.classList.add('off'); this.hub.classList.remove('bye'); this.G.blind = false; this.G.rig.lift = this.lift0; this.state = 'title'; const c = this.G.cur, at = this.lies(c); if (c) D.ride = c.id; this.caption(); this.G.paused = true; this.G.input.mode = 'menu'; for (const r of this.G.rides) r.v.visible = false; this.show.close(); this.show.open(false, !isPlane(D.ride) && (at || S.road !== 'real') ? 'road' : 'deck', at); this.frameShow(); await this.show.put(D.ride); this.title.classList.remove('off'); await this.wipe(false); this.scenery(); }
  /** the first title: waits behind the loading screen until machine, floor and sky are drawn. It always opens with an aeroplane. */
  async toTitleReady() { this.state = 'title'; if (!isPlane(D.ride)) D.ride = isPlane(D.last.air) ? D.last.air : 'f22'; this.hud.show(false); this.caption(); this.G.paused = true; this.G.input.mode = 'menu'; this.show.open(); this.frameShow(); await this.show.put(D.ride); progress(.92, '구름을 띄우는 중'); const f = this.G.e.frame; await until(() => this.G.e.frame > f + 8, 9000); progress(1); this.title.classList.remove('off'); this.caption(); boot.classList.add('gone'); setTimeout(() => boot.remove(), 900); setTimeout(() => { if (this.state === 'title') void this.show.warm(isPlane(D.last.road) ? 'ghost' : D.last.road).catch(() => {}); }, 2600); }
  // ---------------------------------------------------------------- hub
  /** where the solid plate of the menu begins, in pixels from the top; above it the world shows through */
  private pk(v: number, snap: boolean) { this.hub.classList.toggle('snap', snap); this.hub.style.setProperty('--pk', Math.round(v) + 'px'); if (snap) void this.hub.offsetWidth; }
  /** the settings keep a strip of the world above them, which follows the page as it is pushed up; every other page covers it */
  strip(snap = true) { if (this.state === 'hub') this.pk(this.tab === 'set' ? this.sets.lip() : 0, snap); }
  /** the word to the left or right of this one */
  turn(d: 1 | -1) { const L = Object.keys(TABS) as Tab[], t = L[L.indexOf(this.tab) + d]; if (this.state !== 'hub' || !t) return; this.snd('tick'); this.open(t); }
  open(t: Tab = this.tab) {
    if (this.state === 'move' || this.res || this.lost.on) return; const H = this.hub.classList, fresh = this.state !== 'hub'; if (!fresh && t === this.tab) { this.sets.back(); return; } if (fresh) { this.pauser.close(false); this.swapper.close(false); this.where.close(false); clearTimeout(this.byeT); this.from = this.state === 'title' ? 'title' : 'play'; this.title.classList.add('off'); this.hud.show(false); this.G.paused = true; this.G.input.mode = 'menu'; H.remove('off', 'bye'); this.state = 'hub'; } this.panes[this.tab].close(); this.panes[this.tab].el.hidden = true;
    this.tab = t; const p = this.panes[t]; p.el.hidden = false; for (const b of Array.from(this.tabs.children)) b.setAttribute('aria-selected', String(b.id === 'tab-' + t)); H.toggle('solid', !p.clear); H.toggle('live', this.from === 'play'); H.toggle('clear', !!p.clear); H.remove('rise', 'turn'); if (this.from === 'play') { if (t === 'garage') this.enterHangar(); else this.leaveHangar(); } this.G.blind = !p.clear; if (fresh && !p.clear) this.pk(innerHeight, true); p.open(); this.frameShow(); H.add(fresh ? 'rise' : 'turn'); if (fresh && !p.clear) requestAnimationFrame(() => requestAnimationFrame(() => this.strip(false))); else this.strip(false); setTimeout(() => H.remove('rise', 'turn'), 950);
  }
  back() { if (this.state !== 'hub') return; const man = this.hub.querySelector('.man'); if (man) { this.snd('back'); man.remove(); return; } if (this.panes[this.tab].back?.()) return; this.leave(); }
  /** out of the menus: the plate sinks away and the world goes on */
  leave() {
    if (this.state !== 'hub') return; this.snd('back'); this.hub.querySelector('.man')?.remove(); const H = this.hub.classList, p = this.panes[this.tab], hide = () => { p.el.hidden = true; H.add('off'); H.remove('bye'); }, shut = () => { this.G.blind = false; p.close(); if (p.clear) { hide(); return; } H.remove('rise', 'turn'); H.add('bye'); this.pk(innerHeight, false); this.byeT = window.setTimeout(() => { if (this.state !== 'hub') hide(); }, 460); };
    shut(); if (this.from === 'title') { this.state = 'title'; this.caption(); this.scenery(); void this.show.put(D.ride); this.title.classList.remove('off'); this.frameShow(); } else { if (p.clear) this.blink(); this.leaveHangar(); void this.resume(); }
  }
  /** the player bent something about the instruments: lay them out again */ relay() { this.hud.layout(this.shape, K); applySet(this); }
  async resume() { const G = this.G; this.state = 'play'; G.blind = false; G.paused = false; G.input.mode = G.cur?.kind || 'car'; G.input.take(); this.hud.show(true); this.hud.layout(this.shape, K); this.oT = 9; }
  // ---------------------------------------------------------------- into the world
  /** three slanted bars cross the picture and carry the name of the place */
  private async wipe(on: boolean, word = '', text = '') { const c = this.wp.classList; if (on) { this.ww.textContent = word; this.wl.textContent = text; c.remove('out'); void this.wp.offsetWidth; c.add('in'); await wait(540); } else { c.remove('in'); c.add('out'); await wait(580); c.remove('out'); } }
  private drop(r: Ride) { const G = this.G, i = G.rides.indexOf(r); if (i >= 0) G.rides.splice(i, 1); G.V.free(r.v); if (G.cur === r) G.cur = null; }
  private wire(p: PlaneRide) { p.say = (t, w) => this.hud.say(t, w); p.onScore = (s) => this.landed(p, s); p.onWreck = () => this.wrecked(p); return p; }
  private newPlane(id: string, v: any) { const e = this.G.e; return this.wire(new PlaneRide(tuned(PLANE[id], D.ptune[id]), v, () => this.G.air.ends, (a, b) => Math.max(0, e.terrain.height(a, b)))); }
  /** the machine the next trip is made with; whatever stood around is cleared away */
  private async board(id: string): Promise<Ride> {
    const G = this.G, m = MACH[id], c = G.cur, same = c && c.id === id && c.kind === m.kind ? c : null; let r: Ride; if (same && same.kind === 'car') { const q = same as CarRide; q.car.apply({ ...q.car.tune, ...(D.tune[id] || {}) }); r = q; } else { const v = same ? same.v : await G.V.spawn(m.pack); r = m.kind === 'plane' ? this.newPlane(id, v) : new CarRide(CAR[id], v, D.tune[id]); }
    for (const q of [...G.rides]) if (q !== r) { if (q === same) { G.rides.splice(G.rides.indexOf(q), 1); G.cur = null; } else this.drop(q); } if (!G.rides.includes(r)) G.rides.push(r); if (G.cur !== r) G.take(r); Show.dress(r as any); D.ride = id; D.last[m.cat] = id; if (!D.seen.includes(id)) D.seen.push(id); keep(); applySet(this); return r;
  }
  /** waits behind the curtain until land, streets and houses around the camera really stand. The curtain says how far that is. Only a connection that brings nothing at all for half a minute ends the wait early. */
  private async settle(go: () => boolean, text: string): Promise<boolean> {
    const T = this.G.e.terrain, C = this.G.e.city, t0 = performance.now(); let low = 1e9, top = 1, tb = t0, pc = 0, ok = false; const e = this.G.e; T.instant = C.instant = true; e.dark = true;
    for (;;) { await wait(70); const now = performance.now(), left = T.ready + C.pending * 2 + (T.loaded ? 0 : 1); if (go() && left === 0) { ok = true; break; } top = Math.max(top, left); if (left < low || document.hidden) { low = left; tb = now; } pc = Math.max(pc, Math.min(99, Math.round((1 - left / top) * 100))); if (now - t0 > 1400) this.wl.textContent = `${text} · ${pc}%`; if (now - tb > 30000 || now - t0 > 150000) break; }
    e.dark = false; { const d = e.drawn, t1 = performance.now(); while (e.drawn < d + 3 && performance.now() - t1 < 6000) await wait(16); } T.instant = C.instant = false; if (!ok) console.warn('settle', T.ready, C.pending, T.loaded); return ok;
  }
  /** curtain, stream the new place in, set the machine down (or let it fly), curtain up */
  async travel(d: Dest, back = false) {
    if (this.state === 'move') return; const G = this.G, e = G.e, id = d.id || D.ride, { x, z, yaw } = d; this.last = { ...d, id }; if (back) this.first = D.first || { ...d, id }; else if (this.state === 'title' || (this.state === 'hub' && this.from === 'title')) D.first = this.first = { ...d, id }; this.state = 'move'; this.closeRes(); this.lost.close(); this.pauser.close(false); this.title.classList.add('off'); this.hud.show(false); await this.wipe(true, d.word || MACH[id].w, d.label || MACH[id].n);
    this.panes[this.tab].close(); this.panes[this.tab].el.hidden = true; this.hub.classList.add('off'); this.hub.classList.remove('bye'); G.rig.lift = this.lift0; this.acts.stop(true); this.free.cut(); this.gates.list = []; this.left = null; const kind = G.cur?.kind; this.leaveHangar(); G.blind = false; G.paused = true; G.slow = 1; if (d.hour !== undefined) { e.time = d.hour; this.titleTime = true; } else if (this.titleTime && S.hour >= 0) { e.time = S.hour; this.titleTime = false; } const r = await this.board(id); let n = 0; const fly = d.v !== undefined && r.kind === 'plane'; G.director = () => { cam.x = x; cam.z = z; cam.y = Math.max(0, e.terrain.height(x, z)) + (fly ? d.agl ?? 0 : 3); if (fly && d.agl === undefined) cam.y = d.y!; e.camera.rotation.set(-.05, -yaw, 0, 'YXZ'); n++; }; r.v.visible = false; await until(() => n > 3, 5000); const there = await this.settle(() => n > 8, d.label || MACH[id].n);
    r.v.visible = true; if (r.kind === 'plane') { const p = r as PlaneRide; if (fly) p.air(x, d.agl === undefined ? d.y! : Math.max(0, e.terrain.height(x, z)) + d.agl, z, yaw, d.v || undefined); else p.put(x, G.ground(x, z, d.y), z, yaw); } else { const l = laneAt(e.city, x, z, yaw, d.y, d.road ? 40 : 6); if (l) r.put(l.x, G.ground(l.x, l.z, l.y + .4), l.z, l.yaw); else r.put(x, G.ground(x, z, d.y), z, yaw); (r as CarRide).aids(); } this.safe = []; G.director = null; if (kind !== r.kind || !VIEWS[r.kind].includes(G.rig.view)) G.rig.view = 'chase'; G.rig.cut(); e.clouds.fresh = true; void this.resume(); await wait(120); await this.wipe(false); if (!there) this.hud.say('지도를 다 불러오지 못했어요. 연결을 확인해 주세요', true, 4000);
  }
  /** lined up on a runway: the last one used, or Gimpo 14R */
  pickEnd(id = D.ride, key = D.field || 'gimpo:14R'): End { const L = this.G.air.ends, s = PLANE[id], need = !s ? 0 : s.cls === 'air' ? 1700 : s.cls === 'fast' ? 2300 : s.cls === 'jet' ? 1000 : 400, f = key.split(':'); return L.find((q) => q.field === f[0] && q.name === f[1] && q.len >= need) || L.find((q) => q.field === 'gimpo' && q.name === '14R') || L[0]; }
  runway(id = D.ride, key?: string): Dest { const e = this.pickEnd(id, key), a = e.hdg * Math.PI / 180, d = 34 + MACH[id].dim[2] * .6; return { x: e.x + Math.sin(a) * d, z: e.z - Math.cos(a) * d, y: e.elev + 2, yaw: a, id, label: `${FIELD[e.field] || e.field} ${e.name}` }; }
  /** where to? A page of real places first, then the curtain */
  play() { const hub = this.state === 'hub', c = this.hub.classList; if (hub) c.add('off'); this.title.classList.add('off'); this.where.open(() => { if (this.state === 'title') { this.caption(0); this.title.classList.remove('off'); } else if (hub && this.state === 'hub') { c.remove('off'); this.G.blind = !this.panes[this.tab].clear; if (this.tab === 'garage' && this.gar.id !== D.ride) void this.gar.pick(D.ride, true); } }); }
  /** go to an activity and begin it */
  async act(id: string) { const a = this.acts.find(id); if (!a) return; if (a.prep) await a.prep().catch(() => {}); const d = this.acts.place(a, this); if (S.hour >= 0 && a.id !== 'night') delete d.hour; await this.travel(d); this.acts.start(id); }
  // ---------------------------------------------------------------- changing machines on the spot
  /** out of the cockpit and into a car beside the nose, or back into the aeroplane that waits there */
  private async swap() {
    const c = this.G.cur; if (!c || this.state !== 'play') return; if (c.kind === 'plane') { await this.here(isPlane(D.last.road) ? 'ghost' : D.last.road); return; } const p = this.parked(); if (p) await this.change(p.id, async () => { this.drop(c); return p; });
  }
  beside(id: string) { return this.here(id); }
  /** one change at a time: a short curtain falls, the machines are exchanged behind it, and it rises on the new one with its own view and controls. Nothing moves meanwhile, and a second press finds the door closed. */
  private async change(id: string, f: (no: (t: string) => null) => Promise<Ride | null>): Promise<boolean> {
    const G = this.G, was = G.cur, m = MACH[id]; if (!was || !m || this.state === 'move') return false; this.state = 'move'; this.hud.offer(null); this.hud.show(false); G.paused = true; G.input.mode = 'menu'; this.snd('go'); await this.wipe(true, m.w, App.named(id)); let r: Ride | null = null, why = '불러오지 못했어요. 다시 눌러 주세요';
    try { r = await f((t) => { why = t; return null; }); } catch (x) { console.warn('change', x); } if (r) { if (G.cur !== r) G.take(r); Show.dress(r as any); D.ride = id; D.last[m.cat] = id; if (!D.seen.includes(id)) D.seen.push(id); applySet(this); keep(); this.safe = []; this.free.cut(); r.sync(1, 0); }
    if (r && r.kind !== was.kind || !VIEWS[G.cur!.kind].includes(G.rig.view)) G.rig.view = 'chase'; G.rig.cut(); G.input.take(); void this.resume(); if (!r) this.hud.say(why, true); await wait(90); await this.wipe(false); return !!r;
  }
  /** where a machine of this kind could stand around here: x, z, heading, height. An aeroplane near a runway is lined up with it. */
  spot(id: string): [number, number, number, number] | null {
    const G = this.G, c = G.cur; if (!c) return null; const m = MACH[id], b = c.b, car = m.kind === 'car', up = c.kind === 'plane', y = G.ground(b.px, b.pz, b.py - c.com[1] + .8); let yaw = b.yaw, x0 = b.px, z0 = b.pz; const L: [number, number][] = [], gone = G.rides.filter((r) => r === c ? !(up && car) : r.kind === 'car' || !car);
    if (car && up) { const s = (c as PlaneRide).s, [w, , l] = CAR[id].dim, side = s.fus[1] / 2 + w / 2 + 1.7, nose = -(s.fus[3] - s.cg[2]) - l / 2 - .6, tip = c.dim[0] / 2 + w / 2 + 1.3, end = c.dim[2] / 2 + l / 2 + 2; L.push([-side, nose], [side, nose], [-side - 2, nose + 3], [side + 2, nose + 3], [-tip, 0], [tip, 0], [0, end], [0, -end], [-tip - 5, 4], [tip + 5, 4]); }
    else { L.push([0, 0]); const w = m.dim[0], l = m.dim[2]; if (!car) for (const e of G.air.ends) { const a = e.hdg * Math.PI / 180, dx = b.px - e.x, dz = b.pz - e.z, s = dx * Math.sin(a) - dz * Math.cos(a), t = dx * Math.cos(a) + dz * Math.sin(a), d = Math.atan2(Math.sin(a - yaw), Math.cos(a - yaw)); if (s > 0 && s < e.len && Math.abs(t) < e.w / 2 + 6 && Math.abs(d) < 1.2) { yaw = a; x0 -= Math.cos(a) * t; z0 -= Math.sin(a) * t; break; } } const q = car ? 1.6 : Math.max(5, w * .35); for (const k of [1, 2]) L.push([0, l * .5 * k], [-q * k, 0], [q * k, 0], [0, -l * .5 * k], [-q * k, l * .4], [q * k, l * .4]); }
    const R = car ? { dim: CAR[id].dim, plane: false } : { dim: m.dim, plane: true, l: wings(PLANE[id], [0, 0, PLANE[id].cg[2]]) }, sn = Math.sin(yaw), cs = Math.cos(yaw); for (const [u, v] of L) { const x = x0 + cs * u + sn * v, z = z0 + sn * u - cs * v, h = room(R, x, z, yaw, y, G.W, G.rides, gone); if (h !== null) return [x, z, yaw, h]; } return null;
  }
  /** another machine right here. On the ground it takes the place of the one in hand (a car comes to the parked aeroplane); in the air an aeroplane takes over height, heading and speed. */
  async here(id: string): Promise<boolean> {
    const G = this.G, c = G.cur, m = MACH[id]; if (!c || !m || this.state === 'move') return false; const up = c.kind === 'plane' ? (c as PlaneRide) : null, fly = !!up && !up.p.wow && up.p.agl > 6;
    if (fly && m.kind === 'car') { const r = await Roads.get().then((q) => q.lane(c.b.px, c.b.pz, c.b.yaw)).catch(() => null); if (r) await this.travel({ x: r.x, z: r.z, yaw: r.yaw, id, road: true }); return !!r; }
    const near = m.kind === 'car' && up ? G.rides.find((r) => r.kind === 'car' && r.id === id && r.b.R[4] > .8 && Math.hypot(r.b.px - c.b.px, r.b.pz - c.b.pz) < 30 + c.dim[0] / 2) : null; if (near) return this.change(id, async () => { this.halt(up!); return near; });
    return this.change(id, async (no) => {
      const v = await G.V.spawn(m.pack), b = c.b; let r: Ride; if (m.kind === 'plane') { const p = this.newPlane(id, v); r = p; if (fly) { const s = p.s, lo = Math.max(0, G.e.terrain.height(b.px, b.pz)), slow = s.cls === 'prop'; p.air(b.px, clamp(b.py, lo + (slow ? 120 : 260), slow ? lo + 2600 : 15500), b.pz, b.yaw, clamp(b.speed, s.vs * 1.7, slow ? 62 : s.cls === 'air' ? 215 : 320)); } } else { const k = new CarRide(CAR[id], v, D.tune[id]); k.aids(); r = k; }
      if (!fly) { if (up) this.halt(up); const s = this.spot(id); if (s) r.put(s[0], s[3], s[1], s[2]); else if (m.kind === 'plane' || up) { G.V.free(v); return no(m.kind === 'plane' ? '여기는 비행기가 설 자리가 없어요' : '여기는 차를 세울 자리가 없어요'); } else r.put(b.px, G.ground(b.px, b.pz, b.py + .6), b.pz, b.yaw); }
      /* a parked aeroplane waits while its pilot tries one car after another */ for (const q of [...G.rides]) if (m.kind === 'plane' || q.kind === 'car') this.drop(q); G.rides.push(r); return r;
    });
  }
  /** brings an aeroplane to rest where it is: engines idle, brakes on */
  private halt(p: PlaneRide) { const b = p.b; p.p.park = true; p.lev = p.p.thr = 0; p.pilot.off(); b.vx = b.vy = b.vz = b.wx = b.wy = b.wz = 0; }
  private parked(): PlaneRide | null { const G = this.G, c = G.cur; if (!c) return null; for (const r of G.rides) if (r.kind === 'plane' && r !== c && !(r as PlaneRide).p.wreck && Math.hypot(r.b.px - c.b.px, r.b.pz - c.b.pz) < 14 + Math.max(r.dim[0], r.dim[2]) / 2) return r as PlaneRide; return null; }
  /** an aeroplane left far behind is taken out of memory and stands there again when the player returns */
  private left: { id: string; x: number; y: number; z: number; yaw: number } | null = null; private busyL = false;
  private far() { const G = this.G, c = G.cur; if (!c || this.busyL) return; for (const r of [...G.rides]) if (r !== c && Math.hypot(r.b.px - c.b.px, r.b.pz - c.b.pz) > 1700) { if (r.kind === 'plane' && !(r as PlaneRide).p.wreck) this.left = { id: r.id, x: r.b.px, y: r.b.py - r.com[1], z: r.b.pz, yaw: r.b.yaw }; this.drop(r); } const q = this.left; if (q && c.kind === 'car' && Math.hypot(q.x - c.b.px, q.z - c.b.pz) < 1100) { this.busyL = true; void G.V.spawn(MACH[q.id].pack).then((v) => { this.busyL = false; if (this.left !== q || this.G.cur !== c) { G.V.free(v); return; } this.left = null; const p = this.newPlane(q.id, v); p.put(q.x, G.ground(q.x, q.z, q.y + 1), q.z, q.yaw); p.idle = true; Show.dress(p); p.sync(1, 0); G.rides.push(p); }).catch(() => { this.busyL = false; this.left = null; }); } }
  // ---------------------------------------------------------------- cards
  private closeRes() { this.res?.remove(); this.res = null; }
  private card(grade: string, title: string, sub: string, rows: [string, string, string?][], buttons: [string, () => void, string?][], plot?: Result['plot']) {
    this.closeRes(); this.G.paused = true; this.G.input.mode = 'menu'; this.hud.show(false); let pc: HTMLCanvasElement | null = null; if (plot) { pc = document.createElement('canvas'); pc.style.cssText = 'width:100%;height:130px;display:block;margin:12px 0 2px'; } const bs: HTMLElement[] = buttons.map(([t, f, c], i) => h('button.btn' + (c ?? (i ? '.gh' : '.or')), { onclick: () => { this.closeRes(); f(); } }, t)); this.res = h('div.res', { role: 'dialog', 'aria-label': title }, h('div.rc', null, h('div.rh', null, h('b', null, grade), h('div', null, title, h('small', null, sub))), rows.map(([a, b, c]) => h('div.rl', null, h('span', null, a), h('b', null, b, c ? h('small', null, c) : ''))), pc, h('div.rf', null, bs)) as HTMLElement); root.append(this.res!); bs[0]?.focus({ preventScroll: true }); if (pc) this.plot(pc, plot!);
  }
  /** miles won, as a line on every card */
  private miles(n: number): [string, string, string?] { const l = level(D.mi), a = need(l), b = need(l + 1); return ['마일', `+${n}`, `레벨 ${l} ${rank(l)} · 다음까지 ${Math.max(0, Math.ceil(b - D.mi)).toLocaleString()}` + (b > a ? '' : '')]; }
  private result(r: Result, a: Deed) { this.snd('done'); const got = this.free.graded(a.id, r.grade), q = nextAct(a.kind || 'car', a.id); this.card(r.grade, r.title, MACH[D.ride].n, [...r.rows, this.miles(got)], [['계속', () => this.resume()], ['다시', () => void this.act(a.id)], ...(q ? [[`다음 · ${q.n}`, () => void this.act(q.id)] as [string, () => void]] : [])], r.plot); }
  private landed(p: PlaneRide, s: Score) {
    this.free.landed(s, p.s.cls === 'prop'); if (this.state !== 'play' || this.acts.cur?.kind === 'plane' || p !== this.G.cur) { this.acts.landed(s); return; } if (s.on && s.field) { D.field = `${s.field}:${s.name}`; const k = 'land.' + p.id; if (!(D.best[k] >= s.score)) D.best[k] = s.score; keep(); } this.snd('done'); const got = s.on ? this.free.give(({ S: 260, A: 180, B: 110, C: 60 } as Record<string, number>)[s.grade] || 25) : 0; this.card(s.on ? s.grade : '–', s.on ? `${FIELD[s.field] || ''} ${s.name} 착륙` : '활주로 밖 착륙', p.name, [...landRows(s), ...(got ? [this.miles(got)] : [])], [['계속', () => this.resume()], ['다시 이륙', () => void this.travel(this.runway(p.id))], ['차로 갈아타기', () => { this.resume(); void this.swap(); }]]);
  }
  /** a car that went under */
  private drowned(c: CarRide) {
    if (this.state !== 'play' || c !== this.G.cur || this.res || this.lost.on) return; const act = this.acts.cur?.id, b = c.b, deep = Math.max(.3, this.G.W.sea(b.px, b.pz) - this.G.ground(b.px, b.pz, b.py + 1)); this.acts.stop(true); this.snd('back');
    this.lost.open(c, { tag: 'ENGINE FLOODED', word: ['SUBMERGED'], cause: 'WATER IN THE ENGINE', gloss: '엔진에 물이 들어갔어요', facts: [['DEPTH', deep.toFixed(1), 'M'], ['TRIP', (D.km).toLocaleString('en', { maximumFractionDigits: 0 }), 'KM']], ways: [['PULL OUT', '물가로 끌어내기', () => { void this.resume(); this.recover(); }], ...(act ? [['RETRY', '다시 도전', () => void this.act(act)] as [string, string, () => void]] : []), ['HOME', '첫 화면', () => void this.toTitle()]] });
  }
  private wrecked(p: PlaneRide) {
    if (this.state !== 'play' || p !== this.G.cur || this.lost.on) return; const act = this.acts.cur?.id; this.acts.stop(true); const b = p.b, f = p.p.fate, wet = p.p.float > .3 || f?.k === 'w', kt = S.air === 'kt', t = Math.round(p.up); this.snd('back'); const soft = f?.k === 'g' && f.vs > -13 && p.p.gearDn, [cause, gloss] = wet ? ['WATER IMPACT', '물에 떨어졌어요'] : f?.k === 'b' ? ['COLLISION', '무언가에 부딪혔어요'] : f?.k === 'a' ? ['STRUCTURAL FAILURE', '기체가 하중을 못 견뎠어요'] : soft ? ['HARD LANDING', '너무 세게 내려앉았어요'] : ['GROUND IMPACT', '땅에 부딪혔어요'];
    this.lost.open(p, { tag: 'SIGNAL LOST', word: ['AIRCRAFT', 'LOST'], cause, gloss, hurt: p, facts: [['IMPACT', f ? Math.round(f.v * (kt ? 1.94384 : 3.6)).toLocaleString('en') : '–', kt ? 'KT' : 'KM/H'], ['SINK', f ? Math.round(Math.max(0, -f.vs) * 196.85).toLocaleString('en') : '–', 'FPM'], ['LOAD', f ? f.n.toFixed(f.n < 10 ? 1 : 0) : '–', 'G'], ['FLIGHT', `${Math.floor(t / 60)}:${String(t % 60).padStart(2, '0')}`, `${(p.way / 1000).toFixed(1)} KM`]],
      ways: [...(act ? [['RETRY', '다시 도전', () => void this.act(act)] as [string, string, () => void]] : []), ['REPAIR HERE', '이 자리에서 수리', () => void this.repair(p)], ['TAKE OFF AGAIN', '활주로에서 다시', () => void this.travel(this.runway(p.id))], ['AIRBORNE', '공중에서 계속', () => void this.travel(this.above(p, p.s.cls === 'prop' ? 450 : 900))], ['HOME', '첫 화면', () => void this.toTitle()]] });
  }
  private above(p: PlaneRide, h: number): Dest { const b = p.b; return { x: b.px, z: b.pz, yaw: b.yaw, y: Math.max(0, this.G.e.terrain.height(b.px, b.pz)) + h, v: 0, id: p.id, word: 'AIRBORNE', label: '공중에서 이어서' }; }
  /** as good as new, right here. Where it cannot stand (water, a slope, between houses) it goes on in the air above. */
  async repair(p: PlaneRide) {
    const G = this.G, b = p.b; if (this.state !== 'play') return; const wet = p.p.float > .02 || G.W.sea(b.px, b.pz) > G.ground(b.px, b.pz, b.py + 1) + .25; let s = wet ? null : this.spot(p.id); if (!s) { this.state = 'play'; void this.travel({ ...this.above(p, 320), word: 'REPAIRED' }); return; }
    this.state = 'move'; G.paused = true; this.hud.show(false); G.input.mode = 'menu'; await this.wipe(true, 'REPAIR', p.name); s = this.spot(p.id) || s; p.mend(s[0], s[3], s[1], s[2]); applySet(this); p.sync(1, 0); G.rig.view = VIEWS.plane.includes(G.rig.view) ? G.rig.view : 'chase'; G.rig.cut(); G.input.take(); this.snd('done'); void this.resume(); await wait(120); await this.wipe(false); this.hud.say('REPAIRED', false, 1600);
  }
  /** back to where this visit began, with whatever is in hand now */
  private async again() {
    const c = this.G.cur, d = this.first || this.last; if (!c || !d || this.state !== 'play') return; const id = c.id, was = isPlane(d.id || ''); let t: Dest = { ...d, id }; if (c.kind === 'plane') { if (!was) t = { x: d.x, z: d.z, yaw: d.yaw, y: 0, agl: 350, v: 0, id }; else if (d.v !== undefined) t = { ...t, v: 0 }; } else if (d.v !== undefined) { const r = (await Roads.get().catch(() => null))?.lane(d.x, d.z, d.yaw); if (!r) return; t = { x: r.x, z: r.z, yaw: r.yaw, id, road: true }; } else t = { x: d.x, z: d.z, yaw: d.yaw, y: d.y, id, road: d.road }; await this.travel({ ...t, word: 'RESTART', label: d.label || MACH[id].n });
  }
  /** the share of its tanks the player wants filled, in kilograms */
  private load(p: PlaneRide) { return p.s.fmax * (D.ptune[p.id]?.fuel ?? pstock(PLANE[p.id]).fuel) / 100; }
  private plot(c: HTMLCanvasElement, p: NonNullable<Result['plot']>) { const d = Math.min(2, devicePixelRatio || 1), w = (c.width = c.clientWidth * d), hh = (c.height = c.clientHeight * d), g = c.getContext('2d')!; g.scale(d, d); const W = w / d, H = hh / d, X = (x: number) => { const a = p.x[0], b = p.x[p.x.length - 1]; return 4 + (W - 8) * (p.log ? Math.log(x / a) / Math.log(b / a) : (x - a) / (b - a)); }; g.fillStyle = bone(.06); g.fillRect(0, 18, W, H - 34); p.y.forEach((s, i) => { let m = 1e-6; for (const v of s.v) m = Math.max(m, Math.abs(v)); const lo = p.log ? 0 : -m, y = (v: number) => H - 18 - (v - lo) / (m - lo) * (H - 40); g.strokeStyle = s.c; g.lineWidth = i ? 1.3 : 1.8; g.globalAlpha = i ? .85 : 1; g.beginPath(); s.v.forEach((v, k) => (k ? g.lineTo(X(p.x[k]), y(v)) : g.moveTo(X(p.x[k]), y(v)))); g.stroke(); g.globalAlpha = 1; }); g.font = '700 11px Pre'; let x = 4; for (const s of p.y) { g.fillStyle = s.c; g.fillText(s.n, x, 11); x += g.measureText(s.n).width + 14; } g.fillStyle = bone(.6); g.font = '600 11px Sai'; const ti = p.log ? [1, 2, 5, 10, 20] : [0, .25, .5, .75, 1].map((q) => Math.round(p.x[0] + q * (p.x[p.x.length - 1] - p.x[0]))); g.textAlign = 'center'; for (const t of ti) if (t >= p.x[0] && t <= p.x[p.x.length - 1]) g.fillText(String(t), Math.max(12, Math.min(W - 16, X(t))), H - 3); g.textAlign = 'right'; g.fillText(p.xl, W - 2, 11); }
  // ---------------------------------------------------------------- while moving
  /** a car is set upright where it stands or at the last good spot; an aeroplane begins its trip again */
  recover() {
    const G = this.G, c = G.cur; if (!c) return; if (c.kind === 'plane') { void this.travel(this.last && isPlane(this.last.id || '') ? this.last : this.runway(c.id)); return; }
    const b = c.b, wet = G.W.sea(b.px, b.pz) > G.ground(b.px, b.pz, b.py + 1) + .25, up = b.R[4]; let x = b.px, z = b.pz, y = b.py, w = b.yaw; if ((wet || up < .2) && this.safe.length) { const s = this.safe[Math.max(0, this.safe.length - 3)]; [x, y, z, w] = s; }
    if (wet) { /* well above the water line, and not facing it */ const dry = (X: number, Z: number, Y: number) => { const g = G.ground(X, Z, Y + 1.6); for (let i = 0; i < 8; i++) { const a = i * Math.PI / 4; if (G.W.sea(X + Math.cos(a) * 5, Z + Math.sin(a) * 5) > g - .5) return false; } return true; }; let ok = false; for (let i = this.safe.length - 1; i >= 0 && !ok; i--) { const s = this.safe[i]; if (dry(s[0], s[2], s[1])) { [x, y, z, w] = s; ok = true; } } if (!ok) { const l = laneAt(G.e.city, x, z, w, undefined, 160); if (l) { x = l.x; z = l.z; w = l.yaw; y = l.y; } } for (const q of [7, 12, 18]) if (G.W.sea(x + Math.sin(w) * q, z - Math.cos(w) * q) > G.ground(x, z, y + 1.6) - .2) { w += Math.PI; break; } }
    c.put(x, G.ground(x, z, y + 1.6), z, w); G.rig.cut(); this.hud.say('다시 세웠어요', false, 1200);
  }
  /** the free button: null opens the list, an action that is held gets both the press and the release */
  private oKey: OptAct | null = null; private opt(a: OptAct | null, down: boolean) {
    const G = this.G, c = G.cur, k = c?.kind || 'car'; if (!OPTS[k] || this.state !== 'play') return; if (!a) { if (this.root.querySelector('.optp')) return; G.paused = true; this.root.append(chooser(k, c, (ok) => { G.paused = false; if (!ok) return; this.snd('go'); this.hud.layout(this.shape, K); const o = optOf(k); if (o) this.hud.say(`OPT: ${o.n}`, false, 1500); })); return; }
    if (a.id.startsWith('v.')) { if (down) this.look(a.id.slice(2) as View); return; } if (a.hold) { if (a.id === 'back') G.rig.rear(down); else if (a.id === 'hb') G.input.touch.hb = down ? 1 : 0; else if (a.id === 'horn') G.input.touch.horn = down ? 1 : 0; } else if (down) this.doAct(a.id as Act);
  }
  private lastV: View = 'chase'; private look(v: View) { const R = this.G.rig, k = this.G.cur?.kind || 'car'; if (R.view === v) v = this.lastV === v ? 'chase' : this.lastV; else this.lastV = R.view; if (!VIEWS[k].includes(v)) v = 'chase'; R.view = v; R.cut(); this.hud.flight.cut(); this.snd('tick'); this.hud.say(viewName(v, k), false, 1100); }
  doAct(a: Act) {
    const G = this.G, c = G.cur?.kind === 'car' ? (G.cur as CarRide) : null, p = G.cur?.kind === 'plane' ? (G.cur as PlaneRide) : null, tog = (n: string, on: boolean) => this.hud.say(`${n} ${on ? 'ON' : 'OFF'}`, false, 1100), sw = (k: 'tcs' | 'abs' | 'esc' | 'sassist' | 'drift', n: string) => { S[k] = !S[k]; keep(); applySet(this); tog(n, S[k]); }; if (a === 'pause') { if (this.lost.on) return; if (this.pauser.on) { this.pauser.close(); return; } if (this.res) { this.res.querySelector<HTMLElement>('.rf .btn')?.click(); return; } if (this.swapper.on) this.swapper.close(); else if (this.where.on) this.where.close(); else if (this.state === 'hub') this.back(); else if (this.state === 'play') { const o = this.root.querySelector<HTMLElement>('.optp .ib'); if (o) o.click(); else this.pauser.open(); } return; } if (this.state !== 'play' || this.res || this.lost.on || this.pauser.on) return;
    switch (a) {
      case 'swap': this.swapper.open(); return; case 'map': this.open('map'); return; case 'garage': this.open('garage'); return; case 'cam': this.hud.cycle(); return; case 'reset': this.recover(); return; case 'again': void this.again(); return; case 'home': void this.toTitle(); return; case 'repair': if (p) void this.repair(p); return; case 'enter': this.hud.take(); return; case 'photo': this.bare = !this.bare; this.hud.el.style.visibility = this.bare ? 'hidden' : ''; if (this.bare) this.wake(); return;
      case 'hide': S.bare = !S.bare; keep(); this.hud.hush(S.bare); this.snd('tick'); return; case 'fhud': S.fhud = S.fhud === 'green' ? 'new' : 'green'; keep(); this.hud.layout(this.shape, K); this.hud.say(S.fhud === 'green' ? '그린 계기' : '새 디자인 계기', false, 1300); return; case 'optset': this.opt(null, true); return; case 'design': if (!this.root.querySelector('.optp') && G.cur) { G.paused = true; this.root.append(designer(G.cur.kind, this.shape !== 'wide', () => { this.snd('tick'); this.relay(); this.hud.update(.02); }, () => { G.paused = false; this.snd('back'); })); } return; case 'opt': { const o = optOf(G.cur?.kind || 'car'); this.opt(o, true); if (o?.hold) this.oKey = o; return; } case 'slow': G.slow = G.slow < 1 ? 1 : .3; tog('SLOW MOTION', G.slow < 1); return;
    }
    if (p) { const t = p.act(a); if (a === 'level') { S.level = p.p.level; keep(); } if (t) this.hud.say(t, false, 1400); return; } if (!c) return;
    switch (a) {
      case 'dash': { const L: Dials[] = ['race', 'dial', 'green', 'plain']; S.dash = L[(L.indexOf(S.dash) + 1) % L.length]; keep(); this.hud.layout(this.shape, K); this.hud.say(`속도계: ${DIAL_N[S.dash]}`, false, 1300); break; } case 'data': S.hud = S.hud === 'eng' ? 'race' : 'eng'; keep(); break; case 'xray': this.xray(); break; case 'lights': c.lights = (c.lights + 1) % 3; this.hud.say(['LIGHTS OFF', 'LOW BEAM', 'HIGH BEAM'][c.lights], false, 1100); break; case 'haz': c.sig = c.sig === 2 ? 0 : 2; this.hud.say(c.sig ? 'HAZARD ON' : 'HAZARD OFF', false, 1100); break; case 'sigL': case 'sigR': { const s = a === 'sigL' ? -1 : 1; c.sig = c.sig === s ? 0 : s; break; }
      case 'manual': S.manual = !S.manual; applySet(this); this.hud.layout(this.shape, K); this.hud.say(S.manual ? '수동 변속' : '자동 변속', false, 1100); keep(); break; case 'up': case 'down': if (!c.car.as.auto) c.car.shiftTo(c.car.gear + (a === 'up' ? 1 : -1)); break;
      case 'drift': sw('drift', 'DRIFT MODE'); break; case 'tc': sw('tcs', 'TCS'); break; case 'abs': sw('abs', 'ABS'); break; case 'esc': sw('esc', 'ESC'); break; case 'sassist': sw('sassist', 'STEER ASSIST'); break; case 'lsd': S.lsd[c.id] = !c.car.as.lsd; keep(); applySet(this); tog('LSD', !!c.car.as.lsd); break;
    }
  }
  /** the picture alone: two taps anywhere bring everything back */
  private wake() { this.hud.out.append(this.hud.toasts); this.hud.say('두 번 누르면 돌아와요', false, 1700); let t = 0; const f = () => { const n = performance.now(); if (n - t < 380) { removeEventListener('pointerdown', f, true); if (this.bare) this.doAct('photo'); } t = n; }; addEventListener('pointerdown', f, true); }
  xray() { this.hud.say('투시 화면은 다음 업데이트에서 열려요', false, 1500); }
  /** quarter seconds the car has been lying on its side or roof */ private tipped = 0;
  /** what the button in the middle offers right now */
  private offers() {
    const G = this.G, c = G.cur, H = this.hud; if (!c || this.acts.cur) { H.offer(null); return; } const at = this.sign; if (at) { H.offer('START', () => void this.act(at.id), 'F', at.n); return; }
    if (c.kind === 'plane') {
      const r = c as PlaneRide, p = r.p, e = r.near, rest = p.wow && p.gs < 1.2 && r.lev < .05; if (p.wreck) { H.offer(null); return; } if (p.out && p.fuel > 0) { H.offer('ENGINE START', () => { p.relight(); this.snd('go'); H.say(p.wow ? 'ENGINE START' : 'ENGINE RELIGHT', false, 1600); }, 'F', p.wow ? '시동 걸기' : '공중 재시동'); return; }
      if (p.wow && p.gs < 3 && r.hurt > .06) { H.offer('REPAIR', () => void this.repair(r), 'F', '고장 난 곳 수리'); return; }
      if (r.pump) { H.offer('REFUELING', () => { r.pump = 0; }, 'F', `${Math.round(p.fuel / r.s.fmax * 100)}% · 멈추기`); return; }
      if (rest && !S.inf) { const f = G.air.nearest(p.b.px, p.b.pz), want = this.load(r); if (f && Math.hypot(f.x - p.b.px, f.z - p.b.pz) < 3200 && Math.abs(p.b.py - f.elev) < 25 && p.fuel < want * .985) { H.offer('REFUEL', () => { r.pump = want; this.snd('go'); }, 'F', `${Math.round(p.fuel / r.s.fmax * 100)}% → ${Math.round(want / r.s.fmax * 100)}%`); return; } }
      if (rest && p.wowT > 1.5 && this.free.flew) H.offer('GET IN A CAR', () => void this.swap(), 'F', '차로 갈아타기'); else if (r.pilot.mode === 'land') H.offer('MANUAL LANDING', () => this.doAct('land'), 'F', '직접 착륙', 'hand'); else if (e && !p.wow && r.pilot.mode === 'off') { const q = Pilot.rel(p, e); if (q.s > 900 && q.s < 16000 && Math.abs(q.d) < 1.1 && q.y < 1700) H.offer('AUTOLAND', () => this.doAct('land'), 'F', `${FIELD[e.field] || e.field} ${e.name}`, 'target'); else H.offer(null); } else H.offer(null);
    } else if (c.kind === 'car') {
      const over = c.b.R[4] < .42 && c.b.speed < 3.5; if (over && ++this.tipped > 2) { H.offer('FLIP UPRIGHT', () => this.recover(), 'R', '차 바로 세우기'); return; } if (!over) this.tipped = 0; const w = c as CarRide; if (w.swim.dead && w.swim.under < .05) { H.offer('ENGINE START', () => { w.start(); this.snd('go'); H.say('ENGINE START', false, 1600); }, 'F', '시동 걸기'); return; } const p = c.b.speed < 2.5 ? this.parked() : null; if (p) H.offer('BOARD AIRCRAFT', () => void this.swap(), 'F', `${p.name} 타기`); else H.offer(null);
    }
  }
  /** the way down as frames of light on the three-degree path, or the gates of an activity */
  /** the sign the machine stands at (or has just flown through) */ private sign: Deed | null = null; private signT = 0; private posts: { a: Deed; x: number; y: number; z: number; yaw: number }[] | null = null; private postK = '';
  /** where activities begin and speeds are measured: frames of light over the road or in the air, the nearest with a name */
  private signs(): Gate[] {
    const G = this.G, c = G.cur, L: Gate[] = []; this.hud.signs = []; if (!c) return L; const b = c.b, k = c.kind + (c.kind === 'plane' ? c.id : ''); if (!this.posts || this.postK !== k) { this.postK = k; this.posts = []; for (const a of this.acts.all) { if ((a.kind || 'car') !== c.kind) continue; if (c.kind === 'plane') { if (!a.at || a.g !== '비행' || a.ok && !a.ok((c as PlaneRide).s)) continue; const d = a.at(this.acts, this, c.id); this.posts.push({ a, x: d.x, y: d.y || 300, z: d.z, yaw: d.yaw }); } else { const s = this.acts.sign(a); if (s) this.posts.push({ a, x: s[0], y: NaN, z: s[1], yaw: s[2] ?? 0 }); } } }
    const R = c.kind === 'plane' ? 9000 : 900, near: { p: { a: Deed; x: number; y: number; z: number; yaw: number }; d: number }[] = []; let hit: Deed | null = null; for (const p of this.posts) { const d = Math.hypot(p.x - b.px, p.z - b.pz); if (d > R) continue; near.push({ p, d }); if (c.kind === 'car' ? d < 15 && b.speed < 22 : Math.hypot(d, p.y - b.py) < 170) hit = p.a; } near.sort((p, q) => p.d - q.d);
    for (const { p, d } of near.slice(0, 5)) { const y = c.kind === 'plane' ? p.y : G.ground(p.x, p.z, d < 60 ? b.py + 1 : undefined) + 3.1; const w = c.kind === 'plane' ? 70 : 5.4; if (d > (c.kind === 'plane' ? 60 : 7)) L.push({ x: p.x, y, z: p.z, yaw: p.yaw, w, h: c.kind === 'plane' ? 46 : 3.2, k: 4 }); if (this.hud.signs.length < 2 && d > (c.kind === 'plane' ? 260 : 18) && d < R * .55) this.hud.signs.push({ n: p.a.n, x: p.x, y: y + (c.kind === 'plane' ? 60 : 4.6), z: p.z, c: 'var(--amb)', near: false }); }
    if (c.kind === 'car') for (const t of TRAPS) { const d = Math.hypot(t.x - b.px, t.z - b.pz); if (d < 900) L.push({ x: t.x, y: G.ground(t.x, t.z, b.py + 1) + 3.5, z: t.z, yaw: t.yaw * Math.PI / 180, w: 8.6, h: 3.6, k: 5 }); }
    if (hit) { this.sign = hit; this.signT = G.t; } else if (G.t - this.signT > (c.kind === 'plane' ? 7 : .4)) this.sign = null; return L;
  }
  private paths() {
    const A = this.acts, r = this.G.cur; const F = this.hud.flight; F.quiet = false; if (A.cur) { this.hud.signs = []; this.sign = null; } if (A.gates) { this.gates.list = A.gates; return; } if (A.cur && r?.kind !== 'plane') { this.gates.list = []; return; } const X = A.cur ? [] : this.signs(); if (!r || r.kind !== 'plane' || !S.guide) { this.gates.list = X; return; } const p = r as PlaneRide, e = p.near, L: typeof this.gates.list = []; if (e && !p.p.wow && !p.p.wreck) { const q = Pilot.rel(p.p, e), on = q.s > 150 && q.s < 13000 && Math.abs(q.d) < 1.25 && Math.abs(q.l) < 2600 && (p.p.gearDn || p.pilot.mode === 'land'); if (on) { const a = e.hdg * Math.PI / 180, fx = Math.sin(a), fz = -Math.cos(a), big = Math.max(16, p.dim[0] * .62), st = p.s.cls === 'prop' ? 350 : 700; for (let s = 120; s < 9200; s += st) { if (s > q.s - 70) break; L.push({ x: e.x - fx * s, y: e.elev + p.com[1] + (s + e.aim) * .0524, z: e.z - fz * s, yaw: a, pit: -.0524, w: big + s * .003, h: big * .62 + s * .002, k: 2 }); } } } F.quiet = L.length > 0; this.gates.list = L.length ? L : X;
  }
  private lead = false; private update(dt: number) {
    const G = this.G; for (const a of G.input.take()) this.doAct(a); if (this.oKey && !G.input.keys.has('KeyO')) { this.opt(this.oKey, false); this.oKey = null; } if (this.state === 'hub') this.panes[this.tab].update?.(dt); if (this.state !== 'play') return; { const R = G.rig, q = this.lift0 - R.lift; if (q) R.lift = Math.abs(q) < .001 ? this.lift0 : R.lift + q * (1 - Math.exp(-dt * 6)); } const A = this.acts; this.hud.goal = A.goal || this.map.mark; const mp = this.hud.mini; if (A.path) { if (mp.path !== A.path) { mp.path = A.path; this.lead = true; } } else if (this.lead) { mp.path = []; this.lead = false; } if (S.guide && G.cur?.kind === 'car' && !this.hud.el.classList.contains('bare')) this.trail.update(dt, mp.path, G.cur.b); else this.trail.hide(); this.hud.update(dt); this.hud.setTask(A.cur ? A.title : null, A.vals); this.hud.tree(A.cur?.id === 'accel' ? A.lights : 0); if ((this.oT += dt) > .25) { this.oT = 0; this.offers(); this.paths(); }
    const c = G.cur; if (c && (this.sT += dt) > 1) { this.sT = 0; this.far(); const b = c.b; D.km += b.speed / 1000; if (c.kind === 'car') { if ((c as CarRide).car.grounded && b.R[4] > .8 && b.py > G.W.sea(b.px, b.pz) + .3 && !G.W.inside(b.px, b.pz, b.py)) { this.safe.push([b.px, b.py, b.pz, b.yaw]); if (this.safe.length > 12) this.safe.shift(); D.at = [Math.round(b.px * 10) / 10, Math.round(b.pz * 10) / 10, +b.yaw.toFixed(3), +b.py.toFixed(1)]; } if ((c as CarRide).swim.lost > 3) this.drowned(c as CarRide); } keep(); }
  }
  /** move the touch controls: only for the machine in hand */
  editLayout() { const c = this.G.cur; if (!c || this.shape === 'wide') { this.hud.say('탈것에 탄 뒤에 바꿀 수 있어요', true); return; } if (this.state === 'hub') { this.from = 'play'; this.back(); } this.hud.update(0); const t = this.hud.touch; t.edit(true, c); this.G.paused = true; const b = h('div.ebar', null, h('span', null, '끌어서 옮기세요'), h('button.btn', { onclick: () => { t.edit(false, c); b.remove(); this.G.paused = false; this.hud.layout(this.shape, K); keep(); } }, '완료')); this.root.append(b); }
}
export type { Cat };
