# Krivka farieb záberov (AgX, vzhľad Medium High Contrast) zmeraná priamo v Blenderi, podklad pre rovnaké farby živých vecí v prehliadke.
#   blender -b --factory-startup -P kempy/foto/agx-krivka.py -- <vystup.json>
# Lineárne hodnoty (sivé aj farebné) sa zapíšu do obrázka a uložia cez farebnú správu scény (save_render) ako 16-bitové PNG, potom sa prečítajú späť.
import bpy, json, sys
out = sys.argv[sys.argv.index('--') + 1]
sc = bpy.context.scene
sc.view_settings.view_transform = 'AgX'; sc.view_settings.exposure = 0.0
for look in ('AgX - Medium High Contrast', 'Medium High Contrast'):
    try: sc.view_settings.look = look; break
    except Exception: pass
sc.display_settings.display_device = 'sRGB'
grey = [2 ** (e / 4) for e in range(-48, 33)]                       # 2^-12 … 2^8 po štvrť clony
cols = [(0.8, 0.1, 0.05), (0.1, 0.22, 0.05), (0.2, 0.4, 0.8), (0.9, 0.75, 0.5), (0.05, 0.05, 0.06)]
samples = [(g, g, g) for g in grey] + [(c[0] * k, c[1] * k, c[2] * k) for c in cols for k in (0.25, 0.5, 1, 2, 4, 8)]
n = len(samples)
img = bpy.data.images.new('rampa', n, 1, float_buffer=True, alpha=False)
img.colorspace_settings.name = 'Linear Rec.709' if 'Linear Rec.709' in [c.name for c in bpy.types.ColorManagedInputColorspaceSettings.bl_rna.properties['name'].enum_items] else 'Linear'
px = []
for s in samples: px += [s[0], s[1], s[2], 1.0]
img.pixels = px
r = sc.render; r.image_settings.file_format = 'PNG'; r.image_settings.color_depth = '16'; r.image_settings.color_mode = 'RGB'
tmp = out + '.png'; img.save_render(tmp, scene=sc)
back = bpy.data.images.load(tmp); back.colorspace_settings.name = 'Non-Color'
v = list(back.pixels)
res = [{'in': list(s), 'out': [round(v[i * 4 + c], 5) for c in range(3)]} for i, s in enumerate(samples)]
json.dump({'look': sc.view_settings.look, 'samples': res}, open(out, 'w'), indent=0)
print('KRIVKA', sc.view_settings.look, n)
