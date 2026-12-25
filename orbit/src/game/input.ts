import { clamp } from './body';
/** One place for every way of steering: keys, gamepad and the touch controls. Buttons become actions, sticks and pedals stay analogue. */
export type Mode = 'foot' | 'car' | 'plane' | 'heli' | 'boat' | 'menu';
export type Act = 'enter' | 'cam' | 'reset' | 'map' | 'pause' | 'up' | 'down' | 'manual' | 'tc' | 'abs' | 'esc' | 'drift' | 'lights' | 'haz' | 'sigL' | 'sigR' | 'horn' | 'xray' | 'chassis' | 'drs' | 'rev' | 'data' | 'gear' | 'flap' | 'land' | 'flapU' | 'flapD' | 'sbrk' | 'pbrk' | 'level' | 'ap' | 'ab' | 'fire' | 'missile' | 'target' | 'hook' | 'jump' | 'photo' | 'garage' | 'look' | 'slow' | 'time' | 'hide' | 'opt' | 'optset' | 'fhud' | 'swap' | 'design' | 'dash' | 'again' | 'home' | 'repair' | 'lsd' | 'sassist';
const COMMON: Record<string, Act> = { KeyC: 'cam', KeyM: 'map', Escape: 'pause', KeyP: 'photo', KeyF: 'enter', KeyR: 'reset', KeyG: 'garage', KeyJ: 'hide', KeyO: 'opt', KeyK: 'swap' };
const KEYS: Record<Mode, Record<string, Act>> = {
  foot: { ...COMMON, KeyE: 'enter', Space: 'jump' }, menu: { Escape: 'pause' }, boat: { ...COMMON, KeyL: 'lights', KeyH: 'horn' },
  car: { ...COMMON, KeyE: 'up', KeyQ: 'down', KeyN: 'manual', KeyT: 'tc', KeyB: 'abs', KeyY: 'esc', KeyU: 'drift', KeyL: 'lights', KeyZ: 'haz', Comma: 'sigL', Period: 'sigR', KeyH: 'horn', KeyX: 'xray', KeyV: 'data' },
  plane: { ...COMMON, KeyG: 'gear', KeyV: 'flapD', KeyT: 'flapU', KeyB: 'sbrk', KeyN: 'pbrk', KeyX: 'level', KeyZ: 'ap', Tab: 'ab', Space: 'fire', Enter: 'missile', KeyY: 'target', KeyH: 'hook', KeyL: 'lights' }, heli: { ...COMMON, KeyX: 'level', Space: 'fire', KeyL: 'lights' } };
const PAD: Record<Mode, [number, Act][]> = { foot: [[3, 'enter'], [0, 'jump'], [9, 'pause'], [8, 'map']], menu: [[9, 'pause']], car: [[5, 'up'], [4, 'down'], [2, 'cam'], [3, 'enter'], [9, 'pause'], [8, 'map'], [12, 'data'], [13, 'reset'], [14, 'lights'], [15, 'drs']], plane: [[0, 'fire'], [1, 'missile'], [2, 'cam'], [3, 'enter'], [9, 'pause'], [8, 'map'], [12, 'flapU'], [13, 'flapD'], [14, 'gear'], [15, 'sbrk'], [11, 'target']], heli: [[2, 'cam'], [3, 'enter'], [9, 'pause'], [8, 'map']], boat: [[2, 'cam'], [3, 'enter'], [9, 'pause'], [8, 'map']] };
export interface Touch { on: boolean; thr: number; brk: number; steer: number; hb: number; analog: boolean; mx: number; my: number; run: number; pitch: number; roll: number; yaw: number; power: number; lift: number; horn: number }
const dz = (x: number, d = .07, e = 1.5) => { const a = Math.abs(x); return a < d ? 0 : Math.sign(x) * ((a - d) / (1 - d)) ** e; };
export class Input {
  mode: Mode = 'menu'; keys = new Set<string>(); touch: Touch = { on: false, thr: 0, brk: 0, steer: 0, hb: 0, analog: true, mx: 0, my: 0, run: 0, pitch: 0, roll: 0, yaw: 0, power: -1, lift: 0, horn: 0 }; /** camera drag since the last frame, pixels of a 1000 px screen */ look = { x: 0, y: 0, zoom: 0, idle: 9 }; pad: Gamepad | null = null; /** last device used */ dev: 'key' | 'pad' | 'touch' = 'key'; private q: Act[] = []; private down = new Map<number, boolean>(); locked = false;
  constructor(public el: HTMLElement) {
    addEventListener('keydown', (e) => { const t = e.target as HTMLElement; if (t && /INPUT|SELECT|TEXTAREA/.test(t.tagName) && (t as HTMLInputElement).type !== 'range') return; if (/^(Arrow|Space|Tab)/.test(e.code) && this.mode !== 'menu') e.preventDefault(); this.dev = 'key'; if (e.repeat) return; this.keys.add(e.code); const a = KEYS[this.mode][e.code]; if (a) this.q.push(a); });
    addEventListener('keyup', (e) => this.keys.delete(e.code)); addEventListener('blur', () => this.keys.clear());
    let last: [number, number] | null = null; el.addEventListener('mousedown', (e) => { if (e.button === 0 || e.button === 2) last = [e.clientX, e.clientY]; }); addEventListener('mouseup', () => { last = null; }); el.addEventListener('contextmenu', (e) => e.preventDefault());
    addEventListener('mousemove', (e) => { const k = 1000 / Math.max(500, Math.min(innerWidth, innerHeight * 1.8)); if (document.pointerLockElement === el) this.drag(e.movementX * k, e.movementY * k); else if (last) { this.drag((e.clientX - last[0]) * k, (e.clientY - last[1]) * k); last = [e.clientX, e.clientY]; } });
    el.addEventListener('wheel', (e) => { this.look.zoom += e.deltaY * .001; e.preventDefault(); }, { passive: false });
  }
  drag(x: number, y: number) { this.look.x += x; this.look.y += y; this.look.idle = 0; }
  push(a: Act) { this.q.push(a); }
  take(): Act[] { const q = this.q; this.q = []; return q; }
  private k(...c: string[]) { for (const x of c) if (this.keys.has(x)) return 1; return 0; }
  /** once per frame, before anything reads the controls */
  poll(dt: number) {
    this.look.idle += dt; const l = typeof navigator.getGamepads === 'function' ? navigator.getGamepads() : []; this.pad = null; for (const p of l) if (p && p.connected && p.mapping === 'standard') { this.pad = p; break; } const p = this.pad; if (!p) return; const L = this.look;
    for (const [b, a] of PAD[this.mode]) { const d = !!p.buttons[b]?.pressed; if (d && !this.down.get(b)) { this.q.push(a); this.dev = 'pad'; } this.down.set(b, d); } const x = dz(p.axes[2] || 0, .12, 1.8), y = dz(p.axes[3] || 0, .12, 1.8); if (x || y) { L.x += x * dt * 900; L.y += y * dt * 600; L.idle = 0; }
  }
  private ax(i: number) { return this.pad ? dz(this.pad.axes[i] || 0) : 0; }
  private bt(i: number) { return this.pad ? this.pad.buttons[i]?.value || 0 : 0; }
  car() {
    const t = this.touch, st = this.k('KeyD', 'ArrowRight') - this.k('KeyA', 'ArrowLeft'), px = this.ax(0); let steer = st, an = false; if (!st && px) { steer = px; an = true; } if (!steer && t.steer) { steer = t.steer; an = t.analog; }
    return { thr: Math.max(this.k('KeyW', 'ArrowUp'), this.bt(7), t.thr), brk: Math.max(this.k('KeyS', 'ArrowDown'), this.bt(6), t.brk), steer: clamp(steer, -1, 1), hb: Math.max(this.k('Space'), this.bt(1), t.hb), analog: an, clutch: this.k('ShiftLeft') };
  }
  foot() { const t = this.touch; let x = this.k('KeyD', 'ArrowRight') - this.k('KeyA', 'ArrowLeft') + this.ax(0) + t.mx, y = this.k('KeyW', 'ArrowUp') - this.k('KeyS', 'ArrowDown') - this.ax(1) + t.my; const l = Math.hypot(x, y); if (l > 1) { x /= l; y /= l; } return { x, y, run: Math.max(this.k('ShiftLeft', 'ShiftRight'), this.bt(10), t.run, Math.min(1, l) > .92 && t.on && (t.mx || t.my) ? .5 : 0) }; }
  /** pitch: + nose up, roll: + right, yaw: + right, power: change per second */
  fly() { const t = this.touch; return { pitch: clamp(this.k('KeyS', 'ArrowDown') - this.k('KeyW', 'ArrowUp') + this.ax(1) + t.pitch, -1, 1), roll: clamp(this.k('KeyD', 'ArrowRight') - this.k('KeyA', 'ArrowLeft') + this.ax(0) + t.roll, -1, 1), yaw: clamp(this.k('KeyE') - this.k('KeyQ') + this.bt(5) - this.bt(4) + t.yaw, -1, 1), power: clamp(this.k('ShiftLeft', 'Equal') - this.k('ControlLeft', 'Minus') + this.bt(7) - this.bt(6) + t.lift, -1, 1), set: t.power, analog: !!(t.pitch || t.roll || this.ax(0) || this.ax(1)) }; }
}
