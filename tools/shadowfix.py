"""CS:GO prop_static "disableshadows" "1" = no shadows at all (VRAD skips them, no RTT/CSM shadow).  The CS2 importer
turns it into "2" = "Only Realtime Shadows", so ~1900 props (balcony undersides, hanging lamps, windows, ivy...) cast
sun shadows in CS2 that CS:GO never had.  Set them to "1" = "No Shadows".
Usage: shadowfix.py ENV_PREFAB_KV2_IN OUT"""
import re, sys
src, out = sys.argv[1:3]
t = open(src, encoding='utf-8', errors='replace').read()
res, pos, n = [], 0, 0
for m in re.finditer(r'"classname" "string" "prop_static"', t):
    s = t.rfind('"entity_properties"', 0, m.start())
    e = t.find('}', m.start())
    seg = t[s:e]
    seg2, k = re.subn(r'"disableshadows" "string" "2"', '"disableshadows" "string" "1"', seg)
    if k:
        res.append(t[pos:s]); res.append(seg2); pos = e; n += k
res.append(t[pos:])
open(out, 'w', encoding='utf-8').write(''.join(res))
print('prop_static realtime-only shadows -> no shadows', n)
