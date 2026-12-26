from pathlib import Path
import json
import requests
from concurrent.futures import ThreadPoolExecutor

root = Path(__file__).resolve().parent / "assets"
endpoint = "https://earth-search.aws.element84.com/v1/search"
def search(box, dates, number=24):
    r=requests.get(endpoint,params={"collections":"sentinel-2-l2a","bbox":",".join(map(str,box)),
                               "datetime":dates,"limit":number},timeout=25)
    r.raise_for_status()
    return r.json()["features"]

# Use imagery up to the publication date. Restrict the view to the river bend around the bridge.
candidates = search([-51.846,3.825,-51.818,3.877],"2026-08-01T00:00:00Z/2026-12-17T23:59:59Z",80)
candidates = [f for f in candidates if "visual" in f["assets"]]
candidates.sort(key=lambda f:f["properties"].get("eo:cloud_cover",100))
(root / "sentinel-candidates.json").write_text(json.dumps(candidates[:12]),encoding="utf-8")
for f in candidates[:6]:
    print(f["id"],f["properties"]["eo:cloud_cover"],flush=True)
