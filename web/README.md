# Maniac Mansion — local house walkthrough

This local first-person walkthrough covers 34 room units. It starts at the front exterior. The browser loads nearby rooms and shared door and ladder kits on demand. Lighting and soft shading are baked into the models.

## Run

From the project root:

```bash
./walkthrough.sh
```

Open **http://127.0.0.1:5174/**. The first run builds if needed; subsequent runs serve `web/dist/client/` using Node's built-in HTTP server. Node 22.13+ is needed for building. A finished `dist/client/` can also be served by any ordinary static web server without Node or npm.

`PORT=8080 ./walkthrough.sh` selects another port. Stop with Ctrl+C.

The build uses Vite and React directly. No OpenAI Sites plugin, hosting configuration, or hosting account is required.

## Controls

- Walking starts automatically when the room loads.
- The controls hint appears only on desktop and disappears after 3 metres of actual walking.
- Click the scene to capture the mouse, or drag to look.
- **WASD** walks; the **mouse** looks around. Hold either **Shift** key to move twice as fast (5 m/s instead of 2.5 m/s). Release it to return to normal speed. Ladder and crawl animations keep their normal speed.
- **Arrow Up/Down** walk, **Arrow Left/Right** turn.
- **Esc** pauses and releases the mouse; click or tap the scene to continue.
- **R** returns to the initial viewpoint.
- If mouse capture is unavailable, drag to look instead.
- On touch devices, touching anywhere on the left half creates a floating joystick at that point. Deflection controls direction and speed; releasing stops movement and hides the stick. Swipe on the right half to look, independently of the movement thumb. Right-side taps and the contextual action button still interact with doors and ladders. Cancelling a touch, pausing, resizing or resetting clears the stick.
- **Original** shows the current room’s reference artwork. Desktop uses a small preview with optional enlargement; mobile opens a modal overlay. Modal viewing pauses and clears movement, then resumes on close if exploration was active. The hall switches to background 011 on the landing, and the pool switches to 002 when drained. Extra references are selectable. Images load only when opened.
- The GitHub icon and link at the top right open the repository in a new tab and pause the walkthrough.

The curved staircase connects the entrance hall to the upstairs landing at 3.36 m. Walk around the gallery and look down into the entrance, then return along the same stairs. Walking uses a 24 cm radius, room limits, furniture and trim bounds, stair rails and continuous stair surfaces. Unassigned doors remain boundaries. Exploration has no jumping or gameplay.

## Edit and build

```bash
./walkthrough.sh dev       # development server on 127.0.0.1:5173
./walkthrough.sh build     # regenerate static output after edits
```

The interface lives in `web/components/walkthrough.tsx`. See `web/lib/rooms/` for floor and furniture checks and `web/lib/house/` for transforms, movement, collision and rendering. The `prebuild` and `predev` scripts validate `house/layout.json`, each `room.json` and the generated room manifests before creating the browser catalog and adapter registry.

The hall asset is `./models/connected_hall/connected_hall_v6.glb`, losslessly compacted from `generated/models/rooms/connected_hall_v6.glb`. The current room space and connected neighbors load independently. Doorway portals isolate overlapping rooms, with views up to three doors deep; pool and garage share a continuous space. See [portal architecture](../docs/portals.md) and [the architecture guide](../docs/architecture.md).

The viewer uses sRGB output and no tone mapping, preserving the baked appearance. The 3D view renders only when the camera or room space changes, an animation advances, assets load/unload, or the viewport resizes. Standing still does not redraw the scene, even while exploration is active. The input/update loop continues so movement and interactions can respond immediately. At higher screen densities, rendering is capped at 1.5× device pixel ratio.

## Validation

With a local server running:

```bash
cd web
npm run typecheck
WALKTHROUGH_URL=http://127.0.0.1:5174 npm test
```

Playwright uses `CHROME_BIN` if set, then `/usr/bin/google-chrome` if present, then its installed Chromium. To install the latter, run `npx playwright install chromium` from `web/`. The suite covers actual model geometry, gzip downloads, portal rendering, desktop navigation and emulated mobile routes. Touch tests drive the floating stick, look gestures and contextual actions. Screenshots go to `web/test-results/`. Software rendering and emulated touch cannot establish physical phone performance.

The optional feature-detected WebMCP position-read/reset tools share the interface's state. Native WebMCP support was unavailable in this environment; the walkthrough does not depend on it.

For catalog, optimizer and Blender scene checks, see [local verification](../docs/rebuilding.md#local-verification).

## Hosting under any server folder

Build once with `./walkthrough.sh build`, then upload the contents of `web/dist/client/` to any server directory. The same output works at `/`, `/maniac-mansion-3d/`, or `/games/mansion/` without rebuilding or configuring a URL prefix. JavaScript, CSS, the favicon and room-model downloads all use relative URLs.

Use a directory URL ending in `/` (ordinary static servers redirect to this form), or open `index.html` explicitly. Query links such as `?room=kitchen` work in either form. The local server preserves query parameters when redirecting a directory URL. HTTP/HTTPS hosting is required; opening the files directly with `file://` is not supported.

The build uses Vite's React plugin and exports directly to `dist/client/`. There is no server-rendering or export-rewrite step. Blender generation and the prebuild/predev room synchronization remain unchanged.

After building, run `cd web && npx playwright test tests/relative-hosting.spec.ts` from the project root to check one output at all three URL depths. The test starts an isolated temporary static server and checks model loading, movement, doors, refreshes, direct index links and directory redirects.

## Connected living room

Open http://127.0.0.1:5174/?room=hall for the hall, or http://127.0.0.1:5174/?room=living_room to start in the living room. Room assets load independently. Walk through the hall’s right-side doorway, or return through the living room’s left doorway. The same staircase continues upstairs to the landing. Doorway crossings are blocked until the neighboring asset is ready.

The default start is now the exterior approach. `?room=front_exterior`, `?room=hall`, and `?room=living_room` choose starting positions in the same assembled house. Climb the porch steps and open the front double doors to enter the hall. Exterior and hall/living-room assets retain independent downloads and collision definitions.


## Door controls

Aim at the nearby front double doors or hall/living-room door and press **E**, click while in mouse look, or tap the door / contextual button. Doors start closed, swing smoothly, and pause before hitting the walker. Unconnected doors stay closed. Reset position preserves door state; reloading the page resets it.

The loader creates the named hinges for the shared moving leaves from each room manifest. Static room shading remains baked, and the browser adds no real-time shadows or GI. See `lib/house/doors.ts` and `lib/house/door-view.ts` for the reusable behavior.


Use `/?room=kitchen` to start in the furnished kitchen. From the hall, use the door left of the staircase. Open the far door to enter the dining room.


## Shared door assets

The 34 room models share `/models/shared/standard_doors_v1.glb` and `/models/shared/ladder_v1.glb`. The door kit provides reusable leaves and frames, including special designs. The owner selects the hinge side and the builder mirrors the handle with the leaf. The two jambs and head extend through both walls in the room models, with matching wood, metal or black finishes.

Moving leaves reuse the kit geometry and materials. The loader batches static frames and ladder parts per room. Only rooms that use a kit request it. Unloading a room keeps the kit cached and retains interactive door state. A room waits for its door assets before allowing entry. See [door authoring and lifecycle](../shared/doors/README.md).


Use `/?room=dining_room` to start in room 037. The pantry door at the far end opens into room 036.

Pantry room 036 is connected beyond dining at `(-0.82,41.7,0)`, yaw `pi/2`. Its rear blue mesh door now opens onto the pool deck. See [the pantry package](../rooms/pantry/README.md).

Pool deck: `/?room=pool` starts outdoors beside the filled pool. Open the pantry mesh door to reach it from the house. Use E/tap near the edge to drain or refill. Draining exposes the walkable basin and enables the far-rim ladder; refill is available only from the deck away from the ladder. The deck and basin remain one room with static baked lighting.

The [garage and forecourt](../rooms/garage/README.md) connect through the far pool fence opening. The room label and reference change at the shared boundary. Room 016 includes an outdoor approach, a parked car and the floor hatch to the meteor chamber.

The [library and landing-floor rooms](../docs/first_floor.md) are furnished. All interactive doors start closed. The upper storey connects through the windowed hall and upper corridor. The library spiral staircase remains deferred.

### First-floor verification

```bash
npm run typecheck
npx playwright test tests/first-floor.spec.ts tests/doors.spec.ts tests/door-frames.spec.ts tests/door-knobs.spec.ts tests/shared-assets.spec.ts
npx playwright test tests/portal-rendering.spec.ts
WALKTHROUGH_URL=http://127.0.0.1:5174 npx playwright test tests/downloads.spec.ts tests/door-knobs-browser.spec.ts
```

The geometry checks exercise navigation, clearances and door reuse. The portal fixture starts its own Vite server and checks the rendered doorway joins. The last command needs a running local build for HTTP downloads and keyboard interaction from the hall, kitchen and dining room. These browser checks cover desktop Chromium. `scripts/preview_first_floor.py` renders the assembled doors and room connections from the current baked Blender scenes.

The five [ladder portals](../docs/ladders.md) connect lower rooms to upper hatches. Approach and face the ladder, then press E or tap the climb action. The pool has a separate ladder that works when the basin is drained.
