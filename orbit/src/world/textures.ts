import * as THREE from 'three';
import { TexArray } from '../core/glx';
import { BASE, job } from './loader';
import { waves } from './waves';
import { isTouch, tier } from '../core/shared';
/** all tiling material arrays: facades, ground detail, water */
export class Textures {
  fa!: TexArray; fn!: TexArray; det!: TexArray; wave!: TexArray; meta: any; progress = 0;
  constructor(private r: THREE.WebGLRenderer) {}
  private async img(f: string): Promise<ImageBitmap | HTMLImageElement> {
    const b = await (await fetch(BASE + f)).blob(); if (typeof createImageBitmap === 'function') try { return await createImageBitmap(b, { colorSpaceConversion: 'none' }); } catch { /* old browsers */ }
    return new Promise((res, rej) => { const i = new Image(); i.onload = () => res(i); i.onerror = rej; i.src = URL.createObjectURL(b); });
  }
  async load() {
    const gl = this.r.getContext() as WebGL2RenderingContext, m = (this.meta = await (await fetch(BASE + 'tex.json')).json()); const nf = m.fac.reduce((a: number, b: number) => a + b, 0), nd = m.detm.length, low = tier.name === 'low', q = low ? 256 : 512, lv = Math.log2(q) + 1;
    this.fa = new TexArray(this.r, q, q, nf, gl.SRGB8_ALPHA8, gl.RGBA, gl.UNSIGNED_BYTE, lv, true, isTouch ? 4 : 12); this.fn = new TexArray(this.r, 256, 256, nf, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, 9, true, isTouch ? 2 : 8);
    this.det = new TexArray(this.r, q, q, nd * 2, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, lv, true, isTouch ? 4 : 12); this.wave = new TexArray(this.r, 128, 128, 32, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, 8, true, 4);
    const cv = document.createElement('canvas'); cv.width = cv.height = q; const c = cv.getContext('2d', { willReadFrequently: true })!; const read = (im: CanvasImageSource, x: number, y: number, w: number, s: number) => { c.clearRect(0, 0, q, q); c.imageSmoothingQuality = 'high'; c.drawImage(im, x, y, w, w, 0, 0, s, s); return c.getImageData(0, 0, s, s).data; };
    const strip = async (name: string, parts: number[], each: (i: number, a: CanvasImageSource, b: CanvasImageSource, y: number) => void) => { let i0 = 0; const load = parts.map((_, p) => Promise.all([this.img(`${name}c${p}.webp`), this.img(`${name}d${p}.webp`)])); for (let p = 0; p < parts.length; p++) { const [a, b] = await load[p]; for (let k = 0; k < parts[p]; k++) { each(i0 + k, a, b, k * 512); this.progress += 1 / (nf + nd); if (k % 2) await new Promise((r) => setTimeout(r, 0)); } i0 += parts[p]; if ('close' in a) a.close(); if ('close' in b) b.close(); } };
    const wv = job<Uint8Array>('waves', 7, waves);
    await strip('fac', m.fac, (i, a, b, y) => { const A = read(a, 0, y, 512, q), G = read(b, 0, y, 512, q); for (let k = 0; k < A.length; k += 4) A[k + 3] = G[k]; this.fa.put(0, 0, i, q, q, new Uint8Array(A.buffer)); const s = 256, R = read(b, 512, y, 256, s), g = read(b, 512, y + 256, 256, s), B = read(b, 768, y, 256, s), H = read(b, 768, y + 256, 256, s); for (let k = 0; k < R.length; k += 4) { R[k + 1] = g[k]; R[k + 2] = B[k]; R[k + 3] = H[k]; } this.fn.put(0, 0, i, s, s, new Uint8Array(R.buffer)); });
    await strip('det', m.det, (i, a, b, y) => { const A = read(a, 0, y, 512, q), G = read(b, 0, y, 512, q); for (let k = 0; k < A.length; k += 4) A[k + 3] = G[k]; this.det.put(0, 0, i, q, q, new Uint8Array(A.buffer)); const R = read(b, 512, y, 256, q), g = read(b, 512, y + 256, 256, q), B = read(b, 768, y, 256, q), H = read(b, 768, y + 256, 256, q); for (let k = 0; k < R.length; k += 4) { R[k + 1] = g[k]; const ro = B[k]; R[k + 2] = H[k]; R[k + 3] = ro; } this.det.put(0, 0, i + nd, q, q, new Uint8Array(R.buffer)); });
    const w = await wv; for (let f = 0; f < 32; f++) this.wave.put(0, 0, f, 128, 128, w.subarray(f * 65536, f * 65536 + 65536)); for (const t of [this.fa, this.fn, this.det, this.wave]) t.allMips(); this.r.state.reset(); this.progress = 1;
  }
}
