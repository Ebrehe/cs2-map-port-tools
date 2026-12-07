"""CS:GO's VRAD treated toolsnodraw brush faces as opaque (roofs and backs of buildings blocked the sun), but CS2 drops
nodraw faces from the compiled world, so whole buildings cast no sun shadow while their awnings do.
Swap the importer's toolsnodraw for toolssolidblocklight: still invisible and solid, but blocks light and casts shadows.
Thin meshes (planks lying on the floor, posts, trims: smallest extent < THIN units) keep toolsnodraw: as blocklight
their nodraw sides black out the lightmap of their own visible face (a pitch-black plank-shaped "shadow").
Usage: nodrawblock.py PREFAB_KV2_IN OUT [THIN=7]"""
import re, sys
src, out = sys.argv[1:3]
THIN = float(sys.argv[3]) if len(sys.argv) > 3 else 7
t = open(src, encoding='utf-8', errors='replace').read()
a, b = '"materials/tools/toolsnodraw.vmat"', '"materials/tools/toolssolidblocklight.vmat"'
POS = re.compile(r'"name" "string" "position:0".*?"data" "vector3_array"\s*\[(.*?)\]', re.S)
starts = [m.start() for m in re.finditer(r'"CMapMesh"', t)] + [len(t)]
res, pos, n, kept = [t[:starts[0]]], starts[0], 0, 0
for s, e in zip(starts, starts[1:]):
    seg = t[s:e]
    if a in seg:
        m = POS.search(seg)
        thin = False
        if m:
            v = [tuple(map(float, q.split())) for q in re.findall(r'"([^"]+)"', m.group(1))]
            if v:
                ext = [max(p[k] for p in v) - min(p[k] for p in v) for k in range(3)]
                thin = min(ext) < THIN
        if thin:
            kept += seg.count(a)
        else:
            n += seg.count(a)
            seg = seg.replace(a, b)
    res.append(seg)
open(out, 'w', encoding='utf-8').write(''.join(res))
print('toolsnodraw -> toolssolidblocklight', n, 'kept on thin meshes', kept)
