# Kamery 3D mapy: pohľad na celé Slovensko, pohľad na okolie kempu a let medzi nimi. Všetko v jednotkách scény (10 km), počíta sa z nastavenia.json.
import math, os
import numpy as np
from mapa import DATA, KX, KY, N, zbiehanie
U = 10000.0; O = N['okolie']['kamera']; S = N['slovensko'].get('kamera', {})
TEL = (1120, 1400)                                          # výrez okolia pre telefón (4 : 5) v mierke základného obrázka šírky 1920
SEVER = zbiehanie(N['kemp']['lon'])                        # kurz kamery, pri ktorom je pri kempe hore presne zemepisný sever

def okolie(pomer=16 / 9):
    """kamera okolia: sklon a kurz podľa nastavení, kemp v strede šírky a na kemp_y výšky obrazu 16:9; iný pomer strán = iný výrez tej istej kamery"""
    s = math.radians(O['sklon']); t = math.tan(math.radians(O['zorny_uhol'] / 2)); vzd = O['sirka_km'] / 10 / 2 / t; H, D = vzd * math.sin(s), vzd * math.cos(s)
    p = H / math.tan(s + math.atan((O['kemp_y'] - .5) * 2 * t * 9 / 16)); d = D - p      # o toľko je stred obrazu severnejšie než kemp
    h = math.radians(SEVER); return {'ciel': [KX / U + d * math.sin(h), KY / U + d * math.cos(h), 0.0], 'vzd': vzd, 'sklon': O['sklon'], 'kurz': SEVER, 'zorny': O['zorny_uhol']}

def _obrys(ex, hrubka):
    """body modelu na obvode (terén aj spodok steny) a najvyššie vrcholy: podľa nich sa model zmestí do obrazu"""
    d = np.load(os.path.join(DATA, 'scena', 'sk-siet.npz')); e = np.load(os.path.join(DATA, 'scena', 'ok-siet.npz')); p = []
    for q in (d, e): v = q['v']; s = v[np.unique(q['stena'])]; p += [s, np.c_[s[:, :2], np.full(len(s), -hrubka * U / ex)], v[np.argsort(-v[:, 2])[:4000]]]
    return np.concatenate(p)

def slovensko(pomer=16 / 9, ex=None, hrubka=None):
    """kamera na celé Slovensko: model je vodorovne v strede, zaberá sirka šírky obrazu a jeho horný okraj je na hore výšky (nad ním miesto na nadpis)"""
    v = N['vzhlad']; ex, hrubka = ex or v['ex'], hrubka or v['hrubka']; z = 'sirka_na_vysku' if pomer < 1 else 'sirka'; P = _obrys(ex, hrubka); P = np.c_[P, np.ones(len(P))]
    zor = O['zorny_uhol'] if pomer > 1 else math.degrees(2 * math.atan(math.tan(math.radians(O['zorny_uhol'] / 2)) * TEL[0] / 1920)); k = {'ciel': [0.0, 0.0, 0.0], 'vzd': 100.0, 'sklon': S['sklon'], 'kurz': S['kurz'], 'zorny': zor}; h, s = math.radians(k['kurz']), math.radians(k['sklon'])
    for _ in range(40):
        q = P @ matica(k, pomer, 1.0, ex).T; q = q[:, :2] / q[:, 2:]; a, b = q.min(0), q.max(0); k['vzd'] *= (b[0] - a[0]) / pomer / S[z]; t = 2 * k['vzd'] * math.tan(math.radians(zor / 2)) / pomer                  # t = výška obrazu v jednotkách scény pri cieli
        dx = ((a[0] + b[0]) / 2 - pomer / 2) * t; stred = S['hore'] if pomer > 1 else .5 + S['stred_na_vysku'] - (b[1] - a[1]) / 2; dy = (a[1] - stred) * t / math.sin(s); k['ciel'][0] += dx * math.cos(h) - dy * math.sin(h); k['ciel'][1] += -dx * math.sin(h) - dy * math.cos(h)
    return k

def matica(k, w, h, ex=1.0):
    """3 × 4 matica: (x, y, z v metroch, 1) -> pixel obrazu w × h (z sa násobí prevýšením)"""
    s, c = math.radians(k['sklon']), math.radians(k['kurz']); f = np.array([math.sin(c) * math.cos(s), math.cos(c) * math.cos(s), -math.sin(s)]); r = np.array([math.cos(c), -math.sin(c), 0]); u = np.cross(r, f); eye = np.array(k['ciel']) - f * k['vzd']
    F = w / 2 / math.tan(math.radians(k['zorny']) / 2); K = np.array([[F, 0, w / 2], [0, -F, h / 2], [0, 0, 1]]) @ np.array([r, u, f]); M = np.zeros((3, 4)); M[:, :3] = K @ np.diag([1 / U, 1 / U, ex / U]); M[:, 3] = -K @ eye; return M

def let_kamier(pomer=16 / 9, n=None):
    """kamery letu: hladké súčasné priblíženie a posun (van Wijk a Nuij, 2003), pomalý rozbeh aj dojazd; prvá = slovensko(), posledná = okolie()"""
    L = N['let']; n = n or round(L['sekund'] * L['fps']); a, b = slovensko(pomer), okolie(pomer); b['zorny'] = a['zorny']; p = math.tan(math.radians(a['zorny'] / 2)); w0, w1 = 2 * a['vzd'] * p, 2 * b['vzd'] * p          # šírka záberu pri cieli
    if pomer < 1: w1 = O['sirka_km'] / 10 * TEL[0] / 1920; b['vzd'] = w1 / 2 / p
    c0, c1 = np.array(a['ciel'][:2]), np.array(b['ciel'][:2]); u1 = float(np.hypot(*(c1 - c0))); ro = L['ro']; r2 = ro * ro; B0, B1 = (w1 * w1 - w0 * w0 + r2 * r2 * u1 * u1) / (2 * w0 * r2 * u1), (w1 * w1 - w0 * w0 - r2 * r2 * u1 * u1) / (2 * w1 * r2 * u1); r0, r1 = (math.log(-q + math.sqrt(q * q + 1)) for q in (B0, B1)); Sd = (r1 - r0) / ro; von = []; b_ = w1                              # podrobný vzhľad nabehne, keď je záber najviac 1,75× širší než cieľ
    def poloha(t):
        t = min(max(t, 0), 1); e = t ** L['rozbeh'] / (t ** L['rozbeh'] + (1 - t) ** L['dojazd']) if 0 < t < 1 else t; s = e * Sd; u = w0 / r2 * (math.cosh(r0) * math.tanh(ro * s + r0) - math.sinh(r0)); w = w0 * math.cosh(r0) / math.cosh(ro * s + r0); u = min(max(u / u1, 0), 1); c = c0 + (c1 - c0) * u; g = e * e * (3 - 2 * e)
        q = min(max((math.log(w / b_) - math.log(1.75)) / -math.log(1.75), 0), 1); k = {'ciel': [float(c[0]), float(c[1]), 0.0], 'vzd': w / 2 / p, 'sklon': a['sklon'] + (b['sklon'] - a['sklon']) * g, 'kurz': a['kurz'] + (b['kurz'] - a['kurz']) * g + L['oblucik'] * math.sin(math.pi * e) ** 2, 'zorny': a['zorny']}; return k, q * q * (3 - 2 * q)
    for i in range(n): t = i / (n - 1); k, d = poloha(t); h = L['uzavierka'] / 2 / (n - 1); von.append((k, d, [poloha(t - h)[0], poloha(t + h)[0]]))
    von[0] = (a, 0.0, [a, a]); von[-1] = (b, 1.0, [b, b]); return von

if __name__ == '__main__':
    k = okolie(); print(k); M = matica(k, 1920, 1080, 3.5); p = M @ np.array([KX, KY, 162, 1]); print('kemp', p[:2] / p[2] / [1920, 1080])
