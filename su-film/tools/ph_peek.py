"""ph_peek.py out.jpg id...   small colour pictures of several photographed grounds, with their real width"""
import sys, json, subprocess, concurrent.futures as cf, numpy as np, cv2
T=json.load(open('/tmp/claude-0/s/673020358756/scratchpad/work/ph_textures.json'))
def one(i):
    f=json.loads(subprocess.run(['curl','-sf','--retry','2','--max-time','30',f'https://api.polyhaven.com/files/{i}'],capture_output=True).stdout); q=f.get('Diffuse') or f.get('diff_png') or f.get('col_01'); u=q['1k']['jpg']['url']; b=subprocess.run(['curl','-sf','--retry','2','--max-time','40',u],capture_output=True).stdout; im=cv2.resize(cv2.imdecode(np.frombuffer(b,np.uint8),1),(330,330),interpolation=cv2.INTER_AREA); cv2.putText(im,f"{i} {T[i]['dimensions'][0]/1000:.1f}m",(4,322),0,.5,(0,0,0),3); cv2.putText(im,f"{i} {T[i]['dimensions'][0]/1000:.1f}m",(4,322),0,.5,(255,255,255),1); return im
ids=sys.argv[2:]; R=[]
with cf.ThreadPoolExecutor(8) as ex:
    for i,f in zip(ids,[ex.submit(one,i) for i in ids]):
        try: R.append(f.result())
        except Exception as e: print('ERR',i,repr(e)[:100])
n=6; R+= [np.zeros((330,330,3),np.uint8)]*((-len(R))%n); cv2.imwrite(sys.argv[1],np.vstack([np.hstack(R[k:k+n]) for k in range(0,len(R),n)]))
