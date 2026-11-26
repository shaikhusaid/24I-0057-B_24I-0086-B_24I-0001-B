# LIFELINE relief-command engine (Group 4)

Syed Saram Mustafa 24I-0001-B, Usaid Raza 24I-0057-B, Haseeb Ullah 24I-0086-B.
Repository: see repository.txt. Master dataset: master_release_v1 (data/MASTER_DATASET.txt).

The engine plays the seven-day campaign on any case of the master dataset with five modules:
A Relief inventory, B Route planning, C Rescue scheduling, D Emergency queue and F Network planning.
Every module runs its primary algorithm and its baseline on the same input every day, and a validation layer
checks every output.

## Setup

Python 3.12. Everything in results/ was produced with Python 3.12.8 on Windows 11 (hardware in results/hardware.txt).

```
pip install -r requirements.txt
```

The algorithms, tests and campaign use only the Python standard library. numpy and matplotlib are used only by
`python main.py analyse` (least-squares fits and plots). openpyxl is used only by the Iteration 1 generator in
generator/.

The master dataset is not in the repository (about 340 MB unzipped). Download archive.zip from
https://www.kaggle.com/datasets/memoshine/lifeline-master-dataset, unzip it into data/master/ (so that
data/master/cases.csv exists), then:

```
python main.py setup
```

This checks every file against CHECKSUMS.txt and builds data/master.sqlite once (21 s on our PC).

## Run

One command runs the whole project from the master dataset: tests, fault injection, the campaign on our six
cases, all experiments and the analysis.

```
python main.py all
```

The parts separately:

| Command | What it does | Output |
|---|---|---|
| `python -m unittest discover -s tests` | 61 unit, integration and reference tests | console |
| `python tests/fault_injection.py` | plants 6 faults and checks that the suite fails on each | results/fault_injection.txt |
| `python main.py campaign --save` | seven-day campaign on 1-04, 1-24, 1-44, 6-48, 8-47, 2-46 | results/campaign/ |
| `python main.py campaign --case 4-07` | campaign on any case | console |
| `python main.py experiments --round N` | experiment round 1, 2 or 3 | results/results.csv, hardware.txt |
| `python main.py analyse` | growth fits, comparison table, plots | results/growth_fits.csv, comparison_table.csv, plots/ |
| `python main.py ui` | web interface at http://127.0.0.1:8765/ | browser |

Seeds: the group seed is 4. It picks the campaign cases (sample positions s mod 7, s = 4, Section 4.3) and seeds
the synthetic graphs (`random.Random(f"{seed}-{V}-{ratio}-{corridor}")`). Nothing else is random, so every
output is reproducible; only times depend on the machine.

## Layout

```
README.md, prediction_log.md, main.py, requirements.txt, report.pdf
src/lifeline/   loader.py (CSV to SQLite, case model), validation.py, sorting.py, heap.py,
                inventory.py (A), routes.py (B), scheduling.py (C), alarms.py (D), cable.py (F),
                campaign.py (coordinator), instances.py (pooled and synthetic inputs), experiments.py,
                analysis.py, report_text.py, cli.py, ui/ (interface)
tests/          unit tests per module, reference.py (brute-force references), test_master_reference.py,
                test_campaign.py, fault_injection.py
results/        results.csv, hardware.txt, growth_fits.csv, comparison_table.csv, plots/, campaign/,
                fault_injection.txt
data/           MASTER_DATASET.txt (version, link, SHA-256); data/master/ and master.sqlite are not committed
```

Iteration 1 files are kept where they were committed: generator/, validator/, analysis/, cases.xlsx,
validation_report.txt, approach.md, approach_note.pdf, proposal.pdf, members.txt, repository.txt.

## Problem definitions

| Module | Input | Output | Primary | Baseline |
|---|---|---|---|---|
| A Relief inventory | crates (weight 1 to 20 kg, value), capacity W | crates of maximum total value with total weight at most W (0/1 knapsack) | DP over capacity, O(nW) | value-per-kg greedy, O(n log n); exhaustive search O(2^n) as the exact reference |
| B Route planning | today's open roads, step cost = minutes(u,v) + penalty(v) | cheapest route HQ to destination and back, or none; the reachable set | Dijkstra with our binary heap, O((V+E) log V) | Bellman-Ford with early stop, O(VE); fewest-roads route (level-by-level search) as the rule of thumb |
| C Rescue scheduling | windows [s, f) with values; touching windows are compatible | (a) most windows, (b) most total value of compatible windows | (a) earliest finish first, (b) weighted interval DP with binary search, both O(n log n) | (a) shortest first, (b) most valuable first |
| D Emergency queue | alarms (tick, priority 1 to 10) | one alarm per tick: highest priority, then earliest tick, then lowest id | binary min-heap on (-priority, tick, id), O(m log q) | sorted list with insertion, O(mq) |
| F Network planning | today's map reachable from the HQ, cable cost per road | minimum total cable linking all reachable locations | Kruskal with counting sort and union-find, near O(E) | Prim with a key array, O(V^2) |

The decision algorithms use our own merge sort, binary heap and union-find, and no graph library. Python's
built-in sort appears only for bookkeeping: ordering each adjacency list once when the day's map is built, data
loading, output formatting, and the validation layer, which replays the alarm queue independently with heapq.

Campaign interpretation choices (where the specification left room):

- Days 1 to 6 are round trips: the cheapest route out and the cheapest route back are planned separately, and
  the route cost of the day is their sum. Day 7 is one-way.
- Crates loaded on a day are delivered and leave the depot, so later days load from what is left. On cases with
  few crates the depot is empty after a few days (1-04, 1-24, 1-44).
- Day 2 minutes are ceil(1.5 m), computed as (3m + 1) // 2. Day 4 doubles every penalty of 2 or more.
- Wave i is the i-th wave in order of wave_no (some groups number waves from 0, some from 1). Days 6 and 7 block
  the union of all waves.
- The extra alarm of Days 2 and 5 gets id = largest id + 1 and tick 0.
- Windows with window_id + day divisible by 5 are unavailable that day. The value plan maximises total value;
  the count (earliest finish) is reported alongside.
- Cable covers only the part of today's map reachable from the HQ.

## Operation counts

One family per module, as in Section 7.3. `pre_` marks preprocessing (the initial sort), counted separately.

| Algorithm | Counted (column `ops` in results.csv shows the first one) |
|---|---|
| capacity DP | table cells computed; items examined |
| value-per-kg greedy | key comparisons and element moves of the merge sort; items |
| exhaustive search | subsets evaluated (Gray code: one crate changes per step) |
| interval DP, earliest finish, value first, shortest first | key comparisons (sort and binary search), element moves, table cells (DP), element shifts (sorted list of chosen windows) |
| Dijkstra | relaxations attempted, nodes visited, edges examined, queue operations, heap comparisons and moves |
| Bellman-Ford | relaxations attempted (= edges examined), passes |
| level-by-level search | edges examined, nodes visited, maximum queue length |
| binary heap / sorted list | key comparisons and moves (shifts for the list); pre_ comparisons and moves of the arrival sort |
| Kruskal | find steps, unions, edges examined; pre_ key reads and placements of the counting sort |
| Prim with key array | key scans, edges examined |

## Changes after the proposal

All five primary algorithms and baselines of the proposal were retained. Additions: shortest-first as the
baseline for counting windows (the proposal named only a value baseline), Gray-code exhaustive search for module
A as the exact reference and the exponential experiment, and the level-by-level search as a timed third method
in module B. One detail changed: the proposal planned a bit table to rebuild the chosen crates (about 1 MB for
the largest case); the implementation keeps one byte per table cell (a bytearray), about 8 MB for the largest
case, because it is simpler and faster in Python. The proposal's step cost, tie rules and window rule were kept
unchanged.

## Results in short

Hardware: AMD Ryzen 7 8845HS, 15.3 GB RAM, Windows 11, Python 3.12.8, single-threaded. Time is the median of 5
runs after one discarded warm-up, with the interquartile range; memory is the peak traced by tracemalloc.
Of the 38 numbers predicted in prediction_log.md before the runs, 34 held; the four misses are explained there.

| Experiment | Primary | Baseline | Finding |
|---|---|---|---|
| knapsack_vary_n, vary_W (plots/fig01, fig02) | DP slope 1.01 in n, 1.02 in W; 0.41 s at n = 4000 | greedy slope 1.19, 42 times faster | greedy 99.9 to 100% of the optimum on pooled crates |
| knapsack_exhaustive (plots/fig03) | DP under 0.001 s up to n = 35 | base 1.986 per crate, 4.58 s at n = 25, DNF at n = 35 (about 4,200 s) | same optimum wherever both finish |
| windows_value, count (plots/fig04, fig05) | interval DP slope 1.18, 0.064 s at n = 16000 | value first 46 to 85% of the optimum; shortest first 96 to 99% of the count | |
| routes_master, corridor (plots/fig06, fig07) | Dijkstra slope 1.04, 0.012 s at V = 4096 | Bellman-Ford 162 times slower on trap case 4-48 and 446 times on the V = 4000 corridor (slope 2.01); 3.3 times at V = 128, but 0.66 to 1.01 times on the other master maps | |
| cable_master (plots/fig08) | Kruskal slope 0.96, 0.0073 s at V = 4096 | Prim slope 1.79 (2.02 from V = 511), 88 times slower at V = 4096 | same totals at every size |
| alarm_queue (plots/fig09) | heap slope 1.17, 0.199 s at m = 32000 | sorted list slope 1.97, 23 times slower | identical release order |

Campaign (results/campaign/), whole week, ours against the baseline, 0 problems found by the checks in all six:

| Case | Trips | Route cost (fewest roads) | Load value (greedy) | Window value (value first) |
|---|---|---|---|---|
| 1-04 tier S | 5 of 7 | 943 (1,031) | 1,221 (1,218, 99.8%) | 1,849 (1,770, 95.7%) |
| 1-24 tier M | 7 of 7 | 1,743 (1,743) | 3,502 (3,489, 99.6%) | 6,946 (4,007, 57.7%) |
| 1-44 tier L | 7 of 7 | 2,686 (2,786) | 59,957 (59,953, 100.0%) | 35,821 (21,698, 60.6%) |
| 6-48 trap 48 | 4 of 7 | 48 (320) | 66,287 (66,269, 100.0%) | 21,999 (10,248, 46.6%) |
| 8-47 trap 47 | 7 of 7 | 1,537 (2,297) | 380 (310, 81.6%) | 21,801 (12,040, 55.2%) |
| 2-46 trap 46 | 1 of 7 | 19,768 (19,768) | 55,737 (55,737, 100.0%) | 29,077 (14,981, 51.5%) |

Difficult scenario: case 8-47 (trap 47), Day 1. The truck holds 12 kg. The greedy takes the crate with the best
value per kg first and then cannot fit the pair that is worth more: 100 against 170 (58.8%). The DP finds 170.
On 6-48 (trap 48) the route with the fewest roads costs 182 on Day 2 against 18 for the cheapest.
Remaining limitation: on 2-46 (trap 46, a corridor) the closures cut the corridor from Day 2 on, so only one trip
is made all week; no routing algorithm can reach a destination that is disconnected.

## Recommendation (Problem N)

For the lead designer of the relief command.

A Relief inventory. Ship the capacity DP. Evidence: exact on every input (tier S claims, exhaustive search up to
n = 25), linear in crates and in capacity (plots/fig01, fig02), 0.41 s for 4,000 crates and 1,000 kg; on trap 47 the
greedy loses 41% of the value on one day. Assumption: weights are small whole kilograms, so crates x capacity
stays near 10 million table cells (about 1 s). Wrong when weights come in grams or the truck gets much larger:
watch the cell count n x (W + 1) of each day's load; above about 50 million cells (5 s on our PC) switch to the
greedy, which lost at most 0.6% on any campaign day outside trap 47.

B Route planning. Ship Dijkstra with the binary heap for cost and the level-by-level search for reachability.
Evidence: slope 1.04 and 0.012 s at 4,096 locations (plots/fig06); Bellman-Ford is 162 times slower on a trap map
and 446 times on a corridor (plots/fig07), and the fewest-roads route cost 6.7 times more over the week on 6-48.
Assumption: every step cost is zero or positive. Wrong when a step can have a negative cost (a reward for a
detour): the validation layer refuses a case with minutes below 1 or a penalty outside {0, 1, 2, 4, 6}, so the
first refused case is the signal.

C Rescue scheduling. Ship the weighted interval DP for value and earliest finish for counts. Evidence: optimal,
0.064 s for 16,000 windows (plots/fig04); most-valuable-first reaches only 46 to 85% (plots/fig04) and 47 to 61% over the
campaign week on M, L and trap cases. Assumption: each window is staffed by its own crew and windows interact
only by overlapping. Wrong when one crew must travel between sites: watch the share of chosen consecutive
windows whose gap is shorter than the travel time between their sites; once it is not zero the plan is not
feasible and a scheduling-with-travel method is needed.

D Emergency queue. Ship the binary heap. Evidence: slope 1.17 against 1.97 for the sorted list, 23 times faster
at 32,000 alarms (plots/fig09), identical order. Assumption: alarms arrive faster than one per tick, so the queue
grows. Wrong in the sense of not mattering when the queue stays short: at 500 alarms both take 1.5 ms. Watch the
largest number of waiting alarms per day; while it stays under a few hundred either structure is fine.

F Network planning. Ship Kruskal with counting sort and union-find. Evidence: slope 0.96, 0.0073 s at 4,096
locations, 88 times faster than Prim with an array (plots/fig08), same totals. Assumption: sparse maps (E at most 3V)
and whole-number cable costs from 1 to 100. Wrong on dense maps or real-valued costs: watch E / V of each day's
map; when it approaches V / 2 the array version of Prim catches up, and non-integer costs need a comparison sort.

Failure modes of the whole engine that worry us most, ranked:

1. Disconnected destinations. On flood days the closures cut whole corridors (2-46: 1 trip of 7; 6-48: 4 of 7).
   The engine reports the skipped trip but does not pick another reachable target or a partial delivery.
2. The capacity DP's cost grows with the capacity, not with the number of crates. A heavier truck or finer
   weights multiply both time and memory; nothing in the engine stops a day that would take minutes.
3. A gap in the validation layer. Fault injection showed that removing the overweight-load check is caught by
   only one failing test; the other five faults make 5 to 895 tests and sub-cases fail. A missing check lets a
   wrong plan through silently.

## Known limitations

- All times come from one PC; the slopes and ratios carry over, the absolute times do not.
- routes_master uses a different master case at each size, so its fits are weak (R^2 0.94 for Dijkstra, 0.81
  for Bellman-Ford); the corridor experiment is the controlled comparison. Dijkstra's V = 2000 corridor time is
  out of line with its operation count and is treated as a timing outlier.
- The knapsack DP at W = 8000 had an interquartile range of 22% of its median, the noisiest point above 1 ms.
  Points under 0.1 ms (the smallest maps and crate sets) have spreads of up to 27%, so their slopes carry less
  weight than those of the larger sizes.
- Exhaustive search has no size between 25 (finished) and 35 (DNF); the DNF time is extrapolated from the fit.
- The interface runs on the local machine only and is meant for one user.

## Sources

- T. H. Cormen, C. E. Leiserson, R. L. Rivest, C. Stein. Introduction to Algorithms, 3rd ed., MIT Press, 2009:
  merge sort (2.3), heaps and priority queues (6), counting sort (8.2), dynamic programming (15), activity
  selection and 0/1 knapsack (16.1, 16.2; weighted activity selection, exercise 16.1-5), disjoint-set forests
  (21.3), breadth-first search (22.2), Kruskal and Prim (23.2), Bellman-Ford (24.1), Dijkstra (24.3).
- LIFELINE master dataset, master_release_v1, https://www.kaggle.com/datasets/memoshine/lifeline-master-dataset
- Python documentation: time.perf_counter, tracemalloc, multiprocessing (https://docs.python.org/3/library/).
