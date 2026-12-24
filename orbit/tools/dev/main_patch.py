p='/home/user/Runner/orbit/src/main.ts'; s=open(p).read()
s=s.replace("import { bench } from './game/bench';","import { bench } from './game/bench';\nimport { App, bootFail, mountBoot, progress } from './ui/app';\nimport { S, touchy } from './game/store';")
s=s.replace("const Q = new URLSearchParams((window as any).__Q ?? location.search);","const Q = new URLSearchParams((window as any).__Q ?? location.search), DEV = !!(Q.get('p') || Q.get('manual'));\n/** what this machine can probably carry; the player can override it */\nconst guess = () => { const n = navigator as any; if (touchy()) return (n.deviceMemory && n.deviceMemory < 4) || (n.hardwareConcurrency || 4) < 6 ? 'low' : 'mid'; return 'high'; };")
s=s.replace("(async () => {\n  const idx = await (await fetch(BASE + 'idx.json')).json(); setTier((Q.get('tier') as any) || 'high');","(async () => {\n  if (!DEV) mountBoot(); const P = (p: number, t?: string) => { if (!DEV) progress(p, t); }; P(.03, '지도를 읽는 중'); const idx = await (await fetch(BASE + 'idx.json')).json(); setTier((Q.get('tier') as any) || (S.gfx === 'auto' ? guess() : S.gfx));")
s=s.replace("mark('engine');","mark('engine'); P(.12, '하늘을 켜는 중'); await new Promise((r) => setTimeout(r, 30));")
s=s.replace("await air.prep(); isl.prep(); await e.load(); mark('load');","await air.prep(); isl.prep(); P(.2, '땅을 펼치는 중'); { const n = [0, 7]; const bump = setInterval(() => { n[0] = Math.min(n[0] + 1, 60); P(.2 + .42 * (1 - Math.exp(-n[0] / 18))); }, 260); try { await e.load(); } finally { clearInterval(bump); } } mark('load'); P(.64, '활주로와 시험장을 까는 중'); await new Promise((r) => setTimeout(r, 0));")
s=s.replace("mark('sites'); const G =","mark('sites'); P(.8, '차를 꺼내는 중'); const G =")
s=s.replace("  const ground = () => {","""  if (!DEV) {
    const app = (w.APP = new App(G)); let lf = 0, slow = 0; const loop = () => { requestAnimationFrame(loop); const n = performance.now(); if (G.fps && n - lf < 1000 / G.fps - 2) return; lf = n; const dt = Math.min(.1, (n - last) / 1000); last = n; G.frame(dt); w.__f = e.frame; void slow; };
    // the sky and the clouds need a moment; keep the curtain closed until the first good picture
    const first = app.toTitleReady(); loop(); await first; P(1, '준비됐어요'); mark('view'); w.__ready = 1; return;
  }
  const ground = () => {""")
open(p,'w').write(s)
p='/home/user/Runner/orbit/src/ui/app.ts'; s=open(p).read()
s=s.replace("  // ---------------------------------------------------------------- hub\n","""  /** the first title: waits behind the loading screen until car, floor and sky are drawn */
  async toTitleReady() { this.state = 'title'; this.hud.show(false); this.caption(); this.G.paused = true; this.G.input.mode = 'menu'; this.show.open(); this.G.e.time = 16.35; this.frameShow(); await this.show.car(D.ride); progress(.92, '구름을 띄우는 중'); const f = this.G.e.frame; await until(() => this.G.e.frame > f + 8, 9000); progress(1); this.title.classList.remove('off'); boot.classList.add('gone'); setTimeout(() => boot.remove(), 900); }
  // ---------------------------------------------------------------- hub
""",1)
s=s.replace("async toTitle(first = false) { if (!first) await this.fade(true);","async toTitle() { await this.fade(true);").replace("this.title.classList.remove('off'); if (first) { boot.classList.add('gone'); setTimeout(() => boot.remove(), 900); } await this.fade(false); }","this.title.classList.remove('off'); await this.fade(false); }")
open(p,'w').write(s)
