"""Add a whole-map fallback env_combined_light_probe_volume (lowest priority) to the cubemaps prefab text.
Fixes black props outside the imported probe volumes.
Usage: probefix.py in.txt out.txt VOXEL "minx miny minz" "maxx maxy maxz"   (the playable area's bounds)"""
import re, sys, os, uuid, random
TAG = os.environ.get('PORT_TAG', 'port')

src, dst = sys.argv[1], sys.argv[2]
voxel = sys.argv[3] if len(sys.argv) > 3 else "48.0"
t = open(src, encoding="utf-8").read()

MN = tuple(map(float, sys.argv[4].split()))
MX = tuple(map(float, sys.argv[5].split()))
org = tuple((a + b) / 2 for a, b in zip(MN, MX))
half = tuple((b - a) / 2 for a, b in zip(MN, MX))

i = t.index('"classname" "string" "env_combined_light_probe_volume"')
s = t.rfind('"CMapEntity"', 0, i)
ls = t.rfind("\n", 0, s) + 1
indent = t[ls:s]
end_marker = "\n" + indent + "}"
e = t.index(end_marker, s) + len(end_marker)
blk = t[ls:e]

blk = re.sub(r'"elementid" "[0-9a-f-]{36}"', lambda m: '"elementid" "%s"' % uuid.uuid4(), blk)
maxnode = max(int(x) for x in re.findall(r'"nodeID" "int" "(\d+)"', t))
blk = re.sub(r'("nodeID" "int" )"\d+"', '\\1"%d"' % (maxnode + 1), blk, count=1)
blk = re.sub(r'("referenceID" "uint64" )"0x[0-9a-f]+"', '\\1"0x%016x"' % random.getrandbits(64), blk, count=1)

def setkv(b, k, v):
    b2, n = re.subn(r'("%s" "string" )"[^"]*"' % re.escape(k), lambda m: m.group(1) + '"%s"' % v, b, count=1)
    assert n == 1, k
    return b2

blk = setkv(blk, "box_mins", "%g %g %g" % tuple(-h for h in half))
blk = setkv(blk, "box_maxs", "%g %g %g" % half)
blk = setkv(blk, "voxel_size", voxel)
blk = setkv(blk, "indoor_outdoor_level", "-2")
blk = setkv(blk, "targetname", TAG + "_fallback_probe")
blk = setkv(blk, "cubemaptexture", "")
blk = setkv(blk, "lightprobetexture", "") if '"lightprobetexture" "string"' in blk else blk
# entity origin comes after entity_properties block
p = blk.index('"origin" "vector3"', blk.index('"entity_properties"'))
blk = blk[:p] + re.sub(r'"origin" "vector3" "[^"]*"', '"origin" "vector3" "%g %g %g"' % org, blk[p:], count=1)

assert t[e] == ","
out = t[:e] + ",\n" + blk + t[e:]
open(dst, "w", encoding="utf-8").write(out)
print("fallback probe added, origin", org, "half", half, "voxel", voxel)
