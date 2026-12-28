# Trávnik zo stebiel okolo kamery (zábery miest): dlaždice 1 m a na okrajoch štvrtinové chumáče zo stavebnice (zelen.koberec), farba z tej istej mapy ako zem, takže medzi nimi nevidno hranicu.
# Nerastie na cestách, plochách, v budovách, na vode ani na nízkych predmetoch. Najvyššie steblo má 6 cm (mapa výšok pre živé veci hosťa); za plotom kempu vyššia lúka.
import zelen as ZE
def tr_prekazky(x0, y0, R):
    """Strom na lúče zhora: vodorovné plochy nízkych vecí (obrubníky, šľapáky, záhony, pieskovisko, múriky) do 80 cm nad zemou."""
    from mathutils.bvhtree import BVHTree
    zdroje = set(C_SRC.all_objects) | set(C_HARD.all_objects) - set(bpy.data.collections['02 Cesty a plochy'].all_objects); VV, FF, n = [], [], 0
    for o in sc.collection.all_objects:
        if o.type != 'MESH' or o in zdroje or o.name.startswith(('teren', 'okolie', 'travnik', 'stromy', 'kriky', 'potok', 'rieka', 'tuje', 'ciary')) or any(m.type == 'NODES' for m in o.modifiers) or not o.data.polygons: continue
        me = o.data; k = len(me.polygons); c, nr = np.empty(k * 3, np.float32), np.empty(k * 3, np.float32); me.polygons.foreach_get('center', c); me.polygons.foreach_get('normal', nr); W = np.array(o.matrix_world); c = c.reshape(-1, 3) @ W[:3, :3].T + W[:3, 3]; nr = nr.reshape(-1, 3) @ W[:3, :3].T
        w = np.nonzero((c[:, 2] > .036) & (c[:, 2] < .8) & (np.abs(nr[:, 2]) > .4) & (np.hypot(c[:, 0] - x0, c[:, 1] - y0) < R + 25))[0]
        if not len(w): continue
        v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3) @ W[:3, :3].T + W[:3, 3]
        for i in w: f = me.polygons[int(i)].vertices; VV += [tuple(v[q]) for q in f]; FF.append(tuple(range(n, n + len(f)))); n += len(f)
    return BVHTree.FromPolygons(VV, FF) if FF else None
def tr_postav():
    R = O['radius']; x0, y0 = CAMXY[0], CAMXY[1]; rg = np.random.default_rng(int(abs(x0) * 13 + abs(y0) * 7) + 3); r = int(R) + 1; gx, gy = math.floor(x0) - r, math.floor(y0) - r; N_ = 2 * r + 1; e = (np.arange(N_ * 4) + .5) * .25; X, Y = np.meshgrid(gx + e, gy + e); d = np.hypot(X - x0, Y - y0)
    m = [ZMA.vzorka(q, X, Y) for q in ZEM['m']]; vk = (X > ZMA.KX0) & (X < ZMA.KX0 + ZMA.KROZ) & (Y < ZMA.KY1) & (Y > ZMA.KY1 - ZMA.KROZ); strk = np.minimum(m[0], np.abs(m[3] - ZMA.ROZCHOD) - .37 + .8 * ZMA.vytrat(X, Y)); pev = np.minimum(np.minimum(strk + .04, m[1] - .14), m[2] - .10)      # metre od pevného povrchu
    z = zm_z(X, Y); luka = ZMA.vzorka(ZEM['luka'], X, Y, ZMA.OX0, ZMA.OY1, ZMA.OROZ) / 255; von = ZMA.vzorka(VON, X, Y, -216.0, 180.0, 440.0); ok = vk & (d < R) & (pev > rg.uniform(-.08, .06, X.shape)) & (z > -1.5)
    for b in D.get('buildings', []):                          # pôdorysy budov
        q = [P(p) for p in b['pts']] if b.get('poly') else None
        if q is None: c, w, h, a = footprint(b); u, v = (X - c[0]) * math.cos(a) + (Y - c[1]) * math.sin(a), -(X - c[0]) * math.sin(a) + (Y - c[1]) * math.cos(a); ok &= ~((np.abs(u) < w / 2 + .06) & (np.abs(v) < h / 2 + .06)) if not (b.get('style') or {}).get('open') else True
        else: ok &= ~((X > min(p[0] for p in q)) & (X < max(p[0] for p in q)) & (Y > min(p[1] for p in q)) & (Y < max(p[1] for p in q)))
    T = tr_prekazky(x0, y0, R)
    if T:
        dole = Vector((0, 0, -1)); I = np.nonzero(ok & (np.abs(z) < .3)); zas = np.array([T.ray_cast(Vector((x, y, 1.0)), dole, .97)[0] is not None for x, y in zip(X[I], Y[I])]); ok[I[0][zas], I[1][zas]] = False
    bl = lambda A: A.reshape(N_, 4, N_, 4).swapaxes(1, 2).reshape(N_, N_, 16); B = bl(ok); rov = (np.abs(z - .028) < .004) & (von < .5) & (luka < .5); plna = B.all(2) & bl(rov).all(2) & (bl(pev).min(2) > .30) & (bl(d).max(2) < R * .86); cx, cy = gx + .5 + np.arange(N_), gy + .5 + np.arange(N_); CX, CY = (q[plna] for q in np.meshgrid(cx, cy)); n = len(CX)
    kv = ZE.hodnotovy(CX, CY, 7.0, 5) + rg.uniform(-.16, .16, n); da = ZE.hodnotovy(CX, CY, 5.0, 6) + rg.uniform(-.16, .16, n); idx = rg.choice([0, 2, 3, 5], n); idx = np.where(da > .60, 1, idx); idx = np.where(kv > .76, 4, idx); uz = 0
    def poloz(meno, typ, a, var, P_, sxy, sz, rot, ix):
        nonlocal uz
        if not len(P_): return
        zd = ZE.vzory(lambda v: ZE.koberec(typ, v, a), var); K.body('travnik foto ' + meno, zd, P_, C_PHOTO, rot=rot, idx=ix, mierka3=np.stack([sxy, sxy, sz], 1)); ZE.uprac(zd); uz += len(P_)
    poloz('kober', 'travnik', 1.0, 6, np.stack([CX, CY, .028 + rg.uniform(-.002, .001, n)], 1), np.ones(n), rg.uniform(.68, .80, n), rg.integers(0, 4, n) * math.pi / 2, idx)
    o = ok & ~np.repeat(np.repeat(plna, 4, 0), 4, 1) & (rg.random(X.shape) < np.clip((R - d) / (R * .14), 0, 1)); w = o & (luka < .5); svah = z < -.03; P_ = lambda q: np.stack([X[q] + rg.uniform(-.06, .06, q.sum()), Y[q] + rg.uniform(-.06, .06, q.sum()), z[q] - .003], 1)
    q = w & ~svah; n = int(q.sum()); poloz('okraj', 'okraj', .25, 6, P_(q), rg.uniform(.9, 1.15, n), rg.uniform(.56, .68, n), rg.uniform(0, 6.283, n), rg.integers(0, 6, n))
    q = w & svah; n = int(q.sum()); poloz('breh', 'okraj', .25, 6, P_(q), rg.uniform(1.0, 1.4, n), rg.uniform(1.1, 2.0, n), rg.uniform(0, 6.283, n), rg.integers(0, 6, n))
    q = o & (luka >= .5) & (rg.random(X.shape) < .7); n = int(q.sum()); poloz('luka', 'luka', .25, 6, P_(q), rg.uniform(1.0, 1.4, n), rg.uniform(.55, .95, n), rg.uniform(0, 6.283, n), rg.integers(0, 6, n)); print('[moje] travnik: %d dlazdic po 1 m, spolu %d kusov' % (len(CX), uz))
tr_postav()
