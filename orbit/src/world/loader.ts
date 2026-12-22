import { fetchPack, parseTiles, TileRaw } from './codec';
declare const __WORKER__: string;
export interface TileData extends TileRaw { bmp: ImageBitmap | HTMLImageElement }
export const BASE = (window as any).__ORBIT_BASE ?? '';
let worker: Worker | null = null, seq = 0; const wait = new Map<number, [(v: any) => void, (e: any) => void]>();
try {
  worker = new Worker(URL.createObjectURL(new Blob([__WORKER__], { type: 'text/javascript' })));
  worker.onmessage = (e) => { const w = wait.get(e.data.id); if (!w) return; wait.delete(e.data.id); e.data.err ? w[1](new Error(e.data.err)) : w[0](e.data.r); };
  worker.onerror = () => { worker = null; for (const w of wait.values()) w[1](new Error('worker')); wait.clear(); };
} catch { worker = null; }
export const hasWorker = () => !!worker;
export function job<T>(op: string, arg: any, local: (a: any) => T | Promise<T>, transfer: Transferable[] = []): Promise<T> {
  if (!worker) return Promise.resolve().then(() => local(arg));
  return new Promise<T>((res, rej) => { const id = ++seq; wait.set(id, [res, rej]); worker!.postMessage({ id, op, arg }, transfer); }).catch((e) => { if (worker) throw e; return local(arg); });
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
export async function loadTiles(file: string, prio: () => number, retry = 2): Promise<TileData[]> {
  try {
    const raw = await net.add(prio, () => job<(TileRaw & { bmp?: ImageBitmap })[]>('tiles', abs(file), async (u) => parseTiles(await fetchPack(u))));
    return await Promise.all(raw.map(async (t) => t.bmp ? (t as TileData) : ({ ...t, bmp: await dec.add(prio, () => bitmap(t.img)) })));
  } catch (e) { if (retry > 0) { await new Promise((r) => setTimeout(r, 900)); return loadTiles(file, prio, retry - 1); } throw e; }
}
export async function loadPack<T>(op: string, file: string, prio: () => number, local: (a: Uint8Array) => T, retry = 2): Promise<T> {
  try { return await net.add(prio, () => job<T>(op, abs(file), async (u) => local(await fetchPack(u)))); }
  catch (e) { if (retry > 0) { await new Promise((r) => setTimeout(r, 900)); return loadPack(op, file, prio, local, retry - 1); } throw e; }
}
