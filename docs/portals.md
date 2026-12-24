# Room spaces and seamless portals

Each room is an independent space by default. Geometry in another space may occupy the same coordinates without becoming visible or supplying a floor. Room-local navigation functions and the generated Blender models are unchanged.

## Authoring connections

`house/layout.json` version 2 keeps the room placements and connection endpoints. Paired vertical ports require finite threshold centres, unit outward normals and matching widths and heights within 2 cm. Optional `destination` values use instance names. The port state `open` marks a usable connection. Its interactive leaf starts closed.

Connections between different spaces do not need aligned world coordinates. The runtime derives a translation and yaw rotation that maps the source threshold to the destination threshold, source outward to destination inward, and relative floor height without scaling. Placements remain useful for authoring and overview previews, but do not imply visibility between spaces.

The explicit `spaces` list groups `pool` and `garage` as `pool_garage`, with pool as the authoring anchor (`origin`). Their existing relative placements are retained, and their path must stay physically aligned. Group membership is exclusive. The hall/landing/staircase is already one room and needs no grouping. Unassigned doors and original windows remain unchanged.

## Movement and doors

The runtime tracks `activeRoom` and `activeSpace`. It evaluates the existing floor and wall rules only inside that space. Existing floor support takes priority, including stair slopes. A doorway bridge supplies otherwise missing clearance through conservative wall insets only when both sides are loaded. Movement is subdivided to prevent tunnelling; crossing transforms position, floor elevation, facing and remaining displacement. Reset and `?room=...` select an explicit starting space.

At the windowed hall, the descending stair slope continues through the inset to the security hall portal. At the continuous pool and garage opening, the sign of the distance to the shared plane determines which room owns a successful step. The previous owner remains active exactly on the plane. Crossing that seam changes the label and reference artwork while keeping the same outdoor space.

`moveWalker()` also returns `yawDelta`, `heightDelta` and `crossed` for camera continuity. `activate()` is for explicit placement/reset/test setup and camera-plane switches during ladder climbing, not automatic bounds-based room detection. Tests that position a walker directly must also select its room.

A full-height doorway has one frame lining per wall section. Both returns have the same finish and baked color. They cap the wall edges and extend 12 mm past the common plane. The renderer keeps this overlap plus 2 mm of clipping tolerance so filtered pixels see the same finish when looking up from the threshold. The floor stays clear. Open stairs, outdoor paths, hatches and crawl openings retain their own edges. See [door authoring](../shared/doors/README.md).

One persistent door state remains owned by its original room. Opposite-side leaf proxies share the original geometry/materials and copy its animated transform. They are visual instances, not extra doors or independent states. Ray targeting and collision transform into the owning room, so doors work from either side and stop swinging before the walker. Walls still occlude interaction.

Horizontal hatch ports use three-component vertical normals and a rectangular width/depth aperture. [Ladder motion](ladders.md) crosses them continuously, using the same camera mapping, clipping and graph residency as doorway portals.

Low `kind: crawl` apertures use the same doorway renderer with guided crouched motion instead of standing traversal. See [cellar routes](cellar.md) for the camera-height transition and safe landings.

## Rendering and residency

Only the current space is drawn directly. Visible doorways render destination spaces into cropped render targets, using transformed cameras and clipping at the destination entrance plane. The texture is projected back into the source aperture; real walls, frames and leaves provide depth occlusion. Cropping preserves projected pixel detail without rendering a full-screen texture for every small doorway. The main near plane shrinks near a threshold to avoid a blank flash before crossing.

Portal targets use up to four MSAA samples, capped by the GPU’s supported maximum. Canvas antialiasing alone does not smooth geometry rendered into these textures. This applies to nested doorway views too, retaining the existing cropped pixel resolution and 1.5 device-pixel-ratio cap rather than supersampling the entire scene. Unsupported multisampling falls back to a single-sample target. Fine subpixel patterns can still shimmer; this is spatial antialiasing, not temporal filtering.

`portalDepth: 3` bounds rendering to three consecutive doorways. The reverse entrance is excluded from recursion; offscreen apertures are culled conservatively. At the depth limit further apertures show the dark background, without changing or deleting their door leaves. Closed owner-side doors skip their concealed render pass. Opposite-side closed doors may still need a destination pass to show their inset geometry.

Current-space rooms and immediate neighbors are resident. Visible deeper portal chains request more rooms. Unwanted rooms remain cached for ten seconds; render targets no longer used by the current view are disposed immediately. Shared kit resources remain reusable until the walkthrough is disposed. Crossing into an unloaded or failed destination is blocked; a loading failure preserves the current space and displays the existing reload message.

The renderer uses existing unlit, baked materials, sRGB output and no tone mapping or dynamic lighting. `.viewport`'s diagnostic `data-walker` includes current room/space, loaded rooms, moving door keys, portal passes and target count. These are debugging data, not extra interface controls.

## Validation

- `tests/door-frames.spec.ts` casts rays into both sides of each exported doorway to check the jambs and head. It checks a maximum lining depth of 43 cm indoors and 47 cm at the thicker front facade. It walks through every full-height door in both directions, on the centerline and 5 cm to either side. It also checks that paired leaves meet when closed and clear one another throughout the swing.
- `tests/clearance.spec.ts` checks both directions through the security stairs and the pool and garage seam at 1 cm intervals. It compares walking limits with the exported walls in the living room and security corridor. It also checks the hall lintel against the exported mesh and the guided crawl against the grating trim.
- `tests/portals.spec.ts`: translated/rotated/elevated connections, reverse movement, unloaded/closed gates, overlap isolation, continuous outdoors, camera mapping and clipping.
- `tests/portal-rendering.spec.ts` renders exported GLBs in an isolated Vite page. It looks up at all 26 full-height doors from both rooms, 52 cm and 5 cm from the threshold. It checks each row across the join for visible bands, including the raised wallpaper at the security lintel. It also checks the image after moving the kitchen, three-deep views, render-target release and multisample coverage on fine diagonal lines. The test page stays outside the production build.
- Existing movement, shared-door and room tests select their space explicitly when placing a walker at test coordinates. `tests/relative-hosting.spec.ts` checks the portal-enabled static build at three URL depths.

Browser tests use software-rendered Chrome. Their render counts and touch checks do not establish performance on physical mobile hardware. Rebuild affected rooms before testing changes to their meshes or generated collision bounds.
