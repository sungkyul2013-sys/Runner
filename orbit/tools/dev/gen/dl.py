import sys,json,os,urllib.request,concurrent.futures as cf
repo,out=sys.argv[1],sys.argv[2]; pats=sys.argv[3:]
L=json.load(urllib.request.urlopen(f'https://huggingface.co/api/models/{repo}/tree/main?recursive=true',timeout=60)); L=[f for f in L if f['type']=='file' and any(f['path'].startswith(p) for p in pats)]
jobs=[]
for f in L:
    p=os.path.join(out,f['path']); os.makedirs(os.path.dirname(p),exist_ok=True); n=f['size']
    if os.path.exists(p) and os.path.getsize(p)==n and not os.path.exists(p+'.part'): continue
    open(p+'.part','w').close(); fh=open(p,'wb'); fh.truncate(n); fh.close(); B=1<<27; jobs+=[(f['path'],p,a,min(n,a+B)) for a in range(0,max(n,1),B)]
def go(j):
    f,p,a,b=j
    if a==b: return
    for k in range(6):
        try:
            d=urllib.request.urlopen(urllib.request.Request(f'https://huggingface.co/{repo}/resolve/main/{f}',headers={'Range':f'bytes={a}-{b-1}'}),timeout=180).read()
            if len(d)!=b-a: raise IOError('short')
            fd=os.open(p,os.O_WRONLY); os.pwrite(fd,d,a); os.close(fd); return
        except Exception as e: err=e
    raise err
with cf.ThreadPoolExecutor(8) as ex: list(ex.map(go,jobs))
for f in L:
    q=os.path.join(out,f['path'])+'.part'
    if os.path.exists(q): os.remove(q)
print('DLDONE',sum(f['size'] for f in L)/1e9)
