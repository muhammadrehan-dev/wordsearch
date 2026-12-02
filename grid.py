import random
import string

GRID_SIZE = 10
WORD_COUNT = 8

DIFFICULTIES: dict[str, tuple[int, int]] = {
    "Easy (10x10)": (10, 8),
    "Medium (15x15)": (15, 12),
    "Hard (20x20)": (20, 16),
    "Expert (25x25)": (25, 20),
}

DIRECTIONS: tuple[tuple[int, int], ...] = (
    (0, 1),    # right
    (0, -1),   # left
    (1, 0),    # down
    (-1, 0),   # up
    (1, 1),    # down-right
    (1, -1),   # down-left
    (-1, 1),   # up-right
    (-1, -1),  # up-left
)


def _can_place(
    grid: list[list[str]], word: str, row: int, col: int, dr: int, dc: int
) -> bool:
    size = len(grid)
    end_r = row + dr * (len(word) - 1)
    end_c = col + dc * (len(word) - 1)
    if not (0 <= end_r < size and 0 <= end_c < size):
        return False

    for i, ch in enumerate(word):
        cell = grid[row + dr * i][col + dc * i]
        if cell not in ("", ch):
            return False
    return True


def _has_collinear_overlap(
    word: str,
    row: int,
    col: int,
    dr: int,
    dc: int,
    cell_dirs: dict[tuple[int, int], set[tuple[int, int]]],
) -> bool:
    for i in range(len(word)):
        dirs = cell_dirs.get((row + dr * i, col + dc * i))
        if dirs and ((dr, dc) in dirs or (-dr, -dc) in dirs):
            return True
    return False


def _sector(row: int, col: int, size: int) -> tuple[int, int]:
    return (min(2, (row * 3) // size), min(2, (col * 3) // size))


def _place_word(
    grid: list[list[str]],
    word: str,
    row: int,
    col: int,
    dr: int,
    dc: int,
    cell_dirs: dict[tuple[int, int], set[tuple[int, int]]],
    sector_counts: list[list[int]],
    dir_counts: dict[tuple[int, int], int],
) -> list[tuple[int, int]]:
    size = len(grid)
    coords: list[tuple[int, int]] = []
    for i, ch in enumerate(word):
        r, c = row + dr * i, col + dc * i
        grid[r][c] = ch
        cell_dirs.setdefault((r, c), set()).add((dr, dc))
        sr, sc = _sector(r, c, size)
        sector_counts[sr][sc] += 1
        coords.append((r, c))
    dir_counts[(dr, dc)] = dir_counts.get((dr, dc), 0) + 1
    return coords


def _slot_score(
    word: str,
    row: int,
    col: int,
    dr: int,
    dc: int,
    size: int,
    sector_counts: list[list[int]],
    dir_counts: dict[tuple[int, int], int],
) -> float:
    sector_load = sum(
        sector_counts[sr][sc]
        for sr, sc in (_sector(row + dr * i, col + dc * i, size) for i in range(len(word)))
    )
    dir_load = dir_counts.get((dr, dc), 0) * 3.0
    return sector_load + dir_load + random.uniform(0.0, 2.5)


def _find_crossing_slots(
    grid: list[list[str]],
    word: str,
    size: int,
    cell_dirs: dict[tuple[int, int], set[tuple[int, int]]],
) -> list[tuple[int, int, int, int]]:
    by_letter: dict[str, list[tuple[int, int]]] = {}
    for (r, c) in cell_dirs:
        by_letter.setdefault(grid[r][c], []).append((r, c))

    crossings: list[tuple[int, int, int, int]] = []
    seen: set[tuple[int, int, int, int]] = set()
    for i, ch in enumerate(word):
        for r, c in by_letter.get(ch, ()):
            existing_dirs = cell_dirs[(r, c)]
            for dr, dc in DIRECTIONS:
                if (dr, dc) in existing_dirs or (-dr, -dc) in existing_dirs:
                    continue
                sr, sc = r - dr * i, c - dc * i
                slot = (sr, sc, dr, dc)
                if slot in seen:
                    continue
                seen.add(slot)
                if (
                    0 <= sr < size
                    and 0 <= sc < size
                    and _can_place(grid, word, sr, sc, dr, dc)
                    and not _has_collinear_overlap(word, sr, sc, dr, dc, cell_dirs)
                ):
                    crossings.append(slot)
    return crossings


def _try_place_word(
    grid: list[list[str]],
    word: str,
    size: int,
    cell_dirs: dict[tuple[int, int], set[tuple[int, int]]],
    sector_counts: list[list[int]],
    dir_counts: dict[tuple[int, int], int],
    prefer_crossing: bool,
) -> list[tuple[int, int]] | None:
    if prefer_crossing:
        crossings = _find_crossing_slots(grid, word, size, cell_dirs)
        if crossings:
            best = min(
                crossings,
                key=lambda s: _slot_score(
                    word, s[0], s[1], s[2], s[3], size, sector_counts, dir_counts
                ),
            )
            return _place_word(
                grid, word, best[0], best[1], best[2], best[3], cell_dirs, sector_counts, dir_counts
            )

    # Sample random valid placements and pick the one in the least-crowded region/direction.
    candidates: list[tuple[int, int, int, int]] = []
    for _ in range(320):
        r = random.randrange(size)
        c = random.randrange(size)
        dr, dc = random.choice(DIRECTIONS)
        if _can_place(grid, word, r, c, dr, dc) and not _has_collinear_overlap(
            word, r, c, dr, dc, cell_dirs
        ):
            candidates.append((r, c, dr, dc))
            if len(candidates) >= 40:
                break

    if candidates:
        best = min(
            candidates,
            key=lambda s: _slot_score(
                word, s[0], s[1], s[2], s[3], size, sector_counts, dir_counts
            ),
        )
        return _place_word(
            grid, word, best[0], best[1], best[2], best[3], cell_dirs, sector_counts, dir_counts
        )

    slots = [
        (r, c, dr, dc)
        for r in range(size)
        for c in range(size)
        for dr, dc in DIRECTIONS
    ]
    random.shuffle(slots)
    for r, c, dr, dc in slots:
        if _can_place(grid, word, r, c, dr, dc) and not _has_collinear_overlap(
            word, r, c, dr, dc, cell_dirs
        ):
            return _place_word(
                grid, word, r, c, dr, dc, cell_dirs, sector_counts, dir_counts
            )
    return None


def generate_grid(
    word_pool: list[str], size: int = GRID_SIZE, count: int = WORD_COUNT
) -> tuple[list[list[str]], dict[str, list[tuple[int, int]]]]:
    """Generate a size x size letter grid hiding `count` words across all sectors and 8 directions."""
    candidates = [w.upper() for w in word_pool if len(w) <= size]
    chosen = random.sample(candidates, min(count, len(candidates)))
    ordered = sorted(chosen, key=len, reverse=True)
    # Scatter anchor words first across the board, then allow ~45% of words to cross them.
    scatter_quota = max(4, (len(ordered) * 55) // 100)

    for _ in range(25):
        grid = [["" for _ in range(size)] for _ in range(size)]
        cell_dirs: dict[tuple[int, int], set[tuple[int, int]]] = {}
        sector_counts = [[0, 0, 0] for _ in range(3)]
        dir_counts: dict[tuple[int, int], int] = {}
        placements: dict[str, list[tuple[int, int]]] = {}
        placed_all = True

        for idx, word in enumerate(ordered):
            prefer_crossing = idx >= scatter_quota and random.random() < 0.8
            coords = _try_place_word(
                grid, word, size, cell_dirs, sector_counts, dir_counts, prefer_crossing
            )
            if coords is None:
                placed_all = False
                break
            placements[word] = coords

        if placed_all:
            for r in range(size):
                for c in range(size):
                    if grid[r][c] == "":
                        grid[r][c] = random.choice(string.ascii_uppercase)
            ordered_placements = {w: placements[w] for w in chosen}
            return grid, ordered_placements

    raise RuntimeError("Failed to place all words in grid.")


def get_line_cells(
    start: tuple[int, int], end: tuple[int, int]
) -> list[tuple[int, int]]:
    """Return cell coordinates along a straight horizontal, vertical, or diagonal line."""
    r1, c1 = start
    r2, c2 = end
    dr = r2 - r1
    dc = c2 - c1

    if dr == 0 and dc == 0:
        return [start]
    if dr != 0 and dc != 0 and abs(dr) != abs(dc):
        return []

    step_r = (dr > 0) - (dr < 0)
    step_c = (dc > 0) - (dc < 0)
    steps = max(abs(dr), abs(dc)) + 1
    return [(r1 + step_r * i, c1 + step_c * i) for i in range(steps)]


if __name__ == "__main__":
    from words import WORDS_BY_GENRE

    for genre, pool in WORDS_BY_GENRE.items():
        for size, count in DIFFICULTIES.values():
            test_grid, test_placements = generate_grid(pool, size=size, count=count)
            assert len(test_grid) == size and all(
                len(row) == size for row in test_grid
            ), f"{genre} ({size}x{size}): grid dimensions mismatch"
            assert all(
                0 <= r < size and 0 <= c < size
                for coords in test_placements.values()
                for r, c in coords
            ), f"{genre} ({size}x{size}): word out of bounds"
            assert all(
                "".join(test_grid[r][c] for r, c in coords) == word
                for word, coords in test_placements.items()
            ), f"{genre} ({size}x{size}): placed word mismatch"

    print("All grid checks passed.")
