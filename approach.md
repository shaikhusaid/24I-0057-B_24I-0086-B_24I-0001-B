# LIFELINE Iteration 1: approach note

Group 4, seed 4, section B: Usaid Raza 24I-0057, Haseeb Ullah 24I-0086, Syed Saram Mustafa 24I-0001

## 1. From story to numbers

All sizes are drawn at random inside the tier ranges. Tier L radio logs use 20,000 to 60,000 symbols, which keeps cases.xlsx at 3.7 MB. Locations have integer coordinates. Road minutes and cable grow with the length of the road, plus small noise, so the map decides the costs. Alarms always arrive faster than one per tick (1.25 to 1.75 per tick), so the queue keeps growing.

| Case study | Main choices | Story sentence |
|---|---|---|
| 1 Delta Flood | Villages in clusters, average degree 2.3 to 3.0. 45 to 60% of locations have penalty 2, 4 or 6. 3 to 5 waves, each closing 4 to 9% of the roads around one flooded area. Food and water are 58 to 70% of the crates; water is heavy (8 to 20 kg) and cheap. Capacity is 20 to 40% of the total weight. | "A flat delta of small villages joined by raised roads. Roads go under water in waves. Food and water matter most" |
| 2 Mountain Earthquake | Locations in a narrow valley, so the network is almost a path (degree 2.05 to 2.5). Medicine and tools are 48 to 60% of the crates; medicine is light (1 to 6 kg) and valuable. High priorities are more likely. After each aftershock, 6 ticks of extra alarms get +2 priority. | "A valley town with a few roads and almost no alternatives ... Bursts of urgent calls follow each aftershock" |
| 3 Coastal Cyclone | 32% shelters. 3 to 5 waves. Windows of 5 to 90 minutes, grouped around a few surge times, so on average each window overlaps at least 2 others. 7% random noise in the radio log plus short noise bursts. Reports differ by up to 18% edits. | "Rescue windows are short and overlap. The radio is full of noise" |
| 4 Urban Flash Flood | Locations spread evenly, average degree 3.7 to 4.8, short roads. 1.55 to 1.75 alarms per tick, with bursts. Rare crates are 12 to 20%. | "A dense city with many alternative routes. Calls arrive faster than anyone can answer them. Rare equipment is available" |
| 5 Landslide Corridor | One highway holds 55 to 75% of the locations, with the HQ at one end and villages beside it. At most 4 roads per location, degree 2.05 to 2.35. A bridge road on the way to a far target is put in a wave. | "A single mountain highway along a gorge. A collapse cuts off whole communities" |
| 6 Outbreak Camp | Medicine and water are 58 to 70% of the crates. 52 to 66% of crates expire by hour 300. 70% of radio messages are the same camp beacon, followed by 6 to 14 '_' symbols. | "Medicine and water count and supplies spoil. Radio beacons repeat the same messages" |

Choices shared by all case studies:

- Crates: food 4-14 kg, value 12-60; water 8-20 kg, 10-45; medicine 1-6 kg, 35-100; tools 5-18 kg, 25-90, never expire; rare 1-20 kg, 60-100. Capacity is always 10 to 70% of the total weight.
- Network: location 0 is the HQ (D, penalty 0); 20 to 32% shelters, 10 to 20% hospitals, the rest junctions. The three targets are shelters or hospitals in the far half of the map. Each wave closes the roads nearest to one point.
- Windows: 30% short (5-60 min), 50% medium (60-240), 20% long (240-480). Alarms start at tick 0; tiers M, L and X use at least 6 priorities including 1.
- Sites: 80% around a few village centres. Pipeline sizes alternate between thin (2-12) and wide (40-100). Drum prices grow with length, with noise and a bonus on one standard length.
- Rations: 40% small (1-60), 40% medium (100-400), 20% bulk (500-1,000).

## 2. Planted objects and claims

- Tour: nearest neighbour from site 0, then improved with 2-opt. 2-opt only shortens a tour, so it is never longer than the nearest-neighbour tour. tour_length is its measured length.
- Sensor cover: we choose the cover first (2 to n/2 nodes) and then add only edges that touch it.
- Safety rules: we draw a random assignment first. If a new rule is false under it, we flip one literal, which makes it true.
- Rations: a random subset is marked planted and the target is its sum.
- Radio: patterns 0 and 1 are cut from the log, so they occur. Patterns 2 to 4 are cut from the log or have their last symbol changed. Pattern 5 has its last symbol changed and occurs 0 times. Counts include overlaps. report_b is report_a with random edits, and edit_bound is the exact edit distance.
- Tier S claims: the generator tries every subset, order or split (brute force). The validator computes the same values with other exact methods (knapsack DP, earliest-finish greedy, weighted interval DP, rod-cutting DP, Held-Karp, bitmask search). All 20 cases agree.
- Variety rules: rule 1 is planted on odd tier S cases and holds in 13 of 20; rule 2 on even tier S cases (not Landslide) and holds in 12; rule 3 by case number mod 3; rule 4 because every module of every case has its own random stream.
- The generator checks the signature and trap rules while it builds, and redraws when one fails. The validator then checks everything again with its own code.
- Every random value comes from the seed, the case number and the module name. The same seed gives the same content SHA-256 on every PC (we checked on Linux and Windows). Seeds 1 to 40 all pass the validator.

## 3. The traps

| Trap | What we built | Why it is hostile | Check |
|---|---|---|---|
| 46 Dock order | 2,043 crates. Value goes down, weight goes up (so value per kg goes down), expiry and serial go up. All 5 fields are already sorted. | Every sort key is already in order, with only 91 different values and 20 different weights. Quicksort with the first or last element as pivot becomes quadratic. | V8 (sorted fields), V2 (1,500 to 3,000 crates) |
| 47 Best-looking crate | 13 crates, capacity 40: one or two 1 kg medicine vials (value per kg 10 or more), 3 to 6 water tanks of 20 kg, other crates of 20 kg. | Greedy takes the vials and one tank; the 19 kg left fits nothing. It loads 113 of the best 198 (57.1%). | V8 (greedy vs DP optimum) |
| 48 Shortest looks cheapest | 2,055 locations on a long embankment, longest distance at least 1,495 roads. A target 30 to 40 cheap roads away, and a 3-road shortcut over two junctions with penalty 6 and 56 to 60 minutes per road. | The fewest-roads route costs 187, the cheapest 59 (3.17 times). BFS levels and DFS depth go over 1,000. | V8 (BFS diameter; fewest-roads cost vs Dijkstra) |
| 49 Near miss | 82,760 symbols, 98.4% of them 'A' (block of length 1), with 15 to 30 short bursts of speech. Patterns of length 8, 12, 20 and 40 are all 'A' except the last symbol. | The first m-1 symbols match at 97.6 to 98.4% of positions, so a naive search compares about m symbols per position. Pattern 40 ends in 'Z', which never occurs. | V8 (90% block, half the positions), V5 (counts) |

## 4. What will be hard

| Case study | Two hardest decisions and the data property behind them |
|---|---|
| 1 Delta Flood | Route: in 88% of cases a target's fewest-roads route costs more (up to 1.30 times), because half the locations have penalties. All waves together cut 1.2 targets on average. Loading: many food and water crates have almost the same value per kg; greedy gets 98.2 to 100% of the best load, with no guarantee. |
| 2 Mountain Earthquake | Route: the network is almost a tree (degree 2.20), so one closed road can cut off a target. Alarms: mean priority 7.80; most waiting alarms have priority 8 to 10, so the tie rule (tick, then alarm_id) decides most releases. |
| 3 Coastal Cyclone | Windows: up to 136 windows open at once; taking the most valuable first gets only 79.3% of the best on average. Radio: noise spreads the symbol counts (top symbol 11.1%), so a prefix code saves little, and reports up to 1,000 symbols need a full edit-distance table. |
| 4 Urban Flash Flood | Alarms: 1.62 alarms per tick; up to 1,752 alarms wait at once, so a list costs O(q) per alarm. Route: degree 4.41 gives many routes with equal or close costs, and the answer must still be exact. |
| 5 Landslide Corridor | Route: a wave closes the highway itself; all waves together cut 3.0 of 3 targets, and only 2.4 of 7 days have a reachable destination, so "no route" is normal. Cable: after closures the map splits, so the layout must cover only the part reachable from the HQ. |
| 6 Outbreak Camp | Loading: the Day 5 x3 multiplier on medicine changes the value per kg order, so a sorted order cannot be reused across days. Radio: the beacon makes '_' 38.9% of the log, which gives a very uneven code and many overlapping phrase matches. |
