import { fetchPack, parseTiles } from './world/codec';
const post = (self as any).postMessage.bind(self);
self.onmessage = async (e: MessageEvent) => {
  const { id, op, arg } = e.data;
  try {
    if (op === 'tiles') {
      const r: any[] = parseTiles(await fetchPack(arg)); const tr: Transferable[] = [];
      await Promise.all(r.map(async (t) => { tr.push(t.h.buffer, t.m.buffer); try { t.bmp = await createImageBitmap(new Blob([t.img], { type: 'image/webp' }), { colorSpaceConversion: 'none', premultiplyAlpha: 'none' }); tr.push(t.bmp); t.img = null; } catch { tr.push(t.img); } }));
      post({ id, r }, tr);
    }
    else { const h = (OPS as any)[op]; const r = await h(arg); post({ id, r: r.value ?? r }, r.transfer ?? []); }
  } catch (err) { post({ id, err: String(err) }); }
};
export const OPS: Record<string, (a: any) => any> = {};
