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
