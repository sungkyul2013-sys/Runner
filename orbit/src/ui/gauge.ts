import { clamp } from '../game/body';
import { AMB, BONE, INK, Pad, SKY, VER, bone, plate, text } from './ink';
/** Road instruments in the language of the title: a hatched line of revs, the gear on a slanted plate, one big number. Lamps for the aids appear only while they act. */
export interface Dash { v: number; unit: string; rpm: number; idle: number; red: number; max: number; gear: string; thr: number; brk: number; boost: number; abs: number; tcs: number; esc: number; ev: boolean; hb: boolean; man: boolean }
export class Gauge {
  pad = new Pad(236, 82); c = this.pad.c; private rp = 0; private fl = 0; private on = [0, 0, 0]; private t = 0; private dt = 0;
  draw(s: Dash, dt: number) {
    this.t += dt; this.dt += dt; if (this.t < .015) return; const d = this.dt; this.t = 0; this.dt = 0; const g = this.pad.begin(), W = 236, max = Math.ceil(s.max / 1000) * 1000; this.rp += (s.rpm - this.rp) * Math.min(1, d * 28); const q = clamp(this.rp / max, 0, 1), hot = this.rp > s.red * .985, near = this.rp > s.red * .955; this.fl += d; const flash = near && (this.fl * 14 | 0) % 2 === 0;
    // revs: slanted ticks, taller at every thousand
    const N = 48, x0 = 8, w = W - 12, p = w / N, lit = q * N, rk = s.red / max; for (let i = 0; i < N; i++) { const u = i / N, big = Math.floor(u * max / 1000) !== Math.floor((u - 1 / N) * max / 1000) || i === 0, on = i < lit, red = u >= rk - .012; const X = x0 + i * p, h = big ? 11 : 8, y = 12 - h; g.fillStyle = flash ? VER : on ? (red ? VER : BONE) : red ? 'rgba(255,75,43,.42)' : bone(.26); g.beginPath(); g.moveTo(X + h * .25, y); g.lineTo(X + h * .25 + p * .56, y); g.lineTo(X + p * .56, 12); g.lineTo(X, 12); g.fill(); }
    if (s.boost >= 0) { g.fillStyle = bone(.2); g.fillRect(x0 - 1, 15, 74, 1.6); g.fillStyle = SKY; g.fillRect(x0 - 1, 15, 74 * clamp(s.boost, 0, 1), 1.6); }
    // gear
    plate(g, 8, 24, 42, 52, hot ? VER : BONE); g.fillStyle = INK; g.font = '800 43px Sai, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'alphabetic'; g.fillText(s.gear, 28.5, 65); if (s.man) { g.font = '600 11px Sai, sans-serif'; g.fillText('M', 16.5, 73.5); }
    // speed
    g.textAlign = 'right'; g.font = '800 68px Sai, sans-serif'; text(g, String(Math.round(s.v)), 167, 76, BONE, .42); g.textAlign = 'left'; g.font = '600 14px Sai, sans-serif'; text(g, s.unit, 173, 76, bone(.78), .4);
    // aids
    const L: [string, number, number][] = [['ABS', s.abs, 0], ['TCS', s.tcs, 1], ['ESC', s.esc, 2]]; g.textAlign = 'center'; g.textBaseline = 'middle'; g.font = '800 12px Sai, sans-serif'; let y = 24; for (const [t, v, i] of L) { this.on[i] = v === 2 ? 1 : Math.max(0, this.on[i] - d * 5); if (v < 0 || this.on[i] > .05) { if (v < 0) { text(g, t, 203, y + 7.5, bone(.42), .3); g.fillStyle = bone(.42); g.fillRect(190, y + 7, 26, 1.2); } else { plate(g, 187, y, 32, 14, VER); g.fillStyle = INK; g.fillText(t, 203, y + 7.5); } y += 17; } }
    if (s.hb && y < 60) { plate(g, 187, y, 32, 14, AMB); g.fillStyle = INK; g.font = '700 10.5px Pre, sans-serif'; g.fillText('핸드', 203, y + 7.5); }
  }
}
