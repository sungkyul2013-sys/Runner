"""Fetch rows of an Overture type inside lon/lat boxes. usage: ov_fetch.py type out.parquet w s e n [w s e n ...]"""
import sys, json, io, time, urllib.request, concurrent.futures as cf, threading
import pyarrow as pa, pyarrow.parquet as pq, pyarrow.compute as pc
B='https://overturemaps-us-west-2.s3.us-west-2.amazonaws.com/'
typ, out = sys.argv[1], sys.argv[2]; v=list(map(float, sys.argv[3:])); boxes=[v[i:i+4] for i in range(0,len(v),4)]
COLS={'building':['id','geometry','bbox','names','height','min_height','num_floors','class','subtype','roof_shape','facade_color','roof_color','facade_material','is_underground','level'],
 'segment':['id','geometry','bbox','names','subtype','class','subclass','connectors','road_surface','road_flags','level_rules','width_rules','speed_limits','access_restrictions','routes'],
 'infrastructure':['id','geometry','bbox','names','subtype','class','surface','width','height','level'],
 'water':['id','geometry','bbox','names','subtype','class','is_salt'],
 'land_use':['id','geometry','bbox','names','subtype','class']}[typ]
class F(io.RawIOBase):
    def __init__(s,url,size): s.url=url; s.size=size; s.p=0; s.cache=[]
    def readable(s): return True
    def seekable(s): return True
    def tell(s): return s.p
    def seek(s,o,w=0): s.p = o if w==0 else s.p+o if w==1 else s.size+o; return s.p
    def fetch(s,a,b):
        for i in range(5):
            try: return urllib.request.urlopen(urllib.request.Request(s.url,headers={'Range':f'bytes={a}-{b-1}'}),timeout=90).read()
            except Exception:
                if i==4: raise
                time.sleep(1+i)
    def read(s,n=-1):
        if n<0: n=s.size-s.p
        a,b=s.p,min(s.size,s.p+n)
        for ca,cb,d in s.cache:
            if ca<=a and b<=cb: s.p=b; return d[a-ca:b-ca]
        d=s.fetch(a,b); s.p=b
        if n<=1<<22: s.cache.append((a,b,d)); s.cache=s.cache[-8:]
        return d
    def readinto(s,buf): d=s.read(len(buf)); buf[:len(d)]=d; return len(d)
idx=json.load(open(f'ov/idx_{typ}.json'))
def hit(x0,x1,y0,y1): return any(x1>=w and x0<=e and y1>=so and y0<=n for w,so,e,n in boxes)
jobs=[]
for key,size,rgs in idx:
    g=[r[0] for r in rgs if hit(*r[2:6])]
    for i in range(0,len(g),6): jobs.append((key,size,g[i:i+6]))
print(typ,len(jobs),'jobs',sum(len(j[2]) for j in jobs),'row groups',flush=True)
metas={}; lock=threading.Lock()
def job(j):
    key,size,g=j; f=F(B+key,size)
    with lock: md=metas.get(key)
    pf=pq.ParquetFile(pa.PythonFile(f,'r'),metadata=md,pre_buffer=True)
    with lock: metas[key]=pf.metadata
    have=set(pf.schema_arrow.names); t=pf.read_row_groups(g,columns=[c for c in COLS if c in have],use_threads=False)
    bb=t['bbox'].combine_chunks()
    x0,x1,y0,y1=(bb.field(q) for q in ('xmin','xmax','ymin','ymax'))
    m=None
    for w,s,e,n in boxes:
        k=pc.and_(pc.and_(pc.less_equal(x0,e),pc.greater_equal(x1,w)),pc.and_(pc.less_equal(y0,n),pc.greater_equal(y1,s)))
        m=k if m is None else pc.or_(m,k)
    return t.filter(m)
t0=time.time()
with cf.ThreadPoolExecutor(12) as ex: ts=list(ex.map(job,jobs))
ts=[t for t in ts if t.num_rows]
t=pa.concat_tables(ts,promote_options='default') if ts else None
if t is not None: pq.write_table(t,out,compression='zstd'); print(typ,out,t.num_rows,'rows',f'{time.time()-t0:.0f}s',flush=True)
