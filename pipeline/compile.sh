#!/usr/bin/env bash
# Compile the map (and its 3D skybox map if there is one) with baked lighting, then bake cubemaps.
# Usage: bash pipeline/compile.sh [quick|full] [nocubemaps]
#   quick: -lightmapVRadQuality 0, a few minutes, noisy lighting - for checking changes
#   full : -lightmapVRadQuality 2 at 4096 lightmaps, ~40 min for a mid-size map - for release
# CS2 must not be running with the same addon.
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
source "$HERE/config.sh"
MODE=${1:-quick}
BIN="$CS2_DIR/game/bin/win64"
CA="$CS2_DIR/content/csgo_addons/$ADDON"
LOG="$WORK/logs"; mkdir -p "$LOG"
if [ "$MODE" = full ]; then Q=2; RES=4096; SRES=1024; else Q=0; RES=4096; SRES=1024; fi
cd "$BIN"
RC="./resourcecompiler.exe -threads $THREADS -fshallow -dxlevel 110 -unbufferedio -noassert -nop4"
if [ -f "$CA/maps/${MAP}_skybox.vmap" ]; then
  echo "== skybox ($MODE)"
  $RC -i "$CA/maps/${MAP}_skybox.vmap" -world -bakelighting -lightmapMaxResolution $SRES -lightmapDoWeld \
      -lightmapVRadQuality $Q -lightmapLocalCompile -lightmapCompressionDisabled 0 > "$LOG/compile_skybox.log" 2>&1
  tail -2 "$LOG/compile_skybox.log" | head -1
fi
echo "== map ($MODE)"
start=$(date +%s)
$RC -i "$CA/maps/$MAP.vmap" -world -phys -nav -bakelighting -lightmapMaxResolution $RES -lightmapDoWeld \
    -lightmapVRadQuality $Q -lightmapLocalCompile -lightmapCompressionDisabled 0 > "$LOG/compile_$MODE.log" 2>&1
tail -2 "$LOG/compile_$MODE.log" | head -1
echo "compile took $(( ($(date +%s) - start) / 60 )) min"
if [ "$2" != nocubemaps ]; then
  echo "== cubemaps (CS2 opens, bakes and exits)"
  ./cs2.exe -tools -addon "$ADDON" -insecure -novid -condebug -buildcubemaps +map_workshop "$ADDON" "$MAP" > /dev/null 2>&1 || true
  ls -la "$CS2_DIR/game/csgo_addons/$ADDON/maps/$MAP.vpk"
fi
