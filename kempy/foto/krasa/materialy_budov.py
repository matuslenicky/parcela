# Materiály budov a vybavenia (spúšťa jeden riadok v materialy.py): steny, strechy, drevo, okná. Všetko čisté a ako nové.
# Nové stavby berú materiály priamo zo stavebnice (stavby.py); tu sa vymenia tie, ktoré používa spoločná funkcia house() a drobné predmety zo starej časti scény.
import stavby as T
def WALL(c): return T.OMIETKA(c)
def WOOD(c): return K_DREVO(c)
def K_DREVO(c):                                  # drevo bez smeru dosky: jemné letá po výške, každý kus iný odtieň
    key = ('krasa drevo', c)
    if key not in MATC:
        m, nt, b = K.novy('foto drevo ' + c); tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (22, 22, 1.6); nt.links.new(tc.outputs['Object'], mp.inputs[0]); z1 = K.sum_(nt, mp.outputs[0], 1.0, 4, .6); ge = nt.nodes.new('ShaderNodeNewGeometry')
        col = K.mix(nt, 'MULTIPLY', 1.0, K.lin(c), K.rozsah(nt, z1, .3, .7, .8, 1.12)); col = K.mix(nt, 'MULTIPLY', 1.0, col, K.rozsah(nt, ge.outputs['Random Per Island'], 0, 1, .9, 1.1)); nt.links.new(col, b.inputs['Base Color']); b.inputs['Roughness'].default_value = .6; b.inputs['Specular IOR Level'].default_value = .3
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .3; bp.inputs['Distance'].default_value = .002; nt.links.new(z1, bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal']); MATC[key] = m
    return MATC[key]
import kniznica as K
GLASS = T.SKLO_T()                               # okná okolitých domov: odraz oblohy namiesto čiernych obdĺžnikov
