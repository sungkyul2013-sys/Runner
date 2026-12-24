/** Builds the page as one complete document: orbit/dist/index.html to publish, or with --dev orbit/dist/dev.html for local runs. */
import { build } from 'esbuild'; import { writeFileSync, readFileSync, mkdirSync } from 'node:fs'; import { dirname, join } from 'node:path'; import { fileURLToPath } from 'node:url';
const D = dirname(fileURLToPath(import.meta.url)), dev = process.argv.includes('--dev'); mkdirSync(join(D, 'dist'), { recursive: true });
const opt = { bundle: true, format: 'iife', target: 'es2021', write: false, minify: !dev, legalComments: 'none', loader: { '.webp': 'dataurl', '.jpg': 'dataurl', '.png': 'dataurl', '.woff2': 'dataurl', '.svg': 'text', '.css': 'text' } };
const w = await build({ ...opt, entryPoints: [join(D, 'src/worker.ts')] }); const j = await build({ ...opt, entryPoints: [join(D, 'src/main.ts')], define: { __WORKER__: JSON.stringify(w.outputFiles[0].text), __DEV__: String(dev) }, sourcemap: false });
const page = readFileSync(join(D, 'src/page.html'), 'utf8'), js = j.outputFiles[0].text.replace(/<\/script/gi, '<\\/script').replace(/<!--/g, '<\\!--');
const cut = page.indexOf('<canvas'), doc = `<!DOCTYPE html>\n<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">\n${page.slice(0, cut)}</head><body>\n${page.slice(cut)}<script>${js}</script>\n</body></html>\n`;
writeFileSync(join(D, dev ? 'dist/dev.html' : 'dist/index.html'), doc);
console.log(`page ${(doc.length / 1024).toFixed(0)} KB`);
