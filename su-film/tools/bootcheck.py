"""bootcheck.py take...   how the soles of the cloaked man lie: lowest point of each boot and how much of the sole is within 5 mm of it"""
import sys, numpy as np, os; sys.path.insert(0,'/home/user/Runner/su-film/src'); a=sys.argv[1:]; sys.argv=['x']
import bpy, inkman, manview
from mathutils import Matrix
R0='/tmp/claude-0/s/673020358756/scratchpad'; m=inkman.Man(R0+'/paths.json')
for t in a:
    t,_,f=t.partition('@'); f=int(f or 0); fo=next((f'{R0}/work/{q}/{t}' for q in ('man5','man4') if os.path.exists(f'{R0}/work/{q}/{t}.npz')),None); z=np.load(fo+'.npz'); r=z['o'][0][0]; v=manview.View(m,Matrix.Translation((-r[0],r[2],0))); v.X,v.G,v.o=z['X'],z['G'],z['o']; v.set(v.X[f],v.G[f],v.o[f],(0.,0.),f); bpy.context.view_layer.update()
    print('##',t,f,fo[-12:],'cloak lowest',round(float(v.X[f][:,1].min()),3))
    for o,W in v.bt:
        X=np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get('co',X); M=np.array(o.matrix_world); P=X.reshape(-1,3)@M[:3,:3].T+M[:3,3]; q=np.percentile(P[:,2],[0,.1,1,5,10,25]); lo=P[P[:,2]<P[:,2].min()+.012]; print('  ',o.name,len(P),'z percentiles 0/.1/1/5/10/25',q.round(3),'pts within 12 mm of lowest',len(lo),'span',np.ptp(lo[:,0]).round(3),np.ptp(lo[:,1]).round(3))
