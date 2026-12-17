# Obloha pre živé veci v izbe parcely (prehliadka zo záberov): tá istá HDRI ako v Blenderi (Poly Haven, CC0), pripravená tak, aby auto,
# stan či stôl v prehliadke svietili ako na vyrenderovanom zábere.
#   python kempy/foto/obloha.py <vstup_1k.hdr> kempy/pullmann/fotky/obloha.hdr  [--az 215] [--sirka 1024]
# 1. slnko: najjasnejšie miesto, jeho žiara sa zráta na ožiarenie (W/m² v jednotkách HDRI) a z oblohy sa vyberie (prehliadka ho dá ako
#    smerové svetlo s tieňom; v prostredí by bolo rozmazané a svietilo by aj do tieňa)
# 2. otočenie: stĺpce sa posunú tak, aby slnko stálo na azimute --az (ako scena.py: 90° − az od osi x, x = východ)
# 3. pod obzorom: odraz od trávnika a ciest (scéna v Blenderi má zem, HDRI „puresky“ nie)
# Zapíše <výstup>.hdr (RGBE, RLE) a <výstup>.json {slnko: {az, el, E}, obloha: {Eh}}.
import sys, json, math, os
import numpy as np

def citaj(p):
    b = open(p, 'rb').read(); i = 0; lines = []
    while True:
        j = b.index(b'\n', i); line = b[i:j].decode('ascii', 'replace'); i = j + 1
        if line.startswith('-Y') or line.startswith('+Y'): res = line; break
        lines.append(line)
    t = res.split(); H, W = int(t[1]), int(t[3]); out = np.zeros((H, W, 4), np.uint8)
    for y in range(H):
        if b[i] == 2 and b[i + 1] == 2 and (b[i + 2] << 8 | b[i + 3]) == W:
            i += 4
            for c in range(4):
                x = 0
                while x < W:
                    n = b[i]; i += 1
                    if n > 128: n -= 128; out[y, x:x + n, c] = b[i]; i += 1
                    else: out[y, x:x + n, c] = np.frombuffer(b[i:i + n], np.uint8); i += n
                    x += n
        else:
            out[y] = np.frombuffer(b[i:i + W * 4], np.uint8).reshape(W, 4); i += W * 4
    e = out[..., 3].astype(np.int32); f = np.where(e > 0, np.ldexp(1.0, e - 136), 0.0)
    return out[..., :3].astype(np.float64) * f[..., None]

def zapis(p, img):
    H, W, _ = img.shape; m = img.max(axis=2); e = np.zeros((H, W), np.int32); man = np.zeros((H, W, 3), np.float64)
    nz = m > 1e-32; fr, ex = np.frexp(m[nz]); e[nz] = ex + 128; man[nz] = img[nz] * (256.0 / np.ldexp(1.0, ex))[..., None]
    rgbe = np.zeros((H, W, 4), np.uint8); rgbe[..., :3] = np.clip(man, 0, 255).astype(np.uint8); rgbe[..., 3] = np.clip(e, 0, 255).astype(np.uint8)
    o = bytearray(b'#?RADIANCE\nFORMAT=32-bit_rle_rgbe\n\n-Y %d +X %d\n' % (H, W))
    for y in range(H):
        o += bytes([2, 2, W >> 8, W & 255])
        for c in range(4):
            row = rgbe[y, :, c]; x = 0
            while x < W:                     # beh rovnakých hodnôt (aspoň 3), inak doslovné bajty (najviac 128)
                r = 1
                while x + r < W and r < 127 and row[x + r] == row[x]: r += 1
                if r >= 3: o += bytes([128 + r, row[x]]); x += r; continue
                s = x; x += 1
                while x < W and x - s < 128 and not (x + 2 < W and row[x] == row[x + 1] == row[x + 2]): x += 1
                o += bytes([x - s]) + bytes(row[s:x])
    open(p, 'wb').write(bytes(o))

src, dst = sys.argv[1], sys.argv[2]
arg = dict(zip(sys.argv[3::2], sys.argv[4::2])); AZ = float(arg.get('--az', 215)); SW = int(arg.get('--sirka', 1024))
img = citaj(src); H, W, _ = img.shape
lum = img @ np.array([0.2126, 0.7152, 0.0722])
row = (np.arange(H) + 0.5) / H; el = (0.5 - row) * math.pi                       # riadok 0 = zenit
dOm = (2 * math.pi / W) * (math.pi / H) * np.cos(el)                              # priestorový uhol pixelu
y0, x0 = np.unravel_index(np.argmax(lum), lum.shape); sel = (0.5 - (y0 + 0.5) / H) * 180
# žiara slnka: pixely do 7° od stredu, jasnejšie než 30-násobok oblohy okolo; nahradia sa okolím
yy, xx = np.mgrid[0:H, 0:W]; dx = np.minimum(abs(xx - x0), W - abs(xx - x0)) * 360 / W * math.cos(math.radians(sel)); dy = (yy - y0) * 180 / H
dist = np.hypot(dx, dy); ring = (dist > 7) & (dist < 11); sky = np.median(img[ring], axis=0)
sun = (dist < 7) & (lum > 30 * sky @ np.array([0.2126, 0.7152, 0.0722]))
E = float(((lum - sky @ np.array([0.2126, 0.7152, 0.0722])) * dOm[:, None] * sun).sum())    # ožiarenie kolmo na lúče
Ergb = (((img - sky) * sun[..., None]) * dOm[:, None, None]).sum(axis=(0, 1))
img[sun] = sky
# otočenie: slnko na stĺpec azimutu AZ (u = 0,5 − α/2π, α = 90° − az, rovnako ako ekvirektangulárne mapovanie v Cycles aj three.js)
u_ciel = 0.5 - math.radians(90 - AZ) / (2 * math.pi); u_ciel -= math.floor(u_ciel)
img = np.roll(img, int(round(u_ciel * W - (x0 + 0.5))), axis=1)
# zem: odraz od trávnika (albedo ~0,12 / 0,15 / 0,07) z ožiarenia vodorovnej plochy oblohou a slnkom, mäkký prechod 2° pod obzorom
up = el > 0; Eh = float((lum * dOm[:, None] * np.sin(el)[:, None] * up[:, None]).sum()) + E * math.sin(math.radians(sel))
Eh_rgb = (img * (dOm * np.sin(el) * up)[:, None, None]).sum(axis=(0, 1)) + Ergb * math.sin(math.radians(sel))
ground = np.array([0.12, 0.15, 0.07]) * Eh_rgb / math.pi
k = np.clip(-np.degrees(el) / 2.0, 0, 1)[:, None, None]; img = img * (1 - k) + ground * k
if SW != W:                                                                         # zmenšenie priemerovaním (2 × 2 alebo viac)
    f = W // SW; img = img[:H - H % f, :W - W % f].reshape(H // f, f, W // f, f, 3).mean(axis=(1, 3))
zapis(dst, img)
meta = {'slnko': {'az': AZ, 'el': round(sel, 2), 'E': round(E, 3), 'rgb': [round(float(v), 3) for v in Ergb]}, 'obloha': {'Eh': round(Eh, 3)}, 'zem': [round(float(v), 4) for v in ground]}
json.dump(meta, open(os.path.splitext(dst)[0] + '.json', 'w'), indent=1)
print(json.dumps(meta), '%d x %d' % (img.shape[1], img.shape[0]), os.path.getsize(dst) // 1024, 'KB')
