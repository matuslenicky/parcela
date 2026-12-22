# Dokončenie obrazu: lineárne RGBA + podiel modelu z Blendera -> biely stôl s jemným tieňom, tónová krivka, sRGB.
#   python kempy/mapa-sk/farby.py <vstup.npy> <vystup.png|webp> [sirka]
import sys
import numpy as np
from PIL import Image
F = {'exp': .76, 'tien': .55, 'tien_rgb': (.30, .32, .36), 'gama': 1.0, 'sytost': 1.05, 'svetla': .72}

def srgb(x): return np.where(x <= .0031308, x * 12.92, 1.055 * np.maximum(x, 1e-8) ** (1 / 2.4) - .055)
def dokonci(p, **k):
    q = {**F, **k}; p = p.astype(np.float32); a, m = np.clip(p[..., 3:4], 0, 1), np.clip(p[..., 4:5], 0, 1); x = np.maximum(p[..., :3], 0) * q['exp']           # farba je vynásobená podielom modelu
    L = (x @ np.array([.2126, .7152, .0722], np.float32))[..., None]; x = np.maximum(L + (x - L) * q['sytost'], 0)
    if q['gama'] != 1: x = x * (np.maximum(L, 1e-5) / .18) ** (q['gama'] - 1)                                                                   # kontrast okolo strednej sivej
    b = q['svetla']; x = np.where(x <= b, x, b + (1 - b) * (1 - np.exp(-(x - b) / (1 - b))))                                                     # svetlá sa ohnú, nič sa neprepáli natvrdo
    t = np.array(q['tien_rgb'], np.float32); s = np.clip((a - m - .02) / .98, 0, 1)                                                      # najslabší tieň preč, aby bolo pozadie presne biele
    return np.clip(srgb(np.clip(x + (1 - m) - s * q['tien'] * (1 - t), 0, 1)), 0, 1)
def uloz(rgb, von, sirka=None, q=88):
    im = Image.fromarray((rgb * 255 + .5).astype(np.uint8))
    if sirka: im = im.resize((sirka, round(im.height * sirka / im.width)), Image.LANCZOS)
    im.save(von, **({'quality': q, 'method': 6} if von.endswith('.webp') else {})); return im
if __name__ == '__main__': uloz(dokonci(np.load(sys.argv[1])), sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else None)
