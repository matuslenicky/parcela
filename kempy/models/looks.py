# Tvar konkrétnych modelov pre katalóg: to, čím sa auto líši od iného v tej istej kategórii.
# Rozmery (dĺžka, šírka, výška, rázvor, previsy, kolesá) sa tu nemenia, tie sú v cars.json a campers.json.
# Kľúče v CAR[id] prepisujú TYPES v car.py; kľúč 'face' prepisuje FACES (maska, svetlá).
#   cowl, ws = kde začína a aký dlhý je šikmý úsek čelného skla; rw, deck = zadné sklo a kufor; zn, zc = výška kapoty a spodku skla
#   zbr, z3 = pás okien a spodok zadného skla vzadu; rdrop = pokles strechy; pk = kde je vrchol strechy; hb = vyklenutie kapoty
#   rfw, r2, r3 = zaoblenie vrchu skla, konca strechy, hrany kufra; kick, kink, chop, dlo, cshift = tvar bočných okien; wheel = vzor disku
CAR = {
    # ---- malé
    'fiat500': dict(cpil=.12, cdrop=.40, cowl=.08, ws=.72, rw=.62, deck=.12, zn=.62, zc=.735, zbr=.72, z3=.66, rdrop=.13, pk=.42, hb=.055, rfw=.56, r2=.52, r3=.16, Dt=.30, nb=.26, rcF=.50, rcR=.46, roof=.70, sg=.22, pil=[.62], doors=2, chop=.012, dlo='round', wheel='dots', roofpaint='#e8e6df', tf=.19, tr=.13, gc=.135, Dtr=.38, nTr=2.0),
    'fabia': dict(cowl=.32, ws=.84, rw=.52, deck=.12, zn=.455, zc=.60, zbr=.65, z3=.655, rdrop=.085, pk=.28, rfw=.24, r2=.22, sg=.15, pil=[.46,.84], doors=4, wheel=None, spokes=5, twin=False, rcF=.40, cpil=.03, cdrop=.34, cpaint=.07),
    'swift': dict(cpil=.20, cdrop=.18, cowl=.02, ws=.68, rw=.28, deck=.06, zn=.58, zc=.70, zbr=.755, z3=.735, rdrop=.055, pk=.42, hb=.04, rfw=.22, r2=.14, sg=.05, pil=[.50], doors=4, kick=(.62,.02), kink=.012, chop=.03, wheel='y', roofpaint='#17191b', rcF=.50, rcR=.42, r3=.03, nTr=3.2, doorx=-.14),
    # ---- hatchback
    'golf': dict(cpil=.44, cdrop=.10, cowl=.36, ws=.76, rw=.24, deck=.05, zn=.47, zc=.63, zbr=.675, z3=.76, rdrop=.04, pk=.42, rfw=.22, r2=.08, sg=0, pil=[.46], cshift=.20, wheel=None, spokes=5, twin=True, doorx=-.14, r3=.03),
    'ceed': dict(cpil=0, cdrop=.42, cowl=.44, ws=.90, rw=.56, deck=.13, zn=.45, zc=.605, zbr=.70, z3=.63, rdrop=.065, pk=.40, rfw=.32, r2=.24, sg=.20, pil=[.42], dlo='sharp', kick=(.6,.04), wheel='multi', tdrop=.0, r3=.05),
    'mazda3': dict(cpil=.30, cdrop=.34, cowl=.66, ws=.84, rw=.86, deck=.08, zn=.43, zc=.60, zbr=.745, z3=.69, rdrop=.15, pk=.26, hb=.02, rfw=.72, r2=.40, sg=.02, pil=[.62], cshift=.34, chop=.03, dlo='sharp', wheel='y', nb=.26, rcF=.52, doorx=-.14, rgs=.30, rgi=.10),
    # ---- sedan
    'superb': dict(cowl=.60, ws=.78, rw=.92, deck=.36, zn=.45, zc=.61, zbr=.665, z3=.675, rdrop=.085, pk=.46, rfw=.26, r2=.24, sg=.60, pil=[.38, .73], wheel=None, spokes=5, twin=False, r3=.07, tdrop=.015, cpaint=.07),
    'model3': dict(cowl=-.14, ws=1.30, rw=1.34, deck=.16, zn=.42, zc=.575, zbr=.665, z3=.62, rdrop=.16, pk=.34, hb=.005, rfw=.80, r2=.80, r3=.10, sg=.5, pil=[.45], chop=.008, dlo='round', Dt=.24, nb=.26, rcF=.56, wheel='aero', glassroof=True, tdrop=.02),
    'bmw3': dict(cpil=.04, cdrop=.26, cowl=.78, ws=.70, rw=.40, deck=.70, zn=.46, zc=.625, zbr=.665, z3=.74, rdrop=.07, pk=.30, hb=.024, rfw=.22, r2=.09, r3=.045, sg=.42, pil=[.46], kink=.042, dlo='sharp', wheel='multi', rcF=.40, tdrop=.012),
    # ---- kombi
    'octaviacombi': dict(rails=True, cowl=.40, ws=.82, rw=.20, deck=.06, zn=.46, zc=.63, zbr=.665, z3=.735, rdrop=.016, pk=.55, rfw=.22, r2=.08, r3=.04, sg=.72, pil=[.31, .63], wheel=None, spokes=5, twin=False, cdrop=.16, cpaint=.09),
    'passat': dict(cowl=.46, ws=.84, rw=.15, deck=.05, zn=.455, zc=.615, zbr=.635, z3=.76, rdrop=.006, pk=.62, rfw=.22, r2=.045, sg=.70, pil=[.29,.60], rails='flush', chromewin=True, wheel='multi', cpil=0, cdrop=.12, r3=.025, cpaint=.07, tdz=.07),
    'v60': dict(cpil=.20, cdrop=.22, cowl=.60, ws=.82, rw=.28, deck=.06, zn=.455, zc=.625, zbr=.70, z3=.715, rdrop=.085, pk=.14, rfw=.28, r2=.10, sg=.25, pil=[.33,.69], kick=(.72,.018), rails=False, wheel='y', chop=.016, r3=.04, cpaint=.14),
    # ---- SUV
    'duster': dict(rails='low', cowl=.20, ws=.46, rw=.14, deck=.07, zn=.675, zc=.725, zbr=.745, z3=.77, rdrop=.012, pk=.45, hb=.012, rfw=.10, r2=.04, r3=.03, roof=.76, roof3=.83, belt3=.93, sg=.8, pil=[.40, .76], gc=.215, nb=.13, rcF=.30, rcR=.20, nP=3.6, flare='sq', wheel='off', cdrop=.12, cpaint=.10),
    'troc': dict(cpil=.22, cdrop=.30, cowl=.36, ws=.78, rw=.46, deck=.10, zn=.645, zc=.72, zbr=.785, z3=.755, rdrop=.10, pk=.26, rfw=.26, r2=.22, sg=.12, pil=[.46], cshift=.16, chop=.03, dlo='sharp', rails=False, roofpaint='#17191b', wheel='y', gc=.215, r3=.05, doorx=-.14),
    'kodiaq': dict(rails='low', cowl=.34, ws=1.0, rw=.30, deck=.08, zn=.56, zc=.65, zbr=.70, z3=.72, rdrop=.035, pk=.40, rfw=.18, r2=.11, sg=.78, pil=[.27,.57], gc=.20, wheel=None, spokes=5, twin=False, kick=(.72,.012), cdrop=.14, cpaint=.08),
    'x5': dict(cpil=.08, cdrop=.30, cowl=.80, ws=.72, rw=.30, deck=.12, zn=.665, zc=.725, zbr=.79, z3=.75, rdrop=.065, pk=.30, rfw=.22, r2=.14, sg=.50, pil=[.40, .75], kink=.04, dlo='sharp', gc=.215, wheel='multi', rails='flush', nP=3.4, chop=.028, hb=.035, cpaint=.11),
    # ---- MPV
    'touran': dict(cowl=-.06, ws=1.00, rw=.36, deck=.09, zn=.52, zc=.66, zbr=.69, z3=.70, rdrop=.05, pk=.42, rfw=.30, r2=.14, sg=.30, pil=[.30,.64], wheel='cap', hb=.04, cpil=.06, cdrop=.30, cpaint=.08),
    'jogger': dict(cowl=.34, ws=.78, rw=.15, deck=.05, zn=.52, zc=.64, zbr=.69, z3=.76, rdrop=.008, pk=.85, rfw=.18, r2=.05, sg=.7, pil=[.34, .66], kick=(.52,.05), clad=True, rails='low', gc=.185, wheel='off', r3=.03, cdrop=.14, cpaint=.10),
    'sharan': dict(cowl=-.20, ws=1.34, rw=.22, deck=.06, zn=.515, zc=.615, zbr=.665, z3=.72, rdrop=.016, pk=.52, rfw=.62, r2=.10, r3=.03, roof=.78, roof3=.82, sg=.80, pil=[.27, .63], slider=True, wheel='multi', cpaint=.07),
    'caddylife': dict(cowl=.16, ws=.72, rw=.09, deck=.05, zn=.60, zc=.70, zbr=.70, z3=.73, rdrop=.008, pk=.50, hb=.02, rfw=.16, r2=.05, r3=.02, roof=.82, roof3=.86, belt3=.95, sg=.92, pil=[.32, .66], nTr=4.6, rcR=.16, rb=.05, tr=.03, slider=True, wheel='steel', gc=.17, cpaint=.09),
    # ---- pick-up
    'hilux': dict(bedcut=True, cowl=.46, ws=.68, zn=.615, zc=.695, zbr=.715, z3=.70, rdrop=.045, rfw=.22, sg=.25, pil=[.50], gc=.235, flare=None, wheel='y', rcR=.07, nPr=6.0, Dbr=.11, tr=.01, rb=.01),
    'gladiator': dict(bedcut=True, cowl=.26, ws=.42, zn=.665, zc=.705, zbr=.725, z3=.685, rdrop=.012, rfw=.05, r2=.03, roof=.84, roof3=.90, belt3=.965, sg=.10, pil=[.52], gc=.255, nb=.08, tf=.05, rcF=.18, nP=4.6, Dt=.05, flare='sq', wheel='off', hb=.004, rcR=.05, nPr=7.0, Dbr=.09, tr=.008, rb=.008),
    'ram1500': dict(bedcut=True, cowl=.68, ws=.74, zn=.68, zc=.745, zbr=.765, z3=.735, rdrop=.05, pk=.34, rfw=.20, sg=.30, pil=[.48], gc=.22, nb=.10, rcF=.26, nP=4.0, Dt=.075, hb=.018, wheel='multi', clad=False, rcR=.07, nPr=6.0, Dbr=.11, tr=.01, rb=.01),
}

FACE = {
    'fiat500': dict(lamp='round', tail='tall', grille='none', whisker=True, intake='small'),
    'fabia': dict(grille='frame', bars='v', gh_k=1.15, gw_k=1.05, gt=.82, lamp='wedge', tail='slim'),
    'swift': dict(grille='frame', bars='h', chrome=False, gh_k=1.7, gw_k=.82, gt=.74, lamp='tall', tail='tall'),
    'golf': dict(grille='slim', lamp='slim', tail='slim'),
    'ceed': dict(grille='frame', bars='h', chrome=False, gh_k=.8, gw_k=1.2, gt=.86, lamp='split', tail='bar'),
    'mazda3': dict(grille='frame', bars='h', chrome=False, gh_k=1.9, gw_k=.95, gt=.62, lamp='wedge', tail='round'),
    'superb': dict(grille='frame', bars='v', gh_k=1.35, gw_k=1.12, gt=.86, lamp='slim', tail='bar'),
    'model3': dict(grille='none', lamp='wedge', tail='slim', intake='small'),
    'bmw3': dict(grille='kidney', gh_k=1.15, lamp='hammer', tail='slim'),
    'octaviacombi': dict(rails='low', grille='frame', bars='v', gh_k=1.3, gt=.8, lamp='split', tail='slim'),
    'passat': dict(grille='slim', gw_k=1.25, lamp='slim', tail='tall'),
    'v60': dict(grille='frame', bars='v', gh_k=1.5, gt=.92, lamp='hammer', tail='pillar'),
    'duster': dict(rails='low', grille='frame', bars='h', chrome=False, gw_k=1.3, gh_k=.8, gt=.96, lamp='square', tail='tall'),
    'troc': dict(grille='slim', gw_k=1.05, lamp='wedge', tail='slim'),
    'kodiaq': dict(rails='low', grille='frame', bars='v', gh_k=1.05, gw_k=1.18, gt=.84, lamp='split', tail='tall'),
    'x5': dict(grille='kidney', gw_k=1.06, gh_k=1.15, lamp='hammer', tail='slim'),
    'touran': dict(grille='slim', lamp='slim', tail='tall'),
    'jogger': dict(grille='frame', bars='h', chrome=False, gw_k=1.25, gh_k=.82, gt=.94, lamp='square', tail='pillar'),
    'sharan': dict(grille='slim', gw_k=1.1, lamp='tall', tail='tall'),
    'caddylife': dict(grille='frame', bars='h', chrome=False, gw_k=1.12, gh_k=.78, gt=.92, lamp='square', tail='pillar'),
    'hilux': dict(grille='frame', bars='h', chrome=False, gh_k=1.05, gw_k=1.02, gt=.76, lamp='wedge', tail='tall'),
    'gladiator': dict(grille='slots', lamp='round', tail='tall'),
    'ram1500': dict(grille='frame', bars='h', gh_k=1.5, gw_k=1.26, gt=.97, cross=True, lamp='stack', tail='tall', ghmax=.42, bumper='chrome'),
}

def car_look(c):
    """Doplní k položke cars.json tvar konkrétneho modelu; model bez záznamu ostáva v základnom tvare."""
    if c['id'] not in CAR: return c
    c = dict(c); c['look'] = dict(CAR[c['id']]); c['facep'] = dict(FACE.get(c['id'], {}))
    if c['look'].get('rails') is False: c['look']['rails'] = None
    return c


# dodávky, obytné dodávky, obytné autá a karavany (camper.py)
VAN = {
    'caddy': dict(vface=dict(g='slim', l='wedge', b='body', gw=.36), zn=.88, zc=1.05, ws=.74, nose=.16, wh=.72, wheel='cap', lamph=.16, Dp=.42, Dtr=.20, Dpr=.20),
    'transporter': dict(vface=dict(g='wide', l='slim', b='black', gw=.42), zn=1.00, zc=1.20, ws=.66, nose=.00, wh=.76, wheel='steel', lamph=.20, roofh=.036, roofkit=[(.55, 'rails')]),
    'sprinter': dict(vface=dict(g='big', l='tall', b='black', gw=.34, frame='chrom'), zn=1.16, zc=1.40, ws=.80, nose=-.04, wheel='steel', lamph=.27, ramp=1.3, roofh=.05, roofkit=[(.52, 'vent')]),
    'transitbus': dict(vface=dict(g='trap', l='block', b='black', gw=.44), zn=1.24, zc=1.46, ws=.62, nose=-.20, wheel='steel', lamph=.24, ramp=.9, gwk=1.08),
    'california': dict(vface=dict(g='wide', l='slim', b='body', gw=.42, frame='chrom'), zn=1.00, zc=1.20, ws=.66, wh=.68, roofh=.12, lid=(.10, .40), wheel='multi', color='#c9d3d6',
                       cwin=((1, [(.05, .46), (.52, .90)]), (-1, [(.30, .90)])), cz0=.02, cwh=.46, cwt=.05),
    'summit600': dict(vface=dict(g='trap', l='tall', b='black', gw=.40), zn=1.14, zc=1.38, ws=.76, nose=-.08, wheel='steel', roofh=.17, roofkit=[(.34, 'vent'), (.66, 'ac')], ramp=1.8, color='#d8d9d4',
                      cwin=((1, [(.08, .36), (.62, .84)]), (-1, [(.12, .30), (.46, .78)])), cz0=.10, cwh=.46, cwt=.44),
    'boxstar630': dict(vface=dict(g='big', l='block', b='silver', gw=.32), zn=1.18, zc=1.44, ws=.68, nose=-.16, wheel='y', roofh=.05, roofkit=[(.38, 'solar'), (.72, 'vent')], ramp=.8, color='#ecece6',
                       cwin=((1, [(.02, .24), (.34, .50), (.78, .95)]), (-1, [(.08, .22), (.56, .92)])), cz0=.16, cwh=.60, cwt=.46),
    'sunlightt58': dict(vface=dict(g='big', l='block', b='black', gw=.33), ramp=3.0, wheel='steel', roofkit=[(.46, 'vent'), (.70, 'ac')], roofh=.13),
    'caradoa464': dict(vface=dict(g='trap', l='slim', b='silver', gw=.42), ramp=.55, wheel='steel', roofkit=[(.52, 'vent'), (.78, 'vent')], roofh=.06, alcf=.74, alcb=1.5, alce=3.2, alcz=.04),
    'hymerbml890': dict(vface=dict(g='slim', l='wedge', b='body', gw=.30, frame='chrom'), Dt=1.45, nT=1.5, wheel='y', roofkit=[(.34, 'solar'), (.62, 'ac'), (.84, 'vent')], roofh=.14, wz0=1.22, wtop=.30),
    'troll530': dict(Dt=1.55, Dtr=1.30, nF=1.7, nR=1.7, Dp=.46, Dpr=.42, roofh=.11, lid=(.26, .76), low=True, stripe='ribs', nribs=5, zw0=.60, wh=.42, wtop=.40, fh=.36, fm=.52, ftop=.46, fr=.12, wr=.10,
                     wins=((1, [(.20, .34), (.44, .60), (.68, .82)]), (-1, [(.20, .34), (.70, .82)])), door=.47, color='#d9dcdc', wheel='steel'),
    'hobby495': dict(Dt=.26, Dtr=.14, nF=2.8, nR=3.0, Dp=.12, Dpr=.10, zmk=.20, stripe='band', fh=.70, fm=.24, ftop=.34, wh=.62, wr=.03, fr=.03, hatches=(.50,), wheel='steel'),
    'hobby720': dict(Dt=1.05, Dtr=.30, nF=1.9, nR=2.4, Dp=.38, Dpr=.16, zmk=.34, stripe='wave', fh=.86, fm=.20, ftop=.30, fr=.16, wh=.66, wr=.08, fdz=-.08, hatches=(.24, .52, .80),
                     wins=((1, [(.05, .20), (.26, .50), (.74, .95)]), (-1, [(.05, .20), (.27, .44), (.52, .72), (.80, .95)])), door=.54, axle=.56, color='#e9e4d8', wheel='y'),
}

def van_look(c):
    """Doplní k položke campers.json tvar konkrétneho modelu."""
    if c['id'] not in VAN: return c
    c = dict(c); c['look'] = dict(VAN[c['id']])
    return c
