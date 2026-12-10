# Voxel buildings: spike

Can buildings be modelled as voxel *volumes* (add, cut, paint, roof) at a fine
resolution, the way an architectural sandbox builds them, rather than as the
box-and-wedge meshes `tools/buildings.py` draws? This spike answers that for
Borough's twelve homes, without engine changes, and adds a browser editor that
writes the same format.

## What is here

- `tools/voxel.py`: the modelling kernel. A `Volume` at 32 voxels to a cell
  takes `add` (optionally with bevelled corners), `cut`, `paint`, `roof` and
  `dormer` operations and records them as a **recipe** (`borough-voxel/1`
  JSON). Roofs are height fields: a roof cell
  keeps its slab's true top and bottom planes, and the mesher cuts them to the
  cell, so a slope of any pitch is one flat plane, and eaves and gable rims are
  thin sloped boards rather than staircases. A roof cell's sides show the wall
  under it, so a gable is wall up to a clean roofline. Flat faces are greedily
  merged. Every mesh is closed: `tests/test_voxel.py` checks that each home,
  bevel and dormer leaves no open edge.
- `tools/voxel_buildings.py`: the twelve homes (cottages, townhouse pairs,
  flats) written as voxel programs with the same palette and seeding rules.
  It writes `assets/models/voxel/*.glb`, `assets/voxel-review.scene`, and
  `tools/editor/borough-voxel.json` (palette and every home's recipe). Any
  `designs/*.voxel.json` recipe is built into a model too.
- `tools/editor/index.html`: the building editor. Draw a rectangle on the
  ground or any face and pull it out or push it in; drag a roof over a block's
  top (gable, hip, shed or flat, any pitch, with overhang); point at a slope
  to set a dormer into it; bevel a shape's corners; paint; stamp windows and
  doors; remove any past operation; copy the recipe. Its volume
  and mesher are a port of `voxel.py` (change both together), so what it shows
  is what the game draws. Serve the folder (`python3 -m http.server`) to
  open it locally.

```bash
python3 tools/voxel_buildings.py
sindri render capture --scene voxel-review.scene --size 1600x1000 --steps "wait:0.1" --out voxel.png
```

The review scene puts the current homes in front of their voxel versions, and
a street with voxel homes on the near side of the road and the current models
facing them.

## Findings

- **Close up, voxel buildings win.** Recessed windows and doors, porches,
  bay windows, loggias, chimneys, overhanging eaves and true roof planes give
  real depth and shadow lines. The townhouse pairs (front gables, bays,
  porches) are the clearest improvement.
- **At the default game zoom the two read about the same.** Silhouettes and
  colour carry the picture there; detail of one or two voxels does not. Voxels
  are worth it for zooming in, variety and authoring, not for the default view.
- **Authoring is the real gain.** A home is 30 to 70 short operations, readable
  and diffable; the editor can open, change and save any of them, and a
  hand-made design builds with the generated ones.
- **Cost.** 450 to 1,000 triangles a house and up to 1,700 for the bevelled
  flats, against 380 to 1,300 for today's models. Roofs are drawn as whole planes: a column of roof cells
  becomes one polygon and coplanar columns merge into quads, and wall faces
  beside sloped cells merge into runs along the eaves. Across the 12 homes this
  took 29,300 triangles to 11,200 with the same surface area for every
  material.
- **Roofs meet in valleys.** Where two roofs share a cell they combine
  (higher surface wins at each corner, folded along the crease), so an L-shaped
  cottage gets a proper valley instead of the wing cutting a notch into the
  main roof.
- **Dormers** are one operation: pick the slope (N, S, W or E), the width
  along it, the front wall's plane and the eaves height. The kernel finds the
  roof under it, takes the walls down to meet the slope and back until the
  roof buries them (or to the ridge), lays a gable or shed roof that meets the
  main roof in valleys, and glazes the front. Match the main roof's pitch:
  then the valleys run along cell diagonals and stay straight; other pitches
  give a slightly ragged valley. Dormers are costly for now (cottage 1's adds
  about 360 triangles), because roof columns that hold two roof planes are
  drawn cell by cell rather than merged.
- **Bevels** cut a box's upright corners at 45 degrees, a voxel or more along
  each face (wedge cells, half a cube cut down the diagonal). Two voxels on the
  flats' corners, plinth, bands and parapet softens the blocks and reads at
  game zoom; one voxel on the townhouses is barely visible. They cost about 15%
  more triangles on the flats, mostly where floor bands break the chamfer.
- **Too much trim reads as white noise** at this resolution: painted frames,
  light plinths and cream sills made walls look white from the game camera.
  Sills in the wall's colour and no frames work better.

## Gaps and next steps

- Engine: bounded voxel assets with section meshing (one mesh per area, not
  per building), mesh-time AO for imported or voxel props (GLBs have no vertex
  colours today), and runtime edits. See the engine's *Reusable voxel asset
  authoring* row.
- Kernel: a cell holds one roof surface, so where one roof's eave rim sits
  above another's slope with air between, the gap is filled (in the roof's
  colour); invisible at game zoom, a tiny step up close. Merge roof planes
  in columns that hold two roofs, to bring dormers' cost down. Bevels are
  upright corners only; chamfered top edges can be made with a hipped roof
  op today.
- Game: nothing uses these models yet. Adopting them means swapping the
  prefab assets, deciding the zoom levels where detail pays, and measuring a
  phone with the stress scene.
- Editor: multi-cell lots exist but larger buildings are untested; no shop or
  works designs yet; snapping and symmetry would speed it up.
