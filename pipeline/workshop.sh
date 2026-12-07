#!/usr/bin/env bash
# Pack the compiled addon the way the CS2 Workshop Manager does and update an existing Workshop item.
# Usage: bash pipeline/workshop.sh "change note"      (needs WORKSHOP_ID in config.sh, Steam running and logged in)
#        bash pipeline/workshop.sh --pack-only        (just build $WORK/ws_upload)
# Visibility, title, description and preview stay as they are on the Workshop page.
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
source "$HERE/config.sh"
T="$HERE/../tools"
GA="$CS2_DIR/game/csgo_addons/$ADDON"
ST="$WORK/ws_stage"; UP="$WORK/ws_upload"
[ -n "$WORKSHOP_ID" ] || { echo "set WORKSHOP_ID in config.sh (publish once with the Workshop Manager)"; exit 1; }
rm -rf "$ST" "$UP"; mkdir -p "$ST/maps" "$UP"
cp "$GA/addoninfo.txt" "$ST/" 2>/dev/null || true
for d in lighting materials models panorama particles resource sounds soundevents scripts; do
  [ -d "$GA/$d" ] && cp -r "$GA/$d" "$ST/"
done
cp "$GA/maps/$MAP.vpk" "$ST/maps/"
[ -f "$GA/maps/$MAP.nav" ] && cp "$GA/maps/$MAP.nav" "$ST/maps/"
[ -f "$GA/maps/${MAP}_skybox.vpk" ] && cp "$GA/maps/${MAP}_skybox.vpk" "$ST/maps/"
echo "staged $(find "$ST" -type f | wc -l) files, $(du -sh "$ST" | cut -f1)"
"$S2V_CLI" -i "$ST" --vpk_create "$UP/${WORKSHOP_ID}_dir.vpk" --vpk_create_chunk_size 100 | tail -1
now=$(date +%s)
printf '"publish_data"\n{\n\t"title"\t\t"%s"\n\t"source_folder"\t\t"%s"\n\t"publish_time"\t\t"%s"\n\t"publish_time_readable"\t\t"%s"\n}\n' \
  "$WORKSHOP_TITLE" "$ADDON" "$now" "$(date '+%m/%d/%Y %I:%M:%S %p')" > "$UP/publish_data.txt"
ls -la "$UP"
[ "$1" = --pack-only ] && exit 0
$PY -I "$T/ws_update.py" "$WORKSHOP_ID" "$UP" "${1:-update}"
