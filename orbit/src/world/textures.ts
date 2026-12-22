import * as THREE from 'three';
import { LayerPass, TexArray } from '../core/glx';
import { BASE, job } from './loader';
import { waves } from './waves';
import { isTouch, tier } from '../core/shared';
/** all tiling material arrays: facades, ground detail, water */
export class Textures {
  fa!: TexArray; fn!: TexArray; det!: TexArray; wave!: TexArray; pics!: TexArray; meta: any; fac: any; progress = 0;
  constructor(private r: THREE.WebGLRenderer) {}
  private async img(f: string): Promise<ImageBitmap | HTMLImageElement> {
    const b = await (await fetch(BASE + f)).blob(); if (typeof createImageBitmap === 'function') try { return await createImageBitmap(b, { colorSpaceConversion: 'none' }); } catch { /* old browsers */ }
    return new Promise((res, rej) => { const i = new Image(); i.onload = () => res(i); i.onerror = rej; i.src = URL.createObjectURL(b); });
  }
  async load() {
    const gl = this.r.getContext() as WebGL2RenderingContext, m = (this.meta = await (await fetch(BASE + 'tex.json')).json()); const F = (this.fac = await (await fetch(BASE + 'facades.json')).json()), nf = F.n, nd = m.detm.length, low = tier.name === 'low', q = low ? 256 : 512, lv = Math.log2(q) + 1;
    const hi = tier.name === 'high' || tier.name === 'ultra', fq = (tier as any).fq || (low ? 256 : hi ? 1024 : 512), fl = Math.log2(fq) + 1; this.fa = new TexArray(this.r, fq, fq, nf, gl.SRGB8_ALPHA8, gl.RGBA, gl.UNSIGNED_BYTE, fl, true, isTouch ? 4 : 12); this.fn = new TexArray(this.r, fq / 2, fq / 2, F.nd, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, fl - 1, true, isTouch ? 2 : 8);
    this.det = new TexArray(this.r, q, q, nd * 2, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, lv, true, isTouch ? 4 : 12); this.wave = new TexArray(this.r, 128, 128, 32, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, 8, true, 4);
    this.pics = new TexArray(this.r, fq / 2, fq / 2, 32, gl.SRGB8_ALPHA8, gl.RGBA, gl.UNSIGNED_BYTE, fl - 1, true, isTouch ? 4 : 8); 
    const cv = document.createElement('canvas'); cv.width = cv.height = q; const c = cv.getContext('2d', { willReadFrequently: true })!; const read = (im: CanvasImageSource, x: number, y: number, w: number, s: number) => { c.clearRect(0, 0, q, q); c.imageSmoothingQuality = 'high'; c.drawImage(im, x, y, w, w, 0, 0, s, s); return c.getImageData(0, 0, s, s).data; };
    const strip = async (name: string, parts: number[], each: (i: number, a: CanvasImageSource, b: CanvasImageSource, y: number) => void) => { let i0 = 0; const load = parts.map((_, p) => Promise.all([this.img(`${name}c${p}.webp`), this.img(`${name}d${p}.webp`)])); for (let p = 0; p < parts.length; p++) { const [a, b] = await load[p]; for (let k = 0; k < parts[p]; k++) { each(i0 + k, a, b, k * 512); this.progress += 1 / (nf + nd); if (k % 2) await new Promise((r) => setTimeout(r, 0)); } i0 += parts[p]; if ('close' in a) a.close(); if ('close' in b) b.close(); } };
    const tm = (window as any).__t || {}, t0 = performance.now(), mk = (k: string) => { tm['tx_' + k] = Math.round(performance.now() - t0); }; const wv = job<Uint8Array>('waves', 7, waves);
    // facade sheets: four skins per picture, merged on the GPU
    const pc = new LayerPass(this.r, 'void main(){ vec2 c = (vUv+k.xy)*.5; o = vec4(textureLod(a,c,0.).rgb, k.w > .5 ? textureLod(b, vec2(vUv.x*.5, (vUv.y+k.z)*.25), 0.).r : 0.); }'), pd = new LayerPass(this.r, 'void main(){ vec2 h = clamp(vUv, k.x, 1.-k.x)*vec2(.25,.125)+vec2(.5,k.z*.25); o = vec4(textureLod(a,h,0.).r, textureLod(a,h+vec2(0.,.125),0.).r, textureLod(a,h+vec2(.25,0.),0.).r, textureLod(a,h+vec2(.25,.125),0.).r); }'), pq = new LayerPass(this.r, 'void main(){ o = vec4(textureLod(a,(clamp(vUv,.002,.998)+k.xy)*.25,0.).rgb,1.); }'), tg = hi && fq > 256 ? 'h' : 'l';
    const jobs = Array.from({ length: Math.ceil(nf / 4) }, (_, i) => async () => { const [A, B] = await Promise.all([this.img(`f${tg}c${i}.webp`), i * 4 < F.nd ? this.img(`f${tg}d${i}.webp`) : null]); const ta = pc.image(A, true), tb = B ? pc.image(B, false) : null; for (let j = 0; j < 4 && i * 4 + j < nf; j++) { const l = i * 4 + j, dd = l < F.nd && tb; pc.draw(this.fa, l, ta, tb, [j % 2, j >> 1, j, dd ? 1 : 0]); if (dd) pd.draw(this.fn, l, tb!, null, [.5 / this.fn.w, 0, j, 0]); this.progress += 1 / (nf + nd); } pc.drop(ta); if (tb) pc.drop(tb); this.r.state.reset(); for (const q of [A, B]) if (q && 'close' in q) q.close(); });
    for (const i of [0, 1]) jobs.push(async () => { const A = await this.img(`pc${i}.webp`), ta = pc.image(A, true); for (let j = 0; j < 16; j++) pq.draw(this.pics, i * 16 + j, ta, null, [j % 4, j >> 2, 0, 0]); pc.drop(ta); this.r.state.reset(); if ('close' in A) A.close(); });
    let nx = 0; await Promise.all([0, 1, 2].map(async () => { while (nx < jobs.length) await jobs[nx++](); })); pc.end(); pd.end(); pq.end(); mk('fac');
    await strip('det', m.det, (i, a, b, y) => { const A = read(a, 0, y, 512, q), G = read(b, 0, y, 512, q); for (let k = 0; k < A.length; k += 4) A[k + 3] = G[k]; this.det.put(0, 0, i, q, q, new Uint8Array(A.buffer)); const R = read(b, 512, y, 256, q), g = read(b, 512, y + 256, 256, q), B = read(b, 768, y, 256, q), H = read(b, 768, y + 256, 256, q); for (let k = 0; k < R.length; k += 4) { R[k + 1] = g[k]; const ro = B[k]; R[k + 2] = H[k]; R[k + 3] = ro; } this.det.put(0, 0, i + nd, q, q, new Uint8Array(R.buffer)); });
    mk('det'); const w = await wv; mk('wave'); for (let f = 0; f < 32; f++) this.wave.put(0, 0, f, 128, 128, w.subarray(f * 65536, f * 65536 + 65536)); for (const t of [this.fa, this.fn, this.det, this.wave, this.pics]) { t.allMips(); } mk('mips'); this.r.state.reset(); this.progress = 1;
  }
}
