"""Enable the imported sky_camera.
CS2 maps keep the 3D skybox the Source 1 way (de_dust2 pulls maps/prefabs/de_dust2/de_dust2_skybox.vmap
into the main map): small-scale geometry in the world plus a sky_camera. The importer writes the
sky_camera with editorOnly=1, so it never spawns and the 3D skybox is not drawn.
Usage: skycam.py IN.txt OUT.txt"""
import re, sys

src, out = sys.argv[1:3]
t = open(src, encoding='utf-8').read()
n = 0
pos = 0
res = []
for m in re.finditer(r'"classname" "string" "sky_camera"', t):
    e = t.find('"editorOnly" "bool" "1"', m.end())
    nxt = t.find('"classname" "string"', m.end())
    if e < 0 or (0 <= nxt < e):
        continue
    res.append(t[pos:e])
    res.append('"editorOnly" "bool" "0"')
    pos = e + len('"editorOnly" "bool" "1"')
    n += 1
res.append(t[pos:])
open(out, 'w', encoding='utf-8').write(''.join(res))
print('sky_camera enabled', n)
