"""World materials (LightmappedGeneric / WorldVertexTransition) whose CS:GO source had $phong: the importer turns the
phong exponent/amount into a glossy roughness texture (hr_plaster01: 12/255 = mirror), but CS:GO's lightmapped
brushes showed no such sheen.  Replace glossy roughness textures with a constant.
Usage: phongrough.py MATERIALS_DIR OUT_MATFIX_DIR [max_mean=100] [rough=0.75] [apply]"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
root, outdir = sys.argv[1], sys.argv[2]
MAXMEAN = float(sys.argv[3]) if len(sys.argv) > 3 else 100
R = float(sys.argv[4]) if len(sys.argv) > 4 else 0.75
apply = len(sys.argv) > 5 and sys.argv[5] == 'apply'
ROUGH = '[%f %f %f 0.000000]' % (R, R, R)
from PIL import Image


def mean(p):
    try:
        im = Image.open(p).convert('L')
    except OSError:
        return None
    im.thumbnail((64, 64))
    h = im.histogram()
    n = sum(h)
    return sum(i * c for i, c in enumerate(h)) / n


hits = []
for dp, _, fs in os.walk(root):
    for fn in fs:
        if not fn.endswith('.vmat'):
            continue
        p = os.path.join(dp, fn)
        t = open(p, encoding='utf-8', errors='replace').read()
        m = re.search(r'"legacy_import"\s*\{\s*"(\w+)"', t)
        if not m or m.group(1).lower() not in ('lightmappedgeneric', 'worldvertextransition'):
            continue
        leg = t[m.start():]
        if not re.search(r'^\s*"\$phong"\s+"1"', leg, re.M | re.I):
            continue
        rk = re.findall(r'"(Texture(?:Layer\d)?Roughness)"\s+"(materials/[^"]+\.tga)"', t)
        if not rk:
            continue
        means = [mean(os.path.join(root, '..', r[1])) for r in rk]
        if any(x is not None and x < MAXMEAN for x in means):
            hits.append((p, means))
            if apply:
                t2 = re.sub(r'("Texture(?:Layer\d)?Roughness"\s+)"materials/[^"]+\.tga"', lambda mm: mm.group(1) + '"%s"' % ROUGH, t)
                o = os.path.join(outdir, os.path.relpath(p, root))
                os.makedirs(os.path.dirname(o), exist_ok=True)
                open(o, 'w', encoding='utf-8').write(t2)
                open(p, 'w', encoding='utf-8').write(t2)
for p, mm in hits:
    print(os.path.relpath(p, root), [round(x) if x is not None else None for x in mm])
print('total', len(hits), 'applied' if apply else 'dry-run')
