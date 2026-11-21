# Prediction log

Each entry is written before its round of experiments and committed before the round is run.
After the run we add what we got wrong and why. Experiment commands: `python main.py experiments --round N`.

All experiments run on Saram's PC. Its processor and memory are recorded by the run itself in
results/hardware.txt; we make no assumption about them. The absolute times below are calibrated only on the
seven-day campaign that was run on that PC on 2026-11-21 (`python main.py campaign --save`), before any
experiment. What that campaign showed (day 1 times of one run each):

- Capacity DP: 0.484 s for 1193 crates and capacity 4060 (case 6-48), about 100 ns per table cell;
  0.388 s for 1021 crates and capacity 4100 (case 1-44), about 93 ns per cell.
- Value-per-kg greedy: 0.0023 s for 1193 crates (6-48), 0.0017 s for 1021 crates (1-44).
- Weighted interval DP: 0.0042 s for 1638 windows (6-48); most valuable first 0.0034 s.
- Alarm queues on 4,027 alarms (6-48): heap 0.019 s, sorted list 0.141 s.
- Prim with a key array: 0.082 s for V = 1500 (6-48), about 36 ns per key scan; Kruskal 0.0031 s for
  V = 1243, E = 2766 (8-47).
- Dijkstra: 0.0023 s for V = 781, E = 1150 (1-44); 0.0047 s for V = 1243, E = 2766 (8-47).
- Bellman-Ford was faster than Dijkstra on every master map in the campaign: 0.0015 s against 0.0023 s on 1-44,
  0.0033 s against 0.0047 s on 8-47, 0.0008 s against 0.0011 s on 6-48.

## Round 1: modules A and C

Written 2026-11-21 (PKT), before the run.

Experiments: knapsack_vary_n (n = 125 to 4000, W = 1000), knapsack_vary_W (W = 250 to 8000, n = 1000),
windows_value and windows_count (n = 250 to 16000).

Expected winners: the exact methods (capacity DP, weighted interval DP, earliest finish) win on value; the
value-per-kg greedy wins on time for module A. For module C both methods are O(n log n), so neither should
win clearly on time.

Predictions:

1. Capacity DP, time against n at fixed W: log-log slope 1.00, tolerance 0.10. At n = 4000: 0.40 s
   (tolerance: 0.20 to 0.80 s).
2. Value-per-kg greedy against n: slope 1.10, tolerance 0.15. At n = 4000: 0.010 s (0.005 to 0.02 s).
   DP is slower than the greedy by a factor of about 40 at n = 4000 (15 to 100).
3. Capacity DP against W at n = 1000: slope 1.00, tolerance 0.10; at W = 8000: 0.80 s (0.40 to 1.6 s).
   The greedy does not depend on W: slope 0.0, tolerance 0.1.
4. Greedy load value: at least 99.0% of the optimum for n of 1000 and more (we accept 97% to 100%).
5. Weighted interval DP and earliest finish: slope 1.10, tolerance 0.10. At n = 16000 the weighted interval DP
   takes 0.055 s (0.027 to 0.11 s). Most-valuable-first: slope 1.10, tolerance 0.15; its time is 0.7 to 1.5
   times the DP time at every size.
6. Most-valuable-first reaches 45% of the optimal window value at n = 16000 (tolerance 15 percentage points).
   Shortest-first reaches 90% of the optimal count (tolerance 7 points).

Reasoning: the DP fills n rows of W + 1 cells with constant work per cell, so time is linear in each of n and W;
at 100 ns per cell, n = 4000 and W = 1000 give 4.0 million cells. The greedy is a merge sort (n log n
comparisons; between n = 125 and 4000 the log factor adds about 0.1 to the slope) plus one pass; scaling
0.0023 s at n = 1193 by n log n gives about 0.009 s at n = 4000. The interval DP scales the same way from
0.0042 s at n = 1638. With W = 1000 kg and crates of 1 to 20 kg, about 100 crates fit, so the greedy loses at
most about one crate's value at the end. Windows of the pooled cases overlap a lot (tier L cases have hundreds
of overlaps per window), so a long valuable window blocks many others and the value-first rule loses about half.

After the run: (to be filled in)

## Round 2: modules B and F

Written 2026-11-21 (PKT), before the run.

Experiments: routes_master and cable_master (master networks with V close to 8, 32, 128, 512, 2048 and one
synthetic graph with V = 4096, E = 1.5 V), routes_corridor (synthetic corridors, V = 250 to 4000, shuffled ids).

Expected winners: Kruskal over Prim with a key array at every size from V = 32. Dijkstra over Bellman-Ford on
corridors. On master networks we do not expect a clear winner between Dijkstra and Bellman-Ford.

Predictions:

1. Dijkstra: slope 1.15, tolerance 0.15. At V = 4096: 0.015 s (0.0075 to 0.03 s).
2. Bellman-Ford on master networks: slope 1.2, tolerance 0.3; its time is between 0.5 and 2 times the
   Dijkstra time at every size from V = 128.
3. Bellman-Ford on corridors: slope 1.9, tolerance 0.2; at V = 4000 at least 50 times slower than Dijkstra.
4. Level-by-level search (fewest roads) is the fastest of the three at every size, slope 1.0, tolerance 0.1.
5. Kruskal: slope 1.10, tolerance 0.15; at V = 4096 about 0.007 s (0.0035 to 0.014 s). Prim with a key array:
   slope 1.95, tolerance 0.15; at V = 4096 Prim takes 0.6 s (0.3 to 1.2 s) and is at least 50 times slower
   than Kruskal.

Reasoning: Dijkstra does E log V heap work; scaling 0.0023 s at V = 781, E = 1150 by E log V gives about
0.015 s for V = 4096, E = 6144. Bellman-Ford with early stop needs about one pass per road on the longest
cheapest route, so its cost depends on the shape of the map. Master networks have small hop diameters, so it
stops after a few passes, and each pass is a plain loop over the roads while Dijkstra pays for heap operations
in Python; the campaign showed Bellman-Ford ahead on all three large master maps. A corridor has a diameter of
about V / 2, so V / 2 passes of 2E steps give V squared growth and Dijkstra must win there. Kruskal after a
counting sort is almost linear; Prim with an array scans V keys V times, and at 36 ns per scan
4096 squared scans take about 0.6 s.
Risk we see: on master networks the ids may follow the routes (as in case 6-48), which makes Bellman-Ford even
faster; on the shuffled corridors this cannot happen.

After the run: (to be filled in)

## Round 3: module D and exhaustive search for module A

Written 2026-11-21 (PKT), before the run.

Experiments: alarm_queue (pooled alarms, m = 500 to 32000), knapsack_exhaustive (n = 6, 9, 13, 18, 25, 35,
capacity 40% of the total weight).

Expected winners: the binary heap over the sorted list; the capacity DP over exhaustive search at every n.

Predictions:

1. Heap: slope 1.10, tolerance 0.10; at m = 32000: 0.18 s (0.09 to 0.36 s).
2. Sorted list: slope 1.8, tolerance 0.2; at m = 32000: 6 s (3 to 12 s), about 33 times slower than the heap
   (15 to 80).
3. Exhaustive search, semi-log fit of time against n: base 2.00, tolerance 0.08. At n = 25: 5.0 s (2.5 to 10 s).
4. n = 35 is DNF: we predict about 5,200 s, far over the 5-minute limit. The DP stays under 0.01 s at every n.

Reasoning: alarms arrive faster than one per tick (1.25 to 1.75 per tick), so the waiting queue grows with m
(about 0.4 m at the end of a pooled stream). The heap pays log q per alarm; the sorted list walks past about q / 2
alarms per insertion, so m q grows like m squared. Scaling the campaign times at m = 4027 (heap 0.019 s,
sorted list 0.141 s) to m = 32000 gives the figures above. Exhaustive search visits 2^n subsets with constant
work each (Gray-code order changes one crate per step), so its time doubles with every extra crate. The campaign
does not run exhaustive search, so its cost per step is estimated from the capacity DP cost on this PC: one
Gray-code step does about one and a half times the work of one DP cell (find the changed crate, update weight
and value, compare with the capacity and the best), so about 150 ns per subset, and 2^25 subsets take
about 5.0 s.

After the run: (to be filled in)
