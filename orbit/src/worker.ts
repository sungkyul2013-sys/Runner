import { opBundle, opTile } from './world/codec';
import { opCell, opChunk, opDrop } from './world/build';
import { opDress } from './world/dress';
import { opFlora } from './world/flora';
import { waves } from './world/waves';
import { opMotor } from './game/motor';
const post = (self as any).postMessage.bind(self);
self.onmessage = async (e: MessageEvent) => {
  const { id, op, arg } = e.data;
  try {
    if (op === 'ping') post({ id, r: 1 });
    else if (op === 'tile') {
      const t: any = await opTile(arg); if (!t) { post({ id, r: null }); return; } const tr: Transferable[] = [t.h.buffer, t.m.buffer];
      try { t.bmp = await createImageBitmap(new Blob([t.img], { type: 'image/webp' }), { colorSpaceConversion: 'none', premultiplyAlpha: 'none' }); tr.push(t.bmp); t.img = null; } catch { tr.push(t.img); } post({ id, r: t }, tr);
    }
    else { const h = (OPS as any)[op]; const r = await h(arg); post({ id, r: r.value ?? r }, r.transfer ?? []); }
  } catch (err) { post({ id, err: String(err) }); }
};
export const OPS: Record<string, (a: any) => any> = {
  flora: (a) => { const v = opFlora(a); return { value: v, transfer: [v.r.buffer, v.off.buffer] }; }, dress: (a) => { const v = opDress(a); return { value: v, transfer: v.length ? [v.buffer] : [] }; }, cell: opCell, drop: opDrop, bundle: opBundle, waves: (n: number) => { const v = waves(n); return { value: v, transfer: [v.buffer] }; },
  motor: (id: string) => { const v = opMotor(id); return { value: v, transfer: v.flatMap((l) => [l.on.buffer, l.off.buffer]) }; },
  chunk: (a) => { const v: any = opChunk(a), t: Transferable[] = []; for (const k in v) if (v[k]?.buffer && v[k].length) t.push(v[k].buffer); return { value: v, transfer: [...new Set(t)] }; },
};
