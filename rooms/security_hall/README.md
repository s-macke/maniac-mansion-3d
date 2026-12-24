# Security corridor — furnished room v1

Original background: 013. Patterned wallpaper, the original framed portraits, candlesticks, a pink rug and a solid reclining aqua statue furnish the corridor. The staircase has broad white treads and risers, brown wooden nosings, vertical timber balusters beneath the sloping handrail and fine red joints on its wooden side. The newel aligns with the handrail. The white/wood step finish continues through the portal into the upper stair section; floor profiles and destinations remain unchanged.

The hall owns the reinforced landing door. The corridor’s 18 cm front wall starts at the threshold. Its wallpaper and walking limits follow the inside wall face. The corridor owns the medical and arcade doors. The staircase rises 1.68 m through the open `higher_floor` portal, then continues another 1.68 m on the actual steps behind the balustrade in the [windowed stair hall](../windowed_hall/README.md). The former door and frame are removed. The portal rotates the view and movement by 90 degrees.

The inferred footprint is 13.2 × 5.55 m, with a 3.12 m ceiling. These dimensions and unseen walls are provisional. Placement and connections live in `house/layout.json`; [the first-floor guide](../../docs/first_floor.md) explains the complete addition.

`room.json` owns dimensions, ports, palette, furniture collision footprints, bake settings and current paths. `interior.py` supplies the furnishing callback. `build.py` calls `scripts/blender_shared/layout_shell.py`, which builds walls around the declared openings and places shared door frames/leaves. The browser assembles the independent room units. Interactive doors start closed; Blender's exported hinge rest pose is open.

```bash
python3 scripts/build.py room security_hall
python3 scripts/build.py check
./walkthrough.sh build
```

Current scenes are `generated/blender/security_hall/security_hall_source_v1.blend` and `generated/blender/security_hall/security_hall_v1.blend`; browser output is `generated/models/rooms/security_hall_v1.glb` with optimized/gzip companions. Start locally at http://127.0.0.1:5174/?room=security_hall.

Validation and current download sizes are recorded in [the first-floor guide](../../docs/first_floor.md#validation-and-downloads).

## Source and generated files

This folder contains source builders, authored `room.json` and documentation. Original artwork is in `source/`. Generated scenes live in `generated/blender/security_hall/`; GLBs in `generated/models/rooms/`; previews in `generated/previews/rooms/security_hall/`; derived door metadata and shading reports in `generated/reports/rooms/security_hall/`. Builders never write derived data back into `room.json`.

Furniture leaves the entry, circulation routes and any stair approaches clear. The original EGA palette and existing soft vertex-baked shading require no runtime GI. Rebuild with the existing room command; all Blender scenes, model files and previews remain generated outputs.

The furnished export is 1,753,724 bytes optimized and 407,877 bytes with gzip. The shared door kit is cached separately.

Validation: the floor-wide 16 focused navigation/model/portal checks and five desktop Chrome furnishing checks pass, alongside the catalog check, static build and typecheck. Browser screenshots and Blender previews were inspected; physical-mobile performance was not measured.


### Artwork detail review

Added the missing wall-mounted keypad beside the medical doorway, with a dark display and three columns of buttons. Room connections and navigation footprints are unchanged.

## Detailed source review — 2026-09-25

Corrected the floor to the original light blue and increased the wallpaper pattern density. Candlesticks now have white wax, flames, drip trays and stepped feet, with subtle static light. Rebuilt the reclining sculpture with rounded limbs, bent legs, face details, a pale plinth rim and the original plaque lettering. Added the red stair newel and aqua finial outside the tread width. Doorways and navigable stairs are retained.

The sculpture and plinth are larger to better match their height relative to the candlesticks in the source; their collision footprint is updated, with the front aisle retained. Wallpaper is painted flush to the wall in two batched meshes.

The inferred opposite wall continues this room’s architectural finish. See the
[complete wall-finish audit](../../docs/opposite_walls.md) for the specific treatment
and the distinction between repeating decoration and unique source details.

The upper red/brown wooden rail continues across both medical-room and arcade door headers. Only the lower rails retain doorway gaps.

The far-left picture and right silhouette portrait use tight source crops
`(61,33)-(87,55)` and `(400,40)-(428,66)`. Their solid frame proportions follow
those bounds, removing the former wallpaper strips on the right/bottom edges.
