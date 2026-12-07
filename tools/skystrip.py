"""Remove the inlined 3D skybox from the main environment prefab.
The importer imports the skybox func_instance as its own vmap (used through skybox_reference) and
also inlines a copy as a top-level CMapGroup in the main map; that copy (with its own sky_camera and
a second light_environment) must not be in the main world.
Usage: skystrip.py IN.txt OUT.txt"""
import sys, re
src, out = sys.argv[1:3]
lines = open(src, encoding='utf-8').read().split('\n')
cam = next(i for i, l in enumerate(lines) if '"classname" "string" "sky_camera"' in l)
g = max(i for i in range(cam) if lines[i] == '\t\t\t"CMapGroup"')
e = next(i for i in range(g + 2, len(lines)) if lines[i] in ('\t\t\t}', '\t\t\t},'))
blk = '\n'.join(lines[g:e + 1])
cls = re.findall(r'"classname" "string" "([^"]*)"', blk)
print('skybox group lines', g + 1, e + 1, 'meshes', blk.count('"CMapMesh"'), 'entities', len(cls))
print(sorted(set(cls)))
if lines[e].endswith(','):
    del lines[g:e + 1]
else:
    # last child: drop the separator after the previous sibling
    del lines[g:e + 1]
    if lines[g - 1].endswith('},'):
        lines[g - 1] = lines[g - 1][:-1]
open(out, 'w', encoding='utf-8').write('\n'.join(lines))
