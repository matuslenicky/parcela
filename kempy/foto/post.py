# Dokončenie renderu ako fotky: jemná vineta, doostrenie a zrno. python kempy/foto/post.py vstup.png vystup.jpg
import sys
from PIL import Image, ImageFilter, ImageChops
import random
src, dst = sys.argv[1], sys.argv[2]
im = Image.open(src).convert('RGB'); w, h = im.size
im = im.point([min(255, round(255 * (v / 255) ** .93 + 6 * (1 - v / 255) ** 2)) for v in range(256)] * 3)      # tiene svetlejšie, ako z dronu
im = im.filter(ImageFilter.UnsharpMask(radius=1.2, percent=55, threshold=2))
# vineta: radiálny gradient, okraje o ~14 % tmavšie
small = Image.new('L', (256, 256))
px = small.load()
for y in range(256):
    for x in range(256):
        dx, dy = (x - 127.5) / 127.5, (y - 127.5) / 127.5; d = min(1.0, (dx * dx + dy * dy) ** 0.5 / 1.41)
        px[x, y] = int(255 * (1 - 0.14 * d ** 2.2))
vig = small.resize((w, h), Image.BILINEAR)
im = ImageChops.multiply(im, Image.merge('RGB', (vig, vig, vig)))
# zrno ako zo snímača
noise = Image.effect_noise((w, h), 7).convert('L')
grain = Image.merge('RGB', (noise, noise, noise))
im = Image.blend(im, ImageChops.overlay(im, grain), 0.18) if hasattr(ImageChops, 'overlay') else im
im.save(dst, quality=90)
print('ok', dst)
