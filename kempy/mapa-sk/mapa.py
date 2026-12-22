# Spoločné veci 3D mapy: nastavenia, zobrazenie (Lambertovo kužeľové, metre okolo stredu Slovenska) a rozsahy rastrov.
# Os x = východ, y = sever (v strede Slovenska presne). Pri kempe je sever pootočený o uhol zbiehania, o ten sa natočí kamera.
import json, math, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(HERE, '_data')
N = json.load(open(os.path.join(HERE, 'nastavenia.json'), encoding='utf-8'))
A, E2 = 6378137.0, 0.0066943799901413165; E = math.sqrt(E2)
Z = N['zobrazenie']

def _t(phi): s = np.sin(phi); return np.tan(np.pi / 4 - phi / 2) / ((1 - E * s) / (1 + E * s)) ** (E / 2)
def _m(phi): return np.cos(phi) / np.sqrt(1 - E2 * np.sin(phi) ** 2)
_p1, _p2, _p0 = (math.radians(Z[k]) for k in ('lat1', 'lat2', 'lat0')); LON0 = math.radians(Z['lon0'])
NK = float((math.log(_m(_p1)) - math.log(_m(_p2))) / (math.log(_t(_p1)) - math.log(_t(_p2))))
F = float(_m(_p1) / (NK * _t(_p1) ** NK)); RHO0 = float(A * F * _t(_p0) ** NK)

def proj(lat, lon):
    """zemepisná šírka a dĺžka (stupne) -> x, y v metroch"""
    r = A * F * _t(np.radians(lat)) ** NK; th = NK * (np.radians(lon) - LON0)
    return r * np.sin(th), RHO0 - r * np.cos(th)

def unproj(x, y):
    """x, y v metroch -> zemepisná šírka a dĺžka (stupne)"""
    dy = RHO0 - np.asarray(y, float); r = np.hypot(x, dy); th = np.arctan2(x, dy)
    t = (r / (A * F)) ** (1 / NK); phi = np.pi / 2 - 2 * np.arctan(t)
    for _ in range(4):
        s = np.sin(phi); phi = np.pi / 2 - 2 * np.arctan(t * ((1 - E * s) / (1 + E * s)) ** (E / 2))
    return np.degrees(phi), np.degrees(th / NK + LON0)

def zbiehanie(lon): return NK * (lon - Z['lon0'])   # stupne; sever na mieste je o toľko otočený proti osi y (záporné = vľavo od stredu)

KX, KY = (float(v) for v in proj(N['kemp']['lat'], N['kemp']['lon']))

def rozsah_sk():
    """x0, y0, x1, y1 obdĺžnika okolo Slovenska, zarovnané na 2 km"""
    return -214000, -108000, 214000, 106000

def rozsah_ok():
    """obdĺžnik podrobného okolia kempu, zarovnaný na 2 km (musí sedieť na uzly hrubej siete)"""
    o = N['okolie']; f = lambda v: int(round(v / 2000)) * 2000
    return f(KX - o['zapad_km'] * 1000), f(KY - o['juh_km'] * 1000), f(KX + o['vychod_km'] * 1000), f(KY + o['sever_km'] * 1000)

def mriezka(roz, krok):
    """stredy pixelov rastra: riadok 0 = sever"""
    x0, y0, x1, y1 = roz; w, h = round((x1 - x0) / krok), round((y1 - y0) / krok)
    return x0 + (np.arange(w) + .5) * krok, y1 - (np.arange(h) + .5) * krok

def volna_pamat():
    import ctypes
    class M(ctypes.Structure): _fields_ = [('len', ctypes.c_ulong), ('load', ctypes.c_ulong)] + [(n, ctypes.c_ulonglong) for n in ('tp', 'ap', 'tpf', 'apf', 'tv', 'av', 'ex')]
    m = M(); m.len = ctypes.sizeof(m); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)); return m.ap / 2 ** 30

if __name__ == '__main__':
    print('kemp', KX, KY, 'zbiehanie', zbiehanie(N['kemp']['lon']), 'n', NK)
    print('spat', unproj(KX, KY)); print('okolie', rozsah_ok())
    for n, la, lo in (('zapad', 48.38, 16.8334), ('vychod', 49.09, 22.5658), ('sever', 49.6138, 19.4675), ('juh', 47.7314, 18.8)): print(n, [round(float(v)) for v in proj(la, lo)])
