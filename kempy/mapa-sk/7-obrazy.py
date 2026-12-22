# Hotové obrazy pre web zo zapečeného modelu (najprv pec.py): okolie, dlaždice na priblíženie, úvodné Slovensko a let.
#   python kempy/mapa-sk/7-obrazy.py okolie | dlazdice | slovensko | let [pc|tel] | video [pc|tel]
# Hotové snímky sa preskočia (medzivýsledky v _data/obrazy), let sa preto dá kedykoľvek prerušiť a pustiť znova. Po zmene farieb alebo svetla zmaž _data/obrazy.
import json, math, os, subprocess, sys, time
import numpy as np
from PIL import Image
import farby, kamery
from mapa import DATA, HERE, KX, KY, N
from pec import NASOB, STOL, podpis
from render import spusti
WEB = os.path.normpath(os.path.join(HERE, '..', N['kemp']['slug'], 'web', 'mapa')); OB = os.path.join(DATA, 'obrazy'); os.makedirs(OB, exist_ok=True); EXP = N['vzhlad'].get('exp', .76); TW, TH = kamery.TEL
P = lambda m: os.path.join(OB, m + '.npy'); PNG = lambda m: os.path.join(OB, m + '.png'); DRZI = 6; STRANY = {'pc': (16 / 9, 1920, 1080), 'tel': (4 / 5, TW, TH)}

def urob(ul, zaznam, vzorky=32, na_beh=40, **k):
    """vyrenderuje chýbajúce obrazy a hneď ich dokončí do PNG; surové npy zmaže"""
    zost = [z for z in ul if not os.path.exists(z['png'])]; t = time.time(); print(zaznam, 'zostava', len(zost), 'z', len(ul), flush=True)
    for i in range(0, len(zost), na_beh):
        kus = zost[i:i + na_beh]
        for pokus in range(3):
            if spusti({'rezim': 'snimky', 'pec_nasob': NASOB, 'zabery': [{**{q: v for q, v in z.items() if q != 'png'}, 'von': z['png'][:-4] + '.npy'} for z in kus], 'vzorky': vzorky, **k}, os.path.join(OB, '%s-%d.log' % (zaznam, i)), skript='5-scena.py', po=lambda: dokonci(kus)): break
            time.sleep(20)
        dokonci(kus); print(zaznam, min(i + na_beh, len(zost)), 'z', len(zost), 'za %.1f min' % ((time.time() - t) / 60), flush=True)
    ch = [z for z in ul if not os.path.exists(z['png'])]
    if ch: sys.exit('%s: chyba %d obrazov (malo pamate alebo prerusenie), staci spustit znova' % (zaznam, len(ch)))

def dokonci(ul):
    for z in ul:
        s = z['png'][:-4] + '.npy'
        if os.path.exists(s) and not os.path.exists(z['png']): farby.uloz(farby.dokonci(np.load(s), exp=EXP), z['png'][:-4] + '.tmp.png'); os.replace(z['png'][:-4] + '.tmp.png', z['png']); os.remove(s)

def okolie(): urob([{'png': PNG('okolie'), 'kam': kamery.okolie(), 'w': 1920, 'h': 1408, 'detail': 1}], 'okolie', 48, len_ok=True, vstupy='RGB'); farby.uloz(np.asarray(Image.open(PNG('okolie')).convert('RGB')) / 255., os.path.join(WEB, 'okolie.webp'), q=82); print('okolie.webp', os.path.getsize(os.path.join(WEB, 'okolie.webp')) // 1024, 'kB')

def dlazdice(n=4, bw=1920, bh=1408):
    """ostrý obraz 4× väčší než základ (7680 × 5632), po kusoch; z neho pyramída dlaždíc 512 px: 1 = 2×, 2 = 4×"""
    W, H = bw * n, bh * n; k = kamery.okolie(); urob([{'png': PNG('v-%d-%d' % (i, j)), 'kam': k, 'w': W, 'h': H, 'okno': [i * bw, j * bh, (i + 1) * bw, (j + 1) * bh], 'detail': 1} for j in range(n) for i in range(n)], 'dlazdice', 24, 8, len_ok=True, vstupy='RGB')
    V = Image.new('RGB', (W, H)); [V.paste(Image.open(PNG('v-%d-%d' % (i, j))), (i * bw, j * bh)) for j in range(n) for i in range(n)]; V.save(PNG('okolie-velke'), compress_level=1); sp = 0; von = {}
    for z, im in ((2, V), (1, V.resize((W // 2, H // 2), Image.LANCZOS))):
        d = os.path.join(WEB, 'dlazdice', str(z)); os.makedirs(d, exist_ok=True); nx, ny = -(-im.width // 512), -(-im.height // 512); von[z] = {'w': im.width, 'h': im.height, 'nx': nx, 'ny': ny}
        for y in range(ny):
            for x in range(nx): p = os.path.join(d, '%d-%d.webp' % (x, y)); im.crop((x * 512, y * 512, min(im.width, x * 512 + 512), min(im.height, y * 512 + 512))).save(p, quality=84, method=6); sp += os.path.getsize(p)
    zapis('dlazdice', {'velkost': 512, 'adresa': 'dlazdice/{z}/{x}-{y}.webp', 'urovne': von}); print('dlazdice', {z: v['nx'] * v['ny'] for z, v in von.items()}, 'spolu %.1f MB' % (sp / 2 ** 20))

def slovensko():
    for s, (pomer, w, h) in STRANY.items():                                                    # rovnaké rozlíšenie ako video, aby pri štarte letu neskočila ostrosť
        m = 'slovensko-' + s; urob([{'png': PNG(m), 'kam': kamery.slovensko(pomer), 'w': w, 'h': h, 'detail': 0}], m, 96); p = os.path.join(WEB, m + '.webp'); Image.open(PNG(m)).convert('RGB').save(p, quality=86, method=6); print(m, os.path.getsize(p) // 1024, 'kB')

def let_(s, zmensi=1, vzorky=44):
    pomer, w, h = STRANY[s]; L = kamery.let_kamier(pomer); a = '' if zmensi == 1 else 'm'; ul = [{'png': PNG('let%s-%s-%03d' % (a, s, i)), 'kam': k, 'pohyb': po, 'w': round(w / zmensi / 2) * 2, 'h': round(h / zmensi / 2) * 2, 'detail': d} for i, (k, d, po) in enumerate(L)]
    if zmensi == 1:                                                                           # prvá a posledná snímka = presne obrázky, ktoré stránka ukáže pred letom a po ňom
        im = Image.open(PNG('slovensko-' + s)); im.save(ul[0]['png']); V = json.load(open(os.path.join(WEB, 'projekcia.json'), encoding='utf-8'))['okolie']['vyrezy'][s]; Image.open(PNG('okolie')).crop((V['x'], V['y'], V['x'] + V['w'], V['y'] + V['h'])).save(ul[-1]['png'])
    urob(ul, 'let%s-%s' % (a, s), vzorky, 60, stol=STOL, prah=.012, predfilter='NONE', interp='Linear'); return ul

def video(s, zmensi=1, najviac=2.9):
    """H.264 pre všetky prehliadače; kvalita najlepšia, aká sa zmestí do limitu (MB). Posledná snímka chvíľu stojí, aby sa kompresia dotiahla a prechod na obrázok nebolo vidno"""
    import imageio_ffmpeg
    a = '' if zmensi == 1 else 'm'; von = os.path.join(WEB if zmensi == 1 else OB, 'let%s-%s.mp4' % (a, s)); fps = N['let']['fps']; n = round(N['let']['sekund'] * fps)
    for crf in range(20, 30):
        subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), '-y', '-loglevel', 'error', '-framerate', str(fps), '-i', os.path.join(OB, 'let%s-%s-%%03d.png' % (a, s)), '-vf', 'tpad=stop_mode=clone:stop=%d,scale=out_color_matrix=bt709:out_range=tv:flags=lanczos+accurate_rnd,format=yuv420p' % DRZI, '-c:v', 'libx264', '-preset', 'veryslow', '-crf', str(crf),
                        '-x264-params', 'zones=%d,%d,b=2.5:aq-mode=3' % (n - 2, n + DRZI - 1), '-profile:v', 'high', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-movflags', '+faststart', von], check=True)
        if os.path.getsize(von) / 2 ** 20 <= najviac: break
    print(von, 'crf', crf, '%.2f MB' % (os.path.getsize(von) / 2 ** 20))
    if zmensi == 1:                                                                           # poloha kempu na každej snímke, aby značka na stránke mohla letieť s ním
        pomer, w, h = STRANY[s]; z = json.load(open(os.path.join(WEB, 'projekcia.json'), encoding='utf-8')); zk = kemp_vyska(); q = []
        for k, _, _ in kamery.let_kamier(pomer): p = kamery.matica(k, w, h, N['vzhlad']['ex']) @ [KX, KY, zk, 1]; q.append([round(float(p[0] / p[2]), 1), round(float(p[1] / p[2]), 1)])
        zapis('let', {**z.get('let', {}), 'fps': fps, 'snimok': len(q), 'stoji': DRZI, s: {'subor': 'let-%s.mp4' % s, 'w': w, 'h': h, 'prva': 'slovensko-%s.webp' % s, 'posledna': 'okolie-%s.webp' % s, 'kemp': q}})
        Image.open(PNG('let-%s-%03d' % (s, len(q) - 1))).convert('RGB').save(os.path.join(WEB, 'okolie-%s.webp' % s), quality=84, method=6)

def kemp_vyska(): from rastre import vzorka; d = np.load(os.path.join(DATA, 'scena', 'ok-uzly.npz')); g = float(d['g']); z = d['z']; return float(vzorka(z[::-1], (float(d['x0']) - g / 2, 0, 0, float(d['y0']) + (z.shape[0] - .5) * g), g, KX, KY))
def zapis(k, v): p = os.path.join(WEB, 'projekcia.json'); J = json.load(open(p, encoding='utf-8')); J[k] = v; json.dump(J, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, separators=(',', ':'))

if __name__ == '__main__':
    pecene = [int(os.path.getmtime(p)) if os.path.exists(p) else 0 for p in (os.path.join(DATA, 'scena', q) for q in ('ok-pec.png', 'ok-siet.npz', 'sk-pec.png'))]                   # nové pečenie alebo iná kamera = nové obrazy; let má navyše vlastné nastavenia
    podpis('obrazy/okolie.podpis', [pecene[:2], kamery.okolie(), N['vzhlad']], ['obrazy/okolie*.png', 'obrazy/v-*.png']); [podpis('obrazy/slovensko-%s.podpis' % q, [pecene, kamery.slovensko(v[0]), N['vzhlad']], ['obrazy/slovensko-%s.png' % q]) for q, v in STRANY.items()]; [podpis('obrazy/let-%s.podpis' % q, [pecene, N['let'], kamery.okolie(), kamery.slovensko(v[0]), N['vzhlad']], ['obrazy/let-%s-*.png' % q]) for q, v in STRANY.items()]
    a = sys.argv[1]; s = [q for q in sys.argv[2:] if q in STRANY] or list(STRANY); z = 4 if '--nahlad' in sys.argv else 1
    if a in ('okolie', 'dlazdice', 'slovensko'): {'okolie': okolie, 'dlazdice': dlazdice, 'slovensko': slovensko}[a]()
    for q in s if a in ('let', 'video') else []: let_(q, z, 44 if z == 1 else 12) if a == 'let' else video(q, z)
