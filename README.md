# 64-Maze Blitz: Fastest Python Solver Wins

[![make.fun · u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![rank](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/guluguluyuyu-hue/maze64-blitz-solver/rank.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![reward](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/guluguluyuyu-hue/maze64-blitz-solver/reward.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)

Entry for the [make.fun](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142) bounty
"64-Maze Blitz: Fastest Python Solver Wins" ($2 prize pool, 3 paid
places). `main.py` (Python 3.13, standard library only) reads the
batch of mazes from the only file in `/input` and writes one answer
per maze to `/output/<id>.out`: the fewest 4-directional steps from
`S` to `E`, or `-1` if `E` is unreachable.

## Method

Each maze is packed into a single Python int used as a bitset — one
bit per cell, with a wall column padded on the right of every row so
steps never wrap between rows. A whole BFS layer is then a handful of
big-int shifts and ORs executed in C:

```
frontier = ((f << 1) | (f >> 1) | (f << W) | (f >> W)) & remaining
```

where `W` is the padded row width and `remaining` holds the open
cells not yet visited. Input is parsed as bytes (`bytes.split` plus a
`bytes.translate` to `0`/`1` characters fed to `int(..., 2)`), so
there is no per-cell Python work in parsing either.

The one case where layer-by-layer bitset BFS loses is a tree-like maze
(serpentine/spiral corridors, perfect mazes): the frontier is a cell
or two wide but there are thousands of layers, each paying for shifts
of the whole grid. Those mazes are recognised exactly — their
open-cell adjacency graph has no more edges than open cells, counted
with two shifted ANDs and `int.bit_count()` — and are solved with a
plain flat-grid BFS over a wall-bordered `bytearray` instead, which
visits each cell once. As a safety net, if a bitset search ever finds
its frontier shrunk to a few cells with much of the grid still
unvisited (a long corridor after an open area), it hands its current
frontier and distance to the plain BFS and continues from there.

## Verification

- All 3 public examples from the kit match exactly, including the
  40-maze practice batch (~212,000 cells) and the 15 edge mazes
  (2x2, 2x120 and 120x2 corridors, boxed-in `S`, diagonal-only
  `E`, unreachable exits).
- 305 generated mazes (random walls at several densities, sizes
  2x2–40x40, plus serpentines up to 120x120) agree with a naive
  reference BFS, as does a constructed open-area-then-serpentine maze
  that exercises the bitset-to-plain handover.
- End-to-end run through real `/input` and `/output` directories
  reproduces the practice reference output byte for byte.

## Benchmark

Local timings (Python 3.12, best of 20 runs of the solver core;
the grader runs Python 3.13):

- Practice batch, 40 mazes / ~212k cells: **~9 ms**
  (~42 ms wall for a full process run including Python start-up).
- 64 open 62x62 mazes, 246k cells: **~9 ms**.
- 64 random-wall (30%) 62x62 mazes, 246k cells: **~8 ms**.
- 39 serpentine 80x80 mazes, 250k cells (plain-BFS path): **~52 ms**.

All are far inside the 0.75 s per-test cap.

Referral code: `b55cwpv7`
