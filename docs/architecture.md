# Room packages and house assembly

The house is assembled from independently editable architectural units. Room backgrounds 010 and 011 are one unit because they share the open stair hall. Future enclosed rooms have their own packages. Nothing is published; the local walkthrough remains the review surface.

## Where changes belong

| Change | Edit |
|---|---|
| Room shape, furnishings, source-pixel details | `rooms/<unit>/build.py`; generated `.blend` edits are not source changes |
| Asset version, bounds, spawn, ports, lighting settings | `rooms/<unit>/room.json` |
| Position, rotation, elevation, or connection between units | `house/layout.json` |
| Room floor, stairs and authored furniture footprints | `rooms/<unit>/room.json` and `web/lib/rooms/<unit>.ts` |
| Bounds of projecting details, rails and shared ladders | Room builders, `scripts/blender_shared/collision.py` and `scripts/blender_shared/ladder_assets.py` |
| Rectangular shell setup, floors, ceilings, side door openings and reference markers | `scripts/blender_shared/shell.py` |
| Optional shell furnishing callback; room-specific solid interiors | `scripts/blender_shared/layout_shell.py`, `rooms/<room>/build.py` and optional `interior.py` |
| Raised panels, curved trim and original-art pixel-color runs | `scripts/blender_shared/furnishings.py` |
| Boxes, beams and material assignment | `scripts/blender_shared/geometry.py` |
| Hall wall openings, panels and wallpaper | `rooms/connected_hall/walls.py` |
| Door placement, swing and frame depth | `scripts/blender_shared/door_assets.py` and `door_lining.py` |
| Shared soft cel-light bake and export | `scripts/blender_shared/bake.py`, `scripts/blender_shared/polygon_lighting.py`, `scripts/finalize_baked_glb.py` |
| Room spaces, portal transforms, movement and asset loading | `web/lib/house/` |
| Mouse, keyboard, touch controls and interface | `web/components/walkthrough.tsx` |

The [hall builder](../rooms/connected_hall/build.py) starts by generating the entrance geometry in memory with `rooms/connected_hall/entrance.py`. The hall package’s `geometry` defines the staircase dimensions and planter centres. The builder records the exact edges of all 21 treads in the generated `stairEdges` array. The browser uses those edges for walking and derives the stair centreline from their midpoints. Rail clearance uses the height along the stair segment, so an edge that also lies above the ground floor keeps the correct elevation.

Most rectangular rooms delegate their navigation to `web/lib/rooms/shell-navigation.ts`. For a mesh that projects into a walkable path, set `obj['walk_obstacle'] = True` in the builder. Call `collect_obstacles(config)` after placement and wall mirroring, before `save_generated(config)`. The shared layout builder already does this. A leaning mesh can specify `walk_top` in room metres to bound the part a walker can reach. The generated `geometry.walkObstacles` contains room-local bounds, or kit-local bounds with a position and yaw for ladders. The house runtime checks these against the 24 cm walking radius and the vertical span up to the 1.62 m eye height, including at doorway insets.

## Coordinates and connections

All package coordinates use metres, Blender X/Y for the floor and Z for height. A package origin is stable and independent of house placement. House instances supply `[x,y,z]` and a yaw in radians about positive Z. The browser applies the same transform to meshes and navigation; Three.js receives `(x,z,-y)`.

Each port has a unique name within its package, local position at the centre of its threshold, outward horizontal unit vector, width, and state. Hall ports are named after their physical locations. The right-side port connects to the living room and the entrance connects to the exterior; unused ports remain closed. Matching `PORT_*` markers are saved in each room source. The internal hall staircase needs no inter-unit port.

The hall connects to the living room through this pair of ports.

```json
{"a":{"instance":"hall","port":"right_side"},"b":{"instance":"living_room","port":"left_door"}}
```

The catalog validates finite port coordinates, unit normals and positive dimensions. Connected vertical openings must agree in width and height within 2 cm. Hatches require opposing vertical normals. Their widths must match within 2 cm and their depths within 1 mm. A port’s optional `destination` names the other house instance, such as `hall`. Across independent spaces, runtime portal transforms align their endpoints and opposing normals. In a continuous space the check command verifies that transformed positions and normals agree. It also rejects duplicate endpoints. The room geometry must leave an actual opening, with enough space for the walker and any swinging leaf.

## Commands

From the project root:

```bash
python3 scripts/build.py list
python3 scripts/build.py room connected_hall
python3 scripts/build.py check
./walkthrough.sh build
./walkthrough.sh
```

The room command updates the selected room and any shared kit that needs rebuilding. Bake reads its configuration and writes its baked Blender file, previews, and GLB. Keep the current source, bake, export and previews named by `room.json`. Keep temporary comparisons outside the project.

Set `BLENDER_BIN` to select Blender locally, or use `./docker-build.sh` for the included toolchain. All output paths point into `generated/`; builders do not write into source folders.

Website build/dev commands validate and copy active assets automatically. `web/lib/house/generated.json`, `adapters.generated.ts`, and `web/public/models/<unit>/` are generated; edit room packages and the house layout instead. Superseded asset copies have been removed.

### Doorway previews

The doorway preview scripts use [the assembly renderer](../scripts/blender_shared/assembly.py) to load only the rooms needed for each view. Choose a separate group for spaces that overlap, as in [the landing and library](../scripts/preview_first_floor.py). In an open view, only doors between rooms in that group open. A camera specifies an eye position, aim point and expected room beyond the doorway. Use `None` for an overview. Nine rays check for objects within 50 cm of the camera and verify that a targeted view shows a closed leaf or the room beyond the open door.

## Read-only surface audit

With existing room GLBs and installed web dependencies, run
`node web/scripts/audit-surfaces.mjs` (optionally followed by room definition IDs).
Filtered runs use a subdirectory named after the selected rooms, preserving the
full-house report for before/after comparisons.
It writes `generated/reports/surface-audit/positions.md` and `findings.json` with
room-local Blender coordinates, triangle references, overlap areas and plane gaps.
`review-first.md` lists candidates with an unobstructed geometric ray from the
configured room spawn (eye height 1.6 m), sampling the 100 largest same-direction
overlaps per room. This shortlist is a starting point, not exhaustive visibility
coverage; shared kits are absent from the ray test too.
The scan finds parallel triangle overlaps within 0.5 mm; common edges are excluded.
Nearby findings are grouped into 25 cm cells. Opposite face normals are reported
separately because they often indicate internal solid contacts. These candidates
are not proof of visible flicker: occlusion, intentional layers, camera depth
precision and fine-line aliasing require visual review. Separately instanced shared
kits, inter-room seams and runtime portal surfaces are outside this first scan.
Run its synthetic geometry checks with
`node --test web/scripts/audit-surfaces.test.mjs`. No models are modified.

## Adding another room

1. Create `rooms/<new_room>/` with its authored `room.json`, builder and README. Reference original PNGs in `source/` and declare output paths beneath `generated/`. Call `load_config(..., prepare=True)` at construction start and `save_generated(config)` when construction completes. Use the shared geometry helpers and bake configuration.
2. Add `web/lib/rooms/<new_room>.ts` implementing `floorHeight`, `canStand`, and `zone`, plus focused collision tests. Keep room-local coordinates; do not embed house placement here.
3. Add its instance to `house/layout.json`. The generated adapter registry picks up its navigation module automatically.
4. Build and bake this unit independently. For isolated browser review, mark its instance `previewOnly: true` and use `?room=<instance-id>`. It is excluded from the normal house until ready.
5. Agree which entrance doorway connects to it. Align the two port markers, open the matching mesh and collision apertures, then record the connection.
6. Run the check/build commands and test walking both ways before accepting the new version.

## Loading and current limits

Each walkthrough creates one house runtime with `createHouseRuntime()`. The asset loader uses that runtime’s active space and connections to keep the current room group and its immediate neighbors loaded. Visible portal chains can request rooms up to three doorways deep. After ten seconds without a request, the loader releases the room’s meshes, materials and textures. Overlapping coordinates alone never make a cached room visible.

Room spaces are explicit in the runtime. The combined hall remains a single space; pool and garage form one continuous outdoor group. Neighboring interiors appear through clipped doorway render targets. Baked materials, colors, mouse/touch controls and relative-path hosting are preserved. See [portal architecture and validation](portals.md).

`?room=living_room` starts inside that space. Preview-only entries remain isolated. Coordinate transforms, doorway movement, clipping and collision have automated checks; physical-mobile performance still requires device testing.

## Download optimization

The room build and `scripts/build.py sync` share `optimize_baked_glb.py`. It removes unused buffers and normals from the unlit meshes, welds identical position/color pairs and verifies the exact position, color and winding of every indexed triangle corner. WebGL reserves index 65,535 for primitive restart in 16-bit buffers, so a mesh whose largest index reaches that value uses 32-bit indices.

Each `*_compact.glb.json` report records the source, optimizer, compact GLB and gzip digests. A missing or mismatched output triggers fresh optimization and verification. An unchanged sync skips recompression and leaves matching files in place, including the browser models, originals and generated registry.

Room READMEs give sizes measured in a local build. Blender can emit the same triangles in a different order on a fresh bake, which can change the gzip size slightly. Use `optimized_bytes` and `gzip_bytes` in the generated report for exact sizes in your build. The [download test](../web/tests/downloads.spec.ts) checks the served bytes against those files and enforces the room budgets.

The local server negotiates the generated `.glb.gz` sidecars through `Accept-Encoding`, with a plain optimized GLB fallback. Another static host must enable gzip or equivalent compression to achieve the same download sizes.

### Doorway collision and loading

The runtime bridges room-local wall bounds only within a declared open portal, with clearance for the player radius. Unlinked walls remain solid. Both room assets must be loaded before the connecting passage becomes traversable. Crossing a doorway transforms the walker, view direction and remaining movement into its destination space. This is visually continuous, with no fade or loading transition. Floors are evaluated using the existing room-local navigation functions within the active space. Unrelated overlapping rooms cannot provide collision or floor support.

The shared living-room doorway has one physical door leaf, owned by the hall. It is hinged at the south jamb and swings 90 degrees into the hall, with panels and handles on both faces. Its generated bounds block walking through the leaf, including the portal bridge. The living-room asset supplies the matching frame without a duplicate leaf.

## Front exterior

`front_exterior` is an independent package placed at `(-6.4, 2.35, 0)`, yaw `-pi/2`. Its origin matches the hall's entrance port. Lawn elevation is -1.2 m; eight steps lead to the porch at hall level. Porch rails, stair cheeks, posts and ground props have collision. The full-house start is now on the approach; `?room=hall` and `?room=living_room` provide the existing room starts. The hall owns both interactive front leaves; they start closed and swing inward.

The roof/tower exterior is provisional geometry above the current hall ceiling, based on the distant exterior art. It does not assign new room destinations. Star and moon meshes opt out of lighting and shadow casting through `bake_unlit`; all ordinary room geometry keeps the existing bake behavior.


## Reusable interactive doors

One room owns each moving door. For example, the hall owns the front pair and the kitchen door, and the kitchen owns the dining room door. The two sides of a doorway use matching ports. An `open` port means the route exists. Its door still starts closed.

The [door builder](../shared/doors/README.md) derives the frame, panel dimensions and pivot from the port position, outward normal, width and height. Both rooms line their own section of the opening. The owner selects the hinge side or a pair of leaves. Each moving mesh carries a `door_node` reference to its Blender parent pivot. The bake excludes moving leaves from static shadow queries.

The generated room manifest holds the pivots, angles and open bounds in `geometry.doors`. The loader creates the named hinge groups when it attaches the shared meshes. `web/lib/house/doors.ts` owns the session state and oriented collision. `door-view.ts` binds that state to the loaded nodes and handles targeting. The room loader restores the binding after a reload.

Door collision checks precede both room support and the portal bridge. Swings use small angular steps and pause before reaching the walker, including for double doors. The browser adds no lights or real-time shadows; baked shading on moving leaves is a deliberate approximation.


## Kitchen and gallery

New rooms begin as empty shells with doors for layout review. The [furnished kitchen](../rooms/kitchen/README.md) uses the room 007 EGA palette, a 3.12 m ceiling and a ground-level connection behind the hall via `rear_left`. The hall exports the `Door_kitchen` hinge for the shared interaction/collision system.

The kitchen's entry end is below the existing gallery. Room-local navigation rejects the other storey's elevation, and the ceiling ends at z=3.16, flush with the gallery slab underside. Its far door now connects to the dining room through an interactive leaf owned by the kitchen. Shell bounds and physical door positions are stored in the room configuration rather than embedded in the house placement.


## Shared standard door kit (current)

`shared/doors/build.py` produces `standard_doors_v1.blend` and one GLB with fourteen meshes and one unlit vertex-color material. Standard leaves and frames across the indoor rooms reference this library through `geometry.sharedAssets`; double doors compose two mirrored/scaled leaf instances. The security door, pantry mesh door and entrance transom also come from the library.

The shared kit uses neutral edge shading so a door can appear in rooms with different lighting. Each room retains its static lighting bake. Frame and panel proportions scale with the doorway.

The source helper `blender_shared/door_assets.py` places shared Blender meshes directly from the port and writes placement matrices. The bake keeps the kit objects for editable previews, uses fixed parts for shadow queries and omits shared meshes from room GLBs. Runtime `shared-assets.ts` maps Blender coordinates to Three.js, shares geometry/material references, and batches static instances. Dynamic leaves retain named hinge groups and the existing collision state. Negative mirror transforms are placed on static batch objects, leaving instance matrices positive.

The loader caches one promise per shared library URL, waits for attachment before marking a room navigable, and retains shared resources on room unload. Per-room instance buffers are released then; kit geometry/materials are released at walkthrough teardown. No geometry is duplicated for different hinge sides, no runtime GI is introduced, and starting states remain closed.


### Shared ladders and hatch portals

`shared/ladders/build.py` provides one reusable rail/rung section. Generated room manifests declare the named `sharedAssetLibraries.ladders` URL and instances with `library: ladders`; existing door instances retain their default library. The loader waits for all required libraries and caches each once. Ladder sections use the same static instancing and disposal rules as door frames.

[Five hatch routes](ladders.md) use the shared ladder kit. The room geometry supplies the slab openings. `house/layout.json` supplies the connections and safe climb landings.

### Interior/exterior clearance

The current kitchen uses a shell depth of 5.55 m while retaining its placement and door ports. Its exterior-facing surface is at world x=-6.37, 3 cm behind the facade's inner face at x=-6.4. Room shells must clear the complete exterior wall thickness, not merely offset a coplanar outer face. Validate the exported bounds when placing additional shells near the facade.


### Dining room and pantry

The [dining room](../rooms/dining_room/README.md) follows background 037. It continues straight beyond the kitchen at `(-0.82,28.9,0)`, yaw `pi/2`, with a 19.2 × 5.55 m footprint and 3.12 m ceiling. The kitchen owns the connecting leaf. The dining room owns its frame and the interactive pantry door. Both dining cameras look down the aisles beside the high-backed chairs.

Pantry room 036 is connected beyond dining at `(-0.82,41.7,0)`, yaw `pi/2`. The pantry owns the rear blue mesh door to the pool. It starts closed. See [the pantry package](../rooms/pantry/README.md).

## Shared shell helpers

Kitchen, dining and pantry use `blender_shared.shell.side_door` to cut an opening and place the [shared kit](../shared/doors/README.md). Their builders choose the hinge side and retain their palette, cameras and furniture. The rectangular rooms built by `layout_shell.py` use the same door placement helper. Outdoor and custom rooms can use the lining or a kit mesh independently.

## Pool deck

`rooms/pool` is an independent outdoor unit based on room 006, connected to the pantry rear door. Its filled pool and perimeter are collision boundaries; walking is on the deck. The pantry uses `register_hinged` for the shared mesh-door leaf and keeps its matching frame static. Placement and dimensions are provisional; see [pool package](../rooms/pool/README.md).

The [garage and forecourt](../rooms/garage/README.md) connect through the far pool fence opening. Room 016 includes an outdoor approach, a parked car in the covered bay and a floor hatch to the meteor chamber. The exact path placement is provisional.

The [library and complete furnished landing-floor layout](first_floor.md) are connected: art studio, music room, security corridor, medical room and arcade. All connecting doors start closed. The higher storeys are connected as documented in `upper_floor.md`; the library spiral staircase remains decorative without an assigned destination.

See [source/output ownership and the common build CLI](rebuilding.md) for the authoritative folder structure. Generated room manifests are merged through `scripts/room_config.py`; authored configs are never rewritten by builds.

Pool 006/002 is a single room with two floor elevations. Its runtime-local filled/drained state controls basin navigation and the `Pool_water` mesh visibility; `web/lib/house/pool.ts` handles its same-room climb without adding portal connections.

Furnished library, kitchen, dining, pantry and garage packages keep authored furniture footprints in `geometry.obstacles`. Their navigation adapters test the walker radius against those rectangles; furniture does not create new ports or change room placements. The library supplies the optional shell furnishing callback. Kitchen, dining, pantry and garage keep their furnishing recipes in local `interior.py` files.

The five furnished landing-floor packages (art studio, music room, security corridor, medical room and arcade) use the same optional shell callback and authored `geometry.obstacles` convention. Background 014 is labelled Art studio in the UI; its existing `plant_room` identifier and URLs remain stable.

The windowed stair hall and photo darkroom use the same furnishing callback and authored obstacle rectangles. `shell-navigation.ts` accepts optional `geometry.obstacles` so furnished rectangular rooms preserve their existing stair and floor-hole rules. Other shell adapters without obstacles keep the same behavior.

The common shell palette includes all 16 RGB colors found in the source backgrounds, including dark gray `(84,84,84)`. Source-art color runs therefore retain that charcoal tone instead of approximating it with brown.

The seven bedroom-level packages follow the same room-local furnishing callback and obstacle convention. `bedroom_furniture.py` shares small solid bed, cabinet, plant, wallpaper and pendant forms; authored room recipes retain their visual composition and reference-art crops. No portal transforms or shared door ownership change when furnishing a room.

The furnished top-floor rooms retain local `interior.py` recipes. The observatory attaches its recipe to the custom circular builder and combines furniture obstacles with its circular boundary and hatch checks. Exact source-color wall details can use shallow depth layers, as in the wire attic; these create no extra room openings.

Cellar furnishings use per-room `interior.py` callbacks and the small shared `blender_shared/lab_furniture.py` pipe/panel helpers. Pool basin furnishings use the same geometry helpers inside its independent outdoor builder. Basin obstacles are authored under `geometry.pool.obstacles` and apply only at the drained lower floor; deck obstacles remain separate.

### Furniture placement in resized rooms

`scripts/blender_shared/placement.py` provides `rear_anchored(authored_depth)` for existing artwork compositions. It translates only the objects created by the furnishing callback to follow the rear wall, preserving object dimensions and leaving the config-built shell, doors and ladders untouched. `offset_group` relocates complete furniture groups, including meshes authored in world coordinates. Front-anchored pieces cancel the rear offset locally; long wall details are generated for the current dimensions. Room configs separately own the matching collision bounds and hatch geometry; `house/layout.json` owns ladder landing and shaft positions. See the [size audit](room_size_audit.md) for the ten revised footprints.

### Baked lighting

Every room uses adaptive vertex lighting by default. Keep the room's
`bake.cell` setting in metres. The baker uses it to set the base spacing
and vertex budget for each face. Builders need no lists of face indices.

On a planar parallelogram the baker checks the center of each cell as well
as its corners. This catches light between dark edges, for example on a
stair tread. It also checks edge midpoints near changes in lighting.
Other planar outlines, including triangles and concave faces, get samples
along the edges and inside the outline.

The baker keeps the original corners and fits triangles to the sampled
colors. It compares linear RGB interpolation with the measured light after
converting both to 8-bit sRGB. It adds the worst missed point in each
triangle until the fit is within four levels per channel or the face
reaches its budget. The grid budget is the original grid's vertex count.
On a strip one cell wide, a shadow may cross the full width. If the
budget runs out, the baker also tries fitting the edges alone and uses
that mesh only if it matches all the original probes within tolerance.
Other outlines can use up to their edge and interior sample count.
Extra probes cost bake time only.

Small faces keep their corners. Twisted quads retain their bilinear
subdivision and nonplanar polygons keep their original outline. Unlit
artwork and shared kits keep their own colors. Each room's
`generated/reports/rooms/<room>/shading_report_*.json` records the number
of adaptively sampled faces, lighting probes, available vertices and
retained vertices before export. The browser continues to interpolate
the baked colors with no additional runtime lighting.

The hall and living room stripes use `bake_shadow_layer = 'wallpaper'`.
Only the backing walls and headers set `bake_ignore_shadow_layer = 'wallpaper'`.
The front and pool facades follow the same rule with the `siding` layer.
This keeps the fine lines from casting extra bands across the backing
while retaining shadows from fixtures and trim. The safe attic stains
and the flat wallpaper patterns in the windowed hall, security corridor
and Green Tentacle’s room use `bake_no_shadow`. They receive light without
casting shadows on the painted surface.
The baker offsets shadow rays by 8 mm along the surface normal and 2 mm
toward the light to avoid self-shadowing. The wire attic's overlapping
boards set `bake_shadow_bias` to 0.0005 m along the normal so the rays
can detect the next board just 3 mm away.
Rebuild the room after changing these properties so the editable scene
contains the new settings before baking.

### Baked fixture lights

Room `bake.practicalLights` can add local directed lights with `position`, `range`, `strength`, `radius` (soft shadow source radius) and `coneAngle` (half angle in degrees), and optional normalized `direction` (defaults to downward `[0, 0, -1]`). Their distance/cone falloff and occlusion are baked into vertex colors. Optional `fillStrength` scales the existing broad fill. Both are opt-in; other rooms keep their existing bake. Visible bulb/glass geometry can use `bake_unlit` without adding runtime lights. The medical desk lamp is the first fixture using this path.


### Outside windows

`blender_shared/windows.py` supplies `cut_wall` and `outside_window`. The cutter
splits existing axis-aligned wall slabs around one or more rectangular apertures,
preserving pre-existing door openings and materials. Rear-anchored builders pass
their authored Y offset explicitly. The window adds open frames, mullions, jambs
and sills plus a distant enclosed sky; it creates no opaque glass panel, runtime
light or traversable portal. Navigation keeps its normal room boundary.

The green bedroom, mummy bathroom and kitchen use the helper with blue skies
matching their backgrounds. The safe attic retains its already verified custom
black-sky window. Living-room branches/broken panes, leaded stair-hall windows and
the boarded wire-attic opening still need their own artwork-specific treatment.

## Opposite-wall finishes

See [the wall-finish audit](opposite_walls.md) for coverage of all 34 room units.
`blender_shared.opposite_walls.apply()` runs after furnishing and rear anchoring,
continuing architectural finishes onto inferred front walls while preserving
door apertures and reference cutaways. Four custom room builders call it directly.

The rectangular shell supports an optional `geometry.descendingStairs` section (`x0`, `x1`, `y0`, `y1`, `drop`, `segments`), descending along +X. It cuts the floor slab, builds exposed tread/riser surfaces and side walls meeting the slab underside without coincident faces, and supplies the matching navigation slope with guarded sides. The windowed hall uses it for the upper half of the security staircase; its lowered portal joins the two flights at the same elevation.
