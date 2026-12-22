# Písma webu: Aleo (nadpisy) a Figtree (text), obe SIL OFL. Zo zdrojových TTF ostanú len znaky slovenčiny, češtiny, poľštiny, nemčiny a angličtiny.
# python kempy/pullmann/web/_dielna/pisma.py <priečinok s Aleo.ttf a Figtree.ttf>
import os, sys
from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
WEB = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); Z = sys.argv[1]
ZN = ''.join(chr(c) for c in list(range(32, 127)) + [160, 0x2009, 0x202f, 0x2011]) + '§©«®°±²³·»¼½¾×÷ß' + 'áäčďéíĺľňóôŕšťúýžÁÄČĎÉÍĹĽŇÓÔŔŠŤÚÝŽ' + 'ěřůĚŘŮ' + 'ąćęłńóśźżĄĆĘŁŃÓŚŹŻ' + 'öüÖÜẞ' + 'àâèêëîïôûùçÀÈÉ' + '–—‘’‚“”„…•‹›€™←→↑↓↗−≈≤≥№'
for meno, os_ in (('Aleo', {'wght': (400, 700)}), ('Figtree', {'wght': (400, 700)})):
    f = TTFont(os.path.join(Z, meno + '.ttf')); f = instancer.instantiateVariableFont(f, os_); mapa = f.getBestCmap()
    chyba = [z for z in ZN if ord(z) not in mapa]
    o = subset.Options(); o.flavor = 'woff2'; o.layout_features = ['kern', 'liga', 'mark', 'mkmk', 'ccmp', 'locl', 'calt', 'tnum', 'lnum', 'case']; o.name_IDs = [0, 1, 2, 13, 14]
    s = subset.Subsetter(o); s.populate(text=ZN); s.subset(f); c = os.path.join(WEB, 'pismo', meno.lower() + '.woff2'); subset.save_font(f, c, o); print(meno, os.path.getsize(c), 'chyba:', [hex(ord(z)) for z in chyba])
