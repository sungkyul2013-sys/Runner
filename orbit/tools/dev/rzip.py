"""reads a remote zip through range requests: rzip.py list URL | get URL OUTDIR REGEX [threads]"""
import sys, io, re, os, struct, zlib, zipfile, urllib.request, concurrent.futures as cf, json
class R(io.RawIOBase):
    def __init__(s, u): s.u = u; r = urllib.request.urlopen(urllib.request.Request(u, method='HEAD'), timeout=60); s.n = int(r.headers['Content-Length']); s.p = 0; s.c = {}
    def seekable(s): return True
    def readable(s): return True
    def seek(s, o, w=0): s.p = o if w == 0 else s.p+o if w == 1 else s.n+o; return s.p
    def tell(s): return s.p
    def rng(s, a, b):
        for k in range(4):
            try: return urllib.request.urlopen(urllib.request.Request(s.u, headers={'Range': f'bytes={a}-{b-1}'}), timeout=120).read()
            except Exception as e: err = e
        raise err
    def read(s, n=-1):
        if n < 0: n = s.n-s.p
        n = min(n, s.n-s.p)
        if n <= 0: return b''
        B = 1 << 22; out = b''
        while n:
            k = s.p//B
            if k not in s.c: s.c[k] = s.rng(k*B, min(s.n, k*B+B))
            o = s.p-k*B; d = s.c[k][o:o+n]; out += d; s.p += len(d); n -= len(d)
        return out
    def readinto(s, b): d = s.read(len(b)); b[:len(d)] = d; return len(d)
if __name__ == '__main__':
    u = sys.argv[2]; r = R(u); z = zipfile.ZipFile(r); L = z.infolist()
    if sys.argv[1] == 'list': json.dump([(i.filename, i.file_size, i.compress_size, i.header_offset, i.compress_type) for i in L], open(sys.argv[3], 'w')); print(r.n/1e9, 'GB', len(L), 'files')
    else:
        out, rx = sys.argv[3], re.compile(sys.argv[4]); T = [i for i in L if rx.search(i.filename) and not i.is_dir()]; print(len(T), 'files', sum(i.compress_size for i in T)/1e6, 'MB', flush=True)
        def one(i):
            p = os.path.join(out, os.path.normpath('/'+i.filename).lstrip('/'))
            if os.path.exists(p) and os.path.getsize(p) == i.file_size: return
            h = r.rng(i.header_offset, i.header_offset+30); a, b = struct.unpack('<HH', h[26:30]); s = i.header_offset+30+a+b; d = r.rng(s, s+i.compress_size) if i.compress_size else b''; d = zlib.decompress(d, -15) if i.compress_type == 8 else d; os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'wb').write(d)
        with cf.ThreadPoolExecutor(int(sys.argv[5]) if len(sys.argv) > 5 else 12) as ex: list(ex.map(one, T))
        print('done')
