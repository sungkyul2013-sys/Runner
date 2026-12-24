"""Download Copernicus GLO-30 tiles + WorldCover S2 RGBNIR + WorldCover map windows into local GeoTIFF-like npy mosaics.
usage: dem.py <kind dem|s2|lc> name w s e n [ovr]"""
import os,sys,math,time,numpy as np,rasterio,concurrent.futures as cf
from rasterio.windows import from_bounds
os.environ.update(AWS_NO_SIGN_REQUEST='YES',GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',CPL_VSIL_CURL_ALLOWED_EXTENSIONS='.tif',GDAL_HTTP_MULTIRANGE='YES',GDAL_CACHEMAX='512',VSI_CACHE='TRUE')
kind,name=sys.argv[1:3]; w,s,e,n=map(float,sys.argv[3:7]); ov=int(sys.argv[7]) if len(sys.argv)>7 else 1
step={'dem':1,'s2':1,'lc':3}[kind]; px={'dem':3600,'s2':12000,'lc':12000}[kind]//ov
def url(la,lo):
    if kind=='dem': return f'/vsicurl/https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N{la:02d}_00_E{lo:03d}_00_DEM/Copernicus_DSM_COG_10_N{la:02d}_00_E{lo:03d}_00_DEM.tif'
    if kind=='s2': return f'/vsicurl/https://esa-worldcover-s2.s3.eu-central-1.amazonaws.com/rgbnir/2021/N{la:02d}/ESA_WorldCover_10m_2021_v200_N{la:02d}E{lo:03d}_S2RGBNIR.tif'
    return f'/vsicurl/https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N{la:02d}E{lo:03d}_Map.tif'
W,H=round((e-w)*px),round((n-s)*px); nb=3 if kind=='s2' else 1
mos=np.zeros((nb,H,W),np.uint16 if kind=='s2' else np.float32 if kind=='dem' else np.uint8)
def job(t):
    la,lo=t; a0,b0,a1,b1=max(w,lo),max(s,la),min(e,lo+step),min(n,la+step)
    if a1<=a0 or b1<=b0: return 0
    try:
        with rasterio.open(url(la,lo)) as ds:
            win=from_bounds(a0,b0,a1,b1,ds.transform); ow,oh=round((a1-a0)*px),round((b1-b0)*px)
            d=ds.read(list(range(1,nb+1)),window=win,out_shape=(nb,oh,ow),resampling=rasterio.enums.Resampling.average if kind!='lc' else rasterio.enums.Resampling.nearest)
    except Exception as ex: print('missing',t,str(ex)[:60]); return 0
    ox,oy=round((a0-w)*px),round((n-b1)*px); mos[:,oy:oy+d.shape[1],ox:ox+d.shape[2]]=d[:,:H-oy,:W-ox]; return 1
t0=time.time(); la0=math.floor(s/step)*step; lo0=math.floor(w/step)*step
jobs=[(a,b) for a in range(la0,math.ceil(n),step) for b in range(lo0,math.ceil(e),step)]
with cf.ThreadPoolExecutor(8) as ex: k=sum(ex.map(job,jobs))
np.save(f'src/{kind}_{name}.npy',mos); open(f'src/{kind}_{name}.txt','w').write(f'{w} {s} {e} {n} {px}')
print(kind,name,mos.shape,k,'tiles',f'{time.time()-t0:.0f}s',flush=True)
