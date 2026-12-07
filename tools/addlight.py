"""Clone an existing light_omni2 entity block in the env prefab text and add fill lights.
Usage: addlight.py in.txt out.txt "x y z|r g b|lumens|range" ..."""
import re, sys, os, uuid, random
TAG = os.environ.get('PORT_TAG', 'port')
src, dst = sys.argv[1], sys.argv[2]
t = open(src, encoding='utf-8').read()
i = t.index('"classname" "string" "light_omni2"')
s = t.rfind('"CMapEntity"', 0, i)
ls = t.rfind("\n", 0, s) + 1
indent = t[ls:s]
end_marker = "\n" + indent + "}"
e = t.index(end_marker, s) + len(end_marker)
tmpl = t[ls:e]
assert t[e] == ","
maxnode = max(int(x) for x in re.findall(r'"nodeID" "int" "(\d+)"', t))
def setkv(b, k, v):
    b2, n = re.subn(r'("%s" "string" )"[^"]*"' % re.escape(k), lambda m: m.group(1) + '"%s"' % v, b, count=1)
    assert n == 1, k
    return b2
blocks = []
for k, spec in enumerate(sys.argv[3:]):
    pos, col, lum, rng = spec.split('|')
    b = re.sub(r'"elementid" "[0-9a-f-]{36}"', lambda m: '"elementid" "%s"' % uuid.uuid4(), tmpl)
    b = re.sub(r'("nodeID" "int" )"\d+"', lambda m: m.group(1) + '"%d"' % (maxnode + 1 + k), b, count=1)
    rid = random.getrandbits(64)
    b = re.sub(r'("referenceID" "uint64" )"0x[0-9a-f]+"', lambda m: m.group(1) + '"0x%016x"' % rid, b, count=1)
    b = setkv(b, 'color', col)
    b = setkv(b, 'brightness_lumens', lum)
    b = setkv(b, 'brightness_units', '1')
    b = setkv(b, 'range', rng)
    b = setkv(b, 'targetname', TAG + '_fill_%d' % k)
    p = b.index('"origin" "vector3"', b.index('"entity_properties"'))
    b = b[:p] + re.sub(r'"origin" "vector3" "[^"]*"', '"origin" "vector3" "%s"' % pos, b[p:], count=1)
    blocks.append(b)
out = t[:e] + "".join(",\n" + b for b in blocks) + t[e:]
open(dst, 'w', encoding='utf-8').write(out)
print('fill lights added', len(blocks))
