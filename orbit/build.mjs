/** Builds the page: orbit/dist/index.html (content only, as the host wraps it) + orbit/dist/dev.html for local runs. */
import { build } from 'esbuild'; import { writeFileSync, readFileSync, mkdirSync } from 'node:fs'; import { dirname, join } from 'node:path'; import { fileURLToPath } from 'node:url';
const D = dirname(fileURLToPath(import.meta.url)), dev = process.argv.includes('--dev'); mkdirSync(join(D, 'dist'), { recursive: true });
const opt = { bundle: true, format: 'iife', target: 'es2021', write: false, minify: !dev, legalComments: 'none', loader: { '.webp': 'dataurl', '.jpg': 'dataurl', '.png': 'dataurl', '.woff2': 'dataurl', '.svg': 'text', '.css': 'text' } };
const w = await build({ ...opt, entryPoints: [join(D, 'src/worker.ts')] }); const j = await build({ ...opt, entryPoints: [join(D, 'src/main.ts')], define: { __WORKER__: JSON.stringify(w.outputFiles[0].text) }, sourcemap: false });
const page = readFileSync(join(D, 'src/page.html'), 'utf8'), js = j.outputFiles[0].text.replace(/<\/script/gi, '<\\/script');
writeFileSync(join(D, 'dist/index.html'), page + `<script>${js}</script>\n`);
writeFileSync(join(D, 'dist/dev.html'), `<!doctype html><html><head><meta charset=utf8><meta name=viewport content="width=device-width,initial-scale=1,viewport-fit=cover"></head><body>${page}<script>${js}</script></body></html>`);
console.log(`page ${(js.length / 1024).toFixed(0)} KB`);
