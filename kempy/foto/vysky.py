# Mapa výšok na web: 8-bitové PNG, výška nad trávnikom = 40 m × (hodnota / 255)². Steblá trávy (1–5 cm) v nej robia šum, ktorý na webe nič nenesie
# a súbor zdvojnásobí; na holom trávniku (nič nad 25 cm v okolí 9 × 9 bodov) sa preto vyhladí mediánom. Okraje stromov, kríkov, vecí a budov ostávajú presné.
#   python kempy/foto/vysky.py <priečinok so zábermi> <priečinok fotky>     prevedie znova všetky mapy výšok, ktoré na webe už sú
import os, sys
import numpy as np
from PIL import Image, ImageFilter

def hladke(im):
    im = im.convert('L'); a = np.asarray(im); vedla = np.asarray(im.filter(ImageFilter.MaxFilter(9)))
    return Image.fromarray(np.where((a <= 16) & (vedla <= 20), np.asarray(im.filter(ImageFilter.MedianFilter(9))), a).astype('uint8'))

def uloz(z, do): hladke(Image.open(z)).save(do + '.part', 'PNG', optimize=True); os.replace(do + '.part', do); return os.path.getsize(do)
def _jeden(q): return uloz(*q)

if __name__ == '__main__':
    from multiprocessing import Pool
    S, D = sys.argv[1:3]; f = sorted(n for n in os.listdir(D) if n.endswith('.v.png') and os.path.exists(os.path.join(S, n)))
    pred = sum(os.path.getsize(os.path.join(D, n)) for n in f)
    with Pool(int(os.environ.get('VLAKNA', 6))) as p: po = sum(p.imap_unordered(_jeden, [(os.path.join(S, n), os.path.join(D, n)) for n in f], 4))
    print('máp výšok %d: %.1f MB -> %.1f MB' % (len(f), pred / 1e6, po / 1e6))
