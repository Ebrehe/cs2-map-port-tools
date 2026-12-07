"""Split the Source 1 3D skybox room out of a VMF into its own instance VMF.
The importer (source1import) treats a func_instance whose file name matches
import_scripts/source1import_map_vmfskyboxlist.txt ("skybox") as a 3D skybox:
it builds a separate skybox map and adds a skybox_reference to the main map.
Usage: skysplit.py MAIN.vmf OUT_MAIN.vmf OUT_SKY.vmf "minx miny minz" "maxx maxy maxz"
Region: everything fully inside the box (the sky_camera room); use a huge value for an open side."""
import re, sys, os

src, out_main, out_sky = sys.argv[1:4]
LO = tuple(map(float, sys.argv[4].split()))
HI = tuple(map(float, sys.argv[5].split()))
v = open(src, encoding='latin1').read()


def match_block(text, i):
    i = text.find('{', i)
    d = 0
    j = i
    while True:
        c = text[j]
        if c == '{':
            d += 1
        elif c == '}':
            d -= 1
            if d == 0:
                return j + 1
        j += 1


def in_region(x, y, z):
    return LO[0] < x < HI[0] and LO[1] < y < HI[1] and LO[2] < z < HI[2]


def pts(t):
    return [tuple(map(float, p)) for p in re.findall(r'\(([-\d.e]+) ([-\d.e]+) ([-\d.e]+)\)', t)]


# world block
wm = re.search(r'(?m)^world$', v)
w_s, w_e = wm.start(), match_block(v, wm.start())
world = v[w_s:w_e]
sky_solids, keep_world = [], []
pos = 0
parts = []
for m in re.finditer(r'(?m)^\tsolid$', world):
    s = m.start()
    e = match_block(world, s)
    p = pts(world[s:e])
    if p and all(in_region(*q) for q in p):
        sky_solids.append(world[s:e])
        parts.append(world[pos:s])
        pos = e
        # swallow trailing newline
        if world[pos:pos + 1] == '\n':
            pos += 1
parts.append(world[pos:])
new_world = ''.join(parts)
world_head = world[:re.search(r'(?m)^\tsolid$', world).start()]  # worldspawn keys

# entities
sky_ents, light_env = [], None
ent_spans = []
for m in re.finditer(r'(?m)^entity$', v):
    s = m.start()
    e = match_block(v, s)
    b = v[s:e]
    c = re.search(r'"classname" "([^"]+)"', b).group(1)
    o = re.search(r'\n\t"origin" "([-\d.e]+) ([-\d.e]+) ([-\d.e]+)"', b)
    p = pts(b)
    inreg = (o is not None and in_region(*map(float, o.groups()))) or (bool(p) and all(in_region(*q) for q in p))
    if c == 'light_environment':
        light_env = b
    if inreg:
        sky_ents.append(b)
        ent_spans.append((s, e))

# rebuild main
out = []
pos = 0
for s, e in [(w_s, w_e)] + ent_spans:
    pass
spans = sorted([(w_s, w_e, new_world)] + [(s, e, '') for s, e in ent_spans])
for s, e, rep in spans:
    out.append(v[pos:s])
    out.append(rep)
    pos = e
    if rep == '' and v[pos:pos + 1] == '\n':
        pos += 1
out.append(v[pos:])
main = ''.join(out)
inst = '''entity
{
	"id" "99000001"
	"classname" "func_instance"
	"angles" "0 0 0"
	"file" "%s"
	"fixup_style" "0"
	"origin" "0 0 0"
	editor
	{
		"color" "220 30 220"
		"visgroupshown" "1"
		"visgroupautoshown" "1"
		"logicalpos" "[0 0]"
	}
}
''' % os.path.basename(out_sky)
cm = re.search(r'(?m)^cameras$', main)
main = main[:cm.start()] + inst + main[cm.start():]
open(out_main, 'w', encoding='latin1').write(main)

# sky vmf
vi = v[:re.search(r'(?m)^world$', v).start()]  # versioninfo/visgroups/viewsettings
sky = vi + world_head + '\n'.join(s for s in sky_solids) + '\n}\n' + ''.join(b + '\n' for b in sky_ents)
if light_env:
    sky += light_env + '\n'
sky += 'cameras\n{\n\t"activecamera" "-1"\n}\ncordons\n{\n\t"active" "0"\n}\n'
open(out_sky, 'w', encoding='latin1').write(sky)
print('world solids moved', len(sky_solids), 'entities moved', len(sky_ents), 'light_env', light_env is not None)
