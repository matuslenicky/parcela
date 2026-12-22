# Obrázok pre zdieľanie odkazu (Facebook, WhatsApp): titulná fotka kempu a logo. python kempy/pullmann/web/_dielna/nahlad.py
import os
from PIL import Image, ImageDraw, ImageFilter
WEB = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); W, H = 1200, 630
im = Image.open(os.path.join(WEB, 'fotky', 's', 'uvod.webp')).convert('RGB'); k = W / im.width; im = im.resize((W, round(im.height * k)), Image.LANCZOS); y = round((im.height - H) * .62); im = im.crop((0, y, W, y + H))
t = Image.new('L', (W, H), 0); d = ImageDraw.Draw(t); [d.line((0, q, W, q), fill=int(190 * max(0, (q - H * .42) / (H * .58)))) for q in range(H)]
im.paste(Image.new('RGB', (W, H), (18, 32, 27)), (0, 0), t); g = Image.open(os.path.join(WEB, 'obr', 'logo-svetle.webp')).convert('RGBA'); g = g.resize((400, round(g.height * 400 / g.width)), Image.LANCZOS)
im.paste(g, (56, H - g.height - 48), g); im.save(os.path.join(WEB, 'obr', 'nahlad.jpg'), quality=84, optimize=True); print(os.path.getsize(os.path.join(WEB, 'obr', 'nahlad.jpg')))
