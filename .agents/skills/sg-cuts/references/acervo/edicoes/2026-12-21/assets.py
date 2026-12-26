from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import Path
from urllib.parse import quote, urljoin
import requests
from bs4 import BeautifulSoup
from PIL import Image
import json

root = Path(__file__).resolve().parent / "assets"
root.mkdir(exist_ok=True)
names = {
    "capitol": "United States Capitol - west front.jpg",
    "sotto": "Vicente C. Sotto III, Senate portrait 2025.png",
    "barrot": "Barrot Portrait officiel (cropped).jpg",
    "tedros": "Tedros Adhanom Ghebreyesus 2024.jpg",
    "valli": "Frankie Valli 2012-10-27 3.jpg",
    "ponte": "Oiapoque (30690772818).jpg",
    "sarney": "José Sarney em entrevista ao Senado (cortada).jpg",
}
headers = {"User-Agent": "SGCutsEditorial/1.0 (local video production; Commons attribution retained)"}
def fetch(item):
    key, title = item
    url = "https://commons.wikimedia.org/wiki/File:" + quote(title.replace(" ", "_"))
    try:
        response = requests.get(url, headers=headers, timeout=16)
        response.raise_for_status()
        page = BeautifulSoup(response.content, "html.parser")
        photo = page.select_one(".fullImageLink a")
        if photo is None:
            raise ValueError("imagem de arquivo ausente")
        preview = photo.find("img")
        picture_url = urljoin(url, preview['src'] if preview and preview.get('src') else photo['href'])
        raw = requests.get(picture_url, headers=headers, timeout=25)
        raw.raise_for_status()
        with Image.open(BytesIO(raw.content)) as picture:
            picture = picture.convert("RGB")
            picture.thumbnail((1100, 1000), Image.Resampling.LANCZOS)
            picture.save(root / f"{key}.jpg", quality=91)
        author = page.select_one("#fileinfotpl_aut + td")
        license = page.select_one(".licensetpl_short")
        info = {"url": url, "author": author.get_text(" ", strip=True) if author else "",
                "license": license.get_text(" ", strip=True) if license else "Domínio público"}
        return key, info
    except (requests.RequestException, ValueError, OSError) as error:
        print(key, str(error)[:130], flush=True)
        return key, None

with ThreadPoolExecutor(max_workers=2) as executor:
    record = root / "credits.json"
    credits = json.loads(record.read_text(encoding='utf-8')) if record.exists() else {}
    credits.update({key: data for key, data in executor.map(fetch, [(k,v) for k,v in names.items() if k not in credits]) if data})
(root / "credits.json").write_text(json.dumps(credits, ensure_ascii=False, indent=2), encoding="utf-8")
print("Fotos:", ", ".join(credits), flush=True)
world_url = "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_50m_admin_0_countries.geojson"
if (root / "world.geojson").exists(): raise SystemExit(0)
world = requests.get(world_url, headers=headers, timeout=35)
world.raise_for_status()
(root / "world.geojson").write_bytes(world.content)
print("Mapa Natural Earth", flush=True)
