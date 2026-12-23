import css from './ui.css';
import f500 from './font/pre500.woff2';
import f700 from './font/pre700.woff2';
import f900 from './font/pre900.woff2';
import s600 from './font/sai600.woff2';
import s800 from './font/sai800.woff2';
import type { Game } from '../game/game';
import { CarRide } from '../game/drive';
import { Acts, type Result } from '../game/acts';
import { CAR } from '../game/cars';
import { D, S, keep, touchy } from '../game/store';
import { placeAt } from '../game/places';
import { cam } from '../core/shared';
import type { Act } from '../game/input';
import { clear, h, icon } from './dom';
import { Hud, type Shape } from './hud';
import { Touch } from './touch';
import { Show } from './show';
import { Garage } from './garage';
import { ActPane } from './activities';
import { SetPane, applySet } from './settings';
import { MapPane } from './worldmap';
/** The whole interface: loading, title over the sky deck, play with its HUD, and one hub with four tabs that pauses the world. */
export type Tab = 'map' | 'garage' | 'acts' | 'set';
export interface Pane { el: HTMLElement; /** 3D stays visible behind it */ clear?: boolean; open(): void; close(): void; update?(dt: number): void; layout?(): void }
const root: HTMLElement = h('div', { id: 'ui' }), boot = h('div.boot'), bar = h('i'), bt = h('span', null, '준비하는 중'), bp = h('b.n', null, '0%');
/** first thing on the page: the loading screen, before the engine exists */
export function mountBoot() {
  const st = document.createElement('style'); st.textContent = css.replace(/FONT_(\w+)/g, (_, k) => ({ pre500: f500, pre700: f700, pre900: f900, sai600: s600, sai800: s800 } as any)[k]); document.head.append(st); boot.append(h('div.bw', null, h('div.logo', null, h('span', null, 'ZERO TO'), 'ORBIT'), h('div.bar', null, bar), h('div.bt', null, bt, bp))); root.append(boot); document.body.append(root); scale();
}
let shown = 0;
export function progress(p: number, text?: string) { shown = Math.max(shown, p); bar.style.width = shown * 100 + '%'; bp.textContent = Math.round(shown * 100) + '%'; if (text) bt.textContent = text; }
export function bootFail(m: string) { bt.textContent = m; bar.style.background = '#fff'; }
/** one scale for the whole interface, from the short side of the screen */
function scale(): Shape {
  const w = innerWidth, hh = innerHeight, t = touchy() || touchSeen, port = w < hh; let k = t ? (port ? Math.min(w / 390, hh / 760) : Math.min(hh / 390, w / 800)) : Math.min(hh / 800, w / 1080); k = t ? Math.max(.82, Math.min(k, 1.5)) : Math.max(.78, Math.min(k, 1.7)); root.style.setProperty('--k', k.toFixed(3)); const pt = port && (w < 760 || t); root.classList.toggle('port-t', pt); root.classList.toggle('touch', t); return t ? (port ? 'port' : 'land') : 'wide';
}
let touchSeen = false;
const until = (f: () => boolean, ms: number) => new Promise<boolean>((ok) => { const t0 = performance.now(); const go = () => { if (f()) ok(true); else if (performance.now() - t0 > ms) ok(false); else setTimeout(go, 30); }; go(); });
const wait = (ms: number) => new Promise<void>((r) => setTimeout(r, ms));
export class App {
  root = root; hud: Hud; show: Show; acts: Acts; state: 'title' | 'play' | 'hub' | 'move' = 'title'; panes: Record<Tab, Pane>; tab: Tab = 'map'; private from: 'title' | 'play' = 'title'; private title: HTMLElement; private hub: HTMLElement; private main: HTMLElement; private tabs: HTMLElement; private fader = h('div.fade'); private veh = h('div.veh'); private startNote = h('small'); shape: Shape = 'wide'; private safe: number[][] = []; private sT = 0; private res: HTMLElement | null = null; private bare = false; gar: Garage; map: MapPane; snd: (n: string) => void = () => {};
  constructor(public G: Game) {
    this.show = new Show(G); this.acts = new Acts(G); this.acts.say = (t, w) => this.hud.say(t, w); this.acts.onDone = (r) => this.result(r); this.hud = new Hud(G, (t) => this.open((t as Tab) || this.tab)); this.gar = new Garage(this); this.map = new MapPane(this); this.panes = { map: this.map, garage: this.gar, acts: new ActPane(this), set: new SetPane(this) };
    this.title = this.mkTitle(); const names: [Tab, string, string][] = [['map', 'map', '지도'], ['garage', 'car', '차고'], ['acts', 'flag', '시험장'], ['set', 'set', '설정']]; this.tabs = h('div.tabs', { role: 'tablist' }, names.map(([t, ic, n]) => h('button', { role: 'tab', id: 'tab-' + t, 'aria-selected': 'false', onclick: () => { this.snd('tick'); this.open(t); } }, icon(ic), n))); this.main = h('main', null, Object.values(this.panes).map((p) => p.el)); this.hub = h('div.hub.off', { role: 'dialog', 'aria-label': '메뉴' }, h('header', null, this.tabs, h('button.ib', { 'aria-label': '닫기', onclick: () => this.back() }, icon('close'))), this.main); for (const p of Object.values(this.panes)) p.el.hidden = true;
    root.append(this.hud.el, this.hud.toasts, this.title, this.hub, this.fader); G.onFrame.push((dt) => this.update(dt)); this.relayout(); addEventListener('resize', () => this.relayout()); addEventListener('orientationchange', () => setTimeout(() => this.relayout(), 120)); this.gestures(G.e.canvas); applySet(this); document.addEventListener('visibilitychange', () => { if (document.hidden && this.state === 'play' && !this.acts.cur) this.open(this.tab); });
  }
  relayout() { this.shape = scale(); this.G.rig.lift = this.shape === 'land' ? .13 : this.shape === 'port' ? .1 : 0; this.G.e.resize(); this.hud.layout(this.shape); for (const p of Object.values(this.panes)) p.layout?.(); this.frameShow(); }
  /** shifts the showroom car out from under the panels */
  frameShow() { const s = this.show, p = root.classList.contains('port-t'); if (this.state === 'title') { s.ox = p ? 0 : innerWidth > innerHeight * 2 ? .3 : .25; s.oy = p ? .17 : -.06; s.zoom = p ? 1.05 : 1; } else if (this.state === 'hub' && this.tab === 'garage') { s.ox = p ? 0 : -(this.gar.wide()); s.oy = p ? .46 : .0; } }
  // ---------------------------------------------------------------- touch on the picture turns the camera, two fingers zoom
  private gestures(el: HTMLElement) {
    const P = new Map<number, [number, number]>(); let d0 = 0; el.addEventListener('pointerdown', (e) => { if (e.pointerType !== 'mouse' && !touchSeen) { touchSeen = true; this.relayout(); } if (e.pointerType === 'mouse') return; P.set(e.pointerId, [e.clientX, e.clientY]); d0 = 0; }); addEventListener('pointermove', (e) => { const p = P.get(e.pointerId); if (!p) return; const k = 1000 / Math.max(500, Math.min(innerWidth, innerHeight * 1.8)); if (P.size === 1 && this.state === 'play') this.G.input.drag((e.clientX - p[0]) * k, (e.clientY - p[1]) * k); p[0] = e.clientX; p[1] = e.clientY; if (P.size === 2) { const [a, b] = [...P.values()], d = Math.hypot(a[0] - b[0], a[1] - b[1]); if (d0) this.G.input.look.zoom += (d0 - d) * .004; d0 = d; if (this.show.on) this.show.zoom = Math.max(.62, Math.min(1.7, this.show.zoom * (1 + this.G.input.look.zoom))); } }); const up = (e: PointerEvent) => { P.delete(e.pointerId); d0 = 0; }; addEventListener('pointerup', up); addEventListener('pointercancel', up);
  }
  // ---------------------------------------------------------------- title
  private mkTitle() {
    const it = (cls: string, f: () => void, ...k: any[]) => h('button' + cls, { onclick: (e: any) => { const b = e.currentTarget as HTMLElement; if (this.state !== 'title') return; b.classList.add('hit'); this.snd(cls ? 'go' : 'tick'); setTimeout(() => { b.classList.remove('hit'); f(); }, cls ? 430 : 210); } }, ...k); const zz = h('span', { svg: '<svg class="zz" viewBox="0 0 118 84" aria-hidden="true"><path d="M8 0 50 42 8 84"/><path d="M34 0 76 42 34 84"/><path d="M60 0 102 42 60 84"/></svg>' }).firstChild;
    const full = h('button.ib', { 'aria-label': '전체 화면', onclick: () => this.fullscreen() }, icon('full')); if (!document.documentElement.requestFullscreen) full.hidden = true; this.sb = h('button.ib', { 'aria-label': '소리', 'aria-pressed': 'true', onclick: () => { S.vol = S.vol > 0 ? 0 : .8; keep(); applySet(this); } }, icon('sound'));
    const arc = h('span', { svg: '<svg class="arc" viewBox="0 0 310 162" aria-hidden="true"><path d="M2 160C70 152 190 118 290 14"/><circle cx="290" cy="14" r="5.5"/></svg>' }).firstChild;
    return h('div.title.off', null, h('div.lw', null, h('div.logo', null, h('span', null, 'ZERO TO'), 'ORBIT', arc), h('div.kr', null, '제로 투 오빗')), h('div.tm', null, it('.go', () => this.play(), zz, h('div', null, '시작', this.startNote)), it('', () => this.open('map'), icon('map'), '지도에서 출발'), it('', () => this.open('garage'), icon('car'), '차고'), it('', () => this.open('acts'), icon('flag'), '시험장')), this.veh, h('div.tt', null, this.sb, full, h('button.ib', { 'aria-label': '설정', onclick: () => this.open('set') }, icon('set'))));
  }
  sb!: HTMLElement;
  private fullscreen() { if (document.fullscreenElement) void document.exitFullscreen(); else document.documentElement.requestFullscreen?.().then(() => { try { (screen.orientation as any)?.lock?.('landscape').catch(() => {}); } catch { /* not allowed here */ } }).catch(() => this.hud.say('이 화면에서는 전체 화면을 쓸 수 없어요', true)); }
  /** ride names on the title */
  private caption() { const s = CAR[D.ride]; clear(this.veh).append(h('b', null, s.n), h('span', null, s.sub)); const p = D.at && placeAt(D.at[0], D.at[1]); this.startNote.textContent = p ? `이어서 · ${p.n}` : '하네다 공항'; }
  async toTitle() { await this.fade(true); this.acts.stop(true); this.state = 'title'; this.hud.show(false); this.hub.classList.add('off'); this.panes[this.tab].close(); this.caption(); this.G.paused = true; this.G.input.mode = 'menu'; this.show.open(); this.frameShow(); await this.show.car(D.ride); this.title.classList.remove('off'); await this.fade(false); }
  /** the first title: waits behind the loading screen until car, floor and sky are drawn */
  async toTitleReady() { this.state = 'title'; this.hud.show(false); this.caption(); this.G.paused = true; this.G.input.mode = 'menu'; this.show.open(); this.frameShow(); await this.show.car(D.ride); progress(.92, '구름을 띄우는 중'); const f = this.G.e.frame; await until(() => this.G.e.frame > f + 8, 9000); progress(1); this.title.classList.remove('off'); boot.classList.add('gone'); setTimeout(() => boot.remove(), 900); }
  // ---------------------------------------------------------------- hub
  open(t: Tab = this.tab) {
    if (this.state === 'move') return; if (this.state !== 'hub') { this.from = this.state === 'title' ? 'title' : 'play'; this.title.classList.add('off'); this.hud.show(false); this.G.paused = true; this.G.input.mode = 'menu'; this.hub.classList.remove('off'); this.state = 'hub'; this.panes[this.tab].close(); this.panes[this.tab].el.hidden = true; } else if (t === this.tab) return; else { this.panes[this.tab].close(); this.panes[this.tab].el.hidden = true; }
    this.tab = t; const p = this.panes[t]; p.el.hidden = false; for (const b of Array.from(this.tabs.children)) b.setAttribute('aria-selected', String(b.id === 'tab-' + t)); this.hub.classList.toggle('solid', !p.clear); this.hub.classList.toggle('clear', !!p.clear); if (t === 'garage') this.show.open(); else if (this.from !== 'title') this.show.close(); p.open(); this.frameShow();
  }
  back() { if (this.state !== 'hub') return; this.snd('back'); this.panes[this.tab].close(); this.panes[this.tab].el.hidden = true; this.hub.classList.add('off'); if (this.from === 'title') { this.state = 'title'; this.caption(); void this.show.car(D.ride); this.title.classList.remove('off'); this.show.open(); this.frameShow(); } else { this.show.close(); this.resume(); } }
  private resume() { this.state = 'play'; this.G.paused = false; this.G.input.mode = this.G.cur?.kind || 'car'; this.G.input.take(); this.hud.show(true); this.hud.layout(this.shape); }
  // ---------------------------------------------------------------- into the world
  fade(on: boolean, text = '') { clear(this.fader); if (text) this.fader.append(h('span', null, text)); this.fader.classList.toggle('on', on); return wait(on ? 290 : 60); }
  /** the machine that is driven in the world, on the spot it stands */
  async machine(id: string) { const G = this.G, c = G.cur; if (c && c.id === id && c.kind === 'car') { const r = c as CarRide; r.car.apply({ ...r.car.tune, ...(D.tune[id] || {}) }); Show.dress(r); return r; } const s = CAR[id], v = await G.V.spawn(s.pack), r = new CarRide(s, v, D.tune[id]); Show.dress(r); if (c) { const i = G.rides.indexOf(c); if (i >= 0) G.rides.splice(i, 1); G.V.free(c.v); } G.rides.push(r); r.put(c ? c.b.px : 0, c ? c.b.py : 0, c ? c.b.pz : 0, c ? c.b.yaw : 0); G.take(r); D.ride = id; if (!D.seen.includes(id)) D.seen.push(id); keep(); applySet(this); return r; }
  /** black out, stream the new place in, put the car down on its springs, open up again */
  async travel(x: number, z: number, yaw: number, label = '', id = D.ride, y?: number) {
    if (this.state === 'move') return; const G = this.G, e = G.e; this.state = 'move'; this.title.classList.add('off'); await this.fade(true, label); this.panes[this.tab].close(); this.panes[this.tab].el.hidden = true; this.hub.classList.add('off'); this.acts.stop(true); this.show.close(); G.paused = true; if (this.titleTime) { e.time = S.hour; this.titleTime = false; } const r = await this.machine(id); let n = 0; G.director = () => { cam.x = x; cam.z = z; cam.y = Math.max(0, e.terrain.height(x, z)) + 3; e.camera.rotation.set(-.05, -yaw, 0, 'YXZ'); n++; }; r.v.visible = false; await until(() => n > 3, 5000); e.terrain.instant = e.city.instant = true; await until(() => n > 8 && e.terrain.ready === 0 && e.terrain.loaded && e.city.pending === 0, 25000); e.terrain.instant = e.city.instant = false; r.v.visible = true; const gy = G.ground(x, z, y); r.put(x, gy, z, yaw); r.aids(); this.safe = []; G.director = null; G.rig.cut(); G.e.clouds.fresh = true; this.resume(); await wait(120); await this.fade(false); const p = placeAt(x, z); void p; }
  private titleTime = true;
  /** start button: where the last visit ended, or the apron by the runway */
  play() { if (D.at) { const [x, z, w] = D.at; void this.travel(x, z, w, placeAt(x, z)?.n || ''); return; } const s = this.G.isl.spots.find((q) => q.id === 'gate') || this.G.isl.spots[0]; void this.travel(s.x, s.z, s.yaw * Math.PI / 180, '하네다 공항'); }
  /** go to a measured test and begin it */
  async act(id: string) { const { LIST } = await import('../game/acts'); const a = LIST.find((q) => q.id === id)!, s = this.G.isl.spots.find((q) => q.id === a.spot)!; await this.travel(s.x, s.z, s.yaw * Math.PI / 180, a.n); this.acts.start(id); }
  private result(r: Result) {
    this.snd('done'); this.res?.remove(); this.G.paused = true; this.G.input.mode = 'menu'; const id = r.id.split('.')[0], close = () => { this.res?.remove(); this.res = null; if (this.state === 'play') this.resume(); }; let plot: HTMLCanvasElement | null = null; if (r.plot) { plot = document.createElement('canvas'); plot.style.cssText = 'width:100%;height:130px;display:block;margin:12px 0 2px'; }
    const go = h('button.btn', { onclick: close }, '계속'); this.res = h('div.res', { role: 'dialog', 'aria-label': '결과' }, h('div.rc', null, h('div.rh', null, r.title, h('b', null, r.grade)), h('div.rb2', null, r.rows.map(([a, b, c]) => h('div.rl', null, h('span', null, a), h('b', null, b, c && h('small', null, c)))), plot), h('div.rf', null, h('button.btn.gh', { onclick: () => { close(); void this.act(id); } }, '다시'), go))); root.append(this.res!); go.focus({ preventScroll: true }); if (plot) this.plot(plot, r.plot!);
  }
  private plot(c: HTMLCanvasElement, p: NonNullable<Result['plot']>) { const d = Math.min(2, devicePixelRatio || 1), w = (c.width = c.clientWidth * d), hh = (c.height = c.clientHeight * d), g = c.getContext('2d')!; g.scale(d, d); const W = w / d, H = hh / d, X = (x: number) => { const a = p.x[0], b = p.x[p.x.length - 1]; return 4 + (W - 8) * (p.log ? Math.log(x / a) / Math.log(b / a) : (x - a) / (b - a)); }; g.fillStyle = 'rgba(243,245,247,.06)'; g.fillRect(0, 18, W, H - 34); p.y.forEach((s, i) => { let m = 1e-6; for (const v of s.v) m = Math.max(m, Math.abs(v)); const lo = p.log ? 0 : -m, y = (v: number) => H - 18 - (v - lo) / (m - lo) * (H - 40); g.strokeStyle = s.c; g.lineWidth = i ? 1.3 : 1.8; g.globalAlpha = i ? .85 : 1; g.beginPath(); s.v.forEach((v, k) => (k ? g.lineTo(X(p.x[k]), y(v)) : g.moveTo(X(p.x[k]), y(v)))); g.stroke(); g.globalAlpha = 1; }); g.font = '700 11px Pre'; let x = 4; for (const s of p.y) { g.fillStyle = s.c; const t = s.n; g.fillText(t, x, 11); x += g.measureText(t).width + 14; } g.fillStyle = 'rgba(243,245,247,.6)'; g.font = '600 11px Sai'; const ti = p.log ? [1, 2, 5, 10, 20] : [0, .25, .5, .75, 1].map((q) => Math.round(p.x[0] + q * (p.x[p.x.length - 1] - p.x[0]))); g.textAlign = 'center'; for (const t of ti) if (t >= p.x[0] && t <= p.x[p.x.length - 1]) g.fillText(String(t), Math.max(12, Math.min(W - 16, X(t))), H - 3); g.textAlign = 'right'; g.fillText(p.xl, W - 2, 11); }
  // ---------------------------------------------------------------- while playing
  /** back on the road: upright where the car stands, or at the last good spot if that place is no good */
  recover() { const G = this.G, c = G.cur; if (!c) return; const b = c.b, wet = G.e.terrain.height(b.px, b.pz) < -.2 && G.ground(b.px, b.pz, b.py + 1) < .3, up = b.R[4]; let x = b.px, z = b.pz, y = b.py, w = b.yaw; if ((wet || up < .2) && this.safe.length) { const s = this.safe[Math.max(0, this.safe.length - 3)]; [x, y, z, w] = s; } c.put(x, G.ground(x, z, y + 1.6), z, w); G.rig.cut(); this.hud.say('다시 세웠어요', false, 1200); }
  private doAct(a: Act) {
    const G = this.G, c = G.cur?.kind === 'car' ? (G.cur as CarRide) : null, tog = (n: string, on: boolean) => this.hud.say(`${n} ${on ? '켬' : '끔'}`, false, 1100); if (a === 'pause') { if (this.res) { this.res.querySelector<HTMLElement>('.rf .btn:last-child')?.click(); return; } if (this.state === 'hub') this.back(); else if (this.state === 'play') this.open(this.tab); return; } if (this.state !== 'play') return;
    switch (a) {
      case 'map': this.open('map'); break; case 'garage': this.open('garage'); break; case 'cam': this.hud.cycle(); break; case 'reset': this.recover(); break; case 'photo': this.bare = !this.bare; this.hud.el.style.visibility = this.bare ? 'hidden' : ''; break;
      case 'data': S.hud = S.hud === 'eng' ? 'race' : 'eng'; keep(); break; case 'xray': this.xray(); break; case 'lights': if (c) { c.lights = (c.lights + 1) % 3; this.hud.say(['전조등 끔', '하향등', '상향등'][c.lights], false, 1100); } break;
      case 'manual': S.manual = !S.manual; applySet(this); this.hud.layout(this.shape); this.hud.say(S.manual ? '수동 변속' : '자동 변속', false, 1100); keep(); break; case 'up': case 'down': if (c && !c.car.as.auto) c.car.shiftTo(c.car.gear + (a === 'up' ? 1 : -1)); break;
      case 'drift': S.drift = !S.drift; applySet(this); tog('드리프트 모드', S.drift); keep(); break; case 'tc': if (c) { c.car.as.tc = c.car.as.tc ? 0 : 1; tog('구동력 제어', !!c.car.as.tc); } break; case 'abs': if (c) { c.car.as.abs = c.car.as.abs ? 0 : 1; tog('ABS', !!c.car.as.abs); } break; case 'esc': if (c) { c.car.as.esc = c.car.as.esc ? 0 : 1; tog('자세 제어', !!c.car.as.esc); } break;
    }
  }
  xray() { this.hud.say('투시 화면은 다음 업데이트에서 열려요', false, 1500); }
  private update(dt: number) {
    const G = this.G; for (const a of G.input.take()) this.doAct(a); const p = this.panes[this.tab]; if (this.state === 'hub') p.update?.(dt); if (this.state !== 'play') return; this.hud.update(dt); const A = this.acts; this.hud.setTask(A.cur ? A.title : null, A.vals); this.hud.tree(A.cur?.id === 'accel' ? A.lights : 0); if (A.cur && !this.stopB.parentElement) this.hud.task.append(this.stopB);
    const c = G.cur; if (c && (this.sT += dt) > 1) { this.sT = 0; const b = c.b; if (c.kind === 'car' && (c as CarRide).car.grounded && b.R[4] > .8 && !(G.e.terrain.height(b.px, b.pz) < -.2 && b.py < 1.2)) { this.safe.push([b.px, b.py, b.pz, b.yaw]); if (this.safe.length > 12) this.safe.shift(); D.at = [Math.round(b.px * 10) / 10, Math.round(b.pz * 10) / 10, +b.yaw.toFixed(3)]; D.km += b.speed / 1000; keep(); } if (c.kind === 'car' && (c as CarRide).sink > 2.2) this.recover(); }
  }
  private stopB = h('button.end', { 'aria-label': '시험 끝내기', onclick: () => this.acts.stop() }, icon('close'));
  onVol: (() => void) | null = null;
  /** move the touch controls: only for the machine that is being driven */
  editLayout() { if (!this.G.cur) { this.hud.say('운전 중에 바꿀 수 있어요', true); return; } if (this.state === 'hub') this.back(); const t = this.hud.touch; t.edit(true); this.G.paused = true; const b = h('div.ebar', null, h('span', null, '끌어서 옮기세요'), h('button.btn', { onclick: () => { t.edit(false); b.remove(); this.G.paused = false; keep(); } }, '완료')); this.root.append(b); }
}
void Touch;
