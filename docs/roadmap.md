# Borough: development roadmap

Borough is a cozy, living miniature town builder for phones and desktops. Grow
at your own pace, make a place worth looking at, and keep playing without a
losing condition. A village is a valid destination, not a failed city. The
work below is ordered by player value and dependencies, not release promises.
See `plan.md` for the current game; update it as features ship.

## Principles and constraints

- Make building, inspection and correction clear on a phone as well as desktop.
- Explain simulation with its actual data. Avoid fake traffic or utility views.
- Decisions should have understandable consequences, not mandatory busywork.
- No premium currency, energy, real-time timers, forced disasters or daily
  login rewards. Goals are suggestions. Preserve the no-loss design.
- Respect existing cities: version and migrate saves before changing their
  structure. Test restore, undo, interrupted operations and deterministic
  generation. Keep a recoverable old save on migration failure.
- Preserve stable scene IDs and generated-file conventions in `AGENTS.md`.
  Engine changes are general Sindri capabilities, landed there first and
  adopted via a separate pin update.
- Test behavior through headless play and project checks; visually inspect
  desktop and both phone orientations, plus real touch/browser builds. Record
  performance measurements rather than assuming a bottleneck.

## 1. Build a town comfortably

**Outcome:** players can plan blocks without filling the map with roads or
wondering why land does not grow.

- [x] Let zones up to two orthogonal cells from a road develop. Direct roads
  take priority; use deterministic direction ties. A second-row lot may be
  reached only through a zoned first-row lot, not through water, a service,
  trees or empty land. Access is an abstraction, not a simulated driveway.
- [x] Use the same serving-road direction for growth, orientation, warnings
  and inspection. Refresh both rows after a road or intervening tile changes;
  avoid wrapping at map edges. Removing access does not destroy a building;
  it stops further growth and explains why. Existing saves remain readable.
- [ ] Test all four directions, map edges, disconnected roads, ties, blocked
  intermediates, changes and undo, first/second/third rows, saving and reload.
- [x] Show served and unserved planned zones before confirming, with a legend;
  allow zone-first construction and show reasons instead of silently refusing.
- [ ] Improve road and zone drawing, resizing, cancellation, costs, undo and
  replacement on desktop and touch. Review occlusion and accidental taps on
  portrait/landscape devices; include accessibility, readable contrast and
  non-color-only signals.
- [ ] Implement multi-tile zoned and placed buildings: 1 × 1, 1 × 2,
  2 × 1 and 2 × 2 to start, with larger special buildings when appropriate.
  See `multi-tile-buildings.md` for ownership, growth, player control,
  placement, editing, migration and acceptance tests. Deliver this as a core
  building feature; do not just stretch the existing one-cell models.

## 2. Make the simulation legible

**Outcome:** a player can understand a stalled lot and choose a response.

- [x] Show map overlays for road access, power, water, services, greenery,
  pollution and growth eligibility, using simulation data.
- [ ] Improve map contrast and add non-color cues across views.
- [x] Show existing and proposed coverage distinctly while placing a service;
  describe actual square-radius coverage, not road-network coverage.
- [ ] Make the chosen tool's footprint, cost and unmet requirements clear.
- [ ] Expand the inspector with current status, next growth requirement,
  service coverage, local influences and nearby jobs/demand where calculated.
- [x] Show current monthly tax income and upkeep in the borough report.
- [ ] Add budget trends and approachable help; validate values after build,
  remove, undo, growth and reload.
- [ ] Add onboarding that teaches roads, zones, power and inspection through
  optional goals, without forcing a single layout or blocking returning users.

## 3. A place with character

**Outcome:** a small Borough is attractive and recognizably its own.

- [x] Establish the first Scandinavian residential styles with painted timber,
  pitched roofs, cottage gardens and larger homes with shared yards.
- [x] Carry that style into early commercial streets, market halls, parks and plazas.
- [ ] Extend the generated catalogue with distinct, deterministic silhouettes
  and contextual variation; keep the catalogue and draw count within measured
  budgets. Regenerate assets and visually inspect variants and orientations.
- [x] Add automatic street lanterns, benches and planters to developed
  frontages, with gardens included on appropriate properties.
- [x] Show foundations and scaffolding as zoned buildings grow.
- [ ] Offer greenery, plazas, landscaping, building-style choice and control
  over unwanted redevelopment, so a village can remain a village.
- [x] Add representative pedestrians on developed sidewalks, with quieter
  nights and a separate visibility toggle.
- [x] Add calendar-driven seasonal scenery with its own visibility toggle.
- [ ] Add richer daily activity, location-aware ambient sound, and weather as
  independently switchable, measured additions.

## 4. Connected, understandable systems

**Outcome:** planning relationships matter without micromanagement.

- [ ] Improve local jobs, residents, shops and industrial pollution; make the
  reasons for demand and growth visible. Add land value only if it changes
  meaningful choices beyond existing happiness and pleasantness.
- [x] Model local power and water capacity, fuel and water sources, property
  loads, shortages, and recovery using the existing coverage areas.
- [ ] Design service capacities and evaluate separate utility networks before
  requiring connections.
- [ ] Add education and healthcare outcomes, local desirability and economic
  options incrementally; avoid redundant meters and measure player burden.
- [ ] Route persistent citizens' trips and summarize them in the Traffic view.
  Add congestion and accessibility once the routes and causes are inspectable.
  See the [citizen simulation proposal](citizen-simulation.md).
- [ ] Add road hierarchy, pedestrian/bicycle routes and buses when their effects
  are simulated; evaluate bridges, roundabouts, rail and ferries after terrain
  and network support. Do not imply decorative vehicles are individual agents.

## 5. Growth and creative freedom

**Outcome:** players can develop distinct settlements and keep multiple towns.

- [ ] Fill City and Big City progression with useful, distinctive unlocks;
  evaluate farms, markets, libraries, hospitals, offices, hotels and landmarks.
  Avoid arbitrary population gates or rewards that force a preferred style.
- [ ] Add classic and sandbox options: unlimited funds, unlocks and optional
  requirements in sandbox; keep calm, recoverable play in classic.
- [ ] Add city naming, multiple save slots, safe rename/delete/overwrite and
  export/import where platform storage allows. Version, validate and migrate
  saves, with round-trip and corruption tests before adding more map data.
- [ ] Develop organic suburban, rural, town-center, waterfront and industrial
  identities driven by actual surroundings, while allowing player direction.
- [ ] Add camera rotation, cinematic/photo mode and district names where useful;
  support UI hiding, accessible controls and reproducible capture.

## 6. Landscape and scale

**Outcome:** geography affects where and how a town grows.

- [ ] Benchmark stress.scene and representative cities on desktop and phone,
  including frame times, memory, draws, script and HUD costs; record baselines.
- [ ] Address measured Sindri rendering/API gaps upstream, including 3D
  instancing if measurements justify it. Optimize simulation and UI based on
  profiling, keeping cache invalidation and tests correct.
- [ ] Make map dimensions data-driven, then add seeded, reproducible maps with
  lakes/coasts/rivers, forests and terrain. Add expansion and water crossings
  only with clear construction, access, save and performance behavior.
- [ ] Evaluate 32, 48 and 64-cell maps against measured target-device budgets;
  do not promise 128 or a 2,500-resident milestone before proving capacity.

## 7. A community with identity

**Outcome:** residents and places become memorable without becoming chores.

- [ ] Prototype persistent households, jobs, car ownership and Follow through
  a resident's ordinary day. Extend it to life events and journals as described
  in the [citizen simulation proposal](citizen-simulation.md).
- [ ] Add optional local stories, festivals, neighborhood names and milestones;
  avoid fabricated claims of detailed individual simulation.
- [ ] Explore tourism, exports, demographics and unique achievement landmarks
  only when they create legible decisions and support the calm game.

## First implementation slice: two-row access

**Files:** `assets/scripts/city.decay` owns access, orientation and refresh;
`tests/play/*.steps` exercise behavior; `docs/plan.md` describes shipped rules;
`AGENTS.md` documents the real save encoding. Generated content is unchanged.

1. Write a headless play regression that zones beside a road and behind another
   zone, verifies the first two rows have access and the third does not, then
   removes/rebuilds access and reloads. Run it against the old game: it must
   fail specifically on second-row access.
2. Add one deterministic helper returning the serving direction, preferring a
   directly adjacent road, then a road two cells away across a zoned cell.
   Reuse it in growth and facing. Refresh affected lots within two cells of an
   edited tile. Keep road shape masks unchanged.
3. Update player-facing explanation and current design/save documentation.
   Run the play regression and full `tests/play.sh`, `sindri project check`,
   `decay-lsp --check .`, Python tests and the three prescribed captures.
4. Commit and open a reviewable PR. If the pinned engine is unavailable, record
   exactly which checks could not run; never present unverified play as passed.


### Planning staff and public investment

Developers continue to propose private districts. The planning office evaluates
their impact, and the player authorizes the site. Extend that evaluation before
introducing staff salaries. The first additional assessments should cover
walking access to shops, industrial access to freight routes, and whether an
application uses capacity already earmarked for another project.

Public projects now come from municipal planners (see the plan): they track
issues measured from the simulation, prepare two options for each, and bring
the most pressing to a daily council meeting with minutes of what changed;
the mayor commissions or chooses, and standing rules can build within a
budget. Next: let a
blocked district name a specific project on its own network rather than the
first pending one, weigh service sites by street travel time instead of a
square reach, and let declined developers lose interest in the borough.

When staffing becomes part of the game, planners can differ in salary, search
budget, and specialties. A junior planner might stop at the first feasible
site. A more experienced planner can compare alternatives and catch a service
bottleneck. Forecasts should use the same simulation rules for every planner.
Skill affects what they considered and how well they rank options. Mandatory
capacity checks stay in force. The simulation can then track how residents and
businesses respond to the approved decisions.
