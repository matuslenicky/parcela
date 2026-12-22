# Fotky kempu pre web: výrez, zakrytie značiek áut, zmenšenie. Zdroje sú fotky kempu z jeho webu, Instagramu a Facebooku (kempy/_src/pullmann, mimo gitu).
# python kempy/pullmann/web/_dielna/fotky.py [názov …]
import glob, json, os, sys
from PIL import Image, ImageFilter, ImageOps
TU = os.path.dirname(os.path.abspath(__file__)); WEB = os.path.dirname(TU); SRC = os.path.normpath(os.path.join(WEB, '..', '..', '_src', 'pullmann'))
D = {'F': 'foto', 'G': 'foto-galeria', 'I': 'ig-2026-12-22', 'FB': 'fb-2026-12-22'}
S = json.load(open(os.path.join(TU, 'fotky.json'), encoding='utf-8')); len_ = set(sys.argv[1:])
os.makedirs(os.path.join(WEB, 'fotky', 's'), exist_ok=True)

def nacitaj(z, rozmaz):
    d, n = z.split('/', 1); l = [p for p in sorted(glob.glob(os.path.join(SRC, D[d], '*'))) if n in os.path.basename(p) and (n[0] == '_' or n.startswith('x_') or os.path.basename(p).startswith(n))]
    if not l: raise SystemExit('chýba ' + z)
    im = ImageOps.exif_transpose(Image.open(l[0])).convert('RGB'); W, H = im.size
    for a, b, c, e in rozmaz or []:                                            # značka auta alebo cudzie číslo: rozmazať s mäkkým okrajom
        q = (int(a * W / 100), int(b * H / 100), int(c * W / 100), int(e * H / 100)); w, h = q[2] - q[0], q[3] - q[1]; v = im.crop(q).filter(ImageFilter.GaussianBlur(max(6, h * .32)))
        m = Image.new('L', (w, h), 0); m.paste(255, (int(w * .06), int(h * .12), int(w * .94), int(h * .88))); im.paste(v, q[:2], m.filter(ImageFilter.GaussianBlur(max(2, h * .08))))
    return im

def vyrez(im, v):
    W, H = im.size; return im.crop((round(v[0] * W / 100), round(v[1] * H / 100), round(v[2] * W / 100), round(v[3] * H / 100))) if v else im

def uloz(im, meno, sirka, q, avif=False):
    if im.width > sirka: im = im.resize((sirka, round(im.height * sirka / im.width)), Image.LANCZOS)
    im.save(os.path.join(WEB, 'fotky', meno + '.webp'), quality=q, method=6)
    if avif: im.save(os.path.join(WEB, 'fotky', meno + '.avif'), quality=max(40, q - 18), speed=4)
    return im.size

M = {}; mp = os.path.join(TU, 'fotky-rozmery.json')
if os.path.exists(mp): M = json.load(open(mp))
for n, s in S['sceny'].items():
    if len_ and n not in len_: continue
    im = nacitaj(s['z'], s['r']); a = vyrez(im, s['pc']); b = vyrez(im, s['tel'])
    M['s/' + n] = [uloz(a, 's/' + n, 1920, 68, True), uloz(b, 's/' + n + '-tel', 860, 66, True)]
    c = ImageOps.fit(a, (300, 200), Image.LANCZOS); c.save(os.path.join(WEB, 'fotky', 's', n + '-m.webp'), quality=72, method=6)
for n, s in S['fotky'].items():
    if len_ and n not in len_: continue
    im = vyrez(nacitaj(s[0], s[2] if len(s) > 2 else None), s[1] if len(s) > 1 else None)
    M[n] = [uloz(im, n, 1400 if im.width >= im.height else 1000, 66), uloz(im, n + '-m', 600, 64)]
json.dump(M, open(mp, 'w'), indent=0)
v = [os.path.getsize(p) for p in glob.glob(os.path.join(WEB, 'fotky', '**', '*'), recursive=True) if os.path.isfile(p) and p.endswith(('.webp', '.avif'))]; print(len(v), 'súborov', round(sum(v) / 1e6, 2), 'MB')
