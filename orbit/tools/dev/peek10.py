import os, numpy as np, rasterio, time
from rasterio.windows import from_bounds
from PIL import Image
os.environ.update(AWS_NO_SIGN_REQUEST='YES', GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR', CPL_VSIL_CURL_ALLOWED_EXTENSIONS='.tif', GDAL_HTTP_MULTIRANGE='YES')
def url(la, lo): return f'/vsicurl/https://esa-worldcover-s2.s3.eu-central-1.amazonaws.com/rgbnir/2021/N{la:02d}/ESA_WorldCover_10m_2021_v200_N{la:02d}E{lo:03d}_S2RGBNIR.tif'
def get(la, lo, b):
    with rasterio.open(url(la, lo)) as ds:
        print(ds.shape, ds.res, ds.dtypes, ds.overviews(1), ds.block_shapes[0])
        w = from_bounds(*b, ds.transform).round_offsets().round_lengths()
        return ds.read(window=w)
def tone(a):
    x = a[:3].astype(np.float32)/10000.0
    x = np.clip(x*3.2, 0, None); x = x/(1+x*0.35)
    x = np.clip(x,0,1)**(1/2.2)
    return (x.transpose(1,2,0)*255).astype(np.uint8)
t=time.time()
a = get(35,139,(139.70,35.52,139.82,35.62)); print(a.shape, a.max(), time.time()-t)
Image.fromarray(tone(a)).save('p_haneda.png')
a = get(37,126,(126.88,37.49,127.0,37.59)); Image.fromarray(tone(a)).save('p_seoul.png')
a = get(35,138,(138.66,35.30,138.82,35.42)); Image.fromarray(tone(a)).save('p_fuji.png')
