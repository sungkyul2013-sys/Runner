"""a sharp picture of the region around the game world from the open Sentinel-2 composites of ESA WorldCover (CC BY 4.0)
python3 -I earth_s2.py CACHE.npy   (118..152 E, 24..50 N, 96 pixels a degree, 4 bands red green blue infrared)"""
import sys, os, time, threading, numpy as np, rasterio
from concurrent.futures import ThreadPoolExecutor
from rasterio.enums import Resampling
L0, L1, B0, B1, N = 118, 152, 24, 50, 96; OUT = sys.argv[1]; T0 = time.time()
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR', CPL_VSIL_CURL_ALLOWED_EXTENSIONS='.tif', GDAL_HTTP_MAX_RETRY='4', GDAL_HTTP_RETRY_DELAY='1', VSI_CACHE='TRUE')
for k in ('CURL_CA_BUNDLE', 'SSL_CERT_FILE'):
    if os.path.exists('/root/.ccr/ca-bundle.crt'): os.environ.setdefault(k, '/root/.ccr/ca-bundle.crt')
A = np.zeros(((B1-B0)*N, (L1-L0)*N, 4), np.uint16); done = [0, 0, 0]; lock = threading.Lock()
def one(q):
    b, l = q; u = f'/vsicurl/https://esa-worldcover-s2.s3.eu-central-1.amazonaws.com/rgbnir/2021/N{b:02d}/ESA_WorldCover_10m_2021_v200_N{b:02d}E{l:03d}_S2RGBNIR.tif'
    try:
        with rasterio.open(u) as d: a = d.read(out_shape=(d.count, N, N), resampling=Resampling.average)
        with lock: A[(B1-1-b)*N:(B1-b)*N, (l-L0)*N:(l-L0+1)*N] = np.moveaxis(a[:4], 0, -1); done[0] += 1
    except Exception as e:
        with lock: done[1 if 'does not exist' in str(e) or '404' in str(e) or '403' in str(e) else 2] += 1
        if done[2] in (1, 2, 3) and '404' not in str(e): print(b, l, str(e)[:160], flush=True)
    n = sum(done)
    if n % 60 == 0: print(f'{time.time()-T0:.0f}s', n, done, flush=True)
Q = [(b, l) for b in range(B0, B1) for l in range(L0, L1)]
with ThreadPoolExecutor(20) as ex: list(ex.map(one, Q))
np.save(OUT, A); print('saved', A.shape, done, A.reshape(-1, 4).max(0), f'{time.time()-T0:.0f}s')
