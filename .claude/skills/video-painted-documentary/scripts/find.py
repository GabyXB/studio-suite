"""Lists Wikimedia Commons pictures for the painted-documentary type: find.py <words> ... (each argument is one search)."""
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request


def ask(**k):
    u = 'https://commons.wikimedia.org/w/api.php?' + urllib.parse.urlencode(dict(format='json', action='query', **k))
    for _ in range(5):
        try:
            r = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'image-research/1.0'}), timeout=25))
        except urllib.error.HTTPError as e:  # told to slow down: wait as long as asked
            r = {'error': {'code': str(e.code)}}
            time.sleep(int(e.headers.get('Retry-After') or 30))
        if 'error' not in r:
            return r
        time.sleep(4)
    return r


for s in sys.argv[1:] if __name__ == "__main__" else []:
    r = ask(generator='search', gsrsearch=s, gsrnamespace=6, gsrlimit=10, prop='imageinfo', iiprop='size|extmetadata')
    print('##', s, r.get('error', {}).get('code', ''))
    for p in r.get('query', {}).get('pages', {}).values():
        i = p['imageinfo'][0]
        print('  ', p['title'][5:110], i['width'], i['height'], i['extmetadata'].get('LicenseShortName', {}).get('value'))
    time.sleep(8)
