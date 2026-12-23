"""rzip.py url list [regex] | get outdir regex [max]     read a zip on a server without downloading all of it"""
import sys, io, re, os, zipfile, subprocess, collections
class Remote(io.RawIOBase):
    def __init__(s, url):
        s.u = url; h = subprocess.run(['curl', '-sIL', '--max-time', '20', url], capture_output=True, text=True).stdout.lower(); s.n = [int(x) for x in re.findall(r'content-length: (\d+)', h)][-1]; s.n = max(s.n, max([int(x) for x in re.findall(r'x-linked-size: (\d+)', h)] or [0])); s.p = 0; s.c = {}; s.B = 1 << 20
    def seekable(s): return True
    def readable(s): return True
    def tell(s): return s.p
    def seek(s, o, w=0): s.p = o if w == 0 else s.p + o if w == 1 else s.n + o; return s.p
    def block(s, k, m=1):
        if k not in s.c: a = k * s.B; s.c[k] = subprocess.run(['curl', '-sL', '--max-time', '50', '-r', f'{a}-{min(a + s.B, s.n) - 1}', s.u], capture_output=True).stdout
        return s.c[k]
    def readinto(s, b):
        n = min(len(b), s.n - s.p)
        if n <= 0: return 0
        k = s.p // s.B; d = s.block(k)[s.p - k * s.B:][:n]; b[:len(d)] = d; s.p += len(d); return len(d)
if __name__ == '__main__':
    z = zipfile.ZipFile(io.BufferedReader(Remote(sys.argv[1]), 1 << 16)); L = z.infolist()
    if sys.argv[2] == 'list': r = re.compile(sys.argv[3] if len(sys.argv) > 3 else '.'); q = [i for i in L if r.search(i.filename)]; print(len(L), 'entries,', len(q), 'match'); print(collections.Counter(os.path.splitext(i.filename)[1] for i in q).most_common(5)); [print(i.filename, i.file_size, i.compress_size) for i in q[:14]]
    else:
        out, r = sys.argv[3], re.compile(sys.argv[4]); m = int(sys.argv[5]) if len(sys.argv) > 5 else 50; q = [i for i in L if r.search(i.filename) and not i.is_dir() and '__MACOSX' not in i.filename][:m]; os.makedirs(out, exist_ok=True)
        for i in q: f = os.path.join(out, re.sub(r'[^A-Za-z0-9_.-]', '_', i.filename.strip('/'))); open(f, 'wb').write(z.read(i)); print(f, i.file_size)
