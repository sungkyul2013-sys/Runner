"""Cuts the interface fonts down to the characters the game really uses. usage: fonts.py PRETENDARD_DIR SAIRA_CONDENSED_DIR (woff2 folders); run again whenever texts change"""
import sys, glob, re, os
from fontTools import subset
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'); P, C = sys.argv[1:3]
txt = ''.join(open(f, encoding='utf8').read() for f in glob.glob(ROOT + '/**/*.*', recursive=True) if f.endswith(('.ts', '.css', '.html', '.json')))
ko = {c for c in txt if ord(c) > 126 and ord(c) not in range(0x1100, 0x1200)}; base = set(map(chr, range(32, 127))) | set('·…–—“”‘’°²³±×÷→←↑↓㎞№′″')
def cut(src, out, chars, feats=('kern', 'calt', 'tnum', 'case', 'palt')):
    o = subset.Options(); o.flavor = 'woff2'; o.layout_features = list(feats); o.hinting = False; o.desubroutinize = True; o.notdef_outline = True; o.name_IDs = [1, 2, 13, 14]
    f = subset.load_font(src, o); s = subset.Subsetter(o); s.populate(unicodes=[ord(c) for c in chars]); s.subset(f); subset.save_font(f, out, o); print(os.path.basename(out), os.path.getsize(out) // 1024, 'KB')
os.makedirs(ROOT + '/ui/font', exist_ok=True)
for n, w in (('Medium', 500), ('Bold', 700), ('Black', 900)): cut(f'{P}/Pretendard-{n}.woff2', f'{ROOT}/ui/font/pre{w}.woff2', base | ko)
for w in (600, 800): cut(f'{C}/saira-condensed-latin-{w}-normal.woff2', f'{ROOT}/ui/font/sai{w}.woff2', base)
print(len(ko), 'non-ASCII characters')
