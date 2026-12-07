"""3D skybox fixups on keyvalues2 vmap text.
  skyref.py ref LIGHTING_IN LIGHTING_OUT maps/<map>_skybox.vmap
      adds a skybox_reference at 0 0 0 (cloned from env_sky) to the main map's lighting prefab
  skyref.py sky SKYBOX_IN SKYBOX_OUT LIGHTING_TXT
      sets mapUsageType to skybox and copies env_sky + its sky material into the skybox map
Follows Valve's CS2 post-import fixup: skybox geometry and sky_camera keep their original
coordinates, skybox_reference at 0 0 0, light_environment and env_sky copied into the skybox map."""
import re, sys, os, uuid, random
TAG = os.environ.get('PORT_TAG', 'port')


def block_at(text, i):
    """i = index of the '"CMapEntity"' token; returns end index of its {...}."""
    j = text.find('{', i)
    d = 0
    while True:
        c = text[j]
        if c == '{':
            d += 1
        elif c == '}':
            d -= 1
            if d == 0:
                return j + 1
        j += 1


def entity_block(text, classname):
    k = text.find('"classname" "string" "%s"' % classname)
    if k < 0:
        raise SystemExit('no ' + classname)
    s = text.rfind('"CMapEntity"', 0, k)
    s = text.rfind('\n', 0, s) + 1
    return s, block_at(text, s)


def fresh(blk, text):
    blk = re.sub(r'("id" "elementid" )"[^"]*"', lambda m: m.group(1) + '"%s"' % uuid.uuid4(), blk)
    nid = max(int(x) for x in re.findall(r'"nodeID" "int" "(\d+)"', text)) + 1
    blk = re.sub(r'("nodeID" "int" )"\d+"', lambda m: m.group(1) + '"%d"' % nid, blk, count=1)
    blk = re.sub(r'("referenceID" "uint64" )"[^"]*"', lambda m: m.group(1) + '"0x%016x"' % random.getrandbits(64), blk, count=1)
    return blk


mode = sys.argv[1]
if mode == 'ref':
    src, out, target = sys.argv[2:5]
    t = open(src, encoding='utf-8').read()
    if '"skybox_reference"' in t:
        open(out, 'w', encoding='utf-8').write(t)
        print('skybox_reference already present')
        raise SystemExit
    s, e = entity_block(t, 'env_sky')
    blk = fresh(t[s:e], t)
    blk = blk.replace('"classname" "string" "env_sky"', '"classname" "string" "skybox_reference"')
    blk = blk.replace('"targetname" "string" "default_sky"', '"targetname" "string" "%s_3dsky"' % TAG)
    blk = re.sub(r'\n\t*"skyname" "string" "[^"]*"', '', blk)
    blk = re.sub(r'\n\t*"tint_color" "string" "[^"]*"', '', blk)
    blk = re.sub(r'(\n(\t*)"brightnessscale" "string" "[^"]*")',
                 lambda m: '\n%s"targetMapName" "string" "%s"\n%s"fixupNames" "string" "0"'
                 % (m.group(2), target, m.group(2)), blk)
    t = t[:e] + ',\n' + blk + t[e:]
    open(out, 'w', encoding='utf-8').write(t)
    print('skybox_reference added ->', target)
elif mode == 'sky':
    src, out, light = sys.argv[2:5]
    t = open(src, encoding='utf-8').read()
    lt = open(light, encoding='utf-8').read()
    t = t.replace('"mapUsageType" "string" "standard"', '"mapUsageType" "string" "skybox"')
    # cubemaps/probes in the skybox map collide with the main map's cubemap indices
    # ("cubemap array indices isn't dense") and make -buildcubemaps fail: drop them
    removed = 0
    while True:
        k = -1
        for cn in ('env_combined_light_probe_volume', 'env_cubemap', 'env_cubemap_box', 'env_light_probe_volume'):
            k = t.find('"classname" "string" "%s"' % cn)
            if k >= 0:
                break
        if k < 0:
            break
        s = t.rfind('"CMapEntity"', 0, k)
        s = t.rfind('\n', 0, s) + 1
        e = block_at(t, s)
        # remove the element plus its list separator
        if t[e:e + 1] == ',':
            e += 1
        elif t[:s].rstrip().endswith(','):
            s = t[:s].rstrip().rfind(',')
        t = t[:s] + t[e:]
        removed += 1
    print('skybox probes/cubemaps removed', removed)
    t = t.replace('"effect_name" "string" "overpass_clouds"',
                  '"effect_name" "string" "particles/maps/de_overpass/overpass_clouds.vpcf"')
    # Valve's import fixup: the skybox keeps its original coordinates (paste "at center of original")
    # and the skybox_reference sits at 0 0 0. The importer writes the sky_camera as editorOnly,
    # which keeps it from spawning, so turn that off.
    cs, ce = entity_block(t, 'sky_camera')
    t = t[:cs] + t[cs:ce].replace('"editorOnly" "bool" "1"', '"editorOnly" "bool" "0"') + t[ce:]
    # the skybox map needs its own light_environment, but it must not take the sun shadows (CSM)
    # away from the main map
    ls, le = entity_block(t, 'light_environment')
    t = t[:ls] + re.sub(r'("castshadows" "string" )"[^"]*"', r'\1"0"', t[ls:le]) + t[le:]
    if '"classname" "string" "env_sky"' not in t:
        s, e = entity_block(lt, 'env_sky')
        blk = fresh(lt[s:e], t)
        cs, ce = entity_block(t, 'sky_camera')
        t = t[:ce] + ',\n' + blk + t[ce:]
    open(out, 'w', encoding='utf-8').write(t)
    print('skybox map: usage', re.search(r'"mapUsageType" "string" "([^"]*)"', t).group(1), 'env_sky', t.count('"env_sky"'))
