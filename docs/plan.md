# Borough: plan

Borough is a small city builder for phones and desktops, made with Sindri. It
belongs to the broad family of pocket city builders without copying any of
them: its own rules, its own look, its own pressure.

## The game

You run a borough. You lay roads and zone the land beside them for **homes**,
**shops** and **works**. A zoned lot grows a building when its zone is wanted,
and keeps growing, up to three sizes, while it still is:

- homes are wanted when there are jobs to fill;
- shops are wanted when there are residents to serve;
- works are wanted when there are workers.

Money comes in every month from residents and jobs; roads and lots cost upkeep.

### What is at stake

**The council votes every winter.** Approval moves each month towards what
residents think of the borough: whether there is work for everyone, whether
there are jobs nobody fills, whether smoke from works drifts over their homes,
whether the council is in debt. Under half at the vote and you are out, and the
borough starts again.

This is the pressure that keeps Borough a game rather than a toy: a builder
with nothing to lose is the trap Causeway's voxel builder fell into. The vote
gives every placement a consequence you can read (the approval figure, the
wanted arrows) and a deadline you can see coming (*Vote in 3 months*).

The rule is a proposal and the numbers are first guesses. Balance is open (see
*Stages*); the shape of it, a yearly vote on how residents feel, is the part
worth keeping unless play shows otherwise.

### Controls

| | Touch | Desktop |
| --- | --- | --- |
| Build with the selected tool | tap, or drag a straight line | click or drag, or arrows then Enter |
| Ask what a place is | Look tool, tap | Look tool, click; or 1 then Enter |
| Pan | two fingers, or drag with Look | right-drag, WASD, or drag with Look |
| Zoom | pinch | Q / E |
| Choose a tool | dock | dock, or 1 to 8 |
| Fast-forward | the speed chip | the speed chip, or F |
| Council report | tap approval | click approval, or R |

A drag paints along whichever axis it went further in, like a ruler, with a
white frame on each cell the tool will change and a red one where it cannot
or where the money runs out; the toast shows the line's cost as it grows.
Every result and every refusal is said in the toast. The Look tool opens a
card saying what a place is and the one thing that matters about it next:
why it is not growing, or what it is doing to the vote.

Every control works with a thumb on an upright phone: the toolbar sits along
the bottom, the status along the top, and the HUD lays itself out again every
frame, so turning the phone or resizing the browser keeps it whole.

## What it proves in Sindri

Borough is an external project, not one of the engine's showcases, but it
finds gaps the same way they do, by trying to be a good game, and every gap is
closed in the engine as a general capability, never shaped around Borough.
What it exercises:

- **Many placed models**: a built-up borough is hundreds of model instances.
  `assets/stress.scene` is the worst case.
- **Touch-first 3D input**: picking cells through the pointer ray, taps that
  are not drags, pinch zoom, a HUD for any screen shape.
- **A simulation in Decay** over a grid of hundreds of cells, every frame.
- **The browser export on phones**, deployed to GitHub Pages from `main`.

## Engine gaps found so far

`docs/working-with-sindri.md` is the full report on building Borough with
Sindri; this list is the short form.

1. **3D draws are not instanced or batched.** A full borough draws every
   building separately. This is the first engine work Borough asks for, and it
   would help every 3D game. Measure with `stress.scene` before and after.
2. **A script reaches a prefab only through an exported field.** The City
   script carries 38 `@export let …: Prefab` fields, one per model, and long
   if-chains to choose among them. A list of prefabs as one export, or
   spawning a project prefab by path, would make the catalogue data rather
   than code.
3. **`decay-lsp --check a.decay b.decay` from the project root** reports a
   `state Game` member declared in a sibling file as unknown, while
   `--check .` and the runtime both see it. A checker bug.
4. **No way to change an entity's model from Decay.** Growing a building
   despawns it and spawns its next size. That works, but an upgrade animation
   or keeping the same entity would want the model settable.
5. **`text-align` does not move a single line within a wider box.** It
   places lines within the text block, and the block is centred by its
   anchor. Borough sizes left-aligned lines to their words instead.
6. **Shared `state` cannot hold text.** Words go straight into elements by
   id, which is fine, but a board value per message would make tests and
   views simpler.
7. **Weave cannot change an image's picture**, so an icon that depends on
   state is two elements, one shown at a time.

## Stages

1. **Done: first playable.** Roads that join up, three zones, growth to three
   sizes, money, approval, the yearly vote, a restart, touch and keyboard
   controls, a HUD for any screen, the generated catalogue, headless play
   tests, the browser build on Pages.
2. **Done: the interface and the feel of building.** A Weave interface
   written like a web app (top bar, tool dock with costs and demand meters,
   toasts, an inspector card, the vote as a dialog) that rearranges itself
   for phones upright and on their side; drag to paint lines; two-finger
   pan; the Look tool. Still to do: play the Pages build on real phones and
   fix what the thumbs find.
3. **Done: readable stakes.** Approval is five named factors (work for
   everyone, jobs filled, clean air, a council in credit, a growing town)
   that the council report shows as signed points with the biggest worry in
   words; smoke clouds float over spoiled homes and pins over lots with no
   road; money shows its monthly flow and approval its trend; the vote's
   dialog names the reason. First balance pass: taxes and upkeep tightened
   so money stays scarce for the first years. Balance stays open: growth to
   the third size, and what money is for once parks and power exist.
4. **Done: parks, power and saves.** A zoned lot grows only within six
   streets of a power plant ($100, $3 a month, and smoke for two streets
   like works); a yellow bolt floats over lots out of reach. A park ($30)
   lifts approval by up to ten points for the share of homes within two
   streets of one. The borough is saved as it changes (the land as one line
   of text, two digits a cell) and restored when the game opens; New borough
   clears it. Economy retuned so a careful first year with two plants stays
   in credit. Next services: a water tower, schools.
5. **Done: looks, life and textures.** A lake in one corner (nothing is
   built on it, and homes beside it count as near a park) and copses that
   building clears; buildings that rise with a little overshoot when they
   grow; cars that keep left, turn at junctions and double back at dead
   ends, more as the borough fills; a 90-second day (faster on fast-forward)
   with a golden hour, cool moonlight, and windows that glow faintly once
   the sun is down. Generated textures: grass, asphalt, paving, brick,
   plaster, roof tiles and concrete, as soft greyscale detail under each
   material's colour. Still to do: streetlights, seasons, sound.
6. **Done: first feedback from a real phone.** Messages drew under the top
   bar's numbers, and the top bar overflowed when its text came out wider
   than in headless captures: overlays now draw above the bars, the
   upright-phone top bar is three fixed rows, and every message fits a
   phone. Lots sat idle with no explanation, and growth stalled for good
   near 85 residents, because homes only wanted the jobs that existed and
   jobs only wanted the residents who did. Homes now want a quarter more
   residents than jobs plus a few who would come anyway (more with parks);
   the second size comes at 24 residents, not 40, so seven cottages can
   grow; a "…" bubble floats over a lot waiting to be wanted, and every few
   months a toast says what would unstick it ("4 home lots wait for jobs:
   zone shops or works", "Homes are wanted: zone more"). Still open: money
   piles up once a borough stops expanding.
7. **Instancing in the engine,** measured on the stress scene, then a bigger
   land.

## Assets

Every model is generated by `tools/buildings.py`: three zones, three
densities, two variants each, sixteen road tiles (one per neighbour mask, so
none is ever rotated), three lot plates, a cursor and the land. Colours come
from one palette. CI renders `assets/review.scene` so every pull request that
changes a building shows it.
