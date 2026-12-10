"""Webové textúry pre 3D kemp z fotografických CC0 sád v kempy/textury-zdroj (tie sú v .gitignore).

Farba kempu ostáva z modelu: z fotky sa berie len jas (kresba povrchu, sivá okolo strednej hodnoty 216 ako pri
pôvodných kreslených textúrach) a normálová mapa (hrbolatosť). Výstup: kempy/textury/<veľkosť>/<povrch>-farba.webp
a -normala.webp pre počítač (1024 px) a mobil (512 px).

Spustenie:  python -I kempy/build-textures.py
"""
import os, sys
import numpy as np
from PIL import Image, ImageOps, ImageStat, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
SRC, OUT = os.path.join(HERE, 'textury-zdroj'), os.path.join(HERE, 'textury')
SETS = {   # povrch: (priečinok, predpona súboru, kontrast kresby)
    'trava': ('trava', 'Grass004', 1.6), 'strk': ('strk', 'Gravel023', 1.35), 'asfalt': ('asfalt', 'asphalt_02', 1.8),
    'omietka': ('omietka', 'painted_plaster_wall', 1.6), 'drevo': ('drevo', 'weathered_brown_planks', 1.0),
    'kora': ('kora', 'bark_brown_02', 1.0), 'beton': ('beton', 'concrete_floor_02', 0.45), 'plech': ('plech-strecha', 'box_profile_metal_sheet', 1.5),
}
MEAN = 216
GRAIN = {'asfalt': 3}   # z fotky len jemné zrno (polomer v px pri 2K): praskliny a škvrny zmiznú, reliéf sa vypočíta zo zrna
NORMAL_ONLY = {'omietka', 'plech'}   # fasáda nesie okná v kreslenej textúre, z fotky sa berie len reliéf
SIZES = (1024, 512)


def detail(path, contrast):
    """jas fotky -> sivá kresba so stredom MEAN; kontrast zväčší alebo zmenší odchýlky od stredu"""
    g = ImageOps.grayscale(Image.open(path).convert('RGB'))
    m = ImageStat.Stat(g).mean[0] or 1
    lut = [max(0, min(255, round(MEAN + (v * MEAN / m - MEAN) * contrast))) for v in range(256)]
    return g.point(lut)


def grain(path, radius, contrast):
    """vysokopriepustný filter: odchýlka jasu od rozmazaného okolia, orezaná, aby tmavé praskliny nevyčnievali"""
    g = np.asarray(ImageOps.grayscale(Image.open(path).convert('RGB')), dtype=np.float32)
    blur = np.asarray(Image.fromarray(g.astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius)), dtype=np.float32)
    hp = np.clip(g - blur, -18, 18)
    det = Image.fromarray(np.clip(MEAN + hp * contrast, 0, 255).astype(np.uint8))
    h = hp / 18.0
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 0.45
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 0.45
    ln = np.sqrt(dx * dx + dy * dy + 1)
    nrm = np.stack([-dx / ln, dy / ln, 1 / ln], -1) * 0.5 + 0.5   # konvencia three.js (+Y hore)
    return det, Image.fromarray((nrm * 255).astype(np.uint8), 'RGB')


def main():
    report = {}
    for name, (folder, pre, contrast) in SETS.items():
        col = os.path.join(SRC, folder, pre + '_farba_2k.jpg')
        nor = os.path.join(SRC, folder, pre + '_normala_2k.jpg')
        if not (os.path.exists(col) and os.path.exists(nor)):
            sys.exit('chýba zdroj: ' + name + ' (' + folder + ')')
        d, n = detail(col, contrast), Image.open(nor).convert('RGB')
        if name in GRAIN:
            d, n = grain(col, GRAIN[name], contrast)
        for s in SIZES:
            o = os.path.join(OUT, str(s)); os.makedirs(o, exist_ok=True)
            f1, f2 = os.path.join(o, name + '-farba.webp'), os.path.join(o, name + '-normala.webp')
            if name in NORMAL_ONLY:
                f1 = f2
            else:
                d.resize((s, s), Image.LANCZOS).save(f1, 'WEBP', quality=82, method=6)
            n.resize((s, s), Image.LANCZOS).save(f2, 'WEBP', quality=90, method=6)
            report.setdefault(str(s), 0)
            report[str(s)] += (0 if f1 == f2 else os.path.getsize(f1)) + os.path.getsize(f2)
    for s, b in report.items():
        print(f'{s} px: {len(SETS) * 2 - len(NORMAL_ONLY)} súborov, {b / 1048576:.2f} MB')


if __name__ == '__main__':
    main()
