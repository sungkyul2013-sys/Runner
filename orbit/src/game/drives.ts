import type { Dest } from '../ui/app';
import type { Act, Acts, Result } from './acts';
import type { CarRide } from './drive';
import type { Gate } from './gates';
import { Roads } from './roads';
import { START } from './starts';
/** Things to do on the public roads: runs from one quarter to another against the clock, a mountain pass, a bridge to stretch the legs on, and deliveries that punish a heavy foot. The way comes from the road graph of the real cities. */
const H = 1 / 240, tm = (t: number) => { const m = Math.floor(t / 60), s = t - m * 60; return `${m}:${s < 10 ? '0' : ''}${s.toFixed(2)}`; };
interface Run { id: string; n: string; s: string; w: string; g: string; art: string; /** start place, or a point on the graph */ from: string | [number, number]; to: [number, number]; hour: number; /** share of the calm driving time for S, A, B, C */ t: number[]; /** what is on the seat beside the driver */ cargo?: string }
export const RUNS: Run[] = [
  { id: 'run.gangnam', n: '테헤란로 러시', s: '4.7 km · 노을 진 빌딩 숲을 가로질러', w: 'GANGNAM', g: '시티 런', art: 'city', from: 'teheran', to: [47600, 12700], hour: 17.2, t: [.36, .45, .58, .8] },
  { id: 'run.han', n: '한강 하이스피드', s: '9.2 km · 올림픽대로를 따라 동쪽으로', w: 'RIVERSIDE', g: '시티 런', art: 'river', from: 'olympic', to: [42000, 11800], hour: 17.2, t: [.3, .38, .5, .72] },
  { id: 'run.shibuya', n: '시부야 나이트 런', s: '4.2 km · 네온을 지나 신주쿠까지', w: 'NIGHT RUN', g: '시티 런', art: 'neon', from: 'shibuya', to: [-8584, -15783], hour: 18.7, t: [.36, .45, .58, .8] },
  { id: 'run.bay', n: '베이 브리지 최고속', s: '5.1 km · 바다 위 직선에서 끝까지', w: 'BAY LINK', g: '시티 런', art: 'bridge', from: 'bay', to: [8063, 9488], hour: 17.3, t: [.16, .2, .26, .4] },
  { id: 'run.hakone', n: '하코네 일곱 굽이', s: '4.1 km · 헤어핀이 이어지는 옛 산길', w: 'HAKONE', g: '산길', art: 'pass', from: [-29961, 34286], to: [-27447, 35001], hour: 9, t: [.5, .6, .76, 1.05] },
  { id: 'run.bugak', n: '북악 스카이웨이', s: '4.5 km · 서울을 내려다보는 능선길', w: 'BUGAK', g: '산길', art: 'pass', from: [40616, 884], to: [38268, 3524], hour: 15, t: [.48, .58, .74, 1.02] },
  { id: 'mail.coffee', n: '커피 배달', s: '4.3 km · 광화문에서 동대문까지 쏟지 않고', w: 'DELIVERY', g: '배달', art: 'cup', from: 'sejong', to: [40300, 6500], hour: 10, t: [92, 80, 62, 40], cargo: '커피' },
  { id: 'mail.cake', n: '생일 케이크 배달', s: '4.6 km · 도쿄역에서 북쪽 골목까지', w: 'DELIVERY', g: '배달', art: 'cake', from: 'marunouchi', to: [-1200, -18500], hour: 16, t: [94, 84, 68, 45], cargo: '케이크' },
];
interface Way { p: number[]; len: number; time: number; G: Gate[]; yaw: number; x: number; z: number }
const ways = new Map<string, Way>();
/** the way of a run with a gate every few hundred metres; made once */
async function way(q: Run): Promise<Way> {
  const old = ways.get(q.id); if (old) return old; const r = await Roads.get(), s = typeof q.from === 'string' ? START[q.from] : null, x0 = s ? s.x : (q.from as number[])[0], z0 = s ? s.z : (q.from as number[])[1], w = (s ? r.ahead(x0, z0, s.yaw * Math.PI / 180, q.to[0], q.to[1]) : r.route(x0, z0, q.to[0], q.to[1])) || { path: [x0, z0, q.to[0], q.to[1]], len: 1000, time: 60 };
  const P = w.path, G: Gate[] = [], step = Math.max(q.g === '산길' ? 170 : 240, w.len / 44), at = (d: number): [number, number, number] => { let l = 0; for (let i = 2; i < P.length; i += 2) { const dx = P[i] - P[i - 2], dz = P[i + 1] - P[i - 1], L = Math.hypot(dx, dz) || 1e-6; if (l + L >= d || i + 2 >= P.length) { const t = Math.min(1, (d - l) / L); return [P[i - 2] + dx * t, P[i - 1] + dz * t, Math.atan2(dx, -dz)]; } l += L; } return [P[0], P[1], 0]; };
  const n = Math.max(3, Math.round(w.len / step)); for (let i = 1; i <= n; i++) { const [x, z, yaw] = at(i / n * (w.len - 6)); G.push({ x, y: -999, z, yaw, w: i === n ? 9 : 7.4, h: i === n ? 4.6 : 3.8, k: 0 }); }
  const [x, z, yaw] = s ? [s.x, s.z, s.yaw * Math.PI / 180] : at(14); let X = x, Z = z; if (!s) { const jp = x < 15000 ? -1 : 1; X += Math.cos(yaw) * 1.75 * jp; Z += Math.sin(yaw) * 1.75 * jp; } const o = { p: P, len: w.len, time: w.time, G, yaw, x: X, z: Z }; ways.set(q.id, o); return o;
}
/** the line of a run for the small drawings; null until the graph is there */
export const wayOf = (id: string) => ways.get(id)?.p || null;
export async function loadWays() { for (const q of RUNS) if (!ways.has(q.id)) { await way(q); await new Promise((r) => setTimeout(r, 0)); } }
const grade = (v: number, t: number[], low: boolean) => { for (let i = 0; i < 4; i++) if (low ? v <= t[i] : v >= t[i]) return ['S', 'A', 'B', 'C'][i]; return 'D'; };
const run = (q: Run) => function* (a: Acts): Generator<void, Result | null> {
  const w = ways.get(q.id)!, c = a.c as CarRide, G = w.G.map((g) => ({ ...g })), n = G.length; a.gates = G; a.path = w.p; let ht = 0; const lift = (all = false) => { const b = a.b; for (const g of G) { const d = Math.hypot(g.x - b.px, g.z - b.pz); if (d < 1500 || all) g.y = a.G.ground(g.x, g.z, d < 500 ? b.py + 4 : undefined) + g.h * .94; } }; lift(true); G[0].k = 1; if (G[1]) G[1].k = 0;
  a.say(q.cargo ? `${q.cargo}를 실었어요. 급출발, 급제동, 급회전을 피하세요` : '빛의 틀을 차례로 지나가세요'); c.hold = true; try { for (let i = 1; i <= 3 && !a.end; i++) { a.lights = i; a.vals = [['출발까지', String(4 - i)]]; yield* a.wait(.8); } } finally { c.hold = false; } a.lights = 4; let off = 1.4;
  let t = 0, i = 0, miss = 0, vm = 0, prev = -1, km = 0, cup = 100, fx = 0, fz = 0, fy = 0, warn = 0; const limit = w.time * 1.02;
  while (!a.end) {
    t += H; if (off > 0 && (off -= H) <= 0) a.lights = 0; const b = a.b, v = b.fwd; vm = Math.max(vm, v); km += Math.hypot(b.vx, b.vz) * H; if ((ht += H) > .25) { ht = 0; lift(); }
    const near = (g: Gate) => { const f = Math.sin(g.yaw), r = -Math.cos(g.yaw), dx = b.px - g.x, dz = b.pz - g.z; return [dx * f + dz * r, Math.abs(dz * f - dx * r)]; };
    const g = G[i], [s, l] = near(g); let hit = prev <= 0 && s > 0 && s < 30 && l < g.w + 4; prev = s; if (!hit && i + 1 < n) { const [s2, l2] = near(G[i + 1]); if (s2 > 0 && s2 < 12 && l2 < G[i + 1].w + 4) { miss++; g.k = 3; i++; hit = true; a.say('빛의 틀을 놓쳤어요 +5초', true); } }
    if (hit) { G[i].k = 3; i++; prev = -1; if (i >= n) break; G[i].k = 1; a.snd('tick'); }
    if (q.cargo) { const k = 1 - Math.exp(-H * 2 * Math.PI * 2.2); fx += (b.ax - fx) * k; fz += (b.az - fz) * k; fy += (b.ay - fy) * k; const lat = Math.hypot(fx, fz) / 9.81, up = Math.abs(fy) / 9.81, sp = Math.max(0, lat - .3) * 26 + Math.max(0, up - .32) * 34; cup = Math.max(0, cup - sp * H); if (sp > 1.5 && (warn -= H) < 0) { warn = 2.4; a.say(`${q.cargo}가 쏠려요`, true); } if (warn > 0 && sp <= 1.5) warn -= H; if (cup <= 0) { a.say(`${q.cargo}가 엉망이 됐어요`, true); break; } }
    const N = G[i]; a.goal = { n: `${i + 1}/${n}`, x: N.x, y: Math.max(N.y, -5), z: N.z, near: true }; a.vals = [q.cargo ? ['남은 ' + q.cargo, Math.round(cup) + ' %'] : ['시간', tm(t + miss * 5)], ['구간', `${i}/${n}`], ['남은 길', Math.max(0, (n - i) / n * w.len / 1000).toFixed(1) + ' km']]; if (t > limit * 2.2) { a.say('시간이 끝났어요', true); return null; } yield;
  }
  if (a.end && i < n) return null; const T = t + miss * 5, id = `${q.id}.${c.id}`, late = q.cargo && T > limit ? Math.min(40, (T - limit) * .5) : 0, sc = q.cargo ? Math.max(0, cup - late) : T, nw = a.best(id, sc, !q.cargo), gr = q.cargo ? grade(sc, q.t, false) : grade(T, q.t.map((k) => k * w.time), true);
  return { id, title: q.n, grade: gr, rows: [...(q.cargo ? [['남은 ' + q.cargo, Math.round(cup) + ' %', nw], ['걸린 시간', tm(T), late ? '늦음' : '제시간']] : [['기록', tm(T), nw], ['S 기록', tm(q.t[0] * w.time)]]) as [string, string, string?][], ['평균 속도', `${Math.round(km / Math.max(t, 1) * 3.6)} km/h`], ['최고 속도', `${Math.round(vm * 3.6)} km/h`], ...(miss ? [['놓친 구간', `${miss}`]] as [string, string][] : [])] };
};
export const DRIVES: Act[] = RUNS.map((q) => ({ id: q.id, kind: 'car', w: q.w, n: q.n, s: q.s, g: q.g, spot: '', low: !q.cargo, fmt: q.cargo ? (v: number) => Math.round(v) + ' %' : tm, art: 'way:' + q.id, prep: () => way(q), at: (): Dest => { const w = ways.get(q.id)!; return { x: w.x, z: w.z, yaw: w.yaw, hour: q.hour }; }, spotAt: () => { const s = typeof q.from === 'string' ? START[q.from] : null; const a = (s?.yaw || 0) * Math.PI / 180, f = 26; return s ? [s.x + Math.sin(a) * f, s.z - Math.cos(a) * f, a] : [...(q.from as [number, number]), 0]; }, run: run(q) }));
