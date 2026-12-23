import { LIST, type Act } from './acts';
import type { CarRide } from './drive';
import type { PlaneRide } from './fly';
import type { Game } from './game';
import type { Score } from './pilot';
import { MACHINES } from './machines';
import { PLACES, placeAt } from './places';
import { D, keep } from './store';
import { clamp } from './body';
/** What moving around freely is worth: skills that chain into a score, speed traps on real roads, places seen for the first time, and the miles all of it earns. Nothing is ever locked behind them. */
const H = 1 / 240;
export interface Trap { id: string; n: string; x: number; z: number; yaw: number }
export const TRAPS: Trap[] = [
  { id: 'banpo', n: '반포대교', x: 38692, z: 12079, yaw: -21 }, { id: 'teheran', n: '테헤란로', x: 44172, z: 13459, yaw: 68 }, { id: 'sejong', n: '세종대로', x: 37207, z: 5955, yaw: 3 }, { id: 'olympic', n: '올림픽대로', x: 37901, z: 13632, yaw: 76 },
  { id: 'shinjuku', n: '신주쿠 도청로', x: -9084, z: -15766, yaw: -92 }, { id: 'marunouchi', n: '마루노우치', x: -1962, z: -15254, yaw: 16 }, { id: 'bay', n: '베이 브리지', x: 5255, z: 7180, yaw: 130 }, { id: 'oval', n: '고속 주회로', x: 6860, z: 364, yaw: 90 },
];
/** what the road and the sky call you, by miles */
const NAMES: [number, string][] = [[1, '첫걸음'], [3, '여행자'], [6, '길잡이'], [10, '항해사'], [15, '에이스'], [21, '개척자'], [28, '전설']];
export const level = (mi: number) => Math.floor(Math.sqrt(mi / 180)) + 1;
export const need = (l: number) => (l - 1) ** 2 * 180;
export const rank = (l: number) => { let n = NAMES[0][1]; for (const [a, b] of NAMES) if (l >= a) n = b; return n; };
const PTS: Record<string, number> = { S: 500, A: 340, B: 220, C: 120, D: 50 };
const G2: Record<string, number> = { S: 4, A: 3, B: 2, C: 1, D: 0 };
export interface Feat { id: string; n: string; s: string; k: 'air' | 'road' | 'all'; goal: number; v: () => number; u?: string; mi: number }
const cnt = (k: string) => D.n[k] || 0, seen = (c: string) => D.seen.filter((q) => MACHINES.find((m) => m.id === q)?.cat === c).length, been = (r: string) => D.been.filter((q) => REG[q] === r).length, graded = (f: (a: Act) => boolean, min = 0) => LIST.filter((a) => f(a) && D.gr[a.id] !== undefined && G2[D.gr[a.id]] >= min).length;
const REG: Record<string, string> = {}; for (const p of PLACES) REG[p.id || p.n] = p.x > 15000 ? 'seoul' : p.x < -15000 ? 'fuji' : 'tokyo';
export const FEATS: Feat[] = [
  { id: 'fly', n: '첫 비행', s: '활주로를 떠나 하늘로', k: 'air', goal: 1, v: () => cnt('to'), mi: 100 }, { id: 'land', n: '무사 귀환', s: '활주로에 내려앉기', k: 'air', goal: 1, v: () => cnt('land'), mi: 150 }, { id: 'soft', n: '깃털 착륙', s: '강하율 150 fpm 아래로 접지', k: 'air', goal: 1, v: () => cnt('soft'), mi: 250 }, { id: 'ports', n: '네 개의 공항', s: '하네다, 김포, 서울공항, 오시마에 착륙', k: 'air', goal: 4, v: () => D.ports.length, mi: 500 },
  { id: 'm1', n: '음속 돌파', s: '소리보다 빠르게', k: 'air', goal: 1, v: () => cnt('m1'), mi: 200 }, { id: 'm2', n: '마하 2', s: '소리의 두 배로', k: 'air', goal: 1, v: () => cnt('m2'), mi: 400 }, { id: 'high', n: '하늘의 끝', s: '고도 15 km까지', k: 'air', goal: 15, v: () => D.n.high || 0, u: 'km', mi: 300 }, { id: 'low', n: '낮고 빠르게', s: '45 m 아래로 모두 20 km', k: 'air', goal: 20, v: () => D.n.low || 0, u: 'km', mi: 300 },
  { id: 'bridge', n: '다리 밑으로', s: '서로 다른 다리 다섯 곳 아래로', k: 'air', goal: 5, v: () => D.brg.length, mi: 500 }, { id: 'air8', n: '모든 날개', s: '기체 여덟 종 타 보기', k: 'air', goal: 8, v: () => seen('air'), mi: 300 },
  { id: 'v300', n: '시속 300', s: '도로 위에서 300 km/h', k: 'road', goal: 300, v: () => Math.floor(D.n.vmax || 0), u: 'km/h', mi: 250 }, { id: 'jump', n: '날아오른 차', s: '한 번에 20 m 뛰기', k: 'road', goal: 20, v: () => D.n.jump || 0, u: 'm', mi: 250 }, { id: 'slide', n: '옆으로 달리기', s: '한 번에 드리프트 3,000점', k: 'road', goal: 3000, v: () => Math.round(D.n.slide || 0), mi: 250 }, { id: 'km', n: '백 킬로미터', s: '차로 모두 100 km', k: 'road', goal: 100, v: () => D.n.road || 0, u: 'km', mi: 400 },
  { id: 'trap', n: '속도 측정', s: '측정 구간 여덟 곳 모두', k: 'road', goal: 8, v: () => Object.keys(D.trap).length, mi: 300 }, { id: 'runs', n: '길을 아는 사람', s: '시티 런과 산길 여섯 개 완주', k: 'road', goal: 6, v: () => graded((a) => a.id.startsWith('run.')), mi: 500 }, { id: 'mail', n: '흘리지 않는 손', s: '배달 둘 모두 A 이상', k: 'road', goal: 2, v: () => graded((a) => a.id.startsWith('mail.'), 3), mi: 300 }, { id: 'test', n: '시험장 졸업', s: '시험장 활동 열세 개 기록', k: 'road', goal: 13, v: () => graded((a) => !!a.spot), mi: 600 }, { id: 'car13', n: '차고 정복', s: '자동차 열세 대 타 보기', k: 'road', goal: 13, v: () => seen('road'), mi: 300 },
  { id: 'seoul', n: '서울 유람', s: '서울의 이름난 곳 여덟 군데', k: 'all', goal: 8, v: () => been('seoul'), mi: 300 }, { id: 'tokyo', n: '도쿄 유람', s: '도쿄의 이름난 곳 여덟 군데', k: 'all', goal: 8, v: () => been('tokyo'), mi: 300 }, { id: 'fuji', n: '후지의 품', s: '후지와 하코네 네 군데', k: 'all', goal: 4, v: () => been('fuji'), mi: 300 }, { id: 's5', n: '다섯 개의 S', s: '활동 다섯 개에서 S', k: 'all', goal: 5, v: () => graded(() => true, 4), mi: 600 },
];
/** the next things worth doing, closest to done first; one per kind of thing */
export function goals(kind: 'air' | 'road', n = 3): Feat[] { return FEATS.filter((f) => !D.done.includes(f.id)).map((f) => ({ f, q: Math.min(.99, f.v() / f.goal) + (f.k === kind ? .5 : f.k === 'all' ? .3 : 0) })).sort((a, b) => b.q - a.q).slice(0, n).map((q) => q.f); }
/** something not tried yet, or the weakest grade so far */
export function nextAct(kind: 'plane' | 'car', but = ''): Act | null { const L = LIST.filter((a) => (a.kind || 'car') === kind && a.id !== but), g = (a: Act) => (D.gr[a.id] === undefined ? -1 : G2[D.gr[a.id]]); return L.sort((a, b) => g(a) - g(b))[0] || null; }
export class Free {
  /** the running chain: words, points, what is left of the time to add to it */
  names: string[] = []; pts = 0; mul = 1; left = 0; now = ''; live = 0; /** last banked, for the picture */ bank: { p: number; t: number; lost: boolean } | null = null;
  say: (t: string, warn?: boolean) => void = () => {}; snd: (n: string) => void = () => {};
  private dr = 0; private gap = 9; private air = 0; private jx = 0; private jz = 0; private fast = 0; private low = 0; private lg = 9; private ro = 0; private lo = 0; private inv = 0; private kn = 0; private mach = 0; private bt = 0; private side = new Map<string, number>(); private at = 0; private wow = true; private rep: Record<string, number> = {}; private up = 0; /** has been in the air since this trip began */ flew = false;
  constructor(private G: Game, private busy: () => boolean) { G.onStep.push(() => this.step()); G.onFrame.push((dt) => this.frame(dt)); }
  /** forget everything unfinished: a new trip, an activity, a menu */
  cut() { this.names = []; this.pts = 0; this.mul = 1; this.left = 0; this.now = ''; this.live = 0; this.dr = this.air = this.low = this.ro = this.lo = this.inv = this.kn = this.fast = 0; this.gap = this.lg = 9; this.side.clear(); this.wow = true; this.mach = 0; this.up = 0; this.flew = false; }
  count(k: string, v = 1) { D.n[k] = (D.n[k] || 0) + v; } private max(k: string, v: number) { if (v > (D.n[k] || 0)) D.n[k] = +v.toFixed(2); }
  /** miles for the player; says so when a new rank is reached */
  give(n: number) { const a = level(D.mi); D.mi += Math.round(n); const b = level(D.mi); if (b > a) { this.say(`레벨 ${b} · ${rank(b)}`); this.snd('up'); } this.check(); keep(); return Math.round(n); }
  /** a graded activity: only the improvement counts in full */
  graded(id: string, g: string) { const o = D.gr[id]; const had = o === undefined ? 0 : PTS[o] || 0, v = PTS[g] || 0; if (o === undefined || (G2[g] ?? -1) > (G2[o] ?? -1)) D.gr[id] = g; return this.give(v > had ? v - had * .5 : v * .2); }
  private check() { for (const f of FEATS) if (!D.done.includes(f.id) && f.v() >= f.goal) { D.done.push(f.id); D.mi += f.mi; this.say(`목표 달성 · ${f.n} +${f.mi} 마일`); this.snd('feat'); } }
  landed(s: Score, prop: boolean) { void prop; if (!s.on || s.hurt) return; this.count('land'); if (s.fpm < 150) this.count('soft'); if (s.field && !D.ports.includes(s.field)) { D.ports.push(s.field); } this.check(); }
  add(n: string, p: number) { const c = (this.rep[n] = (this.rep[n] || 0) + 1), q = p * Math.max(.3, 1 - (c - 1) * .12); if (!this.names.includes(n)) this.names.push(n); this.pts += q; this.mul = Math.min(4, 1 + (this.names.length - 1) * .5); this.left = 1; }
  private lose() { if (this.pts > 120) { this.bank = { p: 0, t: 1.6, lost: true }; } this.names = []; this.pts = 0; this.mul = 1; this.left = 0; this.now = ''; this.live = 0; this.dr = this.low = 0; }
  private step() {
    const c = this.G.cur; if (!c || this.busy()) return; if (c.kind === 'car') this.car(c as CarRide); else if (c.kind === 'plane') this.plane(c as PlaneRide);
  }
  private car(r: CarRide) {
    const b = r.b, k = r.car, V = Math.hypot(b.vx, b.vz); this.now = ''; this.live = 0; if (r.hits.some((q) => q.v > 7)) { this.lose(); return; }
    if (k.grounded) {
      if (this.air > .42) { const d = Math.hypot(b.px - this.jx, b.pz - this.jz); if (d > 5 && b.R[4] > .5) { this.add('점프', d * 14 + this.air * 160); this.max('jump', d); } } this.air = 0; this.jx = b.px; this.jz = b.pz;
      const be = V > 5 ? Math.abs(Math.atan2(b.vx * b.R[0] + b.vz * b.R[6], b.fwd)) * 57.3 : 0; if (V > 8.5 && be > 12 && be < 105) { this.gap = 0; this.dr += Math.min(be, 60) * V * H * .5; } else this.gap += H; if (this.dr > 60) { this.now = '드리프트'; this.live = this.dr; this.left = 1; if (this.gap > .55) { this.add('드리프트', this.dr); this.max('slide', this.dr); this.dr = 0; this.now = ''; this.live = 0; } } else if (this.gap > .55) this.dr = 0;
    } else this.air += H;
    const kmh = V * 3.6; if (kmh > 180) { this.fast += H * (kmh / 180) ** 2; if (this.fast > 3) { this.fast = 0; this.add('고속 주행', 70 * (kmh / 200)); } } else this.fast = 0;
  }
  private plane(r: PlaneRide) {
    const p = r.p, b = p.b; this.now = ''; this.live = 0; if (p.wreck || p.bangs.some((q) => q.v > 3)) { this.lose(); return; } if (p.wow) { this.low = 0; if (p.wowT > 1.5) this.wow = true; return; } if (p.agl > 40) this.flew = true; if (this.wow && p.agl > 40) { this.wow = false; this.count('to'); this.check(); }
    const V = p.V; if (p.agl < 45 && p.agl > 1 && V > (p.s.cls === 'prop' ? 34 : 75) && p.gear < .5 + (p.s.fixed ? 9 : 0)) { this.lg = 0; this.low += V * H * .1 * clamp(45 / Math.max(p.agl, 12), 1, 3.5); this.count('low', V * H / 1000); } else this.lg += H; if (this.low > 40) { this.now = '저공 비행'; this.live = this.low; this.left = 1; if (this.lg > .6) { this.add('저공 비행', this.low); this.low = 0; this.now = ''; this.live = 0; } } else if (this.lg > .6) this.low = 0;
    if (V < 25) return; const wr = p.p, wq = p.qr; if (Math.abs(wr) < .25) this.ro *= 1 - H * 1.5; else { if (this.ro * wr < 0) this.ro = 0; this.ro += wr * H; } if (Math.abs(this.ro) > 6.2) { this.add(Math.abs(wq) > .12 ? '배럴 롤' : '롤', 120); this.ro = 0; } if (wq < .04) this.lo *= 1 - H * .8; else this.lo += wq * H; if (this.lo > 6) { this.add('루프', 320); this.lo = 0; } if (b.R[4] < -.8) { this.inv += H; if (this.inv > 3) { this.add('배면 비행', 150); this.inv = 0; } } else this.inv = 0; if (Math.abs(b.R[4]) < .28 && Math.abs(b.pitch) < .35 && V > 60) { this.kn += H; if (this.kn > 2) { this.add('나이프 에지', 170); this.kn = 0; } } else this.kn = 0;
  }
  private frame(dt: number) {
    if (this.bank && (this.bank.t -= dt) <= 0) this.bank = null; const c = this.G.cur; if (!c) return; if (this.busy()) { if (this.pts || this.live) this.cut(); return; }
    if (this.pts > 0 && !this.now && (this.left -= dt / 2.6) <= 0) { const p = Math.round(this.pts * this.mul); if (p > 60) { this.bank = { p, t: 2, lost: false }; const k = c.kind === 'plane' ? 'chain.air' : 'chain.road'; if (!(D.best[k] >= p)) D.best[k] = p; this.give(p / 18); } this.names = []; this.pts = 0; this.mul = 1; this.left = 0; this.rep = {}; }
    const b = c.b; if (c.kind === 'car') { const V = Math.hypot(b.vx, b.vz); if ((c as CarRide).car.grounded) this.max('vmax', V * 3.6); D.n.road = (D.n.road || 0) + V * dt / 1000; for (const t of TRAPS) { const dx = b.px - t.x, dz = b.pz - t.z; if (dx * dx + dz * dz > 14400) { this.side.delete(t.id); continue; } const a = t.yaw * Math.PI / 180, s = dx * Math.sin(a) - dz * Math.cos(a), l = Math.abs(dx * Math.cos(a) + dz * Math.sin(a)), o = this.side.get(t.id); this.side.set(t.id, s); if (o !== undefined && o * s < 0 && l < 24 && V > 4) { const v = Math.round(V * 3.6), old = D.trap[t.id] || 0; if (v > old) { D.trap[t.id] = v; this.say(`${t.n} · ${v} km/h ${old ? '· 신기록' : ''}`); this.give(old ? 15 : 40); } else this.say(`${t.n} · ${v} km/h (최고 ${old})`); this.snd('trap'); } } }
    else if (c.kind === 'plane') { const p = (c as PlaneRide).p; D.n.air = (D.n.air || 0) + p.gs * dt / 1000; if (b.py > (D.n.high || 0) * 1000) D.n.high = +(b.py / 1000).toFixed(2); if (p.mach > 1 && this.mach <= 1 && this.up <= 0) { this.add('음속 돌파', 260); this.count('m1'); this.up = 40; this.snd('boom'); this.check(); } if (p.mach > 2 && this.mach <= 2) { this.count('m2'); this.check(); } this.mach = p.mach; this.up -= dt; if ((this.bt -= dt) <= 0 && !p.wow && p.agl < 70) this.under(p); }
    if ((this.at += dt) > 1) { this.at = 0; const q = placeAt(b.px, b.pz), id = q && (q.id || q.n); if (id && !D.been.includes(id) && (c.kind === 'car' || (c as PlaneRide).p.agl < 1600)) { D.been.push(id); this.say(`처음 온 곳 · ${q!.n} +40 마일`); this.give(40); } else this.check(); }
  }
  /** a bridge deck right above the aeroplane */
  private under(p: { b: { px: number; py: number; pz: number }; s: object }) { let hit = false; const { px, py, pz } = p.b; this.G.e.city.near(px, pz, 26, (e, i, d) => { if (e.f === 1 && d < e.hw + 3) { const y = e.y[i]; if (py < y - 1.2 && py > y - 60) hit = true; } }); if (!hit) return; this.bt = 3; this.add('다리 밑 통과', 420); const k = `${Math.round(px / 260)},${Math.round(pz / 260)}`; if (!D.brg.some((q) => { const [a, b] = q.split(',').map(Number); return Math.abs(a * 260 - px) < 330 && Math.abs(b * 260 - pz) < 330; })) { D.brg.push(k); this.say(`새 다리 아래로 · ${D.brg.length}곳`); this.check(); } }
}
