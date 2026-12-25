"""collect finished ElevenLabs takes: reads the links out of this session's own tool results and downloads what is new"""
import json,re,os,sys,glob,urllib.request
T=sorted(glob.glob('/root/.claude/projects/-home-user-Runner/2fda49e3-f685-5feb-9761-a14bd043c267.jsonl'))[-1]
D=os.path.dirname(os.path.abspath(__file__)); M=os.path.join(D,'takes.json'); man=json.load(open(M)) if os.path.exists(M) else {}
seen=0
def lines():
    yield from open(T,errors='replace')
    for q in sorted(glob.glob('/root/.claude/projects/-home-user-Runner/2fda49e3-f685-5feb-9761-a14bd043c267/tool-results/*.txt'),key=os.path.getmtime)[-12:]:
        t=open(q,errors='replace').read()
        if 'generation_links' in t: yield json.dumps({'x':t})
for line in lines():
    if 'fallback_download_url' not in line: continue
    try: o=json.loads(line)
    except Exception: continue
    def walk(v):
        if isinstance(v,str):
            if 'generation_links' in v:
                try: yield json.loads(v)
                except Exception: pass
        elif isinstance(v,dict):
            for q in v.values(): yield from walk(q)
        elif isinstance(v,list):
            for q in v: yield from walk(q)
    for r in walk(o):
        L={g['generation_id']:(g.get('fallback_download_url') or g['download_url']) for g in r.get('generation_links',[])}
        for g in r.get('generations',[]):
            if g['status']!='completed' or g['id'] not in L: continue
            m=man.setdefault(g['id'],{}); m.update(prompt=g.get('prompt'),dur=g.get('duration_secs'),model=g.get('model_id'),credits=(g.get('price') or {}).get('credits')); f=os.path.join(D,'raw',g['id']+'.mp3')
            if not os.path.exists(f):
                try:
                    with urllib.request.urlopen(L[g['id']],timeout=40) as q: b=q.read()
                    open(f,'wb').write(b); seen+=1; print('new',g['id'],len(b),(g.get('prompt') or '')[:70])
                except Exception as e: print('fail',g['id'],str(e)[:120])
json.dump(man,open(M,'w'),indent=1,ensure_ascii=False); print(seen,'new,',len(man),'takes,',round(sum((m.get('credits') or 0) for m in man.values()),1),'credits')
