---
name: isometric-illustration
description: Draw an isometric illustration for a post on this blog in code, not with an image model. People (with detailed faces, clothes that sit on the body, and poses from walking to jumping, squatting, sitting and lying down) and the places and machines around them (a market, a station, an office, a food stall, a street, a power plant, a substation, a house, a city block) on a 30-degree grid, with smooth curved shapes, soft shading and ink outlines in the blog's palette and exact 3D layering, built object first (each object crafted on all sides from a library, then placed and turned in the scene) and published as a matched pair of SVGs for the dark and light themes (plus an optional compact MP4 or looping GIF and a WebP card). Use when Adjie asks for an isometric picture, scene, diagram or animation, or when a post needs a picture of a place or a system with several people or objects, exact counts or layout, or a version for each theme. For one person doing one action, an editorial picture or drawn people on a photo, use editorial-illustration.
---

# Isometric illustration

Drawn with code, object first. Every thing in a picture (a bench, a cart, a shop house, a
pylon) is an **object**: built once in its own space, with detail on every side, checked
alone from four sides, then **placed** in the scene with a position and a turn. People
stand or sit on the **anchors** objects offer (a seat, a counter, an ATM), and cables run
between anchors. The parts of an object still sort one by one against everything around
them, so a placed object sits *in* the scene instead of being pasted on top of it.

`scripts/iso.py` is the engine (`smooth.py` its curves and shading), `scripts/models.py` the
object library, `scripts/motion.py` and `scripts/gif.py` the animation, `scripts/sheet.py`
draws objects alone, and `scripts/render.py` draws a scene file
`_illustrations/<prefix>-iso-<subject>.py` (Jekyll skips folders that start with `_`, so it
stays in git, unpublished), checks it and publishes the pair. No API key, no cost, and the
picture can be changed and redrawn exactly.

```
brief -> the objects (library, or new ones checked on sheet.py) -> arrange on the plan
      -> render.py --out (look, fix, repeat) -> render.py --publish [--card] -> the post
```

## Which illustration skill

| | editorial-illustration | isometric-illustration |
|---|---|---|
| Shows | one person doing one action (wikiHow), people in a real place (live-action hybrid), or the section's point: a metaphor, a caricature, a mood, a slogan (Tempo, Summer flat, Renaissance collage) | a place or a system: several people, buildings, machines, flows |
| Made by | an image model (needs a key, costs money) | code in this skill (free, exact, editable) |
| Output | one WebP that carries its own background, in one of five styles | an SVG pair that follows the reader's theme, optional MP4, GIF and WebP card |
| Words in the picture | a short quoted phrase at most (a speech bubble) | none: labels go in the caption or the prose |
| Best for | a step, a habit, a feeling, satire, an argument, a big theme, a social card | how something works, where things are, how many, a before and after |

## The look (non-negotiable)

- **Grid first.** Scenes sit on the isometric lattice (30-degree axes, no perspective).
  Still scenes snap placements and boxes to a 1/20 sub-grid. Models keep exact measures.
  Animated scenes and their posters keep fractional positions so slow motion can glide.
- **Objects carry craft**: goods on shelves, doors, windows and sills, wheels, lights, seams,
  vents. Every face that can be turned into view gets 2 to 4 marks. A bare box is unfinished.
- **Characters** are adults about 3.5 heads tall with rounded, tapered limbs, a smooth head
  with a painted face (eye whites, irises, lids, brows, a modelled nose, lips, ears), hair
  with volume, and clothes that sit on the body (sleeves with hems, a shirt over or tucked into
  the trousers, a hijab draped over the shoulders). Joints bend, so people can walk, run,
  jump, squat, kneel, sit on a seat or the floor, and lie down (`references/characters.md`).
  Vary skin, hair and outfit; use local dress where it fits (batik, hijab).
- **Smooth finish:** a clean ink outline (no wobble), curves that are real curves, and light
  from the upper left. Flat faces take one of three tones (top lightest, right darkest); a
  curved body (a head, a shirt, a car, a pot, a crown of leaves) takes one soft gradient that
  follows its form. Use one `tube` chain for a continuous wash of light across a bent
  limb. Ground raised objects with a soft `shadow_poly` footprint. Keep flat faces flat.
- **Borders follow the form, not the construction.** A thing modelled from several boxes but
  meant as one piece (a hijab, a head of hair, an arm, a tree's crown, a cushion) goes inside
  `with s.outline():` (`m.outline()` in an object): the ink runs only round its outer
  silhouette and where it meets other things, and its own seams and creases are left to the
  shading. Hard, separate parts (bench slats, a car's cabin, shoes) keep their own borders.
  A person is one soft outline group (`outline(key, soft=True)`): ink on the outer
  silhouette only, a thin line in a darker shade of its own colour where one part passes in
  front of another (it fades in with the distance between the two), and no line where hair,
  garments and skin meet.
- **Palette** = the blog's design tokens, by role name (`references/palette.md`).
- **No text in the art.** Signs use bars and dots. One pair serves both languages.

## Themes

The blog's dark theme is the default `:root`; light is `:root.light`, a class set before
first paint. So the art ships as two files and CSS in `assets/css/blog.css` shows the one that
matches (`references/blog-embed.md`).

| | dark (default) | light (`:root.light`) |
|---|---|---|
| page ground (`--bg`) | `#0F1728` | `#F0F4FF` |
| SVG background | transparent | transparent |
| outline | near-black `#060A14` | navy `#14203A` |
| "white" objects | mid slate `#3A4B6B` (never near-white) | `#FFFFFF` |
| shadows | black 35% | navy 10% |

## Workflow

1. **Brief.** In the post plan when the post goes through `ai-assisted-blog-post`: what the
   scene shows and why the post needs it, the objects that make it read, who is in it and
   what they do, still or animated, the section it goes in, the alt text in each language.
2. **Objects.** List every object the scene needs and take each from the library
   (`references/models.md`; `sheet.py --catalog` draws them all). For one the library lacks,
   build it as a function in the scene file, or in `models.py` if other posts will reuse it,
   following the conventions in `references/models.md`. Draw it alone from four sides:
   ```sh
   python3 .claude/skills/isometric-illustration/scripts/sheet.py _illustrations/<name>.py:<model> --out <scratchpad>/iso
   ```
   Look at both themes and all four sides, fix it until every face reads and the sheet
   reports 0 parts passing through each other. Only then use it.
   For a person the library lacks (a pose, a hair style, an outfit, a held thing), extend the
   rig in `scripts/people.py` following `references/people-rig.md`, and check it alone:
   `sheet.py person --kw pose="'kneel'" --unit 80 --out <scratchpad>/iso`.
3. **Arrange.** Sketch the layout in cells (x runs lower right, y lower left; back walls at
   x = 0 and y = 0, the front open). Write `build(s)` in
   `_illustrations/<prefix>-iso-<subject>.py` with `TITLE`, `DESC` and `UNIT`: the ground,
   then `s.place(model, x, y, rot=...)` for each object (rot 0 shows its front at the lower
   right, 90 at the lower left), then people with `s.person_at(obj.anchor("seat"), ...)` or
   `s.person(...)`, then cables between anchors. Start from the closest example in
   `scripts/examples/`:
   - `street_corner.py`: shop houses, an ATM, a house, a food cart, a bench, a car and a
     scooter, people on anchors (the showcase for the library)
   - `supermarket.py`: a room (floor and walls in the scene) with placed shelves, fridge,
     crates, counter and trolley
   - `food_stall.py`: a small scene; a mirrored, turned cart; a seat turned to face it
   - `power_grid.py`: an object made in the scene file (`plant_building`), library power
     objects, wires from anchor to anchor
   - `rainy_stall.py`: an animated scene that stays in place: rain, steam, a waving child,
     people who breathe and blink
   - `train_station.py`: an animated loop with things that travel: a train out of a tunnel,
     walkers whose feet stay put, scene-made canopy and panels, library benches
   - `characters.py`: every hair style, outfit, facing, arm pose, whole-body pose (run, jump,
     squat, kneel, floor, lie, sleep) and held thing
4. **Render to the scratchpad:**
   ```sh
   python3 .claude/skills/isometric-illustration/scripts/render.py _illustrations/<name>.py --out <scratchpad>/iso
   ```
   It prints the layering report and writes both SVGs, `<name>-pair.png` (both themes),
   `<name>-plan.png` (a top-down map of every object, person and anchor on the grid, for
   spacing and turning) and `<name>-gridcheck.png`.
5. **Look before publishing.** The plan first: objects where you meant them, people clear of
   each other, nobody standing in a doorway or on a kerb. Then the pair, zoomed into the busy
   spots: faces, hands and held things, people at objects, wires at pylons. `check()` lists
   boxes that pass through each other, not people: look yourself that no limb goes through a
   table, a counter or another person. 0 parts passing
   through each other; every object turned so its detailed side shows; nothing important
   hidden behind something tall; dark as clear as light. Fix and render again.
6. **Publish.** `--publish` copies the pair to `assets/img/` and prints the `<figure>` to
   paste. Include the same animation flag you used for the final render. Write the alt text
   and any video labels in the post's language. If the scene is the
   post's lead picture, add `--card` and put the `thumbnail:` and `share_image:` lines it
   prints in the front matter, then mark the card's focus box (step 7) before
   `node _build/og.mjs`.
7. **Mark the card's focus box (mandatory for every `--card`).** The post cards, social card
   and share poster crop the card to other shapes around its box in `_data/focus.yml`. Follow
   `.claude/skills/editorial-illustration/references/focus-box.md` exactly: `--publish --card`
   prints the line to fill in; name the subject in its comment (the person or machine the
   scene is about, such as the cashier at the till or the transformer), box it alone, look at
   every crop with `python3 _build/focus.py --preview <scratchpad>/focus`, and finish when
   `python3 _build/focus.py` says OK. A scene drawn wide with its subject in a corner needs
   the box most; never box the whole scene.
8. **Run the checks in `CLAUDE.md`** and commit the scene file with the SVGs (and the card with its focus line),
   plus `models.py` if you added an object there.

## Layering: how it works

Every primitive is its own sortable unit, including each part of a placed object or a
person. For every pair whose drawings overlap on screen the renderer decides who is in front:
if their 3D bounding boxes are separated on x, y or z, the one that ends first is behind;
otherwise it intersects their projected faces and compares the depth of the two surfaces in
the overlap. The pairs are topologically sorted. This is exact for anything that does not
pass through anything else.

The author's part:

1. **Nothing passes through anything**, inside an object or between objects. `render.py` and
   `sheet.py` list every pair of boxes that pass through each other, and `--publish` refuses
   while any remain. Touching is fine: a thing resting on another starts exactly at its top.
   A thin shell round something (a glove on a hand, a cloth over a table) is settled with
   `s.layer(shell, over=[body])`.
2. **People keep clear**: about 0.05 from furniture, about 1 unit between people side by
   side; anchors already leave the right room. Walkers in an animation keep their own lane.
3. **Cables use `s.wire(a, b, sag)`**, split into short pieces; lattice members may be single
   lines (lines meeting at a joint never fight).
4. **`group()` only for contents inside something see-through** (goods behind glass, in a
   wire basket): a group sorts as one unit, so it stays small.
5. **Cycles.** The report says how many cyclic overlaps were broken. 0 is normal; 1 to 3 where
   a cable crosses a lattice member, a wheel meets a fender or a sitting person's shirt meets
   their thighs are harmless; many at once means parts pass through each other somewhere (the
   report names them). In an animation they also flicker, so there they matter more.

## Composition: what reads

- Tall things at the back; a tall thing in front hides the scene.
- Turn objects so their detailed side faces the viewer (rot 0 or 90). Turn them away (180,
  270) only when what matters is behind them, such as the screen of a desk seen from the
  user's side.
- **Never park a solid object directly behind something see-through** (a pylon, a fence, a
  glass roof): it reads as sitting inside it. Move it sideways on screen (change x - y).
- Anyone under a roof or canopy is hidden by it in this view: keep people at the open sides,
  as the anchors do.
- Faces show only when a person faces `r` or `l`; `ul` and `ur` show their back, for people
  walking away or using something.
- The scene is the subject: pick objects native to the post's topic so the silhouette reads
  without labels.
- Scale, 1 unit = about 0.7 m: person 2.5, seat 0.6, desk 1.1, counter 1.3, door 3.0 x 1.3,
  storey 2.8, car 3.8 x 1.7 x 1.6, train body 3.0. People at `h=1.1` to `1.2` stay readable
  in a wide scene at unit 20; children are `h=0.6` to `0.8`.

## Animation

`build(s, t)` draws the scene at phase `t` in [0, 1). For the blog, use `--mp4` for silent
full-colour motion with a still SVG poster and reduced-motion fallback. Use `--gif` for
a self-looping image or when FFmpeg is unavailable. To compare both formats, pass both
flags. The renderer shares the same poses, framing and timing, then checks each encoded
file in both themes. For a final publish, pass just the format the post uses.

```sh
S=.claude/skills/isometric-illustration/scripts
python3 "$S/render.py" "$S/examples/train_station.py" --out <scratchpad>/iso --mp4
```

- **Exposure.** For each frame the renderer samples two poses across half a frame,
  wrapping through phase zero. `SAMPLES = 3` helps with fast, detailed objects like the
  station train. Each extra sample costs another scene render. Draft with
  `--samples 1 --width 500`, then check at the final size. Keep the camera still.
- **Everything is a phase.** A phase is a number whose whole part does not matter, so the loop
  closes when each phase rises by a whole number: `idle=t + 0.4`, `beat=4 * t`, `rain(s, area, t)`.
  Give people different offsets, or they breathe in step.
- **Cadence.** Set `FPS = 50` and `FRAMES = 150` for three seconds. MP4 alone also
  supports 60 fps. GIF uses a fixed delay in hundredths of a second, so 25 and 50 fps
  fit exactly. When exporting GIF, the renderer adjusts the number of frames to keep
  the duration close to the one requested. A joint export uses the GIF cadence for both.
- **Small steps.** What has sharp or fine detail (a train's doors and windows) moves at most
  about 5 pixels a frame, or it seems to glitter: give it more time or less way to go. Small
  quick things need soft ends and a length of several steps, as the drops of `motion.rain` have
  (`line(..., opacity=[(o, share), ...])` draws such a fading streak).
- **A walker's feet stay on the floor** only if the gait follows the distance:
  `d = 1.4 * seconds * t` and `s.person_center(x0 + d, y, z, facing="r", gait=d / stride())`
  (`stride(h)` for another height). About 1.3 to 1.5 units a second is a calm walk. Never
  animate `walk=` with a sine: that foot slides.
- **Nobody appears or vanishes in view.** What travels starts and ends hidden: a train in a
  tunnel, a walker behind a panel, a tree or a wall (the distance may then be any number of
  strides). Two walkers never share a lane at the same moment.
- **Everyone alive moves a little:** `idle=` for breathing, a shift of weight and a blink every
  loop; `beat=` for the arms of `wave`, `cheer`, `type`, `hold`, `phone` and `point` (a wave is
  about 0.75 s a swing). One or two people act, the rest only idle.
- **Props and weather:** `food_cart(steam=t)`, `motion.steam`, `motion.rain` (drops are lines in
  the scene, so they fall behind and in front of things; `floor=` gives a roof's height), and
  `motion.ease` and `motion.pulse` for doors, lights and lids.
- **Review the encoded output.** Check both themes. The report compares consecutive
  frames including the last to first. `glitter` measures how much change reverses one frame
  later. Compare the same scene, size and speed. A passing train will naturally score
  higher than a quiet scene. Investigate each `jump` or `flash` at the reported coordinates.
  Check layering, visibility and phase wrap before adding samples. With video understanding,
  sample the MP4 across the loop, then step through 8 to 12 consecutive frames around
  fast edges, occlusions and the seam. Inspect the results at display size as well.
- **Delivery.** Keep animations on the matching page ground. Use the theme pair and
  reduced-motion stills printed by `--publish` (see `references/blog-embed.md`). The default
  maximum width is 1000 pixels. Compare bytes per theme before reducing the width or
  removing fine detail.

## API (`scripts/iso.py`)

Scene and objects draw with the same calls: `box` (returns a handle), `tile`, `shadow`,
`shadow_poly`, `poly` (with `inside=` to draw only while facing the viewer), `line`, `wire`,
`tube` (rounded, tapered segments: limbs, pipes, hoses, a ball; several balls in one call make
one soft crown or bush), `cylinder` (with `bands`), `drum` (a round body on any axis with a
profile: a wheel, a pot, a tank), `tower`, `solid` (a smooth body lofted through rings: a car,
a cushion, a piggy bank), `paint(solid, face, shapes)` for details on a solid, `layer`,
`cloud`, `mark(handle, face, shapes)` (`face_mark` is the older form by world
coordinates), `outline` (one border round several parts; `new_outline()` gives a key to join
parts made in different places; `soft=True` for the three line weights a person uses),
`group`, `tag`. Scenes add `place`, `person`, `person_at`,
`person_center`, `tree`, `bench`, `check`, `plan_svg`; objects add `anchor` and nested
`place`. `scripts/models.py` holds the library and the helpers `wheel` and `around`;
`scripts/people.py` holds the character rig.

## Requirements

Use Python 3 with CairoSVG, Pillow and, for animation, NumPy
(`python3 -m pip install cairosvg "pillow>=9.1" numpy`). Only MP4 needs `ffmpeg` with
`libx264` on PATH. Rendering runs locally. Run `python3 tests/test-isometric-illustration.py`
from the repo root to check the renderer.

`references/related-work.md` notes what other isometric skills and engines exist and why
this one draws in code.
