import type { Dest } from '../ui/app';
/** Phones end a page without a word when memory runs short, take the graphics away, or throw a page out while the player is elsewhere. A few lines in this browser remember where the player was, so that the game opens there again, lighter if it was too heavy. */
const KEY = 'orbit.live.1', LEAN = 'orbit.lean.1';
export interface Trip { d: Dest & { id: string }; /** how it ended: by itself, left by the player, graphics lost, restarted on purpose */ why: 'cut' | 'left' | 'gl' | 'again'; ago: number }
interface Rec { t: number; d: Trip['d'] | null; end: 0 | 1 | 2 | 3; n: number }
const read = <T,>(k: string): T | null => { try { return JSON.parse(localStorage.getItem(k) || 'null'); } catch { return null; } }, write = (k: string, v: unknown) => { try { if (v === null) localStorage.removeItem(k); else localStorage.setItem(k, JSON.stringify(v)); } catch { /* private mode */ } };
/** 0 normal, 1 a little lighter, 2 as light as it gets. Forgotten after three days */
export let lean = 0; let cuts = 0;
/** what the last visit left behind. A page cut off twice in a row at the same place does not go back there */
export function revive(): Trip | null {
  const l = read<{ n: number; at: number }>(LEAN); if (l && Date.now() - l.at < 2592e5) lean = Math.min(2, l.n); const r = read<Rec>(KEY); write(KEY, null); if (!r || !r.d || !Number.isFinite(r.d.x) || !Number.isFinite(r.d.z)) return null; const ago = (Date.now() - r.t) / 1000; if (ago < 0 || ago > 2700) return null;
  const why = (['cut', 'left', 'gl', 'again'] as const)[r.end] ?? 'cut'; if (why === 'cut' || why === 'gl') { cuts = (r.n || 0) + 1; lean = Math.min(2, lean + 1); write(LEAN, { n: lean, at: Date.now() }); if (cuts > 2) return null; } return { d: r.d, why, ago };
}
export class Guard {
  private at = 0; private end: Rec['end'] = 0; private last: Trip['d'] | null = null; private t0 = performance.now();
  /** snap: where the player is, or nothing while there is no trip to go back to */
  constructor(cv: HTMLCanvasElement, private snap: () => { d?: Trip['d'] }, private curtain: (t: string) => void) {
    const left = () => { if (this.end < 2) this.end = 1; this.save(); }, here = () => { if (this.end === 1 && !document.hidden) { this.end = 0; this.save(); } };
    document.addEventListener('visibilitychange', () => (document.hidden ? left() : here())); addEventListener('pagehide', left); addEventListener('pageshow', here);
    cv.addEventListener('webglcontextlost', (e) => { e.preventDefault(); if (this.end >= 2) return; this.end = 2; this.save(); this.reload('화면을 다시 켜는 중'); });
  }
  private save() { const d = this.snap().d ?? this.last; if (this.end !== 0 || d) write(KEY, d ? ({ t: Date.now(), d, end: this.end, n: performance.now() - this.t0 > 120000 ? 0 : cuts } satisfies Rec) : null); }
  /** once in a while, while a trip goes on */
  tick() { const n = performance.now(); if (n - this.at < 2500 || this.end) return; this.at = n; const d = this.snap().d ?? null; if (!d && !this.last) return; this.last = d; if (d) this.save(); else write(KEY, null); }
  /** starts the page over and comes back to the same place, for settings that need it */
  restart() { this.end = 3; this.save(); this.reload('다시 시작하는 중'); }
  private reload(t: string) { this.curtain(t); setTimeout(() => { try { location.reload(); } catch { /* not allowed here */ } setTimeout(() => this.curtain('새로 고침해 주세요'), 6000); }, 350); }
}
