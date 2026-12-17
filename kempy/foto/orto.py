# Ortofotka pre okolie kempu bez tieňov, žeriava a staveniska: python kempy/foto/orto.py kempy/_src/<kemp>/orto.jpg kempy/foto/out/orto-<kemp>.jpg
import sys
import numpy as np
from PIL import Image, ImageFilter
Image.MAX_IMAGE_PIXELS = None
im = Image.open(sys.argv[1]).convert('RGB').resize((2200, 2200), Image.LANCZOS); a = np.asarray(im, np.float32) / 255
r, g, b = a[..., 0], a[..., 1], a[..., 2]; lum = .3 * r + .59 * g + .11 * b
zle = (lum < .37) | (b > r * 1.04) & (lum < .75) | (b > r * 1.15) | ((np.max(a, 2) - np.min(a, 2) < .13) & (lum > .62) & (np.arange(2200)[None, :] > 1330))                       # tieň, modrý žeriav, voda
m = Image.fromarray((zle * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(5)); m = np.asarray(m, np.float32)[..., None] / 255
q = np.random.default_rng(4); n = sum(np.asarray(Image.fromarray((q.random((s, s)) * 255).astype(np.uint8)).resize((2200, 2200), Image.BICUBIC), np.float32) / 255 * w for s, w in ((24, .5), (110, .3), (700, .2)))[..., None]
trava = np.array([.36, .45, .22]) * (1 - n) + np.array([.50, .54, .30]) * n                # tráva hrádze: zelená až vysušená
out = np.clip(a * (1 - m) + trava * m, 0, 1); Image.fromarray((out * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2)).save(sys.argv[2], quality=90); print('ok', sys.argv[2], 'nahradené %.0f %%' % (zle.mean() * 100))
