# Copy to config.sh (next to this file) and edit.  Every pipeline script sources it.
# Paths use forward slashes; run the scripts from Git Bash (or another bash) on Windows.

# --- tools ---------------------------------------------------------------------------------------------
export CS2_DIR="C:/Program Files (x86)/Steam/steamapps/common/Counter-Strike Global Offensive"
export S2V_CLI="C:/tools/Source2Viewer-CLI.exe"          # https://github.com/ValveResourceFormat/ValveResourceFormat
PY=python                                                 # Python 3.9+; Pillow for roughremap/phongrough, numpy for nearfix

# --- the map ---------------------------------------------------------------------------------------------
MAP=de_mymap                  # VMF name without .vmf
ADDON=$MAP                    # CS2 addon name (csgo_addons/<ADDON>)
export PORT_TAG=mymap         # short tag for generated files (particles/<tag>/...) and entity names
WORK="D:/port/$MAP"           # your work folder (see README: s1/, content/, matfix/, vmap_txt/)
S1_GAME="$WORK/s1/csgo"       # Source 1 game files the map needs (extracted BSP pakfile + CS:GO vpks), with gameinfo.txt
S1_CONTENT="$WORK/content/csgo"   # Source 1 "content" root; the VMF lives in maps/
VMF="$S1_CONTENT/maps/$MAP.vmf"
MATFIX="$WORK/matfix/materials"   # hand-fixed / generated materials, copied over the addon after every import

# --- lights (lightapply.py) ------------------------------------------------------------------------------
LIGHT_K=3              # global multiplier on the converted CS:GO brightness
LIGHT_CAP=6            # max brightness of one light (spots: 1.5x)
LIGHT_LUMS=1.0         # lumens scale
export SPOT_MUL=0.75   # light_spot multiplier

# --- exposure / ambient (lighting prefab) ----------------------------------------------------------------
MIN_EXPOSURE=0.8
MAX_EXPOSURE=1.6
SKY_SCALE=1.0          # x skyintensity: CS2 fills shade with far more sky light than VRAD did
BOUNCE_SCALE=1.0       # x bouncescale / skybouncescale

# --- static props (propfix.py) ---------------------------------------------------------------------------
# small detail props get blotchy lightmaps in CS2: light them with probes (bakelighting 0) and merge into the world
PROPFIX_PROBE='curbs|/trims/|/nature/|grasstuft|/decay/|props_junk/garbage_|/wires/|drainpipe|props_foliage/'
PROPFIX_BAKE='(?!)'    # regex: props merged into the world but kept lightmapped ('(?!)' = none)

# --- optional fixes (leave empty to skip) ----------------------------------------------------------------
FILL_LIGHTS=()         # ("x y z|r g b|lumens|range" ...) extra light_omni2 where CS2 GI leaves a spot too dark
DUST_ARGS=(0.18 255 0 3 0.0001 1.5 1 1 0.05)   # dustmotes.py tuning, see its docstring
export GLOW_BOOST=""   # "x y z;x y z" lensflare glows to enlarge and lower (glowfix.py)
TREES=()               # ("models/.../mesh/tree_lod0.dmx HEIGHT START_HEIGHT RADIUS START_RADIUS" ...)  treepaint.py
PROBE_MIN="-4096 -4096 -512"   # whole-map fallback light probe volume (probefix.py): playable area bounds
PROBE_MAX="4096 4096 1024"
PROBE_VOXEL=48.0
LAMP_RADIUS=20         # lampshadow.py: props within this of a light stop casting shadows

# --- compile ---------------------------------------------------------------------------------------------
THREADS=16

# --- Workshop --------------------------------------------------------------------------------------------
WORKSHOP_ID=           # published file id (publish once with the CS2 Workshop Manager to get one)
WORKSHOP_TITLE="$MAP"
