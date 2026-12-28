# Svetlo a farby ako v kempe Lekno: obloha bez slnka z HDRI, slnko ako lampa (menej šumu), odrazy bez mrakov, farebná úprava AgX.
# Azimut 215° a výška 47,9° ostávajú: podľa nich svietia živé veci hosťa v prehliadke a sedia s nimi mapy tieňa (tiene.py).
import kniznica as K
world = K.svetlo(az=O['sun'], hdri='4k' if O['tex'] == 0 or O['tex'] > 1024 else '1k', hladina=bpy.data.objects.get('teren hladina'))
O['expo'] = float(os.environ.get('EXPO', .55))
