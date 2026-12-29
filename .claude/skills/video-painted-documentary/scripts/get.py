"""Downloads Wikimedia Commons pictures (public domain or CC0 only) and records licence and author: get.py videos/<slug> [name="File title"] ... -> videos/<slug>/pictures/"""
import json
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from find import ask

D = Path(sys.argv[1]) / 'pictures'
D.mkdir(parents=True, exist_ok=True)
notes = json.loads((D / 'licences.json').read_text(encoding='utf8')) if (D / 'licences.json').exists() else {}
for a in sys.argv[2:]:
    name, title = a.split('=', 1)
    r = ask(titles='File:' + title, prop='imageinfo', iiprop='url|extmetadata', iiurlwidth=2400)
    p = next(iter(r['query']['pages'].values()))
    if 'imageinfo' not in p:
        print('MISSING', title)
        continue
    i = p['imageinfo'][0]
    m = {k: re.sub('<[^>]+>', '', i['extmetadata'].get(k, {}).get('value', '')).strip()[:160] for k in ('LicenseShortName', 'Artist', 'DateTimeOriginal')}
    if not re.match('Public domain|CC0', m['LicenseShortName']):
        print('NOT FREE ENOUGH', title, m)
        continue
    for _ in range(6):
        try:
            x = urllib.request.urlopen(urllib.request.Request(i.get('thumburl') or i['url'], headers={'User-Agent': 'image-research/1.0'}), timeout=60).read()
            break
        except urllib.error.HTTPError as e:
            if e.code != 429:
                raise
            time.sleep(int(e.headers.get('Retry-After') or 45))
    else:
        print('TOO BUSY', title)
        continue
    (D / f'{name}.jpg').write_bytes(x)
    notes[name] = {'title': title, 'page': i['descriptionurl'], **m}
    print(name, len(x) // 1024, 'KB', m)
    (D / 'licences.json').write_text(json.dumps(notes, ensure_ascii=False, indent=1), encoding='utf8')
    time.sleep(15)
