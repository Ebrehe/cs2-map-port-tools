"""CS:GO func_dustmotes -> CS2 particles.
CS2 has no func_dustmotes, and the importer drops them. For every dust volume in the VMF this
writes particles/<PORT_TAG>/dustmotes_NN.vpcf (box emitter sized like the brush, with its SpawnRate,
Color and Size) and adds an info_particle_system at the box centre to the environment prefab.
It also rewrites the short Source 1 effect names the importer leaves on info_particle_system.
Usage: dustmotes.py VMF ENV_IN.txt ENV_OUT.txt CONTENT_ADDON_DIR [radius_mul=0.18] [alpha_max=255] [whiten=0] [wind=3] [screen=0.0001] [speed_mul=1] [wind_all=0] [force=1] [drag=0.05]"""
import re, sys, os, uuid, random
TAG = os.environ.get('PORT_TAG', 'port')

vmf, env_in, env_out, addon = sys.argv[1:5]
RMUL = float(sys.argv[5]) if len(sys.argv) > 5 else 0.3
AMAX = int(sys.argv[6]) if len(sys.argv) > 6 else 200
WHITE = float(sys.argv[7]) if len(sys.argv) > 7 else 0.0
WIND = float(sys.argv[8]) if len(sys.argv) > 8 else 3.0
SCR = float(sys.argv[9]) if len(sys.argv) > 9 else 0.0001
SPDMUL = float(sys.argv[10]) if len(sys.argv) > 10 else 1.0   # x SpeedMax
WINDALL = len(sys.argv) > 11 and sys.argv[11] == '1'
FORCE = float(sys.argv[12]) if len(sys.argv) > 12 else 1.0   # x Valve's dustmotes_64 forces
DRAG = float(sys.argv[13]) if len(sys.argv) > 13 else 0.05
DISTOVR = float(sys.argv[14]) if len(sys.argv) > 14 else 0.0   # test only: force every DistMax   # drift every volume, not only AffectedByWind   # screen fraction per Size unit (Size/10000 rad in Source 1)

VTEX = '''<!-- dmx encoding keyvalues2_noids 1 format vtex 1 -->
"CDmeVtex"
{
	"m_inputTextureArray" "element_array" 
	[
		"CDmeInputTexture"
		{
			"m_name" "string" "0"
			"m_fileName" "string" "materials/%s/sparkles_color.png"
			"m_colorSpace" "string" "srgb"
			"m_typeString" "string" "2D"
			"m_imageProcessorArray" "element_array" 
			[
				"CDmeImageProcessor"
				{
					"m_algorithm" "string" "None"
					"m_stringArg" "string" ""
					"m_vFloat4Arg" "vector4" "0 0 0 0"
				}
			]
		}
	]
	"m_outputTypeString" "string" "2D"
	"m_outputFormat" "string" "DXT5"
	"m_textureOutputChannelArray" "element_array" 
	[
		"CDmeTextureOutputChannel"
		{
			"m_inputTextureArray" "string_array" [ "0" ]
			"m_srcChannels" "string" "rgba"
			"m_dstChannels" "string" "rgba"
			"m_mipAlgorithm" "CDmeImageProcessor"
			{
				"m_algorithm" "string" "Box"
				"m_stringArg" "string" ""
				"m_vFloat4Arg" "vector4" "0 0 0 0"
			}
			"m_outputColorSpace" "string" "srgb"
		}
	]
}
'''

FULLPATH = {
    'ambient_leaf_blow_n': 'particles/ambient_fx/ambient_leaf_blow_n.vpcf',
    'leaf_blow_green_horizontal': 'particles/ambient_fx/leaf_blow_green_horizontal.vpcf',
    'italy_paper_blow_horizontal_west': 'particles/maps/cs_italy/italy_paper_blow_horizontal_west.vpcf',
    'overpass_clouds': 'particles/maps/de_overpass/overpass_clouds.vpcf',
}

VPCF = '''<!-- kv3 encoding:text:version{e21c7f3c-8a33-41c5-9977-a76d3a32aa0d} format:vpcf36:version{d15c9157-10e0-47bc-9333-1ac81da07b8d} -->
{
	_class = "CParticleSystemDefinition"
	m_bShouldHitboxesFallbackToRenderBounds = false
	m_nMaxParticles = %(maxp)d
	m_ConstantColor = [ %(r)d, %(g)d, %(b)d, 255 ]
	m_flConstantRadius = %(rad).2f
	m_Renderers =
	[
		{
			_class = "C_OP_RenderSprites"
			m_flMinSize = %(smin_scr).5f
			m_flMaxSize = %(smax_scr).5f
			m_vecTexturesInput =
			[
				{
					m_hTexture = resource:"materials/@TAG@/sparkles.vtex"
				},
			]
		},
	]
	m_Operators =
	[
		{
			_class = "C_OP_BasicMovement"
			m_fDrag = %(drag).3f
		},
		{
			_class = "C_OP_Decay"
		},
		{
			_class = "C_OP_FadeInSimple"
			m_flFadeInTime = 0.5
		},
		{
			_class = "C_OP_FadeOutSimple"
			m_flFadeOutTime = 0.5
		},
		{
			_class = "C_OP_SetFloat"
			m_InputValue =
			{
				m_nType = "PF_TYPE_PARTICLE_SCREENSPACE_CAMERA_DISTANCE"
				m_nMapType = "PF_MAP_TYPE_REMAP"
				m_flInput0 = 0.0
				m_flInput1 = %(dist).1f
				m_flOutput0 = 1.0
				m_flOutput1 = 0.0
				m_nInputMode = "PF_INPUT_MODE_CLAMPED"
			}
			m_nOutputField = 16
		},
	]
	m_ForceGenerators =
	[
		{
			_class = "C_OP_TurbulenceForce"
			m_flNoiseCoordScale0 = 4.0
			m_flNoiseCoordScale1 = 2.0
			m_vecNoiseAmount0 = [ %(turb).1f, %(turb).1f, %(turb).1f ]
			m_vecNoiseAmount1 = [ %(turb2).1f, %(turb2).1f, %(turb2).1f ]
		},
		{
			_class = "C_OP_RandomForce"
			m_MinForce = [ %(f1a).1f, %(f1b).1f, %(f1c).1f ]
			m_MaxForce = [ %(f1d).1f, %(f1e).1f, %(f1f).1f ]
			m_flOpTimeScaleMin = 0.2
			m_flOpTimeScaleMax = 0.75
			m_flOpStartFadeInTime = 0.2
			m_flOpEndFadeInTime = 0.22
			m_flOpStartFadeOutTime = 0.63
			m_flOpEndFadeOutTime = 0.9
			m_flOpFadeOscillatePeriod = 6.0
		},
		{
			_class = "C_OP_RandomForce"
			m_MinForce = [ %(f2a).1f, %(f2b).1f, %(f2c).1f ]
			m_MaxForce = [ %(f2d).1f, %(f2e).1f, %(f2f).1f ]
			m_flOpStartFadeInTime = 0.09
			m_flOpEndFadeInTime = 0.2
			m_flOpStartFadeOutTime = 0.32
			m_flOpEndFadeOutTime = 0.84
			m_flOpFadeOscillatePeriod = 6.0
		},
	]
	m_Initializers =
	[
		{
			_class = "C_INIT_CreateWithinBox"
			m_vecMin = [ %(nx).1f, %(ny).1f, %(nz).1f ]
			m_vecMax = [ %(hx).1f, %(hy).1f, %(hz).1f ]
		},
		{
			_class = "C_INIT_RandomLifeTime"
			m_fLifetimeMin = %(lmin).2f
			m_fLifetimeMax = %(lmax).2f
		},
		{
			_class = "C_INIT_RandomRadius"
			m_flRadiusMin = %(rmin).2f
			m_flRadiusMax = %(rmax).2f
		},
		{
			_class = "C_INIT_RandomAlpha"
			m_nAlphaMin = %(amin)d
			m_nAlphaMax = %(amax)d
		},
		{
			_class = "C_INIT_VelocityRandom"
			m_LocalCoordinateSystemSpeedMin = [ %(vx0).1f, -%(spd).1f, -%(spdz).1f ]
			m_LocalCoordinateSystemSpeedMax = [ %(vx1).1f, %(spd).1f, %(spdz).1f ]
		},
	]
	m_Emitters =
	[
		{
			_class = "C_OP_InstantaneousEmitter"
			m_nParticlesToEmit = %(burst)d
		},
		{
			_class = "C_OP_ContinuousEmitter"
			m_flEmitRate = %(rate).1f
		},
	]
}
'''

v = open(vmf, encoding='latin1').read()
vols = []
for m in re.finditer(r'(?m)^entity$', v):
    s = m.start()
    e = v.find('\n}\n', s)
    b = v[s:e]
    if '"classname" "func_dustmotes"' not in b:
        continue
    kv = dict(re.findall(r'\n\t"([^"]+)" "([^"]*)"', b))
    pts = [tuple(map(float, p)) for p in re.findall(r'\(([-\d.e]+) ([-\d.e]+) ([-\d.e]+)\)', b)]
    lo = [min(p[k] for p in pts) for k in range(3)]
    hi = [max(p[k] for p in pts) for k in range(3)]
    vols.append((lo, hi, kv))

pdir = os.path.join(addon, 'particles', TAG)
os.makedirs(pdir, exist_ok=True)
# sprite texture: Source 1 dust used materials/particle/sparkles.vtf.  Convert it once with
#   vtf2png.py <csgo>/materials/particle/sparkles.vtf <addon>/materials/<PORT_TAG>/sparkles_color.png
mdir = os.path.join(addon, 'materials', TAG)
os.makedirs(mdir, exist_ok=True)
if not os.path.exists(os.path.join(mdir, 'sparkles_color.png')):
    print('WARNING: materials/%s/sparkles_color.png missing (see the comment above)' % TAG)
if not os.path.exists(os.path.join(mdir, 'sparkles.vtex')):
    open(os.path.join(mdir, 'sparkles.vtex'), 'w', newline='\n').write(VTEX % TAG)
effects = []
for i, (lo, hi, kv) in enumerate(vols):
    c = [(lo[k] + hi[k]) / 2 for k in range(3)]
    h = [(hi[k] - lo[k]) / 2 for k in range(3)]
    rate = float(kv.get('SpawnRate', '20'))
    col = [int(x) for x in kv.get('Color', '255 255 255').split()]
    col = [int(round(x + (255 - x) * WHITE)) for x in col]
    smin, smax = float(kv.get('SizeMin', '10')), float(kv.get('SizeMax', '20'))
    alpha = min(int(kv.get('Alpha', '255')), AMAX)
    # Source 1 C_Func_Dust: sparkles sprite of radius SizeMin..SizeMax, alpha-blended, alpha = sin^2(pi*t) over
    # the lifetime (FadeIn/FadeOutSimple times are lifetime fractions: 0.5/0.5 = rise to the middle, then fall),
    # velocity random in +-SpeedMax per axis; AffectedByWind drifts with env_wind (2-4 u/s toward +X here)
    lmin, lmax = float(kv.get('LifetimeMin', '2')), float(kv.get('LifetimeMax', '4'))
    spd = float(kv.get('SpeedMax', '13')) * SPDMUL
    windy = WINDALL or kv.get('AffectedByWind') == '1'
    life = (lmin + lmax) / 2
    dist = DISTOVR or float(kv.get('DistMax', '1024'))
    # Source 1 DUSTFLAGS_SCALEMOTES: size/10000 * view depth = constant angle of Size/10000 rad (1-2 px);
    # alpha *= 1 - depth/DistMax.  Here: screen-size clamp + alpha scaled by distance to the player (CP1).
    F = FORCE
    d = dict(drag=DRAG, turb=1.0 * F, turb2=1.0 * F,
             f1a=-10 * F, f1b=10 * F, f1c=2 * F, f1d=-4 * F, f1e=0.0, f1f=3 * F,
             f2a=9 * F, f2b=-20 * F, f2c=-2 * F, f2d=2 * F, f2e=9 * F, f2f=-4 * F,
             dist=dist, smin_scr=SCR * smin, smax_scr=SCR * smax, maxp=int(rate * lmax * 1.2) + 4, r=col[0], g=col[1], b=col[2], rad=smin * RMUL,              nx=-h[0], ny=-h[1], nz=-h[2], hx=h[0], hy=h[1], hz=h[2], rmin=smin * RMUL, rmax=smax * RMUL,
             amin=alpha, amax=alpha, rate=rate, burst=int(rate * life * 0.8),
             lmin=lmin, lmax=lmax, spd=spd, spdz=spd,
             vx0=-spd + WIND * windy, vx1=spd + WIND * windy)
    name = 'dustmotes_%02d' % i
    open(os.path.join(pdir, name + '.vpcf'), 'w', newline='\n').write((VPCF % d).replace('@TAG@', TAG))
    effects.append(('particles/%s/%s.vpcf' % (TAG, name), c))
print('dust volumes', len(vols))

t = open(env_in, encoding='utf-8').read()
n = 0
for short, full in FULLPATH.items():
    k = t.count('"effect_name" "string" "%s"' % short)
    t = t.replace('"effect_name" "string" "%s"' % short, '"effect_name" "string" "%s"' % full)
    n += k
print('effect names fixed', n)

if 'particles/%s/dustmotes_' % TAG not in t:
    k = t.find('"classname" "string" "info_particle_system"')
    s = t.rfind('"CMapEntity"', 0, k)
    s = t.rfind('\n', 0, s) + 1
    j = t.find('{', s)
    dpt = 0
    while True:
        ch = t[j]
        if ch == '{':
            dpt += 1
        elif ch == '}':
            dpt -= 1
            if dpt == 0:
                break
        j += 1
    e = j + 1
    tmpl = t[s:e]
    nid = max(int(x) for x in re.findall(r'"nodeID" "int" "(\d+)"', t))
    add = []
    for idx, (eff, c) in enumerate(effects):
        nid += 1
        b = re.sub(r'("id" "elementid" )"[^"]*"', lambda m: m.group(1) + '"%s"' % uuid.uuid4(), tmpl)
        b = re.sub(r'("nodeID" "int" )"\d+"', lambda m: m.group(1) + '"%d"' % nid, b, count=1)
        b = re.sub(r'("referenceID" "uint64" )"[^"]*"', lambda m: m.group(1) + '"0x%016x"' % random.getrandbits(64), b, count=1)
        b = re.sub(r'("effect_name" "string" )"[^"]*"', lambda m: m.group(1) + '"%s"' % eff, b)
        b = re.sub(r'("start_active" "string" )"[^"]*"', lambda m: m.group(1) + '"1"', b)
        b = re.sub(r'("targetname" "string" )"[^"]*"', lambda m: m.group(1) + '"%s_dust_%02d"' % (TAG, idx), b)
        # entity origin is the one after entity_properties
        ep = b.find('"entity_properties"')
        b = b[:ep] + re.sub(r'("origin" "vector3" )"[^"]*"', lambda m: m.group(1) + '"%g %g %g"' % tuple(c), b[ep:], count=1)
        b = b[:ep] + re.sub(r'("angles" "qangle" )"[^"]*"', lambda m: m.group(1) + '"0 0 0"', b[ep:], count=1)
        add.append(b)
    t = t[:e] + ',\n' + ',\n'.join(add) + t[e:]
    print('dust emitters added', len(add))
open(env_out, 'w', encoding='utf-8').write(t)
