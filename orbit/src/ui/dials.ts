import { clamp } from '../game/body';
import { box, glow, GRN, odo, RED, word, YEL } from './green';
import type { Dash } from './gauge';
import { AMB, BONE, INK, OK, SKY, VER, bone, ink, text } from './ink';
/** The other road instruments a driver can choose: a round dial with a real needle, the green numbers of the flight display, and hardly anything at all. Each keeps its own small memory for the needle. */
type G2 = CanvasRenderingContext2D;
export interface Face { W: number; H: number; draw(g: G2, s: Dash, dt: number): void }
const step = (m: number) => [10, 20, 30, 40, 50, 60, 80].find((q) => m / q <= 8.4) || 100;
/** half a round instrument: road speed on the outside, revs in a ring of light inside it, the gear on the hub */
export class Dial implements Face {
  W = 196; H = 112; private v = 0; private r = 0; private bg: HTMLCanvasElement | null = null; private key = ''; private t = 0;
  private ang(u: number) { return Math.PI * (.965 + 1.07 * u); }
  /** everything that stands still is painted once */
  private plate(s: Dash, px: number) {
    const k = [s.top, s.unit, s.max, s.red, px].join(); if (k === this.key && this.bg) return this.bg; this.key = k; const c = (this.bg = document.createElement('canvas')); c.width = Math.round(this.W * px); c.height = Math.round(this.H * px); const g = c.getContext('2d')!; g.scale(px, px); const X = 98, Y = 94, R = 92, a0 = Math.PI * .94, a1 = Math.PI * 2.06, arc = (r: number, a: number, b: number) => { g.beginPath(); g.arc(X, Y, r, a, b); };
    { const f = g.createRadialGradient(X, Y - 10, 10, X, Y, R); f.addColorStop(0, 'rgba(44,51,63,.95)'); f.addColorStop(.62, 'rgba(18,22,29,.95)'); f.addColorStop(1, 'rgba(7,9,12,.96)'); arc(R - 1, a0, a1); g.closePath(); g.fillStyle = f; g.fill(); } { const f = g.createLinearGradient(6, 0, 190, 60); f.addColorStop(0, '#6E737B'); f.addColorStop(.3, '#FFFFFF'); f.addColorStop(.46, '#8B9098'); f.addColorStop(.7, '#E9E6DF'); f.addColorStop(1, '#4C5057'); arc(R - 1.6, a0, a1); g.strokeStyle = f; g.lineWidth = 3.2; g.stroke(); arc(R - 3.8, a0, a1); g.strokeStyle = 'rgba(0,0,0,.7)'; g.lineWidth = 1.2; g.stroke(); }
    const st = step(s.top); g.textAlign = 'center'; g.textBaseline = 'middle'; for (let v = 0; v <= s.top + .01; v += st / 4) { const a = this.ang(v / s.top), big = Math.abs(v / st - Math.round(v / st)) < .01, mid = Math.abs(v / st * 2 - Math.round(v / st * 2)) < .01, l = big ? 10 : mid ? 7 : 4.4, C = Math.cos(a), N = Math.sin(a); g.beginPath(); g.moveTo(X + C * (R - 6), Y + N * (R - 6)); g.lineTo(X + C * (R - 6 - l), Y + N * (R - 6 - l)); g.strokeStyle = big ? BONE : bone(.55); g.lineWidth = big ? 2 : 1; g.stroke(); if (big) { g.font = '600 10.5px Sai, sans-serif'; g.fillStyle = BONE; g.fillText(String(Math.round(v)), X + C * (R - 25), Y + N * (R - 25)); } }
    const rk = s.red / s.max; arc(55, this.ang(0), this.ang(1)); g.strokeStyle = 'rgba(244,241,234,.13)'; g.lineWidth = 5; g.stroke(); arc(55, this.ang(rk), this.ang(1)); g.strokeStyle = 'rgba(255,75,43,.55)'; g.stroke(); { const f = g.createLinearGradient(0, 2, 0, 58); f.addColorStop(0, 'rgba(255,255,255,.16)'); f.addColorStop(1, 'rgba(255,255,255,0)'); g.beginPath(); g.arc(X, Y, R - 5, Math.PI * 1.1, Math.PI * 1.9); g.quadraticCurveTo(X, 40, X + (R - 5) * Math.cos(Math.PI * 1.1), Y + (R - 5) * Math.sin(Math.PI * 1.1)); g.fillStyle = f; g.fill(); } return c;
  }
  draw(g: G2, s: Dash, d: number) {
    const X = 98, Y = 94, px = g.getTransform().a; this.v += (Math.min(s.v, s.top * 1.03) - this.v) * Math.min(1, d * 14); this.r += (s.rpm - this.r) * Math.min(1, d * 26); this.t += d; g.drawImage(this.plate(s, px), 0, 0, this.W, this.H); const u = clamp(this.r / s.max, 0, 1), hot = this.r > s.red * .97;
    if (u > .01) { const f = g.createLinearGradient(43, 0, 153, 0); f.addColorStop(0, BONE); f.addColorStop(.62, AMB); f.addColorStop(.86, VER); g.beginPath(); g.arc(X, Y, 55, this.ang(0), this.ang(u)); g.strokeStyle = f; g.lineWidth = 5; g.stroke(); const a = this.ang(u); g.beginPath(); g.moveTo(X + Math.cos(a) * 50, Y + Math.sin(a) * 50); g.lineTo(X + Math.cos(a) * 60.5, Y + Math.sin(a) * 60.5); g.strokeStyle = '#fff'; g.lineWidth = 2; g.stroke(); }
    if (s.boost > .02) { g.beginPath(); g.arc(X, Y, 49.6, this.ang(0), this.ang(.5 * clamp(s.boost, 0, 1))); g.strokeStyle = SKY; g.lineWidth = 1.8; g.stroke(); }
    g.textAlign = 'center'; g.textBaseline = 'alphabetic'; g.font = '800 30px Sai, sans-serif'; text(g, String(Math.round(s.v)), X, 66, BONE, .7); g.font = '600 9px Sai, sans-serif'; text(g, s.unit, X, 75.5, bone(.7), .4);
    { const a = this.ang(this.v / s.top), C = Math.cos(a), N = Math.sin(a), tip = 80, w = 2.5, q = (o: number) => { g.beginPath(); g.moveTo(X + C * 19 - N * w + o, Y + N * 19 + C * w + o); g.lineTo(X + C * tip - N * .7 + o, Y + N * tip + C * .7 + o); g.lineTo(X + C * tip + N * .7 + o, Y + N * tip - C * .7 + o); g.lineTo(X + C * 19 + N * w + o, Y + N * 19 - C * w + o); g.closePath(); }; q(1.8); g.fillStyle = 'rgba(0,0,0,.45)'; g.fill(); g.beginPath(); g.moveTo(X + C * 26, Y + N * 26); g.lineTo(X + C * tip, Y + N * tip); g.strokeStyle = 'rgba(255,75,43,.28)'; g.lineWidth = 7; g.stroke(); q(0); g.fillStyle = VER; g.fill(); g.beginPath(); g.moveTo(X + C * 24, Y + N * 24); g.lineTo(X + C * (tip - 4), Y + N * (tip - 4)); g.strokeStyle = 'rgba(255,214,196,.85)'; g.lineWidth = .9; g.stroke(); }
    { const f = g.createLinearGradient(X - 18, Y - 18, X + 14, Y + 18); f.addColorStop(0, '#767C85'); f.addColorStop(.4, '#2A2E35'); f.addColorStop(1, '#0B0D11'); g.beginPath(); g.arc(X, Y, 17.5, 0, 7); g.fillStyle = f; g.fill(); g.strokeStyle = hot ? VER : '#C9C5BC'; g.lineWidth = 1.5; g.stroke(); g.font = '800 24px Sai, sans-serif'; g.textBaseline = 'middle'; g.fillStyle = hot && (this.t * 14 | 0) % 2 ? VER : BONE; g.fillText(s.gear, X, Y + 1.2); }
    g.font = '800 10px Sai, sans-serif'; const L: [string, number][] = [['ABS', s.abs], ['TCS', s.tcs], ['ESC', s.esc]], P = [[36, 101], [160, 101], [160, 88]]; L.forEach(([n, w], i) => { if (w === 2) text(g, n, P[i][0], P[i][1], AMB, .6); }); if (s.hb) { g.beginPath(); g.arc(36, 87, 5.5, 0, 7); g.strokeStyle = VER; g.lineWidth = 1.5; g.stroke(); g.fillStyle = VER; g.fillText('P', 36, 87.6); }
  }
}
/** the numbers of the flight display, for the road */
export class Phosphor implements Face {
  W = 206; H = 62; private r = 0;
  draw(g: G2, s: Dash, d: number) {
    this.r += (s.rpm - this.r) * Math.min(1, d * 28); const u = clamp(this.r / s.max, 0, 1), rk = s.red / s.max, x0 = 92, x1 = 202, X = (v: number) => x0 + (x1 - x0) * v, Y = 45; box(g, 3, 68, 81, 40, 18, false); odo(g, s.v, 63, 41, 29, 1, 1, GRN); g.textBaseline = 'middle'; g.font = '600 11px Sai, sans-serif'; g.textAlign = 'left'; word(g, s.unit.toUpperCase(), 4, 13);
    g.beginPath(); g.moveTo(x0, Y); g.lineTo(x1, Y); const n = s.max / 1000, e = n > 11 ? 2 : 1; for (let k = 0; k <= n; k += e / 2) { g.moveTo(X(k / n), Y); g.lineTo(X(k / n), Y - (Number.isInteger(k / e) ? 8 : 4.4)); } glow(g, GRN, 1.3, .3); g.beginPath(); g.moveTo(X(rk), Y); g.lineTo(x1, Y); glow(g, RED, 2.6, .2); if (u > .005) { g.beginPath(); g.moveTo(x0, Y + 4.4); g.lineTo(X(u), Y + 4.4); glow(g, u > rk * .96 ? RED : GRN, 3.6, .2); } g.beginPath(); g.moveTo(X(u), Y - 2); g.lineTo(X(u) - 4, Y - 9.5); g.lineTo(X(u) + 4, Y - 9.5); g.closePath(); g.fillStyle = u > rk * .96 ? RED : GRN; g.fill();
    g.font = '600 9.5px Sai, sans-serif'; g.textAlign = 'center'; for (let k = 2; k < n; k += n > 9 ? 4 : 2) word(g, String(k), X(k / n), Y + 13, k / n >= rk ? RED : GRN);
    g.beginPath(); g.rect(x0, 5, 21, 23); g.fillStyle = 'rgba(0,14,8,.62)'; g.fill(); glow(g, GRN, 1.3, .3); g.font = '800 20px Sai, sans-serif'; g.fillStyle = GRN; g.fillText(s.gear, x0 + 10.6, 17.4); g.font = '600 11px Sai, sans-serif'; g.textAlign = 'left'; let x = x0 + 29; for (const [t, w] of [['ABS', s.abs], ['TCS', s.tcs], ['ESC', s.esc]] as [string, number][]) { if (w === 2) word(g, t, x, 17, YEL); x += 24; } if (s.hb) word(g, 'P', x + 2, 17, RED);
  }
}
/** a number and a line */
export class Slim implements Face {
  W = 146; H = 50; private r = 0;
  draw(g: G2, s: Dash, d: number) {
    this.r += (s.rpm - this.r) * Math.min(1, d * 28); const u = clamp(this.r / s.max, 0, 1), rk = s.red / s.max; g.textBaseline = 'alphabetic'; g.textAlign = 'left'; g.font = '800 45px Sai, sans-serif'; const t = String(Math.round(s.v)), w = g.measureText(t).width; text(g, t, 2, 38, BONE, .5); g.font = '600 12px Sai, sans-serif'; text(g, s.unit, 7 + w, 38, bone(.82), .4); g.font = '800 22px Sai, sans-serif'; g.textAlign = 'right'; text(g, s.gear, 142, 38, u > rk * .97 ? VER : BONE, .5); const L = [s.abs === 2 && 'ABS', s.tcs === 2 && 'TCS', s.esc === 2 && 'ESC', s.hb && 'P'].filter(Boolean) as string[]; g.font = '800 10.5px Sai, sans-serif'; if (L.length) text(g, L.join(' '), 142, 16, AMB, .5);
    g.fillStyle = ink(.4); g.fillRect(2, 43.6, 141, 4.2); g.fillStyle = bone(.3); g.fillRect(2.6, 44.4, 139.8, 2.6); g.fillStyle = 'rgba(255,75,43,.7)'; g.fillRect(2.6 + 139.8 * rk, 44.4, 139.8 * (1 - rk), 2.6); g.fillStyle = u > rk * .97 ? VER : BONE; g.fillRect(2.6, 44.4, 139.8 * u, 2.6);
  }
}
void INK; void OK;
