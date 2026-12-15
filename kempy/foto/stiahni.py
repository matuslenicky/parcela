# Stiahne CC0 modely a oblohu z Poly Haven do kempy/foto/assets/<asset>/ (mimo gitu).
#   python kempy/foto/stiahni.py tree_small_02:2k jacaranda_tree:2k hdri:kloofendal_48d_partly_cloudy_puresky:4k
import json, os, sys, urllib.request

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets')
UA = {'User-Agent': 'kemp-foto/1.0'}


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
        return r.read()


def save(url, path, size=None):
    if os.path.exists(path) and (size is None or os.path.getsize(path) == size):
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    data = get(url)
    with open(path + '.part', 'wb') as f:
        f.write(data)
    os.replace(path + '.part', path)
    print('  ', os.path.relpath(path, ROOT), round(len(data) / 1e6, 1), 'MB')


for arg in sys.argv[1:]:
    parts = arg.split(':')
    if parts[0] == 'hdri':
        name, res = parts[1], parts[2]
        files = json.loads(get('https://api.polyhaven.com/files/' + name))
        f = files['hdri'][res]['exr']
        save(f['url'], os.path.join(ROOT, 'hdri', name + '_' + res + '.exr'), f['size'])
        continue
    name, res = parts[0], parts[1]
    files = json.loads(get('https://api.polyhaven.com/files/' + name))
    b = files['blend'][res]['blend']
    base = os.path.join(ROOT, name)
    save(b['url'], os.path.join(base, name + '_' + res + '.blend'), b['size'])
    for rel, inc in b.get('include', {}).items():
        save(inc['url'], os.path.join(base, rel), inc['size'])
    print(name, 'hotovo')
