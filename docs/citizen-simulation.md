# Citizen lives and traffic

**Design and implementation plan**

Every resident has a place in Borough. Selecting a person, a household, or a
vehicle leads back to the same person and the same life. Traffic comes from
people going somewhere. A new road matters because it changes who can get to
work, what trips they take, and how their day goes.

The player shapes those lives by laying out a town. A two-road village with a
few familiar families should be as satisfying to follow as a dense city. Time
spent following someone is optional, and individuals make their own decisions.

The first playable resident is Ingrid Andersen. Borough assigns her from an
occupied home and a shop or factory on the same street network. She walks to
her 08:00 shift and leaves work at 16:00. Open her card from her home, workplace
or walking figure to follow her or skip to her next departure or arrival.
Removing the connection can put a trip on hold. The save keeps her home,
workplace and position along the active trip. The rest of the register now
generates walking trips too. Street cars still provide ambient traffic.

## Household register

Every occupied residential tile supplies the register with the same capacity
used by the city census. The register generates names, ages, partner links,
parent and sibling links, education, and individual vehicle ownership. Open
**Households** from an occupied home's inspector to browse everyone in that
property. A vehicle plate uses its owner's stable ID and is unique within the
town. The street cars currently continue to provide ambient traffic.

Job matching reserves actual vacancies in the resident's connected road
network. Secondary education can fill retail jobs, vocational education can
also fill trade jobs, and higher education opens teaching and health care.
Children and retirees sit outside that job market. Valid existing assignments
keep their places before new positions are allocated. The walking pilot uses
the same vacancy accounting.

Version 1 derives identity from residential tile and slot. A denser or larger
property retains those identities and opens additional slots. Versioned job
rows in the save preserve assignments across reload while allowing a closed
workplace or changed road network to invalidate its claims. Residents start
with generated families and birth dates. Birthdays advance age and residents
leave the job market at 67. Births, deaths, moves and changes in family status
will need independent persistent person and household records so people can
move without changing identity.

Schools have 48 seats. Pupils aged six and older enroll where their home has
a connected street route and space is available. Existing pupils keep their
seats first. From age 16 an enrollment earns credit on city-calendar weekdays.
At 18, 180 credited weekdays unlock a secondary qualification and 360 unlock
vocational work. Residents who start as adults retain their existing
qualifications. A new vocational qualification can move a retail worker into
a reachable trade vacancy. The household profile and school inspector show
progress and seat usage. Closing the game or disconnecting the school leaves
earned credit intact.

## Citywide walking trips

Every registered resident can make a scheduled round trip. School pupils
walk to their assigned school on weekdays. Workers walk to their assigned
job. Residents without either destination can visit a connected park, shop,
or another household. Stable departure times spread trips across the city
clock. A resident stays home when there is nowhere connected to go.

Walking routes use connected roads and building frontage, including the
second-row frontage used by zoning. The game shares routes between people
with the same origin and destination and shares searches for common
destinations. It reads the calendar and city clock to reconstruct trips
after a reload. A road or building edit recalculates affected schedules and
paths against the new layout. It can change or cancel a walk already in
progress.

The camera selects from nearby trips and reuses a pool of up to 24 pedestrian
models, with a separate model for the original commute. The household card
shows the resident's activity and can follow them into and out of a building.
Hiding models in the report keeps the schedules running.

### What the next slices add

| System | Records and rules | Effect in play |
| --- | --- | --- |
| Family | Household membership and parent IDs persist independently of home address. A partnership or household move keeps prior family links. | Inspect a home to see who lives there and follow former members after they move. |
| Education | Extend enrollment and weekday school walks with apprenticeships and pathways to higher education. | Completing an apprenticeship opens specific trades. |
| Work | Give each resident a shift, a career history, and enough time to recover from a temporary access problem. | A road closure can disrupt a commute without immediately replacing a worker. |
| Vehicles | Give each car an independent ID, registration, owner, parking location, and current driver. Transfers retain the vehicle record. | A car left at work is unavailable at home. Tapping it leads to the driver and active trip. |
| Daily events | Queue departures, arrivals and activities by time. Reuse routes by entrances and mode and invalidate affected paths when a network changes. | Every citizen can travel, while the renderer creates models for nearby and followed people. |

The play fixture migrates a 2,204-person city with two disconnected road
networks, checks the reachable vacancies, and reopens a household with the same
records. The first citywide trip benchmark should reuse that save and include
a commute peak, a road closure and a mid-trip reload. Measure script work
and routing separately from rendering.

The school fixture follows a 17-year-old through enrollment, a road outage,
a secondary qualification and retail job, vocational qualification and a
factory job. It checks reload both while enrolled and after the career change.

## A day with a resident

Tap a person walking down a street, or open a cottage and select Ingrid
Andersen from its household. Her compact card shows her current activity,
home, workplace, and next planned stop. She is walking to a bakery. Tap
**Follow** and the camera goes with her. Open the route to see the few streets
she is taking. When she arrives, the camera settles on the bakery and the
card shows that her shift ends at 16:00. She can walk home, or stop at a shop
if she has time and her household needs something.

The board offers several entry points:

| Select | What opens |
| --- | --- |
| Person | Name, household, age band, occupation, current activity, destination, and next event |
| Home | Households and members, including people who are away |
| Workplace or shop | Jobs filled, current shift, named workers, and access problems |
| Car | Driver, household that owns it, current trip purpose and destination |
| Road in Traffic view | Trip volume by purpose, typical delay, and the destinations using the segment |

**Follow** tracks the same resident through a walk, a drive, or time indoors.
Indoors, the camera frames the building and the card says what the resident
is doing and when they expect to leave. Players can pause, change speed, pan
away to stop camera tracking, or pin the person for later. Construction and
placement keep their existing gestures. The citizen card begins as a small
sheet, with the route, household, and journal behind taps. Pins live in an
on-demand list and carry no permanent screen badges.

The journal records actual events such as moving in, a first job, a change of
address, retirement, or a household change. It gives a reason to return to
people after several in-game years. For example, the child who moved into the
first house could attend the local school, later take a job nearby, then start
a new household across the lake.

## What persists and what changes

| Record | Persistent state | Derived or temporary state |
| --- | --- | --- |
| Citizen | Stable ID, name, birth date once aging ships, household ID, job assignment, routine preferences, recent life events | Next activity, current trip, access and travel estimates |
| Household | Stable ID, members, home property, optional car IDs | Home capacity, household errands, which members are away |
| Property | Stable ID, footprint, use and capacity, road entrance when available | Reachable destinations, available jobs or homes |
| Vehicle | Stable ID, household owner, appearance, parked location or current driver and trip | Rendered car, interpolation, lane pose |
| Trip | Resident, purpose, departure, destination, mode, and the state needed to resume an active journey | Cached route, road reservations, estimated arrival |
| Player | Pinned citizen IDs | Camera follow and open cards |

Names and routine preferences are generated deterministically when an
identity is created. They survive upgrades and reload. A household can own
zero or more cars over time. In the first slice, some households have one car
and others walk. If a household member uses the car, it stays at their
destination until driven elsewhere. Another member can walk, delay an errand,
or go without it. The first slice assumes parking at accessible destinations.

Citizens make choices at events such as the beginning of a shift, finishing a
trip, or losing access to a destination. A work assignment sticks until
something meaningful changes. A new job is matched against vacancies, shift,
reachable travel time, and a small preference for the current job. Shopping
and leisure can be more flexible. Repeat visits emerge from capacity and travel
time, plus a resident's stable preferences. If a trip cannot happen, the
citizen can wait, walk if a route exists, or pick another destination. The
inspector gives the reason.

Longer-term changes happen at a slower cadence. Households can move into
vacancies, grow or split, and citizens can age through school, working life,
and retirement. Later departures can close a journal while keeping pinned
records readable. Exact life-event rates and age ranges need playtesting.
The player should be able to watch a life without having to assign that
person's job, buy their car, or schedule an errand.

## How trips produce traffic

1. A resident has a reason to leave, such as a shift, school, shopping,
   leisure, or going home. Shift windows and per-resident departure offsets
   spread demand through the day.
2. The simulation finds a reachable entrance and chooses a feasible mode.
   Walking uses paths along streets and the existing frontage access rule,
   including a short access leg for second-row zones. Cars move between
   connected road entrances. A property can remain on the map when
   disconnected, with its trips marked unavailable.
3. A routed trip contributes demand to the road segments it uses. Initial
   path costs are distance plus congestion estimated from the previous
   interval. Stable tie-breaking and a small cost for rerouting discourage
   whole neighborhoods from flipping routes each update.
4. Road load and capacity produce travel time and delay. Record actual
   starts, traversals, arrivals, and failed trips separately so the traffic
   map can show observed volume and say when a connection is missing.
5. Sustained poor access can eventually make jobs harder to fill and slow
   local growth. Start by showing those conditions. Add economic effects
   after the map and inspector explain them reliably.

Traffic totals are summaries of actual citizen trips. Add a second connection
and some future commuters may take it. Remove a road and affected trips can
reroute from their current position or wait at a safe connected location. An
overnight lull follows from fewer departures. When looking at a road, the
player can inspect which nearby destinations account for its busiest period.
Road hierarchy, buses, and cycling can later change the choices citizens
already make.

## Time, saves, and performance

**Time.** Borough's saved city clock drives daylight, calendar dates, and
cash flow. At 1× one real second advances time by one city second. Building
defaults to 30×, with 120× for fast-forward. Routines and trip progress in the
first slice use this clock. The follow card can skip to Ingrid's next departure
or arrival. The clock stays paused while the game
is closed. Existing towns keep their recorded year and month and start on the
first day at 07:12 when the old save has no time of day.

**Saves.** Add a versioned citizen snapshot alongside a compatible land
snapshot. A one-time migration creates households from occupied residential
capacity, fills reachable jobs, and preserves the existing town's layout,
funds, and population. Persist IDs, the day clock, active trip position and
state, car ownership and location, and pinned journal entries. Rebuild
derived road graphs and path caches on load. Validate references and capacity
before committing a save, and retain a recovery copy on failure. A building
upgrade retains the property and its households. During demolition and
immediate Undo, restore the property and its identities. If access changes,
resume from a valid location and schedule recovery using the current graph.

**Simulation and rendering.** Keep citizen state as compact records, with a
queue or buckets for the next event. Residents inside buildings stay in
records and wake when their next event is due. Share cached routes between
people with the same entrances and mode. A committed network edit
invalidates affected paths. Rebuild and replan within a per-tick budget,
prioritizing the followed resident and active trips, and show when routing
is being updated. Interpolate a bounded pool of visible people and vehicles.
Bind each selectable model to its actual citizen or vehicle ID. Keep the
followed person prioritized even if the camera would otherwise cull their
model. Render distance, zoom, and device budgets affect model count, while
residents and trip totals continue to exist in the simulation.

Measure script work, route time, frame time, memory, save size, and
exported-browser behavior on a small neighborhood, a dense 24 × 24 town,
and a larger synthetic population. Compare with the current pinned build.
Publish the measurements before setting a supported population ceiling or
requiring engine work. The [crowd rendering benchmark](crowd-benchmark.md)
isolates the renderer before the trip simulation is added.

## Delivery order

| Slice | Player-visible outcome | Proof before expanding |
| --- | --- | --- |
| 1. Follow one real day | In a small district of an ordinary town, pick a resident from their house or on the street, follow them to their assigned workplace, and see them come home. Some households drive and some walk. Local traffic comes from those trips. | Same citizen and car through departure, arrival, pause, fast-forward, road edit, and reload. Add a headless route test and capture the phone follow card. Record a timing baseline. |
| 2. A town that travels | Every occupied property participates. Shops and parks generate visits. The traffic map shows traffic by purpose, congestion, and route recovery. | Work assignments honor vacancies, one car has one driver, two isolated road networks exchange zero trips, and a second crossing relieves a tested bottleneck. Validate migration on an existing dense town. |
| 3. Lives over years | School, career changes, household moves, families across generations, retirement, and a durable journal. | Dates, identities, household capacity, and journals remain consistent over several in-game years and through save/reload. |
| 4. Planning consequences | Access influences jobs, retail and growth. Avenues, buses and cycling earn their place by improving specific journeys. | The inspector explains each consequence and the town recovers after a connection is restored. Profile the intended target before growing the map. |

Slice 1 is a vertical feature through population, roads, UI, and saves. It
uses an ordinary town with a small active district. Start with the first
connected group containing occupied homes and a workplace, with a provisional
limit of 24 tracked residents. Keep that cohort stable once created. Count
tracked residents within the existing population totals, and label the Traffic
view as district coverage until Slice 2. The rest of the town can retain
aggregate population and ambient activity during the prototype. Followable
entities and traffic samples always come from the citizen records.
