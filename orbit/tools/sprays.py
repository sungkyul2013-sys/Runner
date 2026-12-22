"""Layout drawings of cut branches (2x2 on white) for the tree cards; the generator turns them into photographs.
usage: sprays.py OUT_DIR"""
import sys, os, math, numpy as np
from PIL import Image, ImageDraw
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True); S = 2048; Q = S//2
def rot(P, a, x, y, s): c, d = math.cos(a), math.sin(a); return [(x+(p*c-q*d)*s, y+(p*d+q*c)*s) for p, q in P]
def oval(w, tip=.0, n=9): return [(math.sin(t)*w*(1-tip*(1-math.cos(t))*.5), -(1-math.cos(t))/2) for t in np.linspace(0, math.pi*2, n*2)]
SH = dict(zelkova=[oval(.24, .5)], camphor=[oval(.27, .55)], oak=[oval(.3, -.3)], cherry=[oval(.2, .4)],
  ginkgo=[[(0, 0), (-.06, -.35), (-.5, -.72), (-.42, -.95), (-.06, -1.02), (0, -.72), (.06, -1.02), (.42, -.95), (.5, -.72), (.06, -.35)]],
  maple=[[(0, 0), (-.18, -.18), (-.42, -.1), (-.26, -.3), (-.62, -.45), (-.28, -.48), (-.42, -.85), (-.12, -.58), (0, -1.05), (.12, -.58), (.42, -.85), (.28, -.48), (.62, -.45), (.26, -.3), (.42, -.1), (.18, -.18)]])
COL = dict(zelkova=[(96, 140, 52), (70, 112, 38), (120, 158, 66)], camphor=[(66, 104, 34), (92, 132, 44), (46, 78, 26)], oak=[(74, 104, 38), (96, 124, 48), (58, 84, 30)], cherry=[(250, 214, 224), (244, 196, 210), (255, 232, 238)], ginkgo=[(214, 190, 50), (168, 180, 56), (232, 204, 70)], maple=[(188, 44, 24), (214, 84, 30), (150, 26, 20)], cedar=[(44, 74, 34), (60, 92, 42), (34, 58, 28)], pine=[(52, 84, 42), (70, 104, 52), (38, 64, 32)])
SZ = dict(zelkova=70, camphor=82, oak=104, ginkgo=86, maple=88, cherry=0, cedar=0, pine=0); BG = dict(cherry=(20, 40, 150))
GAP = dict(zelkova=34, camphor=36, oak=48, ginkgo=40, maple=44, cherry=52, cedar=20, pine=70); SIDE = dict(zelkova=9, camphor=8, oak=7, ginkgo=8, maple=7, cherry=8, cedar=11, pine=7)
def spray(d, sp, x0, y0, rng):
    """an open, uneven twig from the bottom middle: a leader, alternating side shoots, leaves one by one along them"""
    leaves = []; twigs = []; ins = lambda x, y, m=6: x0+m < x < x0+Q-m and y0+m < y < y0+Q-3
    def shoot(x, y, a, L, w, lev, bend):
        n = max(3, int(L/GAP[sp])); pts = [(x, y)]; st = []; side = 1 if rng.random() < .5 else -1
        for i in range(n):
            a += bend/n+(rng.random()-.5)*.13; x, y = x+math.sin(a)*L/n, y-math.cos(a)*L/n
            if not ins(x, y, 34): break
            pts.append((x, y)); st.append((x, y, a, (i+1)/n)); side = -side
            if lev > 0 or i > n*.5: leaves.append((x, y, a+side*(.62+rng.random()*.5), .82+.3*math.sin((i+1)/n*3)))
        leaves.append((x, y, a+(rng.random()-.5)*.3, 1.05)); twigs.append((pts, w)); return st
    main = shoot(x0+Q*(.5+(rng.random()-.5)*.04), y0+Q*.992, (rng.random()-.5)*.16, Q*(.88+rng.random()*.07), 12, 0, (rng.random()-.5)*.35); n = SIDE[sp]; sg = 1 if rng.random() < .5 else -1; con = sp in ('cedar',)
    for k in range(n):
        t = .16+.76*(k+.5+(rng.random()-.5)*.5)/n; x, y, a, _ = main[min(len(main)-1, int(t*len(main)))]; sg = -sg; L = Q*.5*(1-.62*t)*(.72+rng.random()*.55); st = shoot(x, y, a+sg*(1.12-.45*t+rng.random()*.22), L, 7, 1, -sg*(.25+rng.random()*.35))
        for j in range(3 if con else 2 if rng.random() < .7 else 1):
            if len(st) < 3: continue
            u = st[min(len(st)-1, int(len(st)*(.28+.28*j+rng.random()*.15)))]; s2 = sg if j % 2 else -sg; shoot(u[0], u[1], u[2]+s2*(.75+rng.random()*.3), L*(.42-.07*j)*(.8+rng.random()*.4), 4, 2, -s2*.3)
    for p, w in twigs:
        if len(p) > 1: d.line(p, (98, 78, 58) if sp != 'cherry' else (70, 48, 42), max(4, int(w)), joint='curve')
    rng.shuffle(leaves); C = COL[sp]
    for x, y, a, z in leaves:
        if sp == 'cherry':
            for k in range(4):
                bx, by = x+(rng.random()-.5)*58, y+(rng.random()-.5)*58; r = 13+rng.random()*6; c = C[rng.integers(3)]
                if not ins(bx-r*1.7, by-r*1.7) or not ins(bx+r*1.7, by+r*1.7): continue
                for j in range(5): t = j/5*6.283+k; d.ellipse((bx+math.cos(t)*r*.7-r*.62, by+math.sin(t)*r*.7-r*.62, bx+math.cos(t)*r*.7+r*.62, by+math.sin(t)*r*.7+r*.62), c, outline=(224, 160, 180))
                d.ellipse((bx-3, by-3, bx+3, by+3), (190, 70, 100))
        elif sp in ('cedar', 'pine'):
            m, L = (7, 34) if sp == 'cedar' else (18, 74)
            for k in range(m):
                t = a+(k/(m-1)-.5)*(1.9 if sp == 'cedar' else 2.5); l = L*(.7+rng.random()*.5); ex, ey = x+math.sin(t)*l, y-math.cos(t)*l
                if ins(ex, ey): d.line((x, y, ex, ey), C[rng.integers(3)], 7 if sp == 'cedar' else 3)
        else:
            s = SZ[sp]*z*(.78+rng.random()*.4); tilt = .5+rng.random()*.5; P = rot([(p*tilt, q) for p, q in SH[sp][0]], a, x, y, s)
            if not all(ins(*p) for p in P): continue
            c = np.array(C[rng.integers(3)])*(.75+rng.random()*.4); d.polygon(P, tuple(int(min(255, v)) for v in c), outline=tuple(int(v*.6) for v in c)); tip = rot([(0, -.92)], a, x, y, s)[0]; d.line((x, y, *tip), tuple(int(min(255, v*1.25)) for v in c), 3)
for sp in COL:
    rng = np.random.default_rng(len(sp)*7+3); im = Image.new('RGB', (S, S), BG.get(sp, (255, 255, 255))); d = ImageDraw.Draw(im); [spray(d, sp, i % 2*Q, i//2*Q, rng) for i in range(4)]; im.resize((1024, 1024), Image.LANCZOS).save(f'{OUT}/lf_{sp}.png')
