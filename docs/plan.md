# Borough: plan

Borough is a small city builder for phones and desktops, made with Sindri. It
belongs to the broad family of pocket city builders without copying any of
them: its own rules, its own look, its own pressure.

## The game

Every new borough starts with a town hall and a three-tile street.
Extend the street and zone the land beside it for **homes**,
**shops** and **works**. A zoned lot grows a building when its zone is wanted,
and keeps growing, up to three sizes, while it still is:

- homes are wanted when there are jobs to fill (and more when residents are
  happy and there is green space);
- shops are wanted when there are residents to serve;
- works are wanted when there are workers.

Residents and jobs pay taxes, and everything built costs a little upkeep.
Both are daily rates and accrue as the city clock advances, so money moves at
the pace of the day rather than waiting on a month that takes hours of play.

### Planning office

In **Council** mode (once called Governing) the borough is run, not built by
hand: developers and the municipal planners propose, and the mayor decides.
New regions start in Council. Open **Council** in the dock (or press J) to
review proposals; its badge counts what waits on the agenda. The mode, the
hour the council sits and whether a meeting pauses the clock are in
**Settings** (the gear in the status strip, or on the title menu for new
towns); **Sandbox** keeps hands-on zoning and building.

The council is a side sheet on a desk and a bottom sheet on a phone. Its
header gives the date, hour and sitting; the sliders button swaps the agenda
for the **standing rules** (priority, which districts and which projects go
through without asking). Each item has a heading, the evidence for it and,
for a shortage, a meter of how much of the need is met. Its choices are cards
side by side (stacked rows with the phone on its side): Option A and B for a
project, **As proposed** and **Reduced** for a district. A card shows what it
costs (or, for a district, who it brings), what it gives, a chip for what it
harms or spares (smoke on home lots, clean, school gaps) and its upkeep, and
its own button decides it. Under the cards are **Not now** or **Decline**,
what waiting costs, and Locate.

The **Agenda** holds what needs the mayor's decision: up to four live district
applications from developers, which arrive quietly as they are filed, and the
projects from the last council meeting. Each case has a number, and its land
is reserved while the case is open so two proposals cannot claim the same
site. Selecting a case locates it on the map. **Districts** tracks how much of
each approved area has been developed. **Decisions** keeps every approved,
built and declined case.

#### Council meetings

Public works do not arrive one proposal at a time. The council sits **once a
day**, at 09:00 unless Settings chooses 07:00, 12:00 or 17:00; the mayor can
also **Call meeting** early. At
a meeting:

- Projects still undecided from the last meeting lapse. Their issues stay
  open and come back with fresh options.
- The **minutes** compare the borough with the last meeting, as chips:
  residents, each issue that appeared, changed or was resolved (green when
  better, amber when worse), and any open issue the planners found no site
  for.
- The most pressing issues come up, at most two from the planners plus every
  project the mayor commissioned. Rank comes from what an issue holds back,
  how many days it has been open, and how often it was put off.
- Standing rules settle routine projects at the meeting itself; the minutes
  lead with what they built.
- One message says how many projects need a decision. By default the meeting
  pauses the clock, opens the agenda and shows "Time is paused while the
  council sits" under the status strip; closing the council resumes it.
  **During a meeting · Keep time** in Settings lets the clock run instead.

#### Private districts

Developers use housing, shopping, and employment demand to propose whole
residential, commercial, and industrial districts. Housing comes first in an
empty borough. Once residents arrive, developers take turns proposing each
land use with unmet demand, accounting for pending applications and vacant lots
already connected to the street. Each proposal defines
a rectangular area along a street, at least four tiles across the entire
site, with up to two rows of developable land. When existing frontage is too
short, a developer can include up to two new connecting street tiles.
Blue outlines the district boundary and green shows private road work.

Industrial applicants compare nearby sites using the same downwind smoke model
that factories will use once built. They favor fewer exposed households and
home lots, spare power, and less new street work. They can reuse already smoky
land. New housing also avoids the projected plumes of proposed and zoned
industry, including vacant industrial lots. The review shows how many current residents and planned home lots would
be exposed if the entire site emitted smoke. Red frames highlight the affected
properties. Exposure is advisory so a mayor can weigh it against jobs and
infrastructure cost.

The planning office estimates first-stage buildout and compares power needs
to spare capacity on the connected network. A district that would overload
the network cannot be approved; its review names the power project it waits
on. School access is advisory. Reduce shortens the district by a full
frontage column and drops a proposed road segment if it no longer serves the
site. Decline leaves the land available and keeps developers off that street
for a while.

Approval designates the entire area and completes any private street without
an upfront municipal charge. Buildings then appear gradually through the normal
demand, utility, and construction simulation.

#### Issues and options

Municipal planners keep a list of **issues**, measured with the rules the
simulation uses, and an issue disappears once it is resolved:

- **Power** and **Water**: properties whose growth is held back by the
  utility (unconnected, short, or without the capacity to grow), and for power
  districts that cannot be approved on their network. Growth past the first
  size needs mains water, so water demand only appears once a tower exists;
  buildings waiting to grow are what reveal the need.
- **Land**: developers want a land use but no street has room.
- **Schools, Green, Health, Police, Fire**: once unlocked, at least six
  developed home tiles lack the service, or buildings cannot grow past their
  size because their surroundings lack it.

Between meetings the planners prepare **options** for each open issue, one
bounded search slice a frame. Every search keeps its two best sites, at least
three tiles apart, so the council has a real choice:

- Power compares a coal plant with a wind turbine once turbines are open;
  coal sites are ranked by smoke exposure and road distance and kept clear of
  a waiting homes or shops district.
- Water towers compare sites by distance; a lakeside tower pumps twice as
  much.
- Streets compare straight three- or four-tile extensions by the free
  roadside land they open.
- Services compare roadside sites by the home tiles they would newly reach.

No plant, tower or service is sited where a street would run next: the tile
past a dead end, or across a junction in line with the road. Those stay free
so streets can keep growing.

A second option that would give the same result elsewhere is dropped, and two
items at one meeting never offer the same land, or land a pending district
holds. An agenda item shows the issue, its evidence (how many buildings and
districts are held back, power or water delivered), how many days it has been
open and how often it was put off, each option's cost and effect from the
simulation's own rules (power or water added, smoke on home lots, roadside
tiles opened, home tiles reached), and what waiting costs: the daily taxes
the held-back growth would bring. **Build A** or **Build B** spends the money
and builds through the ordinary build path. **Not now** takes the item off the
agenda; the issue stays open and returns at a later meeting with more weight.

#### Commissioning

In Council mode the build menu commissions projects instead of placing them. The
dock's Build opens the menus; tapping a road or a building asks the planners
for one. They prepare sites and the request comes up at the next council
meeting ahead of the planners' own issues. Clear
and trees stay direct. Zoning only comes through developers.

#### Standing rules

The office's lower rows set how it runs without the mayor:

- **Priority** · Balanced, Homes or Jobs decides which land use developers are
  invited to propose first; the others keep their turns after it.
- **Districts** · Review, Small auto (powered housing of up to six tiles on
  existing streets) or All auto (every district once it is ready, including
  those that were waiting on power).
- **Projects** · Review, or build projects up to $100 or $200 automatically
  at the council meeting.
- **Meetings** · Pause stops the clock for each meeting with projects to
  decide; Keep time lets it run.

The application register, approved zones, and rules are saved with the town.

### A calm builder

Borough is meant to be calm: a place to build at your own pace, not a race
against losing what you built. **There is no way to lose.** An earlier
version had the council vote every winter and put you out under half;
playing it on a phone showed that this made the game a race not to lose the
borough, which is not what it should feel like. Now:

- **Happiness** (0 to 100) is how residents feel, from six factors the
  borough report shows as signed points: work for everyone and clean air can
  only cost; green space, health care, schools and safety can only add, for
  the share of homes within reach of each. A happy borough draws more
  neighbours; an unhappy one fewer. That is all it does.
- **Debt** stops building (nothing costs less than it costs) and stops lots
  growing to their third size, and a toast says how to get out of the red.
  It ends nothing.
- **Levels** give the borough something to grow towards. At 20, 80, 200, 450
  and 900 residents it becomes a Village, a Small town, a Town, a City and a
  Big city; each level opens new buildings and brings a grant from the
  county, said in a dialog worth stopping for.
- **Goals** suggest what to try next, one at a time, each with a small
  reward: lay 8 roads, zone 6 home lots, build a power plant, reach 20
  residents, build a water tower, open a school, grow a block of flats, and
  on to 900 residents. They teach the game without a tutorial.

### What to build

The dock holds the tools that act at once (Look, Road, Clear) and four
categories, each opening a tray of buildings:

| Category | Buildings | Opens at |
| --- | --- | --- |
| Zones | homes, shops, works | Hamlet |
| Utilities | power plant (smoke), wind turbine (clean, lower capacity), water tower | Hamlet; turbine and tower at Village |
| Services | clinic, school, police station, fire station, hospital (2 × 2) | Small town; police and fire at Town; hospital at City |
| Leisure | park, playground, plaza, tree | Hamlet; playground at Village, plaza at Small town |

A locked building shows a padlock and the level that opens it.

### How lots grow

A zoned lot needs road access and connected power to grow at all. A road
serves a zone beside it and a second zone directly behind that one; a third
row needs another road. Removing the road or the intervening zone stops
further growth until access is restored; it does not remove an existing building. To
grow to its second size it needs a connected water tower and a
borough of 24 residents. To grow to its third it needs 120 residents, a
council in credit, and a pleasant neighbourhood: homes and shops want two of
green space, a timely ambulance, a school, and police or fire response; works want a school
for skilled workers. Every lot held back says why: a pin for no road, a bolt
for no power, a drop for no water, a bubble for a zone nobody wants yet, and
the Look tool's card says what would help, in words.

### Planning views and budget

While painting a zone, green outlines show tiles beside a road, blue outlines
show tiles served through the first row, and a pin marks tiles that still need
a road. A first row in the same plan can serve the second row before you build.
You can zone land without access and add roads later.

Use Map to see road access or power, water, health, school, police, fire and
green coverage. Green outlines show accessible or covered tiles and red marks
zoned lots missing the selected service; the view name and legend stay on screen. While planning a utility,
service or park, green outlines mark existing coverage and blue outlines mark
newly covered tiles. Utility previews follow roads and show which zoned lots
can connect. Parks and schools use local tile coverage. Replacing a
source excludes its old connections from the preview. The inspector shows road and utility status,
health, schooling and safety, and highlights a selected multi-tile property.
A steady wind blows east, diagonally down and right on screen. Plumes rise
from coal and industrial chimneys and drift with the wind. **Pollution** shows
where they reach the ground. Smoke spreads farther and wider downwind, and the
same footprint affects residents' happiness and warns when planning homes.
Homes can still grow in smoke, but upwind sites keep the air cleaner.
**Growth** outlines
zoned properties in green when eligible to grow and red when waiting on a
requirement. Finished properties with their basic services in place are left
unmarked. Use Look on a waiting property to see its current blocker.
The borough report shows daily tax income and upkeep alongside net cash flow.

### Emergency response

Fire stations, police stations, clinics, and hospitals need an adjacent road
to respond. Buildings use the fastest connected facility for each service,
anywhere in the region. Ambulances can come from a clinic or a hospital. The
estimate includes one minute for dispatch and 12 seconds per tile of travel,
including the approach to the building.

The Fire, Police, and Health maps use green for four minutes or less, blue
for slower response, and red for no road connection to the service. Blue in a
facility placement preview shows faster or newly reachable locations. The
inspector shows the estimated times.

Health and safety benefits are strongest within four minutes and fade to zero
at 12 minutes. Longer routes remain reachable and keep their estimated
response time. The live estimate and placement preview use delays from
queues on the street and may choose a longer, faster route. Long-term health and safety benefits use free-flow response times.

### Utility supply

Coal plants provide 144 units of power and pollute downwind. Clean wind
turbines provide 40 units. Small buildings use their own wells. Inland water
towers supply 90 units, and a shoreline intake supplies 180.

Power and pipes run along connected roads for any distance. A source or
property can connect up to two tiles straight out from a road on either side,
through dry land. A multi-tile building needs one connection and draws supply
for its whole footprint. Road access for zoning still uses its own frontage
rules. Cutting a road can disconnect an entire neighborhood. Coal smoke still
comes from the plant, so connected industry can sit away from homes.

Existing demand is served in order of shortest route, including the final
connection to each building. Connected sources can share the load. Growth
uses spare capacity after established demand is served. The Power and Water
maps show the network and eligible lots, with red for missing service and a
bubble for shortages. Shop and factory revenue can fall during shortages.

### Neighborhood demand

Borough-wide demand determines which zones can grow. Among eligible homes
of the same zone, short walks to workplaces, schools and shops raise the
chance of growing. Green space gives homes a smaller boost, and smoke
lowers it. Shops grow more readily when occupied homes have a short walk
to the lot. The inspector estimates these walks along the street network,
including the walk between a front door and the street. Building a road or
cutting a connection updates the estimates. Lots with less access can still
grow when they meet the usual infrastructure requirements.

### Commutes and traffic

Residents with a registered car drive to their assigned job when the walk
would take more than six minutes. They leave on staggered schedules and
return after their shift. Children, short-distance commuters and residents
without cars walk. Open a household and follow a driver, or tap their car
on the street to open their profile. The same car registration and model are
used for each trip.

Powered shops and workshops also send local delivery vans to connected
occupied homes from 07:00 to 20:00. Vans pull in to unload and then return to
their business. These trips keep traffic going between the work rushes,
including in small towns where residents can walk to work.

Cars keep left and hold their distance in a lane. A driver waits behind the
car ahead or when there is no space on the far side of a junction. Drivers
take turns at junctions and merge from driveways when the road is clear.
These queues form throughout the town, including streets outside the camera
view. The simulation uses the same city clock at each speed.

Drivers slow down and pull off at their destination. A car can stay visibly
parked at the frontage until departure. Once that space is occupied, later
arrivals turn into off-street parking on the property. Cars retain the same
model as they queue, turn, and park.

**Map → Traffic** shows live road conditions, sampled every 20 seconds of
city time. **Map → Rush** shows the busiest expected five-minute interval
on each street, based on planned trips. Green is clear or light, blue is busy,
and red is heavy. Select a road to compare its current and peak traffic.
Emergency response estimates use the live road conditions.

### Neighborhood architecture

Early homes use red and ochre timber, pitched roofs, cream window frames,
and small street-facing paths and gardens. Terraces step their rooflines and
larger homes share garden space. The game chooses from the same deterministic
catalogue as before, and the frontage turns to face the serving road.
Early shops use striped awnings and timber or painted fronts. Larger shop
lots grow covered markets, with outdoor stalls on the square lots. Parks
have garden beds and ponds, and plazas have stone fountains and lamps.
These details come with the buildings and spaces as they are built. Straight
sidewalks automatically get spaced lanterns near occupied houses, shops and
public spaces. Shops and public spaces can also get benches and planters.
Furniture follows changes to the street and stays clear of junctions.
Each zoning density has four designs. Larger footprints and several civic
buildings have alternate designs, selected by address. Residents wear
different outfits with size based on age. Traffic includes compact cars,
a coupe, an estate car, a pickup, and a van.
As zones grow, foundations and scaffolding appear briefly before the
finished building. The inspector shows the current stage. Population and jobs
update as soon as growth occurs.

Residents travel between home and a connected workplace, school, or leisure
destination. School trips run on weekdays. Residents with neither assignment
can visit a nearby connected shop, a park, or neighbors when there is a
route. A shopping trip uses the nearest store within a 12-minute walk.
Some residents choose a park when both are available. The borough report
can hide pedestrian models while those trips continue on the city clock.
Tap a walker to open their household profile, see their destination, and
follow them. You can also browse a household by inspecting a home and
pressing H, then using the arrow keys or the card's buttons.

The city clock drives the date, daylight, seasons, construction, road
traffic, and chimney smoke. The borough
opens at 07:12 on its first morning. At 1× a day takes 24 real hours. The
default 30× speed takes 48 minutes per day, 120× takes 12, and the 3600×
fast-forward, a game hour each second, takes 24 seconds, for running the
borough on its standing rules. At that speed at most one lot grows a frame,
since each growth step recounts the borough; demand limits growth long
before that does. The city
advances only while it is open and running. Spring brings pale
grass and blossom, summer greens deepen, autumn turns foliage copper and gold,
and winter brings snow to open ground, parks, and trees. Turning off Seasons in
the report keeps the summer landscape. Seasonal changes are visual.

### Larger lots

Lots size themselves as zones grow. Borough tries a 2 × 2 property first,
then a two-tile property along a road, then a single tile. Larger lots need
compatible vacant zoning, coverage and road access across the footprint, and
suitable road frontage. Existing buildings stay in place. The optional Lot
size control in Zones starts at Auto and can cap future growth at 1 or 2 tiles.
Larger properties are a single building; inspect or clear any cell to select
the whole property. Clear previews and charges for all occupied cells. Undo
restores the property. For now these buildings are fully grown at their first
stage; further visual upgrades are future work. The City hospital is placed on
four land or zoned tiles next to a road and costs $300.

### Controls

| | Touch | Desktop |
| --- | --- | --- |
| Plan with the selected tool | drag: a road is a straight line, a zone or trees a rectangle, a building one cell | the same with the mouse |
| Change a waiting plan | drag a handle to resize, the middle to move | the same with the mouse |
| Build it | Build (it shows the cost) | Build, or Enter |
| Build on the cursor's cell at once | | arrows, then Enter |
| Take the last build back | Undo, for a few seconds after | Undo, or U |
| Ask what a place is | Look tool, tap | Look tool, click; or 1 then Enter |
| Pan | two fingers, drag with Look, or drag away from a waiting plan | right-drag, WASD, drag with Look, or drag away from a waiting plan |
| Zoom | pinch | Q / E |
| Choose a tool | dock and trays | dock and trays, or 1 to 7 (a category's key steps through its tray) |
| 1×, 30×, 120×, 3600× and pause | the speed chip | F cycles running speeds, P pauses or resumes |
| Borough report | tap Report | click Report, or R |
| Planning views | Map, then a named view; Off hides it | the same |
| Maximum zoned lot size | Lot size in Zones | Lot size in Zones, or B |

Zoning can replace another zone but skips occupied non-zone tiles. Roads and
other buildings can replace zones, including developed zones. Replacing part
of a larger zoned property removes its whole building; untouched tiles remain
zoned and Undo restores the property.

Nothing is built until Build is pressed, so a stray thumb costs nothing; a
second finger moves the camera without losing the plan. The ideas of
building categories with trays, placing by dragging, an undo, levels that
open buildings and goals with rewards come from looking at how mobile city
builders such as Pocket City handle a phone; the rules, look and buildings
are Borough's own.

A single status strip shows cash, population, city time (24-hour), speed
and Report. The clock has warm colors at dawn and dusk and cool colors at night. Open Report for
the date, jobs, happiness, finances and the current goal. The bottom dock has
**Build**, **Council**, and **Map** as three large tiles. Build opens the
construction tools, Done returns to browsing, and Council opens the council.
On a desk the status strip and its messages sit at the top left, leaving the
right for the council's sheet; a phone centres them. In Council mode, Build opens the menus for commissioning. A waiting plan puts Build and Cancel where the dock normally sits. The
layout follows the viewport as the phone rotates or the browser window changes.

## Regions and title menu

Borough opens on a title menu. Continue returns to the last played town.
Each region has its own save. In a city, choose **Map → Regions** or press
Escape from the idle city view to switch regions, zoom to the overview, or
return to the title menu. V also opens the overview directly.

On the title, hold a region's tile (or right-click it) for its town sheet:
continue the saved town, or start a new one there. Starting over takes a
second press to confirm, replaces only that region's town, and draws the
new town a fresh map.

The three larger regions measure 48 × 48 tiles. River Valley has a winding
river with an inland source, Coastal Inlets has bays and an offshore island,
and Lake Country has several inland lakes. Each map uses a saved seed for
the shape of its water, forest boundaries, and rocky ridges. Every new region opens in a
summer clearing. Water and rocky ridges constrain construction. Original
Borough keeps the 24 × 24 map and the existing town's save.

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

1. **Imported model instancing is in use.** Compatible GLBs share color and
   shadow draws. The [crowd benchmark](crowd-benchmark.md) tracks draw counts,
   culling and frame intervals before expanding the map.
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
8. **Text did not wrap unless the scene wrote a `bounds`.** Fixed in the
   engine (vardirhq/sindri-engine#710).
9. **An animation that moves `y` replaces the element's own `y`**, and a
   press restarts it, so a bar that rose into place moved out from under the
   finger and its buttons never saw the press. Borough animates nothing that
   moves a button.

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
   ends, more as the borough fills; a day that follows the city clock,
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
7. **Done: a calm builder with more to build.** No more vote: happiness
   from six factors, levels from Hamlet to Big city that open buildings and
   bring grants, nineteen goals with rewards. A build menu of categories and
   trays; utilities (wind turbine, water tower), services (clinic, school,
   police, fire station) and leisure (playground, plaza, trees) with their
   models and icons; water as a second need for growth and a pleasant
   neighbourhood for the third size. Plans wait for Build and can be resized
   and moved first; Undo; pause. Text wraps on phones. Still open: data
   overlays (a map of coverage while placing a service), traffic, seasons,
   sound, and balance past a few hundred residents.
8. **Imported model instancing is in the engine.** Verify the larger scenes
   on phones before expanding the map.

## Assets

Every model is generated by `tools/buildings.py`: three zones, three
densities, two variants each, sixteen road tiles (one per neighbour mask, so
none is ever rotated), three lot plates, a cursor and the land. Colours come
from one palette. CI renders `assets/review.scene` so every pull request that
changes a building shows it.
