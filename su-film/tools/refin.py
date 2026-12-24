"""refin.py exr out.jpg '{finish}' [sharpen]   finish again, with film-style acutance"""
import sys, json, numpy as np, cv2; sys.path.insert(0,'/home/user/Runner/su-film/src'); import finish as F
b=F.load(sys.argv[1]); k=json.loads(sys.argv[3]); F.save(F.finish(b,**k),sys.argv[2])
