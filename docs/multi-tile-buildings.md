# Multi-tile buildings

## Goal

A zoned area can develop into individual small buildings or combine adjacent
cells into a single larger building, as in the spirit of Pocket City. Services,
parks and landmarks can also occupy more than one cell. Both types must be
understandable, editable, saved reliably and comfortable to place on a phone.
The first playable implementation supports two-cell and four-cell zoned
buildings, plus a 2 × 2 hospital; further improvements are listed below.

## Footprints

| Footprint | Zoned examples | Placed examples |
| --- | --- | --- |
| 1 × 1 | cottage, corner shop, workshop | tree, small playground |
| 1 × 2 or 2 × 1 | terrace, apartment house, larger shop or workshop | small clinic, garden |
| 2 × 2 | apartments, supermarket, office, factory | school, hospital, park, town hall |
| Larger, later | larger developments where a map can support them | stadiums and landmarks |

Dimensions are in grid cells, not density levels. Both orientations of a
2-cell footprint must work. Art should occupy its actual footprint with an
appropriate frontage, rather than a 1-cell model scaled into a larger shape.
The catalogue needs distinct, readable buildings for every supported kind and
size. Keep art deterministic and measure its rendering cost on target devices.

## Zoned growth and player choice

- The player still paints homes, shops and works onto individual cells. Adjacent
  eligible cells of the same zone can become one larger development. A building
  is one object occupying its whole footprint, not several neighboring buildings
  that merely look alike. Same-zone cells can also remain separate 1 × 1 lots.
- Eligible cells must be in bounds, have compatible zoning, be free of roads,
  water, services and other incompatible property, and satisfy the building's
  road access, utilities, demand and growth requirements. Do not grow through
  blockers, combine diagonally, or consume an occupied lot without a clearly
  communicated redevelopment rule. A planned building's frontage must face a
  road that actually serves its footprint.
- Offer a simple lot-size preference on zoning or for an area: small only,
  up to 2 cells, up to 2 × 2, or automatic. Keep the default accessible and
  allow the player to preserve existing small neighborhoods. This preference
  limits the footprint; it is not a demand for all lots to grow immediately.
- Choose eligible candidates in a deterministic, documented order; avoid
  favoring one rotation unfairly. Prefer preserving existing development over
  silently replacing it. Explain why an area cannot form a larger lot.
- Larger buildings contribute residents, jobs, taxes, upkeep, pollution,
  service needs and growth progress **once per property**, based on its type,
  footprint and level. Adjust capacities deliberately rather than counting one
  full building per tile. Demand and coverage must agree with the inspector.

## Larger placed buildings

- Each catalogue entry defines width and depth, cost, frontage and applicable
  road/utility requirements. Rotate asymmetric footprints before confirmation.
- Preview every occupied cell and the total cost, and explain out-of-bounds,
  occupied, water, terrain and access conflicts. Do not charge for a rejected
  placement. Show service reach from the actual complete footprint, with a
  clear, documented coverage rule; do not pretend it follows roads if it does
  not. Allow cancellation and camera panning while the preview waits.
- Keep existing 1 × 1 services and saves usable. Add larger variants as actual
  new catalogue entries with appropriate visuals and effects; do not silently
  expand an existing building underneath neighboring property.

## One property, many cells

- Store an unambiguous anchor, footprint, orientation, building type, level,
  visual variant and per-cell ownership. Every occupied cell resolves to the
  same property. Validate bounds, overlap, type, anchor and shape before use.
- Tapping any occupied cell opens the same inspector and highlights the entire
  footprint. Show its size, occupants or jobs, requirements and access.
- Clearing or replacing any occupied cell targets the whole property. Preview
  its complete footprint and the full cost before confirmation; never leave
  orphaned cells. Re-zoning or drawing a road over it follows the same explicit
  whole-property rule. Preserve the existing explicit Build confirmation.
- One undo restores the complete prior property, underlying zones, orientation,
  simulation state and money, including operations involving multiple lots.
  No intermediate state may create duplicate buildings or mismatched occupancy.
- If road or utilities are lost, keep the building in place and explain the
  missing requirement; resume growth when restored. Resolve orientation
  deterministically if several roads qualify, favoring an existing frontage
  when it remains valid so buildings do not turn unexpectedly.

## Persistence and compatibility

The current `borough.land` has two characters per cell and cannot express
property ownership. Introduce a versioned save representation for properties,
preferences and dimensions before multi-tile properties are written. Load the
existing numeric/letter-kind format as independent 1 × 1 properties without
changing their appearance, population, cash or progression. Persist all
properties and the player's size preference through restart.

Validate length, version, anchors, references and overlaps before replacing a
loaded city. Keep the previous recoverable save until a new write is complete;
handle corrupt or unsupported saves explicitly rather than silently turning
unknown data into empty land. Test migration, repeated round trips, interrupted
or malformed writes, undo followed by save, and all supported footprints.

## Current implementation and remaining work

The Zones tray lets the player choose a maximum of one, two or four cells.
Compatible vacant zones can develop into a two-cell or 2 × 2 property; the
first release keeps those buildings at one growth stage. A 2 × 2 hospital is
available at City. Existing towns retain their single-cell default. Inspecting
any member resolves to the property, clearing a member clears the footprint,
and undo and versioned save/reload restore it. Zoning skips occupied non-zone
cells; roads and other buildings may replace zones, including a developed
multi-cell property. A replacement preview marks the affected property.

Further work: make larger buildings grow through additional visual stages,
add more service and landmark footprints (including an asymmetric placed
building and rotation controls), improve per-property selection highlighting,
and broaden migration, malformed-save and map-edge testing. Measure model and
simulation performance on actual phones and expand the visual catalogue.

## Implementation order

1. **Ownership and saves:** introduce the versioned model and migration while
   preserving existing 1 × 1 behavior. Prove old saves load unchanged, writes
   round-trip, and a malformed new save cannot destroy the recoverable copy.
2. **Footprint-aware editing:** shared occupancy, picking, whole-building
   selection, placement validation, costs, clear/replace and complete undo.
   Cover 1 × 2, 2 × 1 and 2 × 2 with behavior tests before enabling new growth.
3. **Catalogue and placement:** generate and inspect distinct multi-cell
   models, integrate rotated previews and placeable larger services. Verify the
   generator, scene and prefab contracts and check phone/desktop captures.
4. **Zoned growth:** combine eligible vacant zones into 2- and 4-cell lots,
   orient them to access, enforce size preferences, count each building once,
   and explain blocked growth. Start with a small set of buildings per zone.
5. **Balancing and polish:** test real mobile gestures, menus, costs, saved
   towns and rendering at representative scale; expand the catalogue only
   after measured performance and player feedback.

## Acceptance scenarios

- A road and suitable adjacent home zones can produce 1 × 2, 2 × 1 or 2 × 2
  buildings; equivalent rotations and all four road directions work.
- Incompatible zones, unserved cells, water, map edges, existing properties and
  insufficient demand never produce overlapping or inaccessible buildings.
- The chosen size limit is respected, and small-only neighborhoods stay small.
- Inspecting or clearing any tile selects the same complete building; undo and
  save/reload restore the footprint, residents/jobs and costs exactly once.
- A 2-cell service rotates correctly, its entire placement preview is accurate,
  and occupied/out-of-bounds placements cannot charge or overwrite anything.
- Existing towns load as before, including older digit-only kind encodings;
  unsupported and damaged saves are detected without overwriting recoverable data.
- Play tests cover new growth, direct placement, replacement, demolition, undo,
  road loss, reload, and phone-oriented interactions; generator and visual
  tests cover every footprint and orientation.
