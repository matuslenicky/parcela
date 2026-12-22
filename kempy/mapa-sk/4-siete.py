# Siete modelu: terén orezaný presne po štátnej hranici a bočná stena.  python kempy/mapa-sk/4-siete.py
# Hrubá sieť pokrýva celé Slovensko, v obdĺžniku okolia kempu má otvor, do ktorého sadne jemná sieť. Okraj otvoru je zošitý (rovnaké výšky na spoločnej hrane).
# Výstup: _data/scena/<v>-siet.npz: vrcholy (x, y, z v metroch, bez prevýšenia), rohy, zac (začiatky plôch), stena (dvojice bodov na hranici)
import os, sys
import numpy as np
from PIL import Image, ImageDraw
from mapa import DATA, N, rozsah_ok, rozsah_sk
from rastre import rozmaz, vzorka
HLADKO = N['hranica_hladko_m']                                             # hranica sa mierne vyhladí, aby bočná stena nebola zubatá
VON = os.path.join(DATA, 'scena'); H = np.load(os.path.join(DATA, 'hranica.npz'))['xy']; RS, RO = rozsah_sk(), rozsah_ok(); GS, GO = N['slovensko']['siet_m'], N['okolie']['siet_m']

def vnutro(roz, krok, uzly):
    """kladné vnútri hranice, záporné mimo; vyhladené, aby rez nebol zubatý"""
    m = 50 if krok >= 100 else 25; o = 80; w, h = round((roz[2] - roz[0]) / m) + 2 * o, round((roz[3] - roz[1]) / m) + 2 * o; r2 = (roz[0] - o * m, roz[1] - o * m, roz[2] + o * m, roz[3] + o * m)
    M = Image.new('L', (w, h), 0); q = np.empty(len(H) * 2); q[0::2] = (H[:, 0] - r2[0]) / m; q[1::2] = (r2[3] - H[:, 1]) / m; ImageDraw.Draw(M).polygon(q.tolist(), fill=255)
    a = rozmaz(np.asarray(M, np.float32) / 255, HLADKO / m); return vzorka(a, r2, m, *uzly) - .5

def vysky(v, roz, X, Y):
    K = N['slovensko' if v == 'sk' else 'okolie']; D = np.load(os.path.join(DATA, 'dem-%s.npy' % v)); D = rozmaz(D, .8 if v == 'sk' else 1.3); z = vzorka(D, roz, K['dem_m'], X, Y)
    kp = os.path.join(VON, v + '-koruny.npy')
    if os.path.exists(kp): k = np.load(kp).astype(np.float32); z = z + vzorka(rozmaz(k, 1.2), roz, K['farba_m'], X, Y)
    return z

def siet(v, vynechaj=None, okraj=None, meno=None):
    roz, g = (RS, GS) if v == 'sk' else (RO, GO); w, h = round((roz[2] - roz[0]) / g) + 1, round((roz[3] - roz[1]) / g) + 1
    xs, ys = roz[0] + np.arange(w) * g, roz[1] + np.arange(h) * g; X, Y = np.meshgrid(xs, ys); Zm = vysky(v, roz, X, Y).astype(np.float32); V = vnutro(roz, g, (X, Y))
    if okraj is not None:                                                    # výšky pri okraji obdĺžnika plynule prejdú do hrubej siete
        d = np.minimum.reduce([X - roz[0], roz[2] - X, Y - roz[1], roz[3] - Y]) / 6000; t = np.clip(d, 0, 1); t = t * t * (3 - 2 * t); Zh = okraj(X, Y); Zm = Zh * (1 - t) + Zm * t
    ins = V > 0; bun = np.ones((h - 1, w - 1), bool)
    if vynechaj is not None:
        ex, ey = xs[:-1] + g / 2, ys[:-1] + g / 2; bun &= ~((ex > vynechaj[0]) & (ex < vynechaj[2]))[None, :] | ~((ey > vynechaj[1]) & (ey < vynechaj[3]))[:, None]
    n4 = ins[:-1, :-1].astype(int) + ins[:-1, 1:] + ins[1:, 1:] + ins[1:, :-1]; cele = bun & (n4 == 4); cast = bun & (n4 > 0) & (n4 < 4)
    I = np.arange(w * h).reshape(h, w); q = np.stack([I[:-1, :-1][cele], I[:-1, 1:][cele], I[1:, 1:][cele], I[1:, :-1][cele]], 1)
    hr = {}; nove = []; poly = []; stena = []; fV, fZ = V.ravel(), Zm.ravel(); fX, fY = X.ravel(), Y.ravel()
    def prienik(a, b):
        k = (min(a, b), max(a, b))
        if k not in hr: t = fV[a] / (fV[a] - fV[b]); t = min(max(t, .02), .98); hr[k] = w * h + len(nove); nove.append((fX[a] + (fX[b] - fX[a]) * t, fY[a] + (fY[b] - fY[a]) * t, fZ[a] + (fZ[b] - fZ[a]) * t))
        return hr[k]
    for j, i in zip(*np.nonzero(cast)):
        r = (I[j, i], I[j, i + 1], I[j + 1, i + 1], I[j + 1, i]); p = []; von = []
        for a, b in zip(r, r[1:] + r[:1]):
            if fV[a] > 0: p.append(a)
            if (fV[a] > 0) != (fV[b] > 0): c = prienik(a, b); p.append(c); von.append((c, fV[a] > 0))
        poly.append(p); od = [c for c, z_von in von if z_von]; do = [c for c, z_von in von if not z_von]      # stena vedie od miesta, kde obvod bunky opúšťa vnútro, po miesto, kde sa doň vráti
        for a in od:
            k = min(range(len(von)), key=lambda s: (von[s][0] == a) * 9 + (von[s][1]) * 9); stena.append((a, do[od.index(a)] if len(do) == len(od) else von[k][0]))
    VX = np.concatenate([np.stack([fX, fY, fZ], 1), np.array(nove, float).reshape(-1, 3)]); rohy = np.concatenate([q.ravel(), np.array([a for p in poly for a in p], int)]); dl = np.concatenate([np.full(len(q), 4), np.array([len(p) for p in poly], int)])
    pouz = np.zeros(len(VX), bool); pouz[rohy] = True; mapa = np.cumsum(pouz) - 1; st = np.array(stena, int).reshape(-1, 2)
    np.savez(os.path.join(VON, (meno or v) + '-siet.npz'), v=VX[pouz].astype(np.float32), rohy=mapa[rohy].astype(np.int32), zac=np.concatenate([[0], np.cumsum(dl)[:-1]]).astype(np.int32), stena=mapa[st].astype(np.int32))
    print(meno or v, 'vrcholov', int(pouz.sum()), 'ploch', len(dl), 'stena', len(st), flush=True)
    if not meno: np.savez(os.path.join(VON, v + '-uzly.npz'), z=Zm, x0=roz[0], y0=roz[1], g=g)          # pravidelná mriežka výšok (riadok 0 = juh), z nej počíta aj premietanie
    return lambda x, y: vzorka(Zm[::-1], (roz[0] - g / 2, roz[1] - g / 2, roz[2] + g / 2, roz[3] + g / 2), g, x, y)

if __name__ == '__main__':
    hruba = siet('sk', vynechaj=RO)
    siet('ok', okraj=hruba)
    siet('sk', meno='cele')                                   # celé Slovensko bez otvoru: len na zapečenie svetla
