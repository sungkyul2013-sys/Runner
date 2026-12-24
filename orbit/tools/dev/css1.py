import re
s=open('ui.css').read()
def r(a,b,n=1):
    global s
    assert s.count(a)==n,(s.count(a),a[:130]); s=s.replace(a,b)
def cut(start,end):
    global s
    a=s.index(start); b=s.index(end,a); s=s[:a]+s[b:]
r(".gauge{position:absolute;pointer-events:none;width:calc(204px*var(--k));height:calc(84px*var(--k))}",".gauge{position:absolute;pointer-events:none;width:calc(var(--gw,204)*1px*var(--k));height:calc(var(--gh,84)*1px*var(--k))}\n.hud[data-m=plane]{--gh:80!important}")
r(".hud.land .act{bottom:calc(var(--b) + 64px*var(--k))}",".hud.land .act{bottom:calc(var(--b) + (var(--gh,84) - 2)*1px*var(--k))}")
r(".hud.wide .act{bottom:calc(var(--b) + 132px*var(--k))}",".hud.wide .act{bottom:calc(var(--b) + (var(--gh,84)*1.25 + 30)*1px*var(--k))}")
r("top:calc(var(--t) - 8px*var(--k));display:flex}\n/* words that switch","top:calc(var(--t) - 8px*var(--k));display:flex;align-items:center}\n.hud.port .top .ib{width:calc(37px*var(--k))}\n"
"""/* the free button: first in the row, the player's own */
.oh{display:flex;margin-right:calc(7px*var(--k))}
.opc{position:relative;isolation:isolate;display:flex;align-items:center;gap:calc(7px*var(--k));height:calc(32px*var(--k));padding-right:calc(13px*var(--k));pointer-events:auto;cursor:pointer;touch-action:none;user-select:none;font-weight:700;font-size:calc(13px*var(--k));white-space:nowrap;transition:opacity .2s,transform .1s}
.opc::before{content:"";position:absolute;inset:0;z-index:-1;transform:skewX(var(--sk));background:linear-gradient(180deg,rgba(27,33,43,.62),rgba(11,14,20,.62));box-shadow:inset 0 0 0 1.2px rgba(244,241,234,.5);transition:background .1s,box-shadow .15s}
.opc::after{content:"";position:absolute;inset:calc(-7px*var(--k)) calc(-4px*var(--k))}
.opc b{position:relative;align-self:stretch;display:grid;place-items:center;padding:0 calc(10px*var(--k)) 0 calc(9px*var(--k));font:800 calc(14px*var(--k))/1 Sai,sans-serif;letter-spacing:.02em;color:var(--ink);text-shadow:none}
.opc b::before{content:"";position:absolute;inset:0;z-index:-1;transform:skewX(var(--sk));background:var(--v)}
.opc .ic{width:calc(18px*var(--k));height:calc(18px*var(--k))}
.opc.set{color:var(--ok)}
.opc.set::before{box-shadow:inset 0 0 0 1.7px var(--ok)}
.opc.none b::before{background:var(--bone)}
.opc.none span,.opc.none .ic{opacity:.72}
.opc.down{color:var(--ink);text-shadow:none;transform:scale(.96)}
.opc.down::before{background:var(--bone)}
.hud.port .opc{font-size:calc(11.5px*var(--k));gap:calc(5px*var(--k));padding-right:calc(9px*var(--k))}
.hud.port .opc b{padding:0 calc(7px*var(--k)) 0 calc(6px*var(--k));font-size:calc(12.5px*var(--k))}
.hud.port .opc .ic{display:none}
.hud.port .oh{margin-right:calc(4px*var(--k))}
/* words that switch""")
r(".hud.bare .top .ib:not(:first-child){display:none}",".hud.bare .top .ib:not(.eye){display:none}\n.hud.bare .opc{opacity:.7}")
cut("/* the free button */\n.opt{",".optp{")
for x in [".land .tc .ped~.opt{",".land .tc .shd~.opt{",".port .tc .ped~.opt{"]:
    a=s.index(x); b=s.index("\n",a); s=s[:a]+s[b+1:]
r(",.wide .tc .wbk,.wide .tc .opt{display:none}",",.wide .tc .wbk{display:none}")
a=s.index(".crs .arm{"); b=s.index(".rud{left:"); s=s[:a]+""".crs i,.stp i{position:absolute;left:50%;top:50%;width:calc(60px*var(--k)*var(--s));height:calc(60px*var(--k)*var(--s));margin:calc(-30px*var(--k)*var(--s)) 0 0 calc(-30px*var(--k)*var(--s));border-radius:50%;box-shadow:0 5px 18px rgba(11,14,20,.5);will-change:transform}
.tc .bv,.tc .sec{transition:opacity .12s}
.tc .kr{transition:stroke .1s}
.tc .down .kr{stroke:var(--v)}
.hud.grn .tc[data-dirs=old] :is(.crs,.stp)>svg :is(path,circle){stroke:#6CFF9C}
"""+s[b:]
a=s.index(".rud::before{"); b=s.index(".wbk{left:"); s=s[:a]+s[b:]
a=s.index(".sld::before{"); b=s.index(".bts{left:"); s=s[:a]+""":is(.sld,.rud) :is(b,em){position:absolute;inset:0;font-style:normal}
:is(.sld,.rud) svg{position:absolute;inset:0;width:100%;height:100%;overflow:visible}
:is(.sld,.rud) i{position:absolute;left:50%;top:50%;width:calc(var(--tw)*1px);height:calc(var(--th)*1px);margin:calc(var(--th)*-.5px) 0 0 calc(var(--tw)*-.5px);will-change:transform}
:is(.sld,.rud):not(.down) i{transition:transform .13s var(--ease)}
:is(.sld,.rud).blade i::before{content:"";position:absolute;inset:4% 11%;transform:skewX(-13deg);box-shadow:0 5px 18px rgba(11,14,20,.55)}
:is(.sld,.rud).old i{border-radius:50%;box-shadow:0 5px 18px rgba(11,14,20,.5)}
:is(.sld,.rud) em{inset:33.6% 1.5%;background:repeating-linear-gradient(104deg,var(--v) 0 6px,#FF7A45 6px 9px);clip-path:inset(0 50%)}
:is(.sld,.rud):not(.down) em{transition:clip-path .13s var(--ease)}
:is(.sld,.rud) .cl,:is(.sld,.rud) .cr{transition:stroke .1s}
:is(.sld,.rud) i.l .cl,:is(.sld,.rud) i.r .cr{stroke:var(--v)}
.sld.rim{overflow:hidden;-webkit-mask:linear-gradient(90deg,transparent,#000 9%,#000 91%,transparent);mask:linear-gradient(90deg,transparent,#000 9%,#000 91%,transparent)}
.sld.rim i{inset:0;width:100%;height:100%;margin:0}
.sld u{position:absolute;left:50%;bottom:0;width:calc(12px*var(--k));height:calc(7px*var(--k));margin-left:calc(-6px*var(--k));background:var(--v);will-change:transform}
.sld.rim u{bottom:9%;width:calc(3px*var(--k));margin-left:calc(-1.5px*var(--k));height:calc(12px*var(--k))}
.sld.old u{border-radius:9px}
"""+s[b:]
r(".whl svg{",".bts .pl2::before{display:none}\n.bts svg{width:100%;height:100%;overflow:visible}\n.bts .on{opacity:0;transition:opacity .09s}\n.bts .down .on{opacity:1}\n.tc:not([data-dirs=blade]) .bts .down .ch{stroke:var(--ink)}\n.whl svg{")
r(".gas{right:var(--r);",""".tc:not([data-feet=metal]) :is(.ped,.wbk)>b{display:none}
.gas{right:var(--r);""")
r(".hbk{right:calc(var(--r) + 192px",""".hbk svg{width:84%;height:84%;overflow:visible}
.hbk .on{opacity:0;transition:opacity .08s}
.hbk.down .on{opacity:1}
.hbk.down .ch{stroke:var(--ink)}
.hbk .lv{transform-origin:51px 52px;transition:transform .09s}
.hbk.down .lv{transform:rotate(17deg)}
.hbk.metal.down{background:rgba(255,178,61,.85)}
.hbk:not(.metal),.hbk:not(.metal).down{background:none;box-shadow:none;border-radius:0}
.hbk:not(.metal) svg{width:100%;height:100%}
.tc[data-dirs=blade] .rb:is(.shu,.shd){isolation:isolate;background:none;box-shadow:none;border-radius:0}
.tc[data-dirs=blade] .rb:is(.shu,.shd)::before{content:"";position:absolute;inset:4%;z-index:-1;transform:skewX(var(--sk));background:rgba(11,14,20,.46);box-shadow:inset 0 0 0 1.3px rgba(244,241,234,.55);transition:background .1s}
.tc[data-dirs=blade] .rb.down:is(.shu,.shd)::before{background:var(--bone)}
.hbk{right:calc(var(--r) + 192px""")
r(".looks small{font-size:",""".looks.n3{grid-template-columns:repeat(3,1fr);gap:calc(11px*var(--k))}
.looks.n3 button{grid-template-columns:1fr;align-content:start}
.looks .cv{display:grid;place-items:center;aspect-ratio:132/74;background:linear-gradient(180deg,#2F5E8E,#8FB4CC 58%,#4C5F4A 60%,#26332A)}
.looks .cv canvas{max-width:88%;max-height:86%;transform:skewX(6deg)}
.looks small{font-size:""")
r(".optp p{",""".dsg{background:none;place-items:start center;padding-top:calc(var(--t) + 34px*var(--k))}
.dsg::before{content:"";position:absolute;inset:0;pointer-events:none;background:linear-gradient(180deg,rgba(11,14,20,.93) 58%,rgba(11,14,20,0) 74%)}
.dsg .ob{max-height:calc(100vh - var(--t) - 34px*var(--k) - 292px*var(--k));padding-bottom:calc(20px*var(--k));scrollbar-width:none}
.dsg .fld{padding-block:calc(3px*var(--k))}
.dsg .ob>.gt{margin-bottom:0}
:root:not(.port-t) .dsg::before{background:radial-gradient(ellipse 48% 90% at 50% 40%,rgba(11,14,20,.95) 52%,rgba(11,14,20,0))}
:root:not(.port-t) .dsg .ob{width:calc(400px*var(--k));max-height:calc(100vh - var(--t) - 40px*var(--k) - (var(--gh,84) + 12)*1px*var(--k))}
:root:not(.port-t) .dsg .looks.n4{grid-template-columns:repeat(4,1fr);gap:calc(9px*var(--k))}
:root:not(.port-t) .dsg .looks.n4 button{grid-template-columns:1fr}
:root:not(.touch) .dsg .ob{width:calc(620px*var(--k))}
.optp p{""")
open('ui.css','w').write(s)
t=open('touch.ts').read()
def q(a,b,n=1):
    global t
    assert t.count(a)==n,(t.count(a),a[:130]); t=t.replace(a,b)
q("""  /** the slider at v −1..1; its drawing is cut to the width it really has, the first time it can be measured */
  private rack(v: number) {
    const p = this.p, z = p.th.parentElement as HTMLElement; if (!p.rl) { const H = z.clientHeight; if (!H) return; const u = H / 76, q: Rail = rail(S.dirs, z.clientWidth / u); p.rl = q; p.w = z.clientWidth / 2; p.tw = q.tw / 2 * u; p.th.innerHTML = q.thumb; p.fil = S.dirs === 'blade' ? h('em') : null; z.prepend(h('b', { svg: q.base })); if (p.fil) p.th.before(p.fil); if (q.R) p.th.style.transformOrigin = `50% ${(q.R * u).toFixed(1)}px`; }
    const q = p.rl as Rail;""","""  /** the slider at v −1..1, for steering and for the rudder; its drawing is cut to the width it really has, the first time it can be measured */
  private rack(v: number, look = S.dirs) {
    const p = this.p, z = p.th.parentElement as HTMLElement; if (!p.rl) { const H = z.clientHeight; if (!H) return; const u = H / 76, q: Rail = rail(look, z.clientWidth / u); p.rl = q; p.w = z.clientWidth / 2; p.tw = q.tw / 2 * u; p.th.innerHTML = q.thumb; p.fil = look === 'blade' ? h('em') : null; z.prepend(h('b', { svg: q.base })); z.style.setProperty('--tw', (q.tw * u).toFixed(1)); z.style.setProperty('--th', ((look === 'old' ? 58 : 54) * u).toFixed(1)); if (p.fil) p.th.before(p.fil); if (q.R) p.th.style.transformOrigin = `50% ${(q.R * u).toFixed(1)}px`; }
    const q = p.rl as Rail;""")
a=t.index("    { const k = h('i'), z = h('div.rud'"); b=t.index("\n",a)
t=t[:a]+"""    { const k = h('i'), z = h(`div.rud.${S.dirs === 'blade' ? 'blade' : 'old'}`, { 'data-id': 'rud', role: 'slider', 'aria-label': '방향타' }, k); let R = 1, x0 = 0; const mv = (v: PointerEvent) => { const x = clamp((v.clientX - x0) / R, -1, 1), a = Math.abs(x); P.ry = x; T.yaw = a < .08 ? 0 : Math.sign(x) * (a - .08) / .92; }; this.grab(z, (v, q) => { R = q.width / 2 - (P.tw || 0); x0 = q.left + q.width / 2; mv(v); buzz(6); }, mv, () => { T.yaw = P.ry = 0; }); P.rud = z; P.th = k; P.ry = 0; z.hidden = S.fly === 'easy'; e.append(z); }"""+t[b:]
q("  private air(r: PlaneRide) {\n    const T = this.I.touch, P = this.p, p = r.p; if (!P.hd) return;","  private air(r: PlaneRide) {\n    const T = this.I.touch, P = this.p, p = r.p; if (!P.hd) return; if (P.th && !P.rud.hidden) this.rack(P.ry, S.dirs === 'blade' ? 'blade' : 'old');")
open('touch.ts','w').write(t)
