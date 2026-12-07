"""CS:GO $treeSway materials -> CS2 csgo_foliage with F_VERTEX_ANIMATION (the importer leaves them as static
csgo_vertexlitgeneric).  Trunk and leaves share one sway so the tree bends as a whole (as Valve's banyan trees do);
leaves add flutter (CS:GO's 'scrumble').  Amounts scale with CS:GO's $treeSwayStrength.
Usage: foliagesway.py ADDON_MATERIALS_DIR OUT_DIR"""
import os, re, sys
src, dst = sys.argv[1:3]
n = 0
for root, _, files in os.walk(src):
    for f in files:
        if not f.endswith('.vmat'):
            continue
        p = os.path.join(root, f)
        t = open(p, encoding='utf-8').read()
        if not re.search(r'"\$treeSway"\s+"1"', t, re.I) or 'csgo_foliage' in t:
            continue
        kv = {k.lower(): float(v) for k, v in re.findall(r'"\$(treeSway\w*)"\s+"([-\d.]+)"', t, re.I)}
        strength = kv.get('treeswaystrength', 0.4)
        leaves = bool(re.search(r'"F_ALPHA_TEST"\s+"1"', t))
        sway = min(1.0, 0.9 * (strength / 0.4) ** 0.5)
        speed = 0.3 * (kv.get('treeswayspeed', 0.2) / 0.2) ** 0.5
        params = {
            'F_VERTEX_ANIMATION': '1',
            'g_flSwayAmount': '%.3f' % sway, 'g_flSwayFalloff': '1.5', 'g_flSwayNoiseScale': '0.3', 'g_flSwaySpeed': '%.3f' % speed,
            'g_flFlutterAmount': '%.3f' % (min(0.8, 0.5 * kv.get('treeswayscrumblestrength', 0.4) / 0.4) if leaves else 0),
            'g_flFlutterFalloff': '1.867', 'g_flFlutterNoiseScale': '1.437', 'g_flFlutterSpeed': '1',
        }
        if leaves:
            params.update({'F_TRANSMISSIVE_BACKFACE_NDOTL': '1', 'F_USE_ALBEDO_FOR_TRANSMISSIVE': '1'})
        t = re.sub(r'"Shader"\s+"[^"]*"', '"Shader"\t\t"csgo_foliage.vfx"', t, count=1)
        ins = ''.join('\t"%s"\t\t"%s"\n' % kv2 for kv2 in params.items())
        t = t.replace('\t"Attributes"', ins + '\t"Attributes"', 1) if '\t"Attributes"' in t else t.replace('\t"legacy_import"', ins + '\t"legacy_import"', 1)
        rel = os.path.relpath(p, src)
        o = os.path.join(dst, rel)
        os.makedirs(os.path.dirname(o), exist_ok=True)
        open(o, 'w', encoding='utf-8', newline='\n').write(t)
        n += 1
        print('  sway', rel, 'amount', params['g_flSwayAmount'], 'speed', params['g_flSwaySpeed'], 'flutter', params['g_flFlutterAmount'])
print('foliage sway materials', n)
