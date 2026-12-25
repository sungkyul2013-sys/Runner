"""share of open water, of built-up land and of trees in the region around the game world from ESA WorldCover (CC BY 4.0)
python3 -I earth_wc.py CACHE.npy   (118..152 E, 24..50 N, 96 pixels a degree; 0 water, 1 built up, 2 trees; 0..255)"""
import sys, os, time, threading, numpy as np, rasterio
from concurrent.futures import ThreadPoolExecutor
L0, L1, B0, B1, N, K = 118, 152, 24, 50, 96, 8; OUT = sys.argv[1]; T0 = time.time()
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR', CPL_VSIL_CURL_ALLOWED_EXTENSIONS='.tif', GDAL_HTTP_MAX_RETRY='4', GDAL_HTTP_RETRY_DELAY='1', VSI_CACHE='TRUE')
if os.path.exists('/root/.ccr/ca-bundle.crt'): os.environ.setdefault('CURL_CA_BUNDLE', '/root/.ccr/ca-bundle.crt')
b0, b1, l0, l1 = B0//3*3, -(-B1//3)*3, L0//3*3, -(-L1//3)*3; A = np.zeros(((b1-b0)*N, (l1-l0)*N, 3), np.uint8); A[..., 0] = 255; done = [0, 0, 0]; lock = threading.Lock()
def one(q):
    b, l = q; u = f'/vsicurl/https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N{b:02d}E{l:03d}_Map.tif'; n = 3*N
    try:
        with rasterio.open(u) as d: a = d.read(1, out_shape=(n*K, n*K))
        s = lambda m: (m.reshape(n, K, n, K).mean((1, 3))*255+.5).astype(np.uint8)
        with lock: A[(b1-3-b)*N:(b1-b)*N, (l-l0)*N:(l-l0+3)*N] = np.stack([s((a == 80) | (a == 0)), s(a == 50), s(a == 10)], -1); done[0] += 1
    except Exception as e:
        with lock: done[1 if 'does not exist' in str(e) or '404' in str(e) or '403' in str(e) else 2] += 1
        if '404' not in str(e) and 'exist' not in str(e): print(b, l, str(e)[:160], flush=True)
with ThreadPoolExecutor(12) as ex: list(ex.map(one, [(b, l) for b in range(b0, b1, 3) for l in range(l0, l1, 3)]))
A = A[(b1-B1)*N:(b1-B0)*N, (L0-l0)*N:(L1-l0)*N]; np.save(OUT, A); print('saved', A.shape, done, A.reshape(-1, 3).mean(0), f'{time.time()-T0:.0f}s')
