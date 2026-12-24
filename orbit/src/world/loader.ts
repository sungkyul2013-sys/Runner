import { opBundle, opTile, TileRaw } from './codec';
import { tier } from '../core/shared';
declare const __WORKER__: string;
export interface TileData extends TileRaw { bmp: ImageBitmap | HTMLImageElement }
export const BASE = (window as any).__ORBIT_BASE ?? '';
interface Job { op: string; arg: any; local: (a: any) => any; res: (v: any) => void; rej: (e: any) => void }
let worker: Worker | null = null, url = '', seq = 0, lives = 5, heard = 0; const wait = new Map<number, Job>();
/** called when the helper thread had to be replaced: what it knew is gone */
export const onWorker: (() => void)[] = []; export const health = { restarts: 0, why: '' };
function start() {
  try {
    url ||= URL.createObjectURL(new Blob([__WORKER__], { type: 'text/javascript' })); const w = new Worker(url); worker = w; heard = performance.now();
    w.onmessage = (e) => { heard = performance.now(); const j = wait.get(e.data.id); if (worker !== w || !j) return; wait.delete(e.data.id); if (e.data.err) j.rej(new Error(e.data.err)); else j.res(e.data.r); };
    w.onerror = (e) => { (e as Event).preventDefault?.(); if (worker === w) again('error'); }; w.onmessageerror = () => { if (worker === w) again('message'); };
  } catch { worker = null; }
}
/** Phones stop a helper thread without a word when memory is short, and then nothing new would ever load. It is replaced, and whatever was asked of it is asked again */
function again(why: string) {
  try { worker?.terminate(); } catch { /* gone already */ } worker = null; health.restarts++; health.why = why; console.warn('worker', why); for (const f of onWorker) f(); if (--lives >= 0) start();
  if (worker) for (const [id, j] of wait) (worker as Worker).postMessage({ id, op: j.op, arg: j.arg }); else { const l = [...wait.values()]; wait.clear(); for (const j of l) Promise.resolve().then(() => j.local(j.arg)).then(j.res, j.rej); }
}
start(); let was = 0;
setInterval(() => { const now = performance.now(), slept = now - was > 6000; was = now; if (!worker || !wait.size || document.hidden || slept) { heard = now; return; } if (now - heard > 14000) again('silent'); else if (now - heard > 2500) worker.postMessage({ id: 0, op: 'ping' }); }, 2000);
export const hasWorker = () => !!worker;
/** runs a task on the helper thread, or here if there is none. Arguments are copied, so that a task can be asked again */
export function job<T>(op: string, arg: any, local: (a: any) => T | Promise<T>): Promise<T> {
  if (!worker) return Promise.resolve().then(() => local(arg)); return new Promise<T>((res, rej) => { const id = ++seq; wait.set(id, { op, arg, local, res, rej }); worker!.postMessage({ id, op, arg }); });
}
async function bitmap(buf: ArrayBuffer): Promise<ImageBitmap | HTMLImageElement> {
  const b = new Blob([buf], { type: 'image/webp' });
  if (typeof createImageBitmap === 'function') try { return await createImageBitmap(b, { colorSpaceConversion: 'none', premultiplyAlpha: 'none' }); } catch { /* fall through */ }
  return new Promise((res, rej) => { const im = new Image(); im.onload = () => res(im); im.onerror = rej; im.src = URL.createObjectURL(b); });
}
/** keeps a few requests in flight, nearest first */
class Queue {
  private q: { p: () => number; run: () => Promise<void> }[] = []; private n = 0; constructor(private max: number) {}
  add<T>(prio: () => number, fn: () => Promise<T>): Promise<T> { return new Promise((res, rej) => { this.q.push({ p: prio, run: () => fn().then(res, rej) }); this.pump(); }); }
  private pump() { while (this.n < this.max && this.q.length) { let b = 0, bp = Infinity; this.q.forEach((e, i) => { const p = e.p(); if (p < bp) { bp = p; b = i; } }); const e = this.q.splice(b, 1)[0]; this.n++; e.run().finally(() => { this.n--; this.pump(); }); } }
  get busy() { return this.n + this.q.length; }
}
export const net = new Queue(5); const dec = new Queue(4);
const abs = (f: string) => new URL(BASE + f, location.href).href;
const open = new Map<string, Promise<unknown>>();
/** a terrain tile, taken out of its bundle only when it is needed: hundreds of unpacked pictures would fill the memory of a phone. null: only sea there */
export async function loadTile(file: string, key: string, prio: () => number, retry = 2): Promise<TileData | null> {
  try {
    let p = open.get(file); if (!p) { p = net.add(prio, () => job('bundle', { u: abs(file), max: tier.name === 'low' ? 8 : tier.name === 'mid' ? 12 : 24 }, opBundle)); open.set(file, p); p.then(() => setTimeout(() => open.delete(file), 1500), () => open.delete(file)); } await p;
    const t = await dec.add(prio, () => job<(TileRaw & { bmp?: ImageBitmap }) | null>('tile', { u: abs(file), k: key }, opTile)); if (!t) return null; return t.bmp ? (t as TileData) : { ...t, bmp: await bitmap(t.img), img: null as unknown as ArrayBuffer };
  } catch (e) { if (retry > 0) { await new Promise((r) => setTimeout(r, 900)); return loadTile(file, key, prio, retry - 1); } throw e; }
}
