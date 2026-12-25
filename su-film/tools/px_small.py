# find and fetch a small rendition of each candidate clip, then make a 5-frame strip
import sys,os,subprocess,concurrent.futures as cf,itertools,json
S=sys.argv[1]; ids=sys.argv[2:]
out=f'{S}/assets/pexels/sm'
def head(u):
    r=subprocess.run(['curl','-sS','-m','12','-o','/dev/null','-I','-w','%{http_code}',u],capture_output=True,text=True); return r.stdout.strip()=='200'
def one(i):
    f=f'{out}/{i}.mp4'
    if not os.path.exists(f) or os.path.getsize(f)<20000:
        found=None
        for (w,h),fps in itertools.product([(640,360),(360,640),(640,338),(338,640),(960,540),(540,960),(506,960),(960,506)],[25,24,30,50,60]):
            q='sd'
            u=f'https://videos.pexels.com/video-files/{i}/{i}-{q}_{w}_{h}_{fps}fps.mp4'
            if head(u): found=u;break
        if not found: return i,'no small file found'
        subprocess.run(['curl','-sS','-m','60','-o',f,found])
    p=subprocess.run(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height,r_frame_rate:format=duration','-of','json',f],capture_output=True,text=True)
    try:
        j=json.loads(p.stdout); d=float(j['format']['duration']); s=j['streams'][0]
    except Exception as e: return i,'probe failed '+p.stderr[:80]
    subprocess.run(['ffmpeg','-y','-v','error','-i',f,'-vf',f'fps=5/{d:.3f},scale=-2:230,tile=5x1','-frames:v','1','-q:v','4',f'{S}/renders/check/s_{i}.jpg'])
    return i,f"{s['width']}x{s['height']} {d:.1f}s"
with cf.ThreadPoolExecutor(8) as ex:
    for r in ex.map(one,ids): print(*r,flush=True)
