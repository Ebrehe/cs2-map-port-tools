"""Find world materials (LightmappedGeneric / WorldVertexTransition) whose CS:GO source had no
active $envmap but whose imported CS2 roughness texture is glossy; replace with a constant rough value.
Usage: roughfix.py MATERIALS_DIR OUT_MATFIX_DIR [apply]"""
import os, re, sys, struct, shutil
root, outdir = sys.argv[1], sys.argv[2]
apply = len(sys.argv) > 3 and sys.argv[3] == "apply"
ROUGH = "[0.900000 0.900000 0.900000 0.000000]"

def tga_mean(p):
    try:
        f = open(p, 'rb').read()
    except OSError:
        return None
    idl, it = f[0], f[2]
    w, h = struct.unpack('<HH', f[12:16]); bpp = f[16]
    if it not in (2, 3):
        return None
    s = bpp // 8
    d = f[18 + idl:18 + idl + w * h * s]
    v = d[0::s * 7]  # sample
    return sum(v) / len(v) if v else None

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
        if re.search(r'^\s*"\$envmap"\s', leg, re.M | re.I):
            continue
        rk = re.findall(r'"(Texture(?:Layer\d)?Roughness)"\s+"(materials/[^"]+\.tga)"', t)
        if not rk:
            continue
        means = [tga_mean(os.path.join(root, '..', r[1])) for r in rk]
        if any(x is not None and x < 128 for x in means):
            hits.append((p, means))
            if apply:
                t2 = re.sub(r'("Texture(?:Layer\d)?Roughness"\s+)"materials/[^"]+\.tga"', lambda mm: mm.group(1) + '"%s"' % ROUGH, t)
                rel = os.path.relpath(p, root)
                o = os.path.join(outdir, rel)
                os.makedirs(os.path.dirname(o), exist_ok=True)
                open(o, 'w', encoding='utf-8').write(t2)
                open(p, 'w', encoding='utf-8').write(t2)
for p, mm in hits:
    print(os.path.relpath(p, root), [round(x) if x is not None else None for x in mm])
print('total', len(hits), 'applied' if apply else 'dry-run')
