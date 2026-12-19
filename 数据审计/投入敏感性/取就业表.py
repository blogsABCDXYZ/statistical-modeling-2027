from pathlib import Path
import requests
from PIL import Image
p=Path(__file__).resolve().parent
for y in range(2021,2025):
 f=p/f'年鉴{y}_4-3.jpg'
 if not f.exists():
    url=f'https://www.stats.gov.cn/sj/ndsj/{y}/html/C04-03.jpg'
    r=requests.get(url,timeout=15)
    r.raise_for_status()
    assert r.content[:2]==b'\xff\xd8'
    f.write_bytes(r.content)
 print(y,Image.open(f).size)
