"""prop_dynamic animation fix for imported vmaps.
Source 1 plays DefaultAnim in game; in CS2 DefaultAnim is only a Hammer preview, the game plays IdleAnim
(+ IdleAnimationLoopMode). The importer leaves the sequence in DefaultAnim, so flags/cloth stand still.
Usage: propanim.py IN.txt OUT.txt"""
import re, sys

src, out = sys.argv[1:3]
t = open(src, encoding='utf-8').read()
n = 0
res = []
pos = 0
for m in re.finditer(r'"entity_properties" "EditGameClassProps"\n\t*\{', t):
    s = m.end()
    e = t.find('}', s)
    blk = t[s:e]
    if '"classname" "string" "prop_dynamic"' not in blk:
        continue
    da = re.search(r'"DefaultAnim" "string" "([^"]*)"', blk)
    if not da or not da.group(1) or da.group(1).startswith('act_'):
        continue
    anim = da.group(1)
    nb = re.sub(r'("IdleAnim" "string" )"[^"]*"', lambda mm: mm.group(1) + '"%s"' % anim, blk)
    nb = re.sub(r'("IdleAnimationLoopMode" "string" )"[^"]*"', lambda mm: mm.group(1) + '"ANIM_LOOP_MODE_LOOPING"', nb)
    nb = re.sub(r'("use_animgraph" "string" )"[^"]*"', lambda mm: mm.group(1) + '"0"', nb)
    if nb != blk:
        res.append(t[pos:s])
        res.append(nb)
        pos = e
        n += 1
res.append(t[pos:])
open(out, 'w', encoding='utf-8').write(''.join(res))
print('prop_dynamic idle anims set', n)
