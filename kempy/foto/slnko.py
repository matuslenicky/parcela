# Slnko a výrez máp tieňov (spúšťa detaily.py, len pri --tiene, ešte pred postavením stromov): ktoré stromy vôbec dočiahnu tieňom do mapy.
# Ostatné sa nestavajú: zo 6 331 stromov v okolí ich na kemp tieni zlomok a výpočet sa zmestí do pamäte aj popri inej práci. Náhodné čísla sa míňajú rovnako, scéna sa inak nemení.
OUTT = os.path.abspath(O['tiene']); os.makedirs(OUTT, exist_ok=True)
DT = json.load(open(os.path.join(CAMPDIR, 'camp.json'), encoding='utf-8')); SUNC, ST_, OT_ = DT['sun'], DT['pxPerM'], DT['origin']
bx_, by_ = [(p[0] - OT_[0]) / ST_ for p in DT['boundary']], [-(p[1] - OT_[1]) / ST_ for p in DT['boundary']]      # mená s podčiarknutím: beží v tom istom priestore mien ako scéna (ST = stavebnica stromov)
CT = ((min(bx_) + max(bx_)) / 2, (min(by_) + max(by_)) / 2); STRANA = math.ceil(max(max(bx_) - min(bx_), max(by_) - min(by_)) + 24); REST = int(O.get('tres') or 2048)
def slnko_h(h):                                               # ten istý výpočet ako sunAt() v prehliadke: výška a azimut (v osiach scény, vrátane pootočenia plánu) v stupňoch
    g = 2 * math.pi / 365 * (SUNC['doy'] - 1 + (h - 12) / 24); la = math.radians(SUNC['lat'])
    de = .006918 - .399912 * math.cos(g) + .070257 * math.sin(g) - .006758 * math.cos(2 * g) + .000907 * math.sin(2 * g) - .002697 * math.cos(3 * g) + .00148 * math.sin(3 * g)
    eq = 229.18 * (.000075 + .001868 * math.cos(g) - .032077 * math.sin(g) - .014615 * math.cos(2 * g) - .040849 * math.sin(2 * g))
    ha = math.radians((h * 60 + eq + 4 * SUNC['lon'] - 60 * SUNC['tz']) / 4 - 180); el = math.asin(math.sin(la) * math.sin(de) + math.cos(la) * math.cos(de) * math.cos(ha))
    return math.degrees(el), math.degrees(math.atan2(math.sin(ha), math.cos(ha) * math.sin(la) - math.tan(de) * math.cos(la)) + math.pi) + SUNC['north']
HOD = [float(x) for x in O['hodiny'].split(',')] if O.get('hodiny') else [8, 13, 19, 10, 16] + [h / 2 for h in range(12, 41) if h not in (16, 26, 38, 20, 32)]          # 6:00 až 20:00 po polhodinách, najprv tie, na ktorých sa dá skúšať prehliadka
JE_ = lambda f: os.path.exists(os.path.join(OUTT, f + '.png'))
HOD = [h for h in HOD if not JE_('h%02d%02d' % (int(h), round(h % 1 * 60)))]; OBLOHA = not JE_('obloha')
SL = [slnko_h(h) for h in HOD] + ([] if JE_('zaklad') else [(48.0, O['sun'])])                                                 # slnko všetkých máp, ktoré sa majú ešte nakresliť (pri základe výška slnka z oblohy)
def v_dosahu(kind, pts):                                     # pts: (x, y, z, mierka xy, mierka z, otočenie); nechá stromy, ktorých tieň v niektorú hodinu dopadne do mapy
    if not pts: return pts
    A = np.array(pts, float); H, R = A[:, 4] * KINDS[kind][0], A[:, 3] * KINDS[kind][1]; q = STRANA / 2 + 1
    ok = (np.abs(A[:, 0] - CT[0]) < q + 45 * OBLOHA + R) & (np.abs(A[:, 1] - CT[1]) < q + 45 * OBLOHA + R)
    for el, az in SL:
        l = H / math.tan(math.radians(max(el, 1))); a = math.radians(az)
        for t in np.linspace(0, 1, 24): ok |= (np.abs(A[:, 0] - math.sin(a) * l * t - CT[0]) < q + R + l / 23) & (np.abs(A[:, 1] - math.cos(a) * l * t - CT[1]) < q + R + l / 23)
    return [p for p, k in zip(pts, ok) if k]
