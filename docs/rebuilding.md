# Source files and reproducible outputs

```text
source/                    Original game backgrounds and connection_suggestion.png
rooms/<room>/              build.py, authored room.json, README.md
shared/doors/, ladders/    Shared asset builders and documentation
house/layout.json          Placement and connections
scripts/build.py           Common local/Docker build command
scripts/blender_shared/    Blender construction and baking helpers
web/                       Website source, tests and npm lockfile
generated/
  blender/                 Generated source and baked .blend scenes
  models/                  GLBs, optimized copies and gzip files
  previews/                Room, shared-asset and assembly renders
  reports/rooms/<room>/     manifest.json, shading and layout reports
  reference/               Inventory, exact palette and contact sheets
```

Git also retains the small, selected README presentation assets in `docs/media/` (the promotional MP4 and its poster). Working video captures and intermediate previews remain under `generated/video/`. These documentation assets are not needed to build the walkthrough.

Git tracks the authored inputs and ignores `generated/`, web build products, dependencies and caches. Files named `_source_*.blend` are generated editable scenes, not the authoritative recipe. Durable geometry changes belong in the builders. Hand-authored assets that cannot be regenerated must be kept outside `generated/` and included in both Git and the Docker context.

Blender recalculates the [adaptive lighting mesh](architecture.md#baked-lighting) each time you bake a room. Changing a lamp or a shadow caster can change which vertices the baker retains. The baked `.blend` and the exported GLB store the resulting triangles and colors under `generated/`. The browser loads this fixed mesh. Rebuild the affected room after a lighting change, or all rooms after changing the shared baker.

`room.json` stores authored dimensions, palette choices, navigation, ports, bake settings and output paths. The builder writes derived door pivots, mesh placements and collision bounds to `generated/reports/rooms/<room>/manifest.json`. The catalog merges this metadata with authored inputs for baking and browser synchronization. A missing manifest stops the build. Regenerate affected rooms after changing their builders, ladder dimensions or solid props. The catalog checks the hall’s generated stair edges, ladder transforms and bounds against the current authored inputs.

## Docker / Compose

No host Blender or npm is required. See [Docker instructions](docker.md).

```bash
./docker-build.sh all
./docker-build.sh room kitchen --site
```

## Local equivalent

Install Blender 4.2.3, Python 3 with Pillow, and Node.js >=22.13.0 with npm. Install DejaVu Sans to match the Docker contact-sheet labels. If the font is absent, the inventory renderer uses Pillow’s default font. This only affects labels on the generated reference sheets.

```bash
export BLENDER_BIN="$PWD/blender-4.2.3-linux-x64/blender"
python3 scripts/build.py list
python3 scripts/build.py all
./walkthrough.sh
```

`all` creates the shared door and ladder kits, all room scenes/GLBs, inventories and assembly previews, then runs `npm ci`, compilation and typechecking. It stops immediately on failure. Use `all --assets-only` to omit npm, `room kitchen` for one room, `room kitchen --site` to also update the browser build, or `site` to compile existing models. `check`, `sync`, `doors` and `export exports/local` are also available through the same command. `scripts/rooms.py` is the lower-level catalog/sync helper; it contains no second full-build recipe.

`npm run build` calls `scripts/build.py sync` before compilation. Browser models, reference artwork under `web/public/originals/`, and TypeScript adapters are generated copies under `web/`; they remain ignored. Synchronization copies the catalogued originals from `source/` for the in-view comparison, and Vite includes them in the static site. A clean checkout must generate Blender outputs before npm compilation. Baking can take several minutes per detailed room.

Repeated syncs reuse each verified compact GLB and gzip sidecar when the source and optimizer digests match. The [architecture guide](architecture.md#download-optimization) describes the checks.

## Local verification

The first two checks run without Blender. The last two use a complete set of generated assets. The Blender check tests [adaptive lighting](architecture.md#baked-lighting) on flat, concave and twisted surfaces. It checks vertex budgets, smooth gradients and highlights between grid points. It also reads room scenes and shared kits, checks for unused vertices and empty faces, verifies the dungeon and ladder shaft cutaways and tests the full swing of every moving panel against fixed room geometry at quarter-degree intervals. This covers the linings, decorative casings, wall trim, furniture and the porch grating. It also checks the hall plants against the stairs.

```bash
python3 -B -m unittest discover -s scripts/tests
node --test web/scripts/audit-surfaces.test.mjs
python3 scripts/build.py check
"$BLENDER_BIN" -b --python-exit-code 1 --python scripts/tests/check_scenes.py
```

See the [web checks](../web/README.md#validation) for TypeScript, Playwright and local browser verification.

The full asset build also verifies the [doorway cameras](architecture.md#doorway-previews) while rendering them. After rebuilding the rooms on both sides, you can rerun individual views locally. For example, these commands check the dining room’s two aisles and the first-floor doors.

```bash
"$BLENDER_BIN" -b --python-exit-code 1 --python scripts/preview_dining.py
"$BLENDER_BIN" -b --python-exit-code 1 --python scripts/preview_pantry.py
"$BLENDER_BIN" -b --python-exit-code 1 --python scripts/preview_first_floor.py
```
