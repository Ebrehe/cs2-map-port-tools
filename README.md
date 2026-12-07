# cs2-map-port-tools

Scripts for porting a **CS:GO (Source 1) map to CS2** so it still *looks like CS:GO*.

Valve's importer (`source1import` / `import_map_community.py`) gets a map into Hammer, but the result looks different:
lights are too bright or flat, props throw shadows they never had, whole buildings lose their shadow, materials turn
into mirrors, glows spin and pop, dust and swaying trees are gone, and the Workshop build can be missing files that
worked in tools mode. Each script here fixes one of those things on the imported files. `pipeline/` runs them in order,
so you can re-import as often as you like.

They were written while porting **de_mikla** and checked against CS:GO screenshots. Most of them apply to any map.
The few map-specific numbers are kept in [`examples/de_mikla.config.sh`](examples/de_mikla.config.sh).

> **Port only maps you have the right to.** A Workshop map belongs to its author: ask before you publish a port.
> This repo contains no map or game assets. Every script works on files from your own game install.

## Requirements

- Windows, CS2 with the **Counter-Strike 2 Workshop Tools** (the `content/` and `game/bin/win64` tools).
- **Python 3.9+**. Most scripts use only the standard library. `roughremap.py` and `phongrough.py` need Pillow,
  and `nearfix.py` needs numpy.
- **Git Bash** (or another bash) for the `pipeline/*.sh` scripts.
- [**Source2Viewer-CLI**](https://github.com/ValveResourceFormat/ValveResourceFormat/releases), used for VPK packing,
  decompiling and reference checks.
- The CS:GO map's source files: the decompiled VMF and the Source 1 assets it uses.

Tools find CS2 by themselves through Steam's library list. If that fails, set `CS2_DIR`. Set `S2V_CLI` if
Source2Viewer-CLI is not on PATH. `PORT_TAG` names generated files (`particles/<tag>/...`).

## Work folder layout

```
WORK/
  s1/csgo/              Source 1 game files the map needs (gameinfo.txt + models/materials, pakfile extracted)
  content/csgo/maps/    MAP.vmf (decompiled), plus Source 1 content
  matfix/materials/     your fixed/generated .vmat/.tga; copied over the addon after every import
  vmap_txt/             keyvalues2 text of the prefabs (written by the pipeline)
```

## Pipeline

```bash
cp pipeline/config.example.sh pipeline/config.sh      # edit paths + map name
python tools/make_noprompt_import.py                   # once: unattended copy of Valve's import script
# first full import (models, materials, sounds...) with Valve's script:
cd "$CS2_DIR/game/csgo/import_scripts"
python import_map_noprompt.py "$WORK/s1/csgo" "$WORK/content/csgo" "$CS2_DIR/game/csgo" de_mymap de_mymap.vmf

bash pipeline/rebuild_vmaps.sh        # re-import the VMF only + apply all fixes  (close the map in Hammer first)
bash pipeline/compile.sh quick        # ~5 min, noisy lighting: for checking
bash pipeline/compile.sh full         # q2 lighting + cubemaps: for release
python tools/refcheck.py "$CS2_DIR/game/csgo_addons/de_mymap" base_csgo.txt base_core.txt   # missing files?
bash pipeline/workshop.sh "change note"   # pack + update the Workshop item (after the first manual publish)
```

### Before the first import (VMF fixes)

| Script | Problem → fix |
|---|---|
| `fix_disp.py` | Displacements without `offsets`/`offset_normals` make the importer fail → fills them in. |
| `skysplit.py` | The 3D skybox room has to be its own `func_instance` named `*skybox*` before the importer builds a skybox map from it → moves the brushes and entities inside a box into `MAP_skybox.vmf`. |
| `overlay_audit.py` | CS:GO clipped overlays to their faces, the importer writes the whole quad (smears) → reports them and optionally trims them. |

### After every import (`rebuild_vmaps.sh`, on the prefab text)

| Script | Problem → fix |
|---|---|
| `lightapply.py` + `lightfix.py` | Imported lights have the wrong brightness. VRAD's `_fifty_percent_distance` falloff differs from CS2's 1/d² → each CS2 light gets its own CS:GO source light's intensity and range, with a global K and a cap. |
| `propfix.py` | Small detail props (curbs, trims, wires, foliage) get blotchy lightmaps → light them with probes or merge them into the world. |
| `glowfix.py` | `env_particle_glow` sprites come out huge, spin with the view angle (glow01's roll) and pop at screen edges. Floor glints become bright blobs → shrinks them, switches to `glow_static.vpcf` (see `make_glow_static.py`) and disables glints on the floor. |
| `addlight.py` | Adds a fill light where CS2's GI leaves a spot darker than CS:GO did. |
| `dustmotes.py` | CS2 has no `func_dustmotes` and the importer drops them → writes a matching particle system for each volume. It also fixes short Source 1 particle names. |
| `propanim.py` | `prop_dynamic` flags and cloth stand still (CS2 plays IdleAnim, not DefaultAnim) → moves the sequence across. |
| `shadowfix.py` | CS:GO `disableshadows 1` (no shadow at all) is imported as `2` (realtime only), so props cast sun shadows CS:GO never had → sets it back to `1`. |
| `nodrawblock.py` | VRAD let nodraw faces block the sun but CS2 drops them, so buildings lose their shadows → turns nodraw into `toolssolidblocklight`. Thin meshes (smaller than 7 units) are skipped because they would black out their own lightmap. |
| `lampshadow.py` | A light placed inside a lamp model now gets shadowed by that model → props within R of a light stop casting shadows. |
| `skystrip.py`, `skyref.py`, `skycam.py` | 3D skybox setup as in Valve's own post-import fixup: drops the inlined copy, adds `skybox_reference` and makes the skybox map a skybox. |
| `overlayfar.py` | Static overlays project 128 units deep and land on walls behind them → limits each to its own faces. |
| `probefix.py` | Props outside the imported light probe volumes turn black → adds a whole-map fallback probe volume. |
| `pathfix.py` | Asset paths without their folder work in tools mode but are left out of the Workshop package, so the published map crashes with "error material" → fixes the paths. |
| `treepaint.py` | Imported trees don't sway (`csgo_foliage` reads vertex colours and the import has none) → paints sway and flutter from CS:GO's `$treeSway` settings. |

Optional ones, which did not help on de_mikla but may on other maps: `nearfix.py` (near-field light falloff
correction) and `lightprops.py` (lamp shades and window bars shadowing the light inside them).

### Materials (once, keep the output in `matfix/materials`)

| Script | Problem → fix |
|---|---|
| `roughremap.py` | `$envmap`/`$phong` materials become glossy, with sharp reflections and sun highlights → `r' = 0.6 + 0.4·r` (glass 0.3). The texture's pattern is kept. |
| `phongrough.py`, `roughfix.py` | World materials with phong, or without envmap, get mirror-like roughness → replaced with a constant. |
| `foliagesway.py` | `$treeSway` materials become static → `csgo_foliage` with vertex animation. |
| `make_glow_static.py` | Builds the non-rolling glow particle from your own `glow01.vpcf`, with wider culling bounds. |
| `radaralpha.py` | A CS:GO radar's dark background shows up as a square in CS2 → makes it transparent. |

### Build and publish

| Script | What it does |
|---|---|
| `pipeline/compile.sh` | resourcecompiler for the map and its skybox map. Quick (VRAD quality 0) or full (quality 2, 4096 lightmaps), then `cs2.exe -tools -buildcubemaps`, which bakes the cubemaps and exits. |
| `refcheck.py` | Follows every reference in the compiled map. Anything that is neither in the addon nor in the base game is listed, because it would be missing for Workshop players. |
| `pipeline/workshop.sh` + `ws_update.py` | Packs the addon the way the Workshop Manager does (`<id>_dir.vpk` in 100 MB chunks, plus `publish_data.txt`) and updates the item through Steamworks (`ISteamUGC`). No GUI needed. Title, description and visibility are left alone. |

### Inspection helpers

`bspinfo.py`, `texdiff.py`, `texdelta.py`, `texcompare.py` (compare two BSP versions), `vpk_tool.py` (list/extract
Source 1 VPKs), `vtf2png.py` / `vtflib.py` / `dds2png.py` (textures to PNG), `sky_equirect.py` (Source 1 sky faces to
an equirect sky for CS2).

## Things learned the hard way

- CS2 `prop_static` `disableshadows`: 0 = on, 1 = none, 2 = realtime only, 3 = baked only.
- `toolssolidblocklight` on a thin plank mesh blacks out that mesh's own lightmap, which shows as black floor strips.
- A particle's culling box comes from `m_BoundingBoxMin/Max` (default ±10). Big glows vanish when that box leaves the
  screen.
- Editing a `.vpcf` while CS2 tools are running hot-reloads it and kills the existing instances. Reload the map.
- Quick compiles (`-lightmapVRadQuality 0`) are noisy. Don't tune small dark speckles on them.
- `-buildcubemaps` writes into `maps/MAP.vpk`, so run it after every compile, before packing.
- Workshop items that are hidden return result 9 from the public `GetPublishedFileDetails`. That is expected.

## License

MIT. See [LICENSE](LICENSE). Valve, Counter-Strike, CS:GO and CS2 are trademarks of Valve Corporation. This project is
not affiliated with Valve.
