from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import sys,json
sys.path.append(str(Path.home()/".codex/tools/sg-geografia"))
import numpy as np
from PIL import Image
import rasterio
from rasterio.warp import transform_bounds
from rasterio.windows import from_bounds
from rasterio.enums import Resampling

root=Path(__file__).resolve().parent/"assets"
data=json.loads((root/"sentinel-candidates.json").read_text(encoding="utf-8"))
bounds=(-51.874,3.808,-51.786,3.906)
def fetch(item):
    try:
        with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",GDAL_HTTP_TIMEOUT="16",GDAL_HTTP_MAX_RETRY="1"):
            with rasterio.open(item["assets"]["visual"]["href"]) as handler:
                target=transform_bounds("EPSG:4326",handler.crs,*bounds)
                window=from_bounds(*target,transform=handler.transform)
                if min(window.col_off,window.row_off) <0 or window.col_off+window.width>handler.width or window.row_off+window.height>handler.height:
                    return None
                image=np.moveaxis(handler.read([1,2,3],window=window,out_shape=(3,1000,900),resampling=Resampling.bilinear),0,-1)
        brightness=image.mean(axis=2)
        white=(brightness>148)&(image.max(axis=2)-image.min(axis=2)<32)
        cloud=float(white.mean()+white[300:700,250:650].mean()*2)
        print(item["id"],cloud,flush=True)
        return cloud,item,image
    except (rasterio.errors.RasterioError,ValueError) as e:
        print(item["id"],str(e)[:160],flush=True)
        return None
with ThreadPoolExecutor(max_workers=3) as pool:
    found=[entry for entry in pool.map(fetch,data[:6]) if entry]
if not found:
    raise SystemExit("Satellite crop unavailable")
_,meta,img=min(found,key=lambda x:x[0])
stack=np.stack([hit[2] for hit in found]).astype(np.float32)
bright=stack.mean(axis=3)
cloud=(bright>115)&((stack.max(axis=3)-stack.min(axis=3))<61)
cloud|=bright<22
stack[cloud]=np.nan
import warnings
with warnings.catch_warnings():
    warnings.simplefilter("ignore",category=RuntimeWarning)
    combined=np.nanmedian(stack,axis=0)
combined=np.where(np.isfinite(combined),combined,img).astype(np.uint8)
Image.fromarray(combined).save(root/"sentinel-oiapoque.jpg",quality=96)
(root/"sentinel-meta.json").write_text(json.dumps({"id":meta["id"],"datetime":meta["properties"]["datetime"],"bounds":bounds,
    "url":meta["assets"]["visual"]["href"]},indent=2),encoding="utf-8")
print(meta["id"],flush=True)
