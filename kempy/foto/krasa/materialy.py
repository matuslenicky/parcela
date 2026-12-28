# Povrchy zeme ako v kempe Lekno, čisté a letné (materiály sú v zem_uzly.py): asfalt bez prasklín, svetlý štrk, dlažba, piesok, okruhliaky.
# Beží hneď po materiáloch v scena.py. pbr() si materiály pamätá v MATC podľa (mena, farby): čo je v ňom vopred, použijú aj detaily.py a susedia.py bez zmeny.
# Steny, strechy a drevo budov patria do krasa/materialy_budov.py (spustí sa odtiaľto, ak existuje).
import importlib.util as zm_iu
def zm_modul(m):                                              # krasa/<m>.py ako modul; priečinok krasa sa nedáva do sys.path, lebo má súbory s rovnakými menami ako stavebnica
    if m not in sys.modules: s = zm_iu.spec_from_file_location(m, os.path.join(HERE, 'krasa', m + '.py')); q = zm_iu.module_from_spec(s); sys.modules[m] = q; s.loader.exec_module(q)
    return sys.modules[m]
ZMA = zm_modul('zem_masky'); ZU = zm_modul('zem_uzly')
def zm_vopred(meno, farba, stavba, *a, **k): MATC[(meno, farba)] = m = ZU.novy(meno, stavba, *a, **k); return m
ASF = zm_vopred('foto asfalt', '#98938a', ZU.asfalt)
STRK = zm_vopred('foto strk', '#c9b89c', ZU.strk)
OKRUHLIAKY = zm_vopred('foto biele okruhliaky', '#ddd8cb', ZU.kamienky, '#d6d2c6', .032)
DLAZBA = zm_vopred('foto dlazba', '#bdb8ad', ZU.dlazba)
PIESOK = zm_vopred('foto piesok', '#d8c8a2', ZU.piesok)
HRISKO = zm_vopred('foto hrisko', '#cbc4b4', ZU.strk)
zm_vopred('foto asfalt cesta', '#8d8c8a', ZU.asfalt, '#757572'); zm_vopred('foto asfalt ulica', '#8c8a86', ZU.asfalt); zm_vopred('foto asfalt chodnik', '#a09b94', ZU.asfalt, '#94918a'); zm_vopred('foto krajnica', '#b3aa98', ZU.strk)
zm_vopred('foto priechod', '#d3d1ca', ZU.asfalt, '#d6d5cf', .45); zm_vopred('foto petang', '#d6d3ca', ZU.kamienky, '#cfcbbf', .009, .12)
def zm_nevidno(meno, farba):                                  # plocha, ktorú po novom maľuje priamo zem (zem.py)
    m = bpy.data.materials.new(meno); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); nt.links.new(nt.nodes.new('ShaderNodeBsdfTransparent').outputs[0], nt.nodes.new('ShaderNodeOutputMaterial').inputs['Surface']); MATC[(meno, farba)] = m
if not KRASA_BEZ & {'zem'} and (not KRASA_LEN or 'zem' in KRASA_LEN): zm_nevidno('foto svetly strk', '#dad4c6')
krasa('materialy_budov')
