/** Is the sea water everywhere? Samples the whole detailed land and what lies around it, compares the physics with the water map the world was made from.
 *  DATA=dir node -r ./wpre.cjs water.cjs hgrid.bin mask.bin step part parts */
import fs from 'node:fs';
import { World } from './world'; import { cam } from '../src/core/shared'; import { S } from '../src/game/body';
const [step, part, parts] = process.argv.slice(2).map(Number), G = globalThis as any, sim = G.__sim;
(async () => {
  const w = new World(), T = w.T, W = w.W, o: any = { y: 0, nx: 0, ny: 1, nz: 0, s: 0, w: 0 }, m = { sd: 0, tree: 0, veg: 0 }, bad: string[] = []; let n = 0, wet = 0, dry = 0, k = 0;
  for (let z = -40000; z < 62000; z += step) for (let x = -74000; x < 74000; x += step) {
    if (k++ % parts !== part) continue; const X = x + ((z / step) % 2 ? step / 2 : 0); cam.x = X; cam.z = z; cam.y = 40; T.instant = true; for (let i = 0; i < 60; i++) { sim.t += .2; await G.__pump(true); T.update(9, w.cam, 0); if (T.ready === 0 && T.loaded && i > 1) break; } T.instant = false; n++;
    const h = T.height(X, z); T.mask(X, z, m); (W as any).ver++; W.ground(X, z, h + 3, o); const sea = W.sea(X, z); const isW = m.sd < -3; if (isW) wet++; else dry++;
    // water by the map, but the physics stands on it
    if (isW && !(sea > -1e8 && o.y < sea - .2)) bad.push(`${X} ${z} sd ${m.sd.toFixed(0)} h ${h.toFixed(2)} sea ${sea.toFixed(1)} ground ${o.y.toFixed(2)} surf ${o.s}`);
    if (!isW && h < .05 && m.sd < 40 && Math.abs(h) < .05) bad.push(`FLAT ${X} ${z} sd ${m.sd.toFixed(0)} h ${h.toFixed(2)} surf ${o.s}`);
  }
  console.log(`part ${part}: ${n} points, water ${wet}, land ${dry}, wrong ${bad.length}`); for (const b of bad.slice(0, 14)) console.log('  ' + b); void S; process.exit(0);
})().catch((x) => { console.log('ERR', x.stack); process.exit(1); });
