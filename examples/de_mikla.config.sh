# The settings used for the CS2 port of de_mikla (a CS:GO Workshop map), as a worked example.
# Paths are placeholders; the numbers are the ones that matched the CS:GO look best.
export CS2_DIR="C:/Program Files (x86)/Steam/steamapps/common/Counter-Strike Global Offensive"
export S2V_CLI="C:/tools/Source2Viewer-CLI.exe"
PY=python

MAP=de_mikla
ADDON=de_mikla
export PORT_TAG=mikla
WORK="D:/port/de_mikla"
S1_GAME="$WORK/s1/csgo"
S1_CONTENT="$WORK/content/csgo"
VMF="$S1_CONTENT/maps/$MAP.vmf"
MATFIX="$WORK/matfix/materials"

LIGHT_K=1.5
LIGHT_CAP=6
LIGHT_LUMS=1.0
export SPOT_MUL=0.75

MIN_EXPOSURE=0.45
MAX_EXPOSURE=0.7
SKY_SCALE=0.5
BOUNCE_SCALE=0.5

PROPFIX_BAKE='models/istanbul/walls/walltrim'
PROPFIX_PROBE='curbs01/|oldcurb|/trims/|walls/walltrim|roadtrim|bazaar_trim|/nature/|grasstuft|/decay/|props_junk/garbage_|/wires/wires|drainpipe|props_foliage/'

FILL_LIGHTS=("1776 -1580 240|200 215 235|600|320")     # a stairwell CS2's GI left too dark
DUST_ARGS=(0.18 255 0 3 0.0001 1.5 1 1 0.05)
export GLOW_BOOST="4512 -64 256;4512 192 256;4512 448 256"   # skylight "stars" sunk into the ceiling
TREES=("models/props_foliage/urban_tree_giant01_refs/mesh/urban_tree_giant01_bg_body_lod0.dmx 300 0.5 200 0")
PROBE_MIN="-1650 -2330 -300"
PROBE_MAX="5600 3250 1050"
PROBE_VOXEL=48.0
LAMP_RADIUS=20

THREADS=16
WORKSHOP_ID=
WORKSHOP_TITLE="de_mikla"

# Before the first import the VMF's 3D skybox room was split into its own instance:
#   python tools/skysplit.py de_mikla.vmf de_mikla_split.vmf de_mikla_skybox.vmf "6000 6000 -1e9" "1e9 1e9 -900"
# Materials (once, output kept in matfix/materials and re-applied by rebuild_vmaps.sh):
#   python tools/roughremap.py "$CS2_DIR/content/csgo_addons/de_mikla/materials" "$MATFIX" 0.6 0.3 apply
#   python tools/phongrough.py ... ; python tools/foliagesway.py ...
