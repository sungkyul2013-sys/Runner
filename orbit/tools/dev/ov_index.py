"""Index Overture parquet row groups by bbox (reads footers only). usage: ov_index.py theme type"""
import sys, re, json, struct, io, os, time, urllib.request, concurrent.futures as cf
import pyarrow.parquet as pq, pyarrow as pa
REL='release/2026-12-16.0'; B='https://overturemaps-us-west-2.s3.us-west-2.amazonaws.com/'
theme, typ = sys.argv[1], sys.argv[2]
def get(url, rng=None, tries=4):
    for i in range(tries):
        try:
            r = urllib.request.Request(url, headers={'Range': rng} if rng else {})
            return urllib.request.urlopen(r, timeout=60).read()
        except Exception as e:
            if i == tries-1: raise
            time.sleep(1+i)
keys=[]; tok=''
while True:
    x = get(f'{B}?list-type=2&prefix={REL}/theme={theme}/type={typ}/&max-keys=1000'+(f'&continuation-token={urllib.parse.quote(tok)}' if tok else '')).decode()
    keys += list(zip(re.findall(r'<Key>(.*?)</Key>', x), map(int, re.findall(r'<Size>(\d+)</Size>', x))))
    m = re.search(r'<NextContinuationToken>(.*?)</', x)
    if not m: break
    tok = m.group(1)
keys=[k for k in keys if k[0].endswith('.parquet')]
print(len(keys), 'files', sum(k[1] for k in keys)/1e9, 'GB', flush=True)
def job(k):
    key,size=k; url=B+key
    tail=get(url, f'bytes={size-65536}-{size-1}')
    n=struct.unpack('<I', tail[-8:-4])[0]
    foot = tail if n+8<=len(tail) else get(url, f'bytes={size-n-8}-{size-1}')
    md=pq.read_metadata(io.BytesIO(b'PAR1'+foot[-(n+8):]))
    names={md.schema.column(i).path:i for i in range(md.num_columns)}
    c=[names[f'bbox.{q}'] for q in ('xmin','xmax','ymin','ymax')]
    out=[]
    for g in range(md.num_row_groups):
        rg=md.row_group(g); s=[rg.column(i).statistics for i in c]
        out.append([g, rg.num_rows, s[0].min, s[1].max, s[2].min, s[3].max])
    return key,size,out
t=time.time()
with cf.ThreadPoolExecutor(24) as ex: res=list(ex.map(job, keys))
json.dump(res, open(f'ov/idx_{typ}.json','w'))
print(typ, len(res), 'files', sum(len(r[2]) for r in res), 'row groups', f'{time.time()-t:.0f}s', flush=True)
