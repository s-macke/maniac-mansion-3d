# Shared EGA door library

One kit supplies the panels, hardware, decorative casings and special designs. Each room supplies the opening and the lining through its part of the wall. The two rooms share one moving door, including when a double door has two panels.

## Authoring

Declare the opening in the room’s `ports` array. Use the same port for the wall cut and the door. The builder derives the orientation, width, height and floor level from it. Positive local X goes right when looking out of the owning room. Depths are in metres, measured from the threshold into the room.

```python
from blender_shared.door_assets import doorway

# The owner supplies the moving panel.
doorway(config, geo, ports['dining_door'], wall_depth=.18,
        hinge='left', node='Door_dining', label='Dining room door')

# In the adjoining room the same opening needs only a casing and lining.
doorway(config, geo, ports['kitchen_door'], wall_depth=.18)
```

| Parameter | Effect |
|---|---|
| `hinge` | `left` or `right` mirrors the panel and handle together. `double` places both leaves. Omit it on the receiving side. |
| `frame` | Adds the stepped wood casing by default. Set to `False` where the artwork has another surround. |
| `lining` | Match the profile on both sides. Choose `wood`, `metal`, `concealed` or `security` for the finish and clearances at the jambs and head. Use `None` for a bare opening such as the security stairs. |
| `surface` | Fits the stepped casing to a 30 mm projection on the wall face. The panel center and pivot sit 25 mm beyond the casing so the leaf clears the rails and opens along the jamb. The hall side doors and living room use this setting. |
| `leaf_depth`, `hinge_offset` | Override the closed panel depth and additional inward distance of the pivot to clear projecting trim. |
| `asset` | Selects a normalized kit leaf. The default is `Standard_leaf`. |
| `node`, `door_id`, `label` | Preserve a named pivot, runtime ID or action label when it differs from the port default. |

`blender_shared.shell.side_door` cuts a rectangular side wall and calls this same builder. Rectangular rooms use `shell.entries` to name each port and choose its fittings. The port’s outward normal selects the wall for the opening, trim and wallpaper. Both sides can specify `frame` and `lining`. The room that specifies `hinge` owns the moving panel and can also set `hingeOffset`, `asset` and `label`. The low porch grating and the ladder hatches have their own surrounds.

For example, the dungeon owns the reinforced door to the outer lab. Its entry specifies the panel and swing.

```json
{"port": "lab_door", "hinge": "left", "frame": false, "lining": "metal", "asset": "Dungeon_reinforced_leaf", "label": "Lab door"}
```

The outer lab needs only the matching opening and finish.

```json
{"port": "dungeon_door", "frame": false, "lining": "metal"}
```

## Opening dimensions

The two matching ports specify the opening. The wooden casing scales to its width independently of the depth of the wall.

| Opening | Width |
|---|---:|
| Standard single door | 1.30 m |
| Hall side doors to the living room, art studio and music room | 1.05 m |
| Library double doors | 1.80 m |
| Front double doors | 1.85 m |
| Reinforced landing door | 1.90 m |
| Reinforced outer lab door | 1.95 m |

Measure the finished passage from one lining face to the other. Each room usually contributes an 18 cm wall section and a 2 mm cap. A surface-mounted casing adds 3 cm on its side. Stop raised rails and skirting at `casing_margin(width)` so the leaf can swing past them. The 12 mm overlap at the join sits inside the opposite lining and adds no length to the passage.

The standard panel retains its 13 cm thickness and leaves 17.5 mm at each outer jamb and 5 cm above and below. A pair divides the remaining width evenly. The bevels meet at the center when closed and clear one another throughout the swing. The front entrance and the library use the same paired placement.

The U-shaped lining in `blender_shared/door_lining.py` runs through the wall and covers the exposed edges of the molding. A tapered lip extends 12 mm past the threshold on each side so the portal image shows the same finish even at steep viewing angles. The casing colors remain visible on the face. The lining uses matching EGA shading in both rooms, has no sill across the floor and joins the room bake. Metal frames leave additional clearance for the relief on the moving panel.

## Building and checking

```bash
export BLENDER_BIN=/path/to/blender
python3 scripts/build.py doors
python3 scripts/build.py room connected_hall
python3 scripts/build.py sync
```

`designs.py` supplies the geometry. `build.py` packs fourteen meshes into `generated/blender/shared/doors/standard_doors_v1.blend` and `generated/models/doors/standard_doors_v1.glb`. The saved Blender display positions and `generated/previews/shared/doors.png` are for inspection. Rooms use the underlying local meshes. Rebuild each affected room after changing a design, including both ends of a connection when changing the lining.

The [Blender checks](../../docs/rebuilding.md#local-verification) sample every door swing at quarter-degree intervals against the complete fixed geometry of the owning room. In `web/tests/`, `door-frames.spec.ts` measures both ends of each exported lining and checks the open passage, the dimensions and colors at the join, the clearance for both rear hall doors and the paired leaves’ swept radius. `door-knobs.spec.ts` checks handle sides and `door-knobs-browser.spec.ts` checks both views of the kitchen door. Shared-asset tests cover kit requests, reloads and disposal.

## Runtime and ownership

The builder places shared meshes in Blender and writes their transforms to the generated room manifest. `geometry.sharedAssets` lists the instances. A moving leaf refers to its `doorNode` in `geometry.doors`, which records the pivot, swing angle and open bounds. Blender stores the open pose for inspection. The browser starts every interactive door closed and shares its state across both rooms.

The bake retains kit objects for previews, excludes moving geometry from static shadow queries and omits the kit meshes from room GLBs. The loader attaches the kit before marking a room ready. It batches static instances and shares the moving leaves’ geometry and material. A room unload releases its instance buffers and preserves door state. Walkthrough teardown releases the kit. The offline assembly resolves each pivot through its child’s `door_node` property because Blender can rename objects during assembly.

## Designs and hardware

- `Standard_leaf` has the same panels and knobs on both faces. Its handle is on local negative X. The kitchen door in the hall hinges on the right. The kitchen to dining connection follows the knob side shown in background 037 when viewed from dining.
- `Standard_plain_leaf` omits both knobs and their backings for the cellar entrance in background 010.
- `Standard_frame` scales with the opening. The triangular `Entrance_transom` retains its original width and height and follows the depth of the front casing.
- `Pool_leaf` carries the screen, white rails and a positive-X handle on both faces. The blue `Pool_frame` stays behind its rails. The reinforced `Security_leaf` and `Security_frame` reproduce the landing door from background 011. Both pairs use natural dimensions. The screen and security panel sit 4 mm above the floor. The 20 cm security frame starts at the threshold. The panel center sits 34 cm inside the hall so the wheel and raised bars clear the frame throughout the swing.
- `Concealed_leaf` uses the red panel and paint blotch from background 027. Its black return continues through to the ladder shaft.
- `Grating_leaf` uses the existing porch frame. The crawl action requires it fully open.
- `Dungeon_leaf`, `Lab_leaf` and `Metal_leaf` use the original colors from backgrounds 004, 030 and 031. `Dungeon_reinforced_leaf` is the distinct left-hand door from 004 with nested panels, twin crossbars, keepers and padlocks. These locks are scenery.

## Mechanical relief

`designs.py` defines source-aligned profiles for the landing security door's
crossbars, keypad case, wheel/lever and bolt heads, the dungeon door's locking
bar, wheel and keeper, the lab door's display, wheel and fasteners, and the plain
metal door's handle. The double-barred dungeon door also has raised nested
panels and hinge plates beneath its existing solid bars and padlocks.

The plain metal door uses only the gray door area of background 031,
`(378,18)-(391,109)`, excluding the blue floor and surrounding wall. Its core,
edges and both faces are gray metal. The handle and seams remain dark. The
handle relief is aligned to this corrected crop.

The lab door leading into the meteor room has a cyan metal core matching
background 030, including all four exposed edges; it does not use the blue core
of the reinforced security doors. Five blue floor pixels at the source crop's
lower-left corner are replaced by the same cyan metal continuation.

The original color runs form the front surfaces of these solid profiles, with
side faces at changes in depth and recessed dark seams. There are no image
textures, normal maps or additional runtime materials. Both faces receive the
same geometry. The deepest mechanisms project up to 19 cm beyond their original
artwork plane. Rebuild the
six rooms with these door designs (`connected_hall`, `cellar`, `dungeon`, `outer_lab`, `main_lab`,
`meteor_chamber`) after a kit edit to regenerate collision bounds and previews.

The door build additionally writes oblique `*_relief.png` close-ups under
`generated/previews/shared/`. The saved `.blend` retains the full library layout.
