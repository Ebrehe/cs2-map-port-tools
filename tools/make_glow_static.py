"""Make particles/<PORT_TAG>/glow_static.vpcf from CS2's own particles/environment/glow01.vpcf.

Imported env_particle_glow entities use glow01, which rolls the sprite by the player's view angle to the glow
(control point 12 dot product -> rotation): star/streak lens flares spin and flip as you walk past.  CS:GO kept them
upright.  This drops the roll operators and the random start rotation, and widens the culling bounds (glow01's
default +-10 units makes big glows pop in and out at screen edges).

First decompile glow01 from your own game files:
  Source2Viewer-CLI -i "<CS2>/game/csgo/pak01_dir.vpk" -f particles/environment/glow01.vpcf_c -d -o OUTDIR
Usage: make_glow_static.py OUTDIR/particles/environment/glow01.vpcf <addon content>/particles/<tag>/glow_static.vpcf [BBOX=128]"""
import os, re, sys

src, dst = sys.argv[1:3]
BB = float(sys.argv[3]) if len(sys.argv) > 3 else 128.0
t = open(src, encoding='utf-8').read()


def drop_elem(t, marker):
    # remove the top-level list element (opened by "\n\t\t{") that contains marker
    i = t.index(marker)
    s = t.rfind('\n\t\t{\n', 0, i) + 1
    e = t.index('\n\t\t},\n', s) + len('\n\t\t},')
    return t[:s - 1] + t[e:]


for marker in ('_class = "C_OP_SetControlPointToPlayer"', '_class = "C_OP_RemapDotProductToScalar"',
               '_class = "C_OP_SetFloat"', 'm_flRandomMax = 360.0'):
    t = drop_elem(t, marker)
t = re.sub(r'\n\tm_PreEmissionOperators = \n\t\[\n\t\]', '', t)
assert 'RemapDotProduct' not in t and 'ToPlayer' not in t
t = re.sub(r'\n\tm_BoundingBox(Min|Max) = \[[^\]]*\]', '', t)
i = t.index('\n', t.index('\tm_nMaxParticles'))
t = t[:i] + '\n\tm_BoundingBoxMin = [ %.1f, %.1f, %.1f ]\n\tm_BoundingBoxMax = [ %.1f, %.1f, %.1f ]' % ((-BB,) * 3 + (BB,) * 3) + t[i:]
os.makedirs(os.path.dirname(os.path.abspath(dst)), exist_ok=True)
open(dst, 'w', encoding='utf-8').write(t)
print('wrote', dst)
