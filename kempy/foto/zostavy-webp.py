# Snímky zo zostavy.cjs -> kempy/<kemp>/fotky/z: karta 720 x 480 a riadok 240 x 160 (-s), zoznam zostavy.json
# python kempy/foto/zostavy-webp.py <priečinok so snímkami> <fotky/z>
import os, shutil, sys
from PIL import Image
SRC, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True); n = 0; b = 0
for f in sorted(os.listdir(SRC)):
    if not f.endswith('.png'): continue
    im = Image.open(os.path.join(SRC, f)).convert('RGB')
    for w, q, s in ((720, 70, ''), (240, 62, '-s')):
        p = os.path.join(OUT, f[:-4] + s + '.webp'); im.resize((w, round(w * im.height / im.width)), Image.LANCZOS).save(p, quality=q, method=6); b += os.path.getsize(p)
    n += 1
shutil.copy(os.path.join(SRC, 'zostavy.json'), OUT)
print('náhľadov', n, 'spolu', round(b / 1e6, 1), 'MB')
