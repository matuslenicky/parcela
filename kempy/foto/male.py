# Malé verzie záberov pre plynulé otáčanie: fotky/<meno>.webp + .v.png -> fotky/m/<meno>.webp (640 px) + .v.webp (400 px, bezstratovo)
#   python kempy/foto/male.py [priečinok fotky]      (predvolene kempy/pullmann/fotky; prevádza len nové a zmenené, volá ho aj publikuj.py)
# Prehliadka ich stiahne pre celé miesto naraz (asi 0,5 MB), takže otáčanie nečaká na sieť; ostrý záber sa doplní, keď obraz zastane.
import json, os, sys
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
S, SV, Q = 640, 400, 62

def novsi(a, b): return not os.path.exists(b) or os.path.getmtime(a) > os.path.getmtime(b)
def jeden(F, n):
    k = 0; a, b = os.path.join(F, n + '.webp'), os.path.join(F, 'm', n + '.webp')
    if novsi(a, b): Image.open(a).convert('RGB').resize((S, S), Image.LANCZOS).save(b, 'WEBP', quality=Q, method=6); k = 1
    a, b = os.path.join(F, n + '.v.png'), os.path.join(F, 'm', n + '.v.webp')
    if novsi(a, b): v = Image.open(a).convert('L').resize((SV, SV), Image.BOX); Image.merge('RGB', (v, v, v)).save(b, 'WEBP', lossless=True, method=6, exact=True); k = 1
    return k
def urob(F, mena):
    os.makedirs(os.path.join(F, 'm'), exist_ok=True)
    with ThreadPoolExecutor(6) as ex: nove = sum(ex.map(lambda n: jeden(F, n), mena))
    ref = {n + e for n in mena for e in ('.webp', '.v.webp')}; zmaz = [f for f in os.listdir(os.path.join(F, 'm')) if f not in ref]
    for f in zmaz: os.remove(os.path.join(F, 'm', f))
    return nove
def mena(M):
    P = M['prehlad']; SM = P.get('smery') or [{'img': P.get('img', 'kemp')}]
    return [SM[k]['img'] for k in P.get('have', [0])] + ['%s-%d' % (i.lower(), k) for i, m in M['miesta'].items() for k in m['have']]
if __name__ == '__main__':
    F = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'kempy', 'pullmann', 'fotky')
    J = os.path.join(F, 'fotky.json'); M = json.load(open(J, encoding='utf-8')); m = mena(M); n = urob(F, m)
    if M.get('male') != S: M['male'] = S; json.dump(M, open(J, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    v = sum(os.path.getsize(os.path.join(F, 'm', f)) for f in os.listdir(os.path.join(F, 'm'))); print('malých záberov %d, nových %d, spolu %.1f MB, na jeden smer %.0f KB' % (len(m), n, v / 1e6, v / 1024 / len(m)))
