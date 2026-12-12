"""64-Maze Blitz solver (make.fun).

For each maze, print the fewest 4-directional steps from S to E, or -1.

Method
------
Each maze is packed into one Python int used as a bitset: one bit per
cell, with a wall column padded on the right of every row so a step
left/right can never wrap into the neighbouring row.  A whole BFS
layer is then a handful of big-int shifts/ORs, which run in C:

    frontier = ((f << 1) | (f >> 1) | (f << W) | (f >> W)) & remaining

where W is the padded row width and `remaining` holds the open cells
not visited yet (so visited cells and walls are both excluded).

The one case where layer-by-layer bitset BFS loses is a tree-like
maze (a serpentine/spiral corridor or a perfect maze): the frontier
is a cell or two wide but there are thousands of layers, each paying
for shifts of the whole grid.  Those mazes are recognised exactly --
their open-cell adjacency graph has no more edges than open cells --
and are solved with a plain flat-grid BFS instead, which visits each
cell once.  As a safety net, if a bitset search ever finds its
frontier shrunk to a few cells with much of the grid still unvisited
(a long corridor after an open area), it hands its current frontier
and distance over to the plain BFS and continues from there.
"""

from os import listdir, makedirs

# '.'/'S'/'E' -> '1' (open), '#' -> '0' (wall).  The '0' padding
# inserted between rows is left unchanged.
_TO_BITS = bytes.maketrans(b".#SE", b"1011")
# Inverse map for handing a bitset state to the plain BFS:
# '1' (unvisited open) -> '.', '0' (wall or visited) -> '#'.
_FROM_BITS = bytes.maketrans(b"10", b".#")
_WALL = 35  # ord('#')


def _plain_bfs(grid, width, queue, dist, target):
    """BFS on a bytearray grid fully bordered by walls.

    `queue` holds the current frontier (all at distance `dist`);
    every cell already visited, and every wall, is '#' in `grid`.
    Returns the distance to `target`, or -1 if it is unreachable.
    """
    head = 0
    append = queue.append
    while head < len(queue):
        dist += 1
        end = len(queue)
        while head < end:
            u = queue[head]
            head += 1
            v = u - 1
            if grid[v] != _WALL:
                if v == target:
                    return dist
                grid[v] = _WALL
                append(v)
            v = u + 1
            if grid[v] != _WALL:
                if v == target:
                    return dist
                grid[v] = _WALL
                append(v)
            v = u - width
            if grid[v] != _WALL:
                if v == target:
                    return dist
                grid[v] = _WALL
                append(v)
            v = u + width
            if grid[v] != _WALL:
                if v == target:
                    return dist
                grid[v] = _WALL
                append(v)
    return -1


def _solve_plain(rows, n_rows, n_cols):
    """Plain BFS from scratch on a wall-bordered flat grid."""
    width = n_cols + 2
    border = b"#" * width
    grid = bytearray(
        border + b"".join(b"#" + row + b"#" for row in rows) + border
    )
    start = grid.find(83)  # 'S'
    target = grid.find(69)  # 'E'
    grid[start] = _WALL
    return _plain_bfs(grid, width, [start], 0, target)


def _continue_plain(remaining, frontier, dist, n_rows, n_cols, target_index):
    """Continue a bitset BFS with the plain BFS from the same state.

    `remaining`/`frontier` are bitsets over the padded grid (row width
    n_cols + 1, first cell most significant); `target_index` is E's
    index in that padded grid.  The plain grid gets a full wall border
    (width n_cols + 2), so indices are remapped row by row.
    """
    padded_width = n_cols + 1
    n_cells = n_rows * padded_width
    # Bit i of the padded grid (counted from the first cell) becomes
    # character i here; unvisited open cells are '.', the rest '#'.
    cells = format(remaining, "b").zfill(n_cells).encode().translate(_FROM_BITS)
    width = n_cols + 2
    border = b"#" * width
    grid = bytearray(
        border
        + b"".join(
            b"#" + cells[r * padded_width : r * padded_width + n_cols] + b"#"
            for r in range(n_rows)
        )
        + border
    )

    def remap(index):
        row, col = divmod(index, padded_width)
        return (row + 1) * width + col + 1

    queue = []
    while frontier:
        lowest = frontier & -frontier
        # Bit position counted from the last cell -> index from the first.
        queue.append(remap(n_cells - lowest.bit_length()))
        frontier ^= lowest
    return _plain_bfs(grid, width, queue, dist, remap(target_index))


def _solve_maze(rows, n_rows, n_cols):
    padded_width = n_cols + 1
    joined = b"0".join(rows) + b"0"  # one wall column of padding per row
    start = joined.find(83)  # 'S'
    target = joined.find(69)  # 'E'
    # One bit per padded cell, first cell most significant.  Neighbour
    # offsets are +-1 and +-padded_width in either bit order.
    mask = int(joined.translate(_TO_BITS), 2)

    # Tree-like mazes (corridors, perfect mazes) have at most as many
    # open-cell adjacencies as open cells; plain BFS wins there.
    open_cells = mask.bit_count()
    edges = (mask & (mask >> 1)).bit_count() + (
        mask & (mask >> padded_width)
    ).bit_count()
    if edges <= open_cells:
        return _solve_plain(rows, n_rows, n_cols)

    n_cells = len(joined)
    target_bit = 1 << (n_cells - 1 - target)
    frontier = 1 << (n_cells - 1 - start)
    remaining = mask ^ frontier
    dist = 0
    while True:
        frontier = (
            (frontier << 1)
            | (frontier >> 1)
            | (frontier << padded_width)
            | (frontier >> padded_width)
        ) & remaining
        if not frontier:
            return -1
        dist += 1
        if frontier & target_bit:
            return dist
        remaining ^= frontier
        # Safety net: a frontier this narrow with most of the grid
        # still unvisited means a long corridor; plain BFS, which
        # pays per cell rather than per layer, finishes faster.
        if dist % 32 == 0 and frontier.bit_count() <= 4:
            if remaining.bit_count() > 2000:
                return _continue_plain(
                    remaining, frontier, dist, n_rows, n_cols, target
                )


def solve(data):
    """Solve one input batch (bytes) and return a list of answers."""
    tokens = data.split()
    n_mazes = int(tokens[0])
    answers = []
    i = 1
    for _ in range(n_mazes):
        n_rows = int(tokens[i])
        n_cols = int(tokens[i + 1])
        rows = tokens[i + 2 : i + 2 + n_rows]
        i += 2 + n_rows
        answers.append(_solve_maze(rows, n_rows, n_cols))
    return answers


def main():
    name = listdir("/input")[0]
    with open("/input/" + name, "rb") as handle:
        answers = solve(handle.read())
    makedirs("/output", exist_ok=True)
    stem = name[:-3] if name.endswith(".in") else name.rsplit(".", 1)[0]
    with open("/output/" + stem + ".out", "w") as handle:
        handle.write("\n".join(map(str, answers)) + "\n")


if __name__ == "__main__":
    main()
