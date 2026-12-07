"""CS:GO $envmap / $phong materials come out of the importer with glossy roughness (stone_wall_huge 0.13, window bars 0.05,
signs/awnings ~0.2): CS2 renders sharp cubemap reflections + Fresnel + sun highlights where CS:GO only showed a faint,
blurry low-res cubemap tint.  Raise roughness: r' = FLOOR + (1-FLOOR)*r (glass: GFLOOR), keeping the texture's pattern.
Constant roughness is rewritten in place; a roughness texture is remapped into <name>_mkrough.tga and the vmat repointed.
Usage: roughremap.py MATERIALS_DIR MATFIX_DIR [FLOOR=0.6] [GFLOOR=0.3] [apply]"""
import os, re, sys
from PIL import Image
root, fixdir = sys.argv[1], sys.argv[2]
FLOOR = float(sys.argv[3]) if len(sys.argv) > 3 else 0.6
GFLOOR = float(sys.argv[4]) if len(sys.argv) > 4 else 0.3
apply = len(sys.argv) > 5 and sys.argv[5] == 'apply'
SKIP = ('water', 'puddle')
GLASS = ('glass', 'window_set')
ROUGH = re.compile(r'("Texture(?:Layer\d)?Roughness"\s+)"([^"]+)"')
n = 0
for dp, _, fs in os.walk(root):
    for fn in fs:
        if not fn.endswith('.vmat'):
            continue
        p = os.path.join(dp, fn)
        rel = os.path.relpath(p, root).replace(os.sep, '/')
        t = open(p, encoding='utf-8', errors='replace').read()
        if 'F_SPECULAR_INDIRECT' not in t or any(s in rel for s in SKIP) or '_mkrough' in t:
            continue
        fl = GFLOOR if any(g in rel for g in GLASS) else FLOOR

        def sub(m):
            v = m.group(2)
            if v.startswith('['):
                x = [float(q) for q in v[1:-1].split()]
                r = fl + (1 - fl) * x[0]
                return m.group(1) + '"[%f %f %f %f]"' % (r, r, r, x[3] if len(x) > 3 else 0.0)
            src = os.path.join(root, '..', v)
            try:
                im = Image.open(src).convert('L')
            except OSError:
                return m.group(0)
            out = v[:-4] + '_mkrough.tga'
            if apply:
                im.point(lambda q: int(round(255 * fl + (1 - fl) * q))).save(os.path.join(root, '..', out))
                fo = os.path.join(fixdir, '..', out) if False else os.path.join(fixdir, os.path.relpath(os.path.join(root, '..', out), root))
                os.makedirs(os.path.dirname(fo), exist_ok=True)
                im.point(lambda q: int(round(255 * fl + (1 - fl) * q))).save(fo)
            return m.group(1) + '"%s"' % out
        t2 = ROUGH.sub(sub, t)
        if t2 != t:
            n += 1
            if apply:
                open(p, 'w', encoding='utf-8').write(t2)
                o = os.path.join(fixdir, os.path.relpath(p, root))
                os.makedirs(os.path.dirname(o), exist_ok=True)
                open(o, 'w', encoding='utf-8').write(t2)
print('materials remapped', n, 'apply' if apply else 'dry-run', 'floor', FLOOR, 'glass', GFLOOR)
