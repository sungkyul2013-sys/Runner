import * as THREE from 'three';
import { cam } from '../core/shared';
import { b64 } from '../world/codec';
import { BASE, job } from '../world/loader';
import { SURF, clamp, lerp, sstep } from './body';
import type { CarRide, Ride } from './drive';
import type { PlaneRide } from './fly';
import type { Game } from './game';
import { VOICES, type Loop, opMotor } from './motor';
import { S } from './store';
/** Everything that can be heard. Recordings come in packs, engine notes are made in the worker. The world is heard from where the camera is: distance, air, pitch shift by speed, the body of the machine around the driver. */
export interface Shot { gain?: number; rate?: number; pan?: number; delay?: number; /** world position */ at?: ArrayLike<number>; /** distance at which it is as loud as recorded, m */ ref?: number; inside?: boolean }
type Bank = { b: AudioBuffer; s: 0 | [number, number] };
const C0 = 343, V = new THREE.Vector3(), F = new THREE.Vector3();
const db = (x: number) => Math.pow(10, x / 20);
/** a gain or rate that glides, and is left alone while nothing changes */
class Knob { private v = NaN; constructor(private c: BaseAudioContext, private p: AudioParam, v = 0) { p.value = v; this.v = v; } set(v: number, tc = .04) { if (!Number.isFinite(v)) return; const d = Math.abs(v - this.v); if (d < 1e-4 || d < Math.abs(this.v) * .002) return; this.v = v; this.p.setTargetAtTime(v, this.c.currentTime, tc); } get now() { return this.v; } }
/** one endless sound */
class Hum {
  s: AudioBufferSourceNode; g: Knob; r: Knob; private G: GainNode; f: Knob | null = null; private F: BiquadFilterNode | null = null;
  constructor(c: AudioContext, k: Bank, to: AudioNode, lp = 0) { this.s = c.createBufferSource(); this.s.buffer = k.b; this.s.loop = true; if (k.s) { this.s.loopStart = k.s[0]; this.s.loopEnd = k.s[1]; } this.G = c.createGain(); this.g = new Knob(c, this.G.gain, 0); this.r = new Knob(c, this.s.playbackRate, 1); if (lp) { this.F = c.createBiquadFilter(); this.F.type = 'lowpass'; this.F.Q.value = .4; this.f = new Knob(c, this.F.frequency, lp); this.s.connect(this.F).connect(this.G); } else this.s.connect(this.G); this.G.connect(to); this.s.start(0, k.s ? k.s[0] + Math.random() * (k.s[1] - k.s[0]) * .8 : 0); }
  off() { try { this.s.stop(); } catch { /* never started */ } this.s.disconnect(); this.F?.disconnect(); this.G.disconnect(); }
}
/** an engine: all speeds run in step, two neighbours are heard, on and off the throttle */
class Motor {
  private q: { rpm: number; on: Knob; off: Knob; r1: Knob; r2: Knob; gOn: number; gOff: number }[] = []; private n: AudioNode[] = []; private src: AudioBufferSourceNode[] = []; out: GainNode; ld = 0; private wh: { o: OscillatorNode; g: Knob; f: Knob }[] = [];
  constructor(private c: AudioContext, L: Loop[], to: AudioNode, whistle: number) {
    this.out = c.createGain(); this.out.connect(to); const t = c.currentTime + .03;
    for (const l of L) { const mk = (x: Float32Array) => { const b = c.createBuffer(1, x.length, 32000); b.copyToChannel(x as Float32Array<ArrayBuffer>, 0); const s = c.createBufferSource(), g = c.createGain(); s.buffer = b; s.loop = true; s.connect(g).connect(this.out); s.start(t); this.src.push(s); this.n.push(s, g); return [new Knob(c, g.gain, 0), new Knob(c, s.playbackRate, 1)]; }; const [on, r1] = mk(l.on), [off, r2] = mk(l.off); this.q.push({ rpm: l.rpm, on, off, r1, r2, gOn: l.gOn, gOff: l.gOff }); }
    for (let i = 0; i < whistle; i++) { const o = c.createOscillator(), g = c.createGain(); o.type = 'sine'; o.connect(g).connect(this.out); o.start(); this.src.push(o as any); this.n.push(o, g); this.wh.push({ o, g: new Knob(c, g.gain, 0), f: new Knob(c, o.frequency, 1000) }); }
  }
  /** ld = how hard it pulls 0..1, dop = pitch shift by motion */
  run(rpm: number, ld: number, dop: number, dt: number, sp: number, race: number) {
    this.ld += (ld - this.ld) * Math.min(1, dt / (ld > this.ld ? .045 : .07)); const q = this.q, L = clamp(this.ld, 0, 1); let k = 0; while (k < q.length - 2 && rpm > q[k + 1].rpm) k++; const w = clamp(Math.log(Math.max(1, rpm) / q[k].rpm) / Math.log(q[k + 1].rpm / q[k].rpm), 0, 1);
    for (let i = 0; i < q.length; i++) { const e = q[i], g = i === k ? 1 - w : i === k + 1 ? w : 0, r = rpm / e.rpm * dop; e.r1.set(r, .025); e.r2.set(r, .025); e.on.set(g * e.gOn * Math.pow(L, .85), .03); e.off.set(g * e.gOff * (1 - L * .85), .03); }
    if (this.wh[0]) { this.wh[0].f.set((2600 + 7400 * sp) * dop, .06); this.wh[0].g.set(.012 * sp * sp, .05); } if (this.wh[1]) { this.wh[1].f.set(race * dop, .04); this.wh[1].g.set(.006 * clamp(race / 3000, 0, 1), .06); }
  }
  end() { const g = this.out.gain, t = this.c.currentTime; g.cancelScheduledValues(t); g.setTargetAtTime(0, t, .06); const { src, n, out } = this; setTimeout(() => { for (const s of src) try { s.stop(); } catch { /* gone */ } for (const x of n) x.disconnect(); out.disconnect(); }, 500); }
}
const UI: Record<string, string> = { tick: 'ui_tick', back: 'ui_back', go: 'ui_go', done: 'ui_done', feat: 'ui_feat', up: 'ui_up', trap: 'ui_trap', gate: 'ui_gate', warn: 'ui_warn', wipe: 'ui_wipe' };
export class Sound {
  c: AudioContext | null = null; private bank = new Map<string, Bank>(); private packs = new Map<number, Promise<void>>(); private master!: GainNode; private game!: Knob; private eng!: GainNode; private fx!: GainNode; private amb!: GainNode; private cab!: GainNode; private uiB!: GainNode; private musB!: GainNode; private out!: GainNode; private lp!: Knob; private lg!: Knob; private hum = new Map<string, Hum>(); private motor: Motor | null = null; private mId = ''; private cur: Ride | null = null; private lv: { eng: Knob; fx: Knob; ui: Knob; mus: Knob } | null = null;
  private d0 = 0; private vr = 0; private last = new Map<string, number>(); private want: string | null = null; private n = 0; /** tests read this */ log: string[] = []; private t = 0;
  // what the machine did a moment ago
  private s = { gear: 1, gT: 0, thr: 0, boost: 0, wow: true, vy: 0, g: 0, f: 0, sb: 0, wreck: false, mach: 0, scr: 0, warn: '', wt: 0, on: false, wowT: 0, up: 0, hot: 0, tT: 0 }; private pk = [0, 0, 0, 0]; private env = { city: 0, sea: 0, wood: 0 }; private eT = 0; private mask = { sd: 0, tree: 0, veg: 0 };
  /** 1 while the player is in the world, 0 behind a menu */ constructor(private G: Game, private live: () => boolean, private title: () => boolean) {
    const go = () => this.start(); for (const e of ['pointerdown', 'pointerup', 'touchend', 'keydown', 'click']) addEventListener(e, go, { capture: true, passive: true }); document.addEventListener('visibilitychange', () => { if (!this.c) return; if (document.hidden) void this.c.suspend(); else void this.c.resume(); });
    G.onFrame.push((dt) => { try { this.update(dt); } catch (e) { if (this.n++ < 3) console.warn('sound', e); } }); G.onStep.push(() => { const c = this.G.cur; if (c?.kind === 'car') { const w = (c as CarRide).car.w; for (let i = 0; i < 4; i++) { const v = w[i].wv; if (v > this.pk[i]) this.pk[i] = v; } } });
    setTimeout(() => void this.load(0), 1500);
  }
  // ------------------------------------------------------------------ start-up
  /** recordings are unpacked before the first touch, so that the very first button is heard */
  load(i: number): Promise<void> {
    let p = this.packs.get(i); if (p) return p; p = (async () => {
      const OC: typeof OfflineAudioContext = (window as any).OfflineAudioContext || (window as any).webkitOfflineAudioContext; if (!OC) return; const o = new OC(1, 1, 44100), j = await (await fetch(BASE + `snd${i}.json`)).json(), d = b64(j.d);
      await Promise.all(j.m.map(async (m: { n: string; s: 0 | [number, number]; o: number; l: number }) => { const a = d.slice(m.o, m.o + m.l).buffer; try { const b = await new Promise<AudioBuffer>((ok, no) => { const r = o.decodeAudioData(a, ok, no); if (r?.then) r.then(ok, no); }); this.bank.set(m.n, { b, s: m.s }); if (this.want === m.n) { this.want = null; this.shot(m.n, { inside: true }, this.uiB); } } catch { /* this one stays silent */ } }));
    })().catch(() => { this.packs.delete(i); }); this.packs.set(i, p); return p;
  }
  private start() {
    if (this.c) { if (this.c.state !== 'running' && !document.hidden) void this.c.resume(); return; } const A: typeof AudioContext = window.AudioContext || (window as any).webkitAudioContext; if (!A) return; try { const n = navigator as any; if (n.audioSession) n.audioSession.type = 'playback'; } catch { /* only some phones */ }
    const c = (this.c = new A({ latencyHint: 'interactive' })), g = (to: AudioNode, v = 1) => { const x = c.createGain(); x.gain.value = v; x.connect(to); return x; }; const lim = c.createDynamicsCompressor(); lim.threshold.value = -11; lim.knee.value = 9; lim.ratio.value = 9; lim.attack.value = .002; lim.release.value = .16; lim.connect(c.destination); this.master = g(lim, S.vol); const game = g(this.master, 0); this.game = new Knob(c, game.gain, 0); this.out = g(game); const f = c.createBiquadFilter(); f.type = 'lowpass'; f.Q.value = .3; f.frequency.value = 20000; this.lp = new Knob(c, f.frequency, 20000); const og = g(game); this.lg = new Knob(c, og.gain, 1); this.out.disconnect(); this.out.connect(f).connect(og);
    this.eng = g(this.out); this.fx = g(this.out); this.amb = g(this.out); this.cab = g(game); this.uiB = g(this.master); this.musB = g(this.master, 0); this.lv = { eng: new Knob(c, this.eng.gain, 1), fx: new Knob(c, this.fx.gain, 1), ui: new Knob(c, this.uiB.gain, 1), mus: new Knob(c, this.musB.gain, 0) }; this.vol(); void c.resume(); void this.load(0).then(() => setTimeout(() => void this.load(1), 4000));
  }
  vol() { if (!this.lv) return; this.master.gain.setTargetAtTime(S.vol * S.vol * 1.25, this.c!.currentTime, .03); this.lv.eng.set(S.vEng * S.vEng, .03); this.lv.fx.set(S.vFx * S.vFx, .03); this.lv.ui.set(S.vUi * S.vUi * 1.6, .03); this.cab.gain.value = 1; }
  // ------------------------------------------------------------------ single sounds
  ui(n: string) { const k = UI[n]; if (!k) return; if (!this.bank.has(k)) { this.want = k; setTimeout(() => { if (this.want === k) this.want = null; }, 260); return; } this.shot(k, { inside: true, gain: 1 }, this.uiB); }
  /** plays a recording once; with a place it comes from there, later and duller the farther away it is */
  shot(n: string, o: Shot = {}, bus?: AudioNode) {
    const c = this.c, k = this.bank.get(n); if (!c || !k || c.state !== 'running') return; const now = c.currentTime, l = this.last.get(n) ?? -9; if (now - l < .045) return; this.last.set(n, now); this.log.push(n); if (this.log.length > 60) this.log.shift(); let g = o.gain ?? 1, pan = o.pan ?? 0, dl = o.delay ?? 0, f = 0;
    if (o.at) { const dx = o.at[0] - cam.x, dy = o.at[1] - cam.y, dz = o.at[2] - cam.z, d = Math.hypot(dx, dy, dz), ref = o.ref ?? 12; g *= ref / Math.max(ref, d); dl += Math.min(14, Math.max(0, d - 25) / C0); if (d > 3) { V.set(1, 0, 0).applyQuaternion(this.G.e.camera.quaternion); pan = clamp((dx * V.x + dy * V.y + dz * V.z) / d, -1, 1) * .75; } if (d > 120) f = Math.max(260, 16000 / (1 + d / 260)); } if (g < .004) return;
    const s = c.createBufferSource(), G = c.createGain(); s.buffer = k.b; s.playbackRate.value = o.rate ?? 1; G.gain.value = g; let e: AudioNode = s; if (f) { const q = c.createBiquadFilter(); q.type = 'lowpass'; q.frequency.value = f; q.Q.value = .3; e = e.connect(q); } if (pan && c.createStereoPanner) { const p = c.createStereoPanner(); p.pan.value = pan; e = e.connect(p); } e.connect(G).connect(bus ?? (o.inside ? this.cab : this.fx)); s.start(now + dl); s.onended = () => { s.disconnect(); G.disconnect(); };
  }
  /** an endless sound by name; made when first needed, silent at gain 0 */
  private h(id: string, n: string, bus: AudioNode, g: number, r = 1, tc = .06, lp = 0) { let x = this.hum.get(id); if (!x) { if (g < .002) return; const k = this.bank.get(n); if (!k) return; x = new Hum(this.c!, k, bus, lp); this.hum.set(id, x); } x.g.set(g, tc); if (g > .001) x.r.set(r, tc); if (lp && x.f) x.f.set(lp, tc); }
  private hush() { for (const x of this.hum.values()) x.off(); this.hum.clear(); this.motor?.end(); this.motor = null; this.mId = ''; }
  // ------------------------------------------------------------------ every picture
  update(dt: number) {
    const c = this.c; if (!c || c.state !== 'running' || !dt) return; this.t += dt; const G = this.G, r = G.cur, live = this.live() && !G.paused; this.game.set(live ? 1 : 0, live ? .25 : .12); this.lv!.mus.set(this.title() ? 1 : 0, .8);
    if (r !== this.cur) { this.hush(); this.cur = r; this.d0 = 0; this.vr = 0; const s = this.s; s.wreck = false; s.on = false; s.warn = ''; s.mach = 0; if (r?.kind === 'plane') { const p = (r as PlaneRide).p; s.g = p.gear; s.f = p.c.f; s.wow = p.wow; s.sb = p.brk; s.wreck = p.wreck; s.up = 0; s.hot = 0; } }
    if (!r) return; const v = r.v, dx = v.x - cam.x, dy = v.y - cam.y, dz = v.z - cam.z, d = Math.hypot(dx, dy, dz), inside = G.rig.view === 'cockpit'; const jump = Math.abs(d - this.d0) > 40 || !this.d0, q = jump ? 0 : (d - this.d0) / dt; this.d0 = d; this.vr += (clamp(q, -330, 330) - this.vr) * Math.min(1, dt * 9); if (jump) this.vr = 0; const pass = G.rig.view === 'pass', dop = pass ? clamp(C0 / (C0 + this.vr), .55, 1.8) : 1;
    const own = r.kind === 'plane' ? 6 + r.dim[2] * 1.5 : 9 + r.dim[2], far = clamp(own / Math.max(own, d), 0, 1); // everything the machine makes: distance, air, and the walls around the driver
    this.lp.set(inside ? (r.kind === 'plane' ? 1500 : (r as CarRide).spec.snd === 'f1' || (r as CarRide).spec.snd === 'v6t' ? 6000 : 1150) : clamp(20000 / (1 + Math.max(0, d - own) / 330), 500, 20000), .05); this.lg.set(inside ? .62 : 1, .05);
    if (r.kind === 'car') this.car(r as CarRide, dt, inside, far, dop); else if (r.kind === 'plane') this.plane(r as PlaneRide, dt, inside, far, dop, d, dx, dy, dz); this.place(dt, r);
  }
  // ------------------------------------------------------------------ road
  private car(r: CarRide, dt: number, inside: boolean, far: number, dop: number) {
    const k = r.car, s = this.s, sp = r.spec, id = sp.snd in VOICES ? sp.snd : ''; const V0 = Math.abs(r.b.fwd), v = r.b.speed; if (id && this.mId !== r.id) { this.mId = r.id; void job('motor', id, opMotor).then((L) => { if (this.cur === r && this.c) { this.motor?.end(); this.motor = new Motor(this.c, L as Loop[], this.eng, 2); if (this.live()) this.shot('start_car', { gain: .7 }, this.eng); } }); }
    const gT = k.gT, cut = k.cut > 0, pull = cut || gT > 0 ? .02 : k.thr; const boost = clamp(k.boost ?? 0, 0, 1.4); const idle = k.on ? 1 : 0; if (this.motor) { const cr = sstep(sp.idle * .3, sp.idle * .7, k.rpm) * idle; this.motor.out.gain.setTargetAtTime(cr * far * .9, this.c!.currentTime, .05); this.motor.run(Math.max(sp.idle * .5, k.rpm), Math.max(pull, k.thr > .02 && k.rpm < sp.idle * 1.3 ? .25 : 0), dop, dt, sp.turbo ? boost * clamp(k.rpm / sp.lim, 0, 1) : 0, /^(f1|v6t|v8r|v10)$/.test(id) ? V0 * 42 : 0); }
    if (s.gT <= 0 && gT > 0) this.shot('shift', { gain: .35 + .4 * k.thr, rate: .92 + Math.random() * .16, inside }); s.gT = gT; if (sp.turbo && s.thr > .55 && k.thr < .25 && s.boost > .45) this.shot('bov', { gain: .5 * clamp(s.boost, 0, 1), rate: .92 + Math.random() * .2 }, this.eng); if (s.thr > .7 && k.thr < .1 && k.rpm > sp.lim * .62 && /^(flat6|v8r|f1|v6t|v10|i4t|v8t)$/.test(id) && Math.random() < .75) this.shot('pops', { gain: (id === 'v8t' ? .3 : .55) * clamp(k.rpm / sp.lim, 0, 1), rate: .9 + Math.random() * .3 }, this.eng); s.thr += (k.thr - s.thr) * Math.min(1, dt * 14); s.boost += (boost - s.boost) * Math.min(1, dt * 14);
    // tyres
    let sq = 0, lo = 0, ro = 0, lat = 0; const m = k.b.m * 9.81 / 4; for (let i = 0; i < 4; i++) { const q = k.w[i]; if (!q.on) { this.pk[i] = 0; continue; } const F = SURF[q.surf], ld = clamp(q.Fz / m, 0, 2.2), ss = Math.hypot(q.w * q.s.R - q.vx, q.vy); const hard = 1 - F.loose; if (hard > .4) { const x = sstep(.72, 1.9, q.slip) * sstep(.5, 3.5, ss) * hard * Math.sqrt(ld); sq += x; lat += x * ss; } lo += F.loose * ld * (clamp(V0 / 26, 0, 1) * .55 + clamp(ss / 9, 0, 1) * .8); ro += hard * ld * (.6 + F.amp * 90); if (this.pk[i] > 1.3 && this.t > s.tT) { const a = clamp((this.pk[i] - 1.3) / 3, 0, 1); s.tT = this.t + .13; this.shot('thump', { gain: .1 + .95 * a, rate: 1.2 - .32 * a + Math.random() * .1, inside }); } this.pk[i] = 0; }
    const wetT = 1 - .6 * (k.w[0].wet || 0); this.h('sq', 'squeal', this.fx, clamp(sq * .42, 0, 1) * far * wetT, (sq > .01 ? clamp(.86 + lat / sq * .02, .82, 1.25) : 1) * dop, .05); this.h('lo', 'gravel', this.fx, clamp(lo * .3, 0, 1.1) * far, .8 + clamp(V0 / 60, 0, .6), .07); this.h('ro', 'road', this.fx, clamp(ro * .25, 0, 1.6) * Math.pow(clamp(V0 / 48, 0, 1.4), 1.25) * (inside ? 1.5 : .75) * far, .72 + clamp(V0 / 70, 0, .8), .08); this.h('wi', 'wind', this.fx, Math.pow(clamp(v / 78, 0, 1.3), 2) * (inside ? 1.1 : .9), .8 + clamp(v / 110, 0, .8), .1);
    // knocks and scraping
    let hv = 0, hx = 0, hy = 0, hz = 0, n = 0; for (const h of r.hits) { n++; if (h.v > hv) { hv = h.v; hx = h.x; hy = h.y; hz = h.z; } } if (hv > .9) { const a = clamp(hv / 13, 0, 1); this.shot(hv > 7 ? 'crash2' : hv > 2.4 ? 'crash1' : 'bump1', { gain: .25 + .95 * a, rate: 1.12 - .22 * a + Math.random() * .08, at: [hx, hy, hz], ref: 14 }); if (hv > 9) this.shot('glass', { gain: .7 * a, at: [hx, hy, hz], ref: 14, delay: .03 }); } s.scr = Math.max(s.scr - dt * 5, n ? clamp(v / 14, 0, 1) : 0); this.h('scr', 'scrape', this.fx, s.scr * far, .85 + s.scr * .3, .04); this.h('horn', 'horn', this.fx, r.horn ? .9 * far : 0, r.spec.id === 'ghost' || r.spec.id === 'gls' ? .84 : /^(kei|ray|goblin)$/.test(r.spec.id) ? 1.22 : 1, .012);
  }
  // ------------------------------------------------------------------ air
  private plane(r: PlaneRide, dt: number, inside: boolean, far: number, dop: number, d: number, dx: number, dy: number, dz: number) {
    const p = r.p, s = this.s, E = r.s.eng, t = E[0].t, b = r.b; let n = 0, ab = 0, rpm = 0; for (const e of p.e) { n += e.n; ab += e.ab; rpm += e.rpm; } n /= p.e.length; ab /= p.e.length; rpm /= p.e.length; const k = p.e.length > 1 ? 1 : .86;
    // a jet howls ahead and roars behind: where are we?
    F.set(-b.R[2], -b.R[5], -b.R[8]); const cs = d > 1 ? -(dx * F.x + dy * F.y + dz * F.z) / d : 0, ahead = inside ? .55 : sstep(-.35, .85, cs), aft = inside ? .8 : lerp(1, .5, sstep(-.5, .7, cs)); const dry = Math.pow(clamp((n - .3) / .7, 0, 1), 1.5), rev = p.revOn ? .5 : 0; s.hot += (Math.max(ab, dry * .4) - s.hot) * Math.min(1, dt / 5); const away = (1 - .42 * sstep(90, 330, p.V)) * (1 - .3 * s.hot), wob = 1 + .07 * Math.sin(this.t * 5.3) * Math.sin(this.t * 2.1 + 1);
    if (t === 'prop') {
      if (this.mId !== r.id) { this.mId = r.id; void job('motor', 'fly4', opMotor).then((L) => { if (this.cur === r && this.c) { this.motor?.end(); this.motor = new Motor(this.c, L as Loop[], this.eng, 0); } }); } const run = sstep(180, 420, rpm); if (this.motor) { this.motor.out.gain.setTargetAtTime(run * far * .44 * (1 - .3 * s.hot), this.c!.currentTime, .06); this.motor.run(Math.max(300, rpm), p.thr, dop, dt, 0, 0); } const c = sstep(1000, 1900, rpm); this.h('pr', 'prop', this.eng, c * far * (.38 + .36 * p.thr) * (1 - .3 * s.hot), clamp(rpm / 2300, .5, 1.3) * dop, .05); this.h('pi', 'prop_idle', this.eng, (1 - c) * run * far * .75, clamp(rpm / 720, .55, 1.9) * dop, .05);
    } else {
      const fan = t === 'fan' || t === 'cs'; this.h('ji', 'jet_idle', this.eng, (.95 - .6 * dry) * sstep(.06, .24, n) * far * (.55 + .55 * ahead), (.72 + .62 * n) * dop, .08); this.h('jm', 'jet_mil', this.eng, clamp(dry + rev, 0, 1) * k * aft * far * away * (fan ? .55 : .95), (.7 + .34 * n) * dop, .08); this.h('w1', 'whine', this.eng, (.12 + .5 * n * n) * sstep(.05, .2, n) * ahead * far * (fan ? .5 : .62), (.42 + .62 * n) * dop, .09); if (p.e.length > 1) this.h('w2', 'whine', this.eng, (.1 + .4 * n * n) * sstep(.05, .2, n) * ahead * far * (fan ? .4 : .5), (.42 + .62 * n) * 1.0057 * dop, .09);
      if (fan) this.h('fan', 'fan', this.eng, (.2 + .8 * n) * sstep(.05, .2, n) * far * .8, (.55 + .5 * n) * dop, .08); if (ab > .01 || this.hum.has('ab')) this.h('ab', 'ab', this.eng, Math.pow(clamp(ab, 0, 1), .6) * k * aft * far * 1.2 * away * wob, (.95 + .07 * ab + .015 * Math.sin(this.t * 7)) * dop, .06);
    }
    const q = clamp(p.ias / 340, 0, 1.4), air = sstep(8, 40, p.ias); this.h('wi', 'wind', inside ? this.cab : this.fx, (Math.pow(q, 1.35) * 1.5 + .1 * air + p.brk * q * .6 + (p.gear > .05 && !r.s.fixed ? p.gear * q * .5 : 0)) * (inside ? .55 : .9), .72 + .55 * q, .1, 500 + 9000 * Math.pow(q, 1.1)); this.h('cab', 'cabin', this.cab, inside ? .8 : 0, 1, .15); const sh = clamp((p.stall - .12) / .7, 0, 1) * sstep(12, 45, p.ias); this.h('bu', 'buffet', this.fx, sh * 1.1 + p.brk * q * .35, .85 + .3 * q, .07);
    // undercarriage, flaps
    const gv = Math.abs(p.gear - s.g) / dt, moving = !r.s.fixed && gv > .01; this.h('gm', 'gear_move', this.cab, moving ? (inside ? 1.1 : .7) : 0, 1, .06); if (!r.s.fixed && ((p.gear >= 1 && s.g < 1) || (p.gear <= 0 && s.g > 0))) this.shot('gear_lock', { gain: inside ? 1 : .75, inside: true }); s.g = p.gear; const fv = Math.abs(p.c.f - s.f) / dt; this.h('fl', 'flap', this.cab, fv > .004 ? (inside ? 1 : .5) : 0, 1, .06); s.f = p.c.f;
    // ground
    if (p.wow) s.wowT += dt; if (p.wow && !s.wow && s.up > .7) { const w = clamp(-s.vy / 3.2, 0, 1); if (p.gs > 14) this.shot(Math.random() < .5 && this.bank.has('chirp2') ? 'chirp2' : 'chirp1', { gain: clamp(.35 + .5 * w + p.gs / 260, 0, 1.2) * far, rate: clamp(1.28 - r.b.m / 90000 - .1 * w, .72, 1.3) + Math.random() * .06 }); if (w > .1) this.shot('thump', { gain: .3 + 1.1 * w, rate: .86 - .26 * w }); } if (!p.wow) { s.vy = b.vy; s.wowT = 0; s.up += dt; } else if (s.wowT > .3) s.up = 0; s.wow = p.wow; this.h('rl', 'roll', this.fx, p.wow ? Math.pow(clamp(p.gs / 78, 0, 1.2), .8) * .95 : 0, .62 + clamp(p.gs / 110, 0, .8), .07); this.h('sk', 'squeal', this.fx, p.wow && p.gs > 4 && !p.wreck ? clamp(p.w.reduce((a, w) => a + sstep(1, 2.2, w.slip) * (w.on ? 1 : 0), 0) / p.w.length, 0, 1) * .5 * far : 0, .8, .05);
    // damage
    let sc = 0; for (const x of p.bangs) { if (x.k === 9) { sc = 1; continue; } const a = clamp(x.v / 16, 0, 1), at = [x.x, x.y, x.z]; if (x.k === 6) this.shot('splash', { gain: .4 + .8 * a, at, ref: 40 }); else if (x.v > .8) this.shot(x.v > 5 ? 'crash2' : 'crash1', { gain: .35 + .9 * a, rate: 1 - .2 * a, at, ref: 40 }); } s.scr = Math.max(s.scr - dt * 4, sc); this.h('scr', 'scrape', this.fx, s.scr * clamp(p.gs / 30, 0, 1) * far, .8, .04); if (p.wreck && !s.wreck) { this.shot('boom1', { gain: 1.15, at: [b.px, b.py, b.pz], ref: 90 }); void this.load(1); } s.wreck = p.wreck; this.h('fire', 'fire', this.fx, p.wreck || p.burning ? .9 * far : 0, 1, .3);
    // the shock wave, heard by anyone watching from outside
    if (p.mach >= 1 && s.mach < 1 && s.mach > .8 && !inside) this.shot('sonic', { gain: .9 }); s.mach = p.mach;
    // warnings are inside the helmet
    const w = this.live() ? r.warn : ''; s.wt += dt; this.h('st', t === 'prop' ? 'stall_horn' : 'tone_over', this.cab, w === '실속' ? (t === 'prop' ? .55 : .4) : 0, 1, .012); this.h('pu', 'tone_warn', this.cab, w === '기수 올려' ? .6 : 0, 1, .012); this.h('ov', 'tone_over', this.cab, w === '과속' || w === '기어 과속' ? .35 : 0, .84, .012); if (w && w !== s.warn && !/실속|기수|과속/.test(w)) this.shot('ui_warn', { inside: true, gain: .9 }); if (w === '엔진 화재' && s.wt > 1.6) { s.wt = 0; this.shot('ui_warn', { inside: true, gain: .8 }); } s.warn = w;
  }
  // ------------------------------------------------------------------ the place
  private place(dt: number, r: Ride) {
    const E = this.env, T = this.G.e.terrain; this.eT -= dt; if (this.eT < 0) { this.eT = .5; const x = cam.x, z = cam.z, m = this.mask, h = Math.max(0, cam.y - Math.max(0, T.height(x, z))); T.mask(x, z, m); const up = 1 / (1 + Math.pow(h / 160, 2)), low = 1 / (1 + Math.pow(h / 45, 2)), land = m.sd > 0 ? 1 : 0; E.city = land * (1 - m.veg) * (1 - m.tree) * up; E.wood = land * m.tree * low; E.sea = (m.sd < 0 ? .7 : sstep(180, 10, m.sd)) * low; } const q = 1 - .8 * sstep(6, 60, r.b.speed);
    this.h('a1', 'city', this.amb, E.city * q, 1, .6); this.h('a2', 'sea', this.amb, E.sea * q, 1, .6); this.h('a3', 'woods', this.amb, E.wood * q, 1, .6);
  }
}
