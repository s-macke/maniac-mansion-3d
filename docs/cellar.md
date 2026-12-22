# Cellar rooms and entrance routes

Two independent entrance routes are implemented:

| Entrance | Destination | Movement |
|---|---|---|
| Entrance hall rear-right door | Cellar / machinery room 008 | Open the shared door, then walk down the right-side stairs |
| Grating behind the left porch bush | Under-house passage 029 | Open the grating, then use the guided crouched passage |

Both destinations are furnished from their original backgrounds: the cellar has its furnace, ductwork and switch box; the under-house passage has blue pipes, yellow supports and red braces. The cellar's left door now leads through the dungeon and laboratories to the meteor chamber. The under-house passage remains separate.

## Hall and cellar

The hall owns `cellar_door`, attached to `rear_right`, closed initially. The cellar's `higher_floor` portal is on its stair landing. Room placement puts the cellar floor at -3.36 m and the landing at hall elevation. Walking is continuous down and back up; no guided action or camera cut is used on the stairs.

## Low bush grating

The existing bushes and the 1.25 × 0.72 m grating aperture are retained. The fixed exterior frame remains in the exterior model; its movable bars use `Grating_leaf` in the shared door kit. The leaf swings inward into the recess. The solid black backing is removed so the destination can render through it. Its `seeThrough` port keeps the destination view visible between the bars even while the grille is closed.

A `kind: crawl` portal uses the normal doorway renderer but excludes standing movement. `house/layout.json` declares `crawls` with safe landing positions and a path around the bush's edge. The sideways segment runs at exterior Y = −2.365 m, keeping the camera 81 mm clear of the blue trim in both directions. `web/lib/house/crawls.ts` lowers the camera to 0.42 m, follows this path, maps position/facing at the portal plane, then restores the 1.62 m standing eye height. Destination assets and the fully open grating are required before crossing. There is no fade, teleport cut, puzzle or character animation.

From the side of the bush, face the grating and press E or use the action button to open it. Use the resulting **Crawl under house** action. From inside, face the opening and use **Crawl outside**. Clicking the visible grille uses normal door interaction, including closing it. Pause suspends guided motion; Reset cancels it.

The under-house floor is provisionally at -1.2 m, with a small raised sill matching the existing exterior opening. Independent room spaces keep the standing-height interior clear of unrelated porch geometry.

## Build and verification

```bash
./docker-build.sh room cellar
./docker-build.sh room under_house
./docker-build.sh room connected_hall
./docker-build.sh room front_exterior --site
```

The common build creates the new shared grille template automatically. Generated files remain ignored. `tests/cellar.spec.ts` covers closed entrances, staircase descent/ascent, crouched camera continuity, safe return landings, loading gates and route isolation. `tests/cellar-browser.spec.ts` exercises both routes in the local browser. The existing exterior tests retain bush collision checks. Browser automation does not establish physical-mobile performance.

## Dungeon and laboratories

The underground route is **008 cellar → 004 dungeon → 031 big-screen outer laboratory → 030 three-apparatus main laboratory → 051 meteor chamber**. Each room is an independent portal space. All four connecting leaves start closed and open from either side without keys or puzzles. Provisional dimensions and a common cellar floor level avoid inventing unseen stairs.

| Owner | Door | Destination |
|---|---|---|
| Cellar | Left door | Dungeon right rear door |
| Dungeon | Left rear laboratory door | Outer laboratory back-left door |
| Outer laboratory | Right gray door | Main laboratory left gray door |
| Main laboratory | Right teal door | Meteor chamber left teal door |

The user confirmed the artwork order as dungeon (004) → big-screen room (031) → three-apparatus room (030) → meteor room (051). This corrects the earlier reversed assignment of 031 and 051. Shared gray doors join the screen room to the main laboratory; shared teal doors join the main laboratory to the meteor chamber. Room IDs retain their semantic roles, and the final meteor room retains the requested garage escape ladder. Door sides follow the original backgrounds: 031 has a back-left dungeon entrance and right exit, 030 has a left entrance and right exit, and 051 has a left entrance. Exact depths remain inferred.

The dungeon has irregular stonework, barred recesses, graffiti, a chandelier and skeletal remains above a red/brown floor. The laboratories have blue floors and sides with riveted light-blue rear panels, colored pipes, consoles and machinery. Shared `Dungeon_leaf`, `Lab_leaf` and `Metal_leaf` templates reproduce source EGA door pixels on both faces. The main laboratory includes three apparatus chairs, a drinks machine and radiation-marked cabinet; the outer laboratory has its green monitor, console and articulated arm, and the meteor chamber has the suspended apparatus, lever cabinet and horizontal tank. The nested locked-door mechanism remains simplified to one shared interactive leaf. All equipment is static scenery.

At the user's request, the meteor chamber's former right-hand exit door is replaced by a direct ladder portal into the garage floor. The original door and long escape passage are omitted in this walkthrough interpretation. The radiation-marked compartment in 030 is equipment, not an extra room connection.

Build the extension with `./docker-build.sh room ROOM --site` for `dungeon`, `outer_lab`, `main_lab` and `meteor_chamber`. Rebuild `cellar` too when starting from the preceding revision. Direct local review links use `/?room=dungeon` (and the other room IDs). `tests/cellar-extension.spec.ts` checks initially closed doors, one shared owner per connection, forward/reverse portal movement and route isolation; `tests/cellar-extension-browser.spec.ts` walks the whole route and returns.

The garage escape uses matching ceiling/floor hatches and shared ladder sections. Press E or the climb action in either direction. The garage floor is cut around the hatch, and ordinary walking cannot step into it. The garage remains part of the continuous pool/garage outdoor space. Rebuild `meteor_chamber` and `garage`; the route is covered by the shared ladder tests and `tests/garage-ladder-browser.spec.ts`.

## Furnishing and basin details

Each cellar room uses `interior.py` on the existing shared shell. `scripts/blender_shared/lab_furniture.py` supplies pipework, gauges and metal panels. Authored collision footprints reserve the main cross-room aisle and every stair, door, crawl and ladder landing. Generated bounds also protect the projecting furnace outlet. The dungeon’s low floor decoration clears the reinforced laboratory door throughout its swing. Existing independent spaces and route transforms are unchanged. Original artwork pixels supply signs, graffiti and monitor graphics; geometry uses EGA materials and soft baked vertex shading.

The [drained pool basin](../rooms/pool/README.md) is furnished in this same pass from background 002. It remains part of the outdoor pool unit, accessible using its existing drain/refill control and ladder, rather than another cellar portal.

Focused coverage includes furnished-room collision routes and browser views, hall stairs and bush crawl round trips, the complete laboratory route, the garage ladder and the pool drain/climb/refill sequence.

Validation of the corrected artwork order: all three affected Blender builds, production web build, TypeScript and catalog checks passed. Ten focused navigation/asset checks and four Chrome checks passed: the full cellar route in both directions, both reassigned interiors, and the meteor-room/garage ladder round trip. The route test steps back before waiting for swinging doors to finish, matching the existing safety prompt. Earlier hall-stair, bush-crawl and pool checks remain documented with those features; physical-mobile performance was not tested.

The laboratory doorway correction preserves room order and furniture orientation;
rotating whole independent spaces would not correct which wall contains each opening.
The outer-lab metal panels are cut around its back-left doorway. The meteor
escape hatch and ladder occupy the clear right-hand bay, with matching portal
shaft and landing coordinates; the garage hatch itself stays in place.

Validation of doorway-side correction: three Blender builds, production site,
typecheck and catalog validation pass. Eleven focused model/navigation tests
pass, including original-artwork doorway sides and actual GLB hatch clearance.
Chrome completed the full cellar route and return, and the relocated garage
ladder round trip; updated Blender previews and browser screenshots were inspected.
