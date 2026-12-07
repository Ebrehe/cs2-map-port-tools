#!/usr/bin/env bash
# Re-import the VMF with source1import and re-apply every fix to the generated vmaps.
# Safe to run again and again: it always starts from a fresh import.  Do not run it while the map is open in Hammer.
# Usage: bash pipeline/rebuild_vmaps.sh
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
source "$HERE/config.sh"
T="$HERE/../tools"
BIN="$CS2_DIR/game/bin/win64"
CA="$CS2_DIR/content/csgo_addons/$ADDON"
P="$CA/maps/prefabs/$MAP"
TX="$WORK/vmap_txt"
mkdir -p "$TX"
dmx() { "$BIN/dmxconvert.exe" -i "$1" -o "$2" -oe "$3" | tail -1; }

echo "== import"
( cd "$BIN" && ./source1import.exe -retail -nop4 -nop4sync -src1gameinfodir "$S1_GAME" -src1contentdir "$S1_CONTENT" \
    -s2addon "$ADDON" -game csgo "maps\\$MAP.vmf" > "$WORK/reimport_last.log" 2>&1 )
tail -2 "$WORK/reimport_last.log"
dmx "$P/${MAP}_environment_prefab.vmap" "$TX/env.txt" keyvalues2
dmx "$P/${MAP}_lighting_prefab.vmap" "$TX/lighting.txt" keyvalues2

cd "$TX"
step() { echo "-- $1"; }   # each fix reads env_final.txt and replaces it

step "lights: CS:GO brightness/falloff -> CS2"
$PY -I "$T/lightapply.py" "$VMF" $LIGHT_K $LIGHT_CAP env.txt env_final.txt $LIGHT_LUMS | head -1
step "small props baked into the world"
$PY -I "$T/propfix.py" env_final.txt env_t.txt "$PROPFIX_BAKE" ${PROPFIX_PROBE:+"$PROPFIX_PROBE"} && mv env_t.txt env_final.txt
step "glows"
$PY -I "$T/glowfix.py" env_final.txt env_t.txt && mv env_t.txt env_final.txt
for L in "${FILL_LIGHTS[@]}"; do
  step "fill light $L"
  $PY -I "$T/addlight.py" env_final.txt env_t.txt "$L" && mv env_t.txt env_final.txt
done
step "func_dustmotes -> particles"
$PY -I "$T/dustmotes.py" "$VMF" env_final.txt env_t.txt "$CA" "${DUST_ARGS[@]}" && mv env_t.txt env_final.txt
step "prop_dynamic idle animations"
$PY -I "$T/propanim.py" env_final.txt env_t.txt && mv env_t.txt env_final.txt
step "disableshadows 1 stays 'no shadows'"
$PY -I "$T/shadowfix.py" env_final.txt env_t.txt && mv env_t.txt env_final.txt
step "nodraw faces block light like in VRAD"
$PY -I "$T/nodrawblock.py" env_final.txt env_t.txt && mv env_t.txt env_final.txt
step "lamp fixtures don't shadow their own light"
$PY -I "$T/lampshadow.py" "$VMF" env_final.txt env_t.txt $LAMP_RADIUS | tail -1 && mv env_t.txt env_final.txt
if [ -f "$CA/maps/${MAP}_skybox.vmap" ]; then
  step "drop the inlined 3D skybox copy"
  $PY -I "$T/skystrip.py" env_final.txt env_t.txt && mv env_t.txt env_final.txt
fi
step "static overlays project only onto their own faces"
$PY -I "$T/overlayfar.py" "$VMF" env_final.txt env_t.txt && mv env_t.txt env_final.txt

step "exposure / sky / bounce"
sed -e "s/\"minexposure\" \"string\" \"[^\"]*\"/\"minexposure\" \"string\" \"$MIN_EXPOSURE\"/" \
    -e "s/\"maxexposure\" \"string\" \"[^\"]*\"/\"maxexposure\" \"string\" \"$MAX_EXPOSURE\"/" lighting.txt > lighting_final.txt
$PY -I -c "import re,sys;p='lighting_final.txt';t=open(p,encoding='utf-8').read()
t=re.sub(r'(\"skyintensity\" \"string\" \")([^\"]*)\"',lambda m:m.group(1)+'%.6f\"'%(float(m.group(2))*float(sys.argv[1])),t)
t=re.sub(r'(\"(?:bouncescale|skybouncescale)\" \"string\" \")([^\"]*)\"',lambda m:m.group(1)+'%.6f\"'%(float(m.group(2))*float(sys.argv[2])),t)
open(p,'w',encoding='utf-8').write(t)" $SKY_SCALE $BOUNCE_SCALE

SK="$CA/maps/${MAP}_skybox.vmap"
if [ -f "$SK" ]; then
  step "3D skybox: skybox_reference + skybox map setup"
  $PY -I "$T/skyref.py" ref lighting_final.txt lighting_t.txt "maps/${MAP}_skybox.vmap" && mv lighting_t.txt lighting_final.txt
  dmx "$SK" "$TX/skybox.txt" keyvalues2
  $PY -I "$T/skyref.py" sky skybox.txt skybox_final.txt lighting_final.txt
  dmx "$TX/skybox_final.txt" "$SK" binary
fi
dmx "$TX/env_final.txt" "$P/${MAP}_environment_prefab.vmap" binary
dmx "$TX/lighting_final.txt" "$P/${MAP}_lighting_prefab.vmap" binary

step "whole-map fallback light probe volume"
CP="$P/${MAP}_cubemaps_prefab.vmap"
dmx "$CP" "$TX/cubemaps.txt" keyvalues2
$PY -I "$T/probefix.py" cubemaps.txt cubemaps_final.txt $PROBE_VOXEL "$PROBE_MIN" "$PROBE_MAX"
dmx "$TX/cubemaps_final.txt" "$CP" binary

if [ -d "$MATFIX" ]; then
  step "re-apply fixed materials"
  cp -r "$MATFIX/." "$CA/materials/"
fi
for TR in "${TREES[@]}"; do
  set -- $TR
  step "tree sway vertex colors $1"
  $PY -I "$T/treepaint.py" "$CA/$1" $2 $3 $4 $5
done
step "folder-less asset paths"
$PY -I "$T/pathfix.py" "$P/${MAP}_gameplay.vmap" "$CA"
echo "== done: compile with pipeline/compile.sh"
