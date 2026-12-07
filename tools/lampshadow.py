"""A light placed inside a lamp/light-fixture model: CS:GO's VRAD did not let the fixture shadow its own light, but CS2
does, so the fixture throws a huge black shadow (e.g. the construction safety lamp under the A-site scaffold).
Turn shadows off for prop_static models whose origin is within R units of a light / light_spot origin.
Usage: lampshadow.py VMF ENV_PREFAB_KV2_IN OUT [R=20]"""
import re, sys
vmf, src, out = sys.argv[1:4]
R = float(sys.argv[4]) if len(sys.argv) > 4 else 20
v = open(vmf, encoding='latin1').read()
L = []
for m in re.finditer(r'\nentity\n\{(.*?)\n\}', v, re.S):
    b = m.group(1)
    c = re.search(r'"classname" "([^"]*)"', b)
    o = re.search(r'"origin" "([^"]*)"', b)
    if c and o and c.group(1) in ('light', 'light_spot', 'light_dynamic'):
        L.append(tuple(map(float, o.group(1).split())))
t = open(src, encoding='utf-8', errors='replace').read()
res, pos, n = [], 0, 0
for m in re.finditer(r'"classname" "string" "prop_static"', t):
    s = t.rfind('"entity_properties"', 0, m.start())
    e = t.find('}', m.start())
    om = re.compile(r'"origin" "vector3" "([^"]*)"').search(t, e)
    p = tuple(map(float, om.group(1).split()))
    if not any(sum((p[i] - q[i]) ** 2 for i in range(3)) < R * R for q in L):
        continue
    seg = t[s:e]
    seg2, k = re.subn(r'"disableshadows" "string" "[02]"', '"disableshadows" "string" "1"', seg)
    if k:
        mdl = re.search(r'"model" "string" "([^"]*)"', seg).group(1)
        print(' ', mdl, p)
        res.append(t[pos:s]); res.append(seg2); pos = e; n += k
res.append(t[pos:])
open(out, 'w', encoding='utf-8').write(''.join(res))
print('lamp props shadow off', n)
