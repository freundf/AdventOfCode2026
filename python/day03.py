from bisect import bisect_right
from collections import namedtuple, defaultdict
from typing import Callable

from AdventOfCode2026.python.util.solver import aoc_day, AdventSolver


Tree = namedtuple('Tree', ['x', 'y'])
TREE_MARKER = '#'

class Forest:
    def __init__(self, trees: list[list[bool]]):
        self.tree_set = {
            Tree(i, j)
            for i, row in enumerate(trees)
            for j, x in enumerate(row)
            if x
        }

        self.tree_grid = trees

        by_y: dict[int, list[Tree]] = defaultdict(list)
        for tree in self.tree_set:
            by_y[tree.y].append(tree)

        self.by_y: dict[int, list[Tree]] = {
            y: sorted(row, key=lambda t: t.x)
            for y, row in by_y.items()
        }
        self.ys_desc: list[int] = sorted(self.by_y.keys(), reverse=True)

    def count_horizontal_squares(self) -> int:
        squares = 0
        trees_set = self.tree_set

        for ay, row in self.by_y.items():
            for a in row:
                ax = a.x
                for b in row:
                    bx = b.x
                    if ax <= bx:
                        continue
                    dx = bx - ax
                    if (ax, ay + dx) in trees_set and (bx, ay + dx) in trees_set:
                        squares += 1

        return squares

    def count_rotated_squares(self) -> int:
        squares = 0
        trees_set = self.tree_set
        by_y = self.by_y
        ys_desc = self.ys_desc

        for a in trees_set:
            ax, ay = a.x, a.y

            for y in ys_desc:
                if y >= ay:
                    continue

                row = by_y[y]
                cut = bisect_right(row, ax, key=lambda t: t.x)
                dy = y - ay

                for idx in range(cut):
                    b = row[idx]
                    dx = b.x - ax
                    if (ax - dy, ay + dx) in trees_set and (b.x - dy, y + dx) in trees_set:
                        squares += 1

        return squares


PuzzleInput = Forest
@aoc_day(2026, 3)
class Day03(AdventSolver):
    def preprocess(self, puzzle_input: str) -> Forest:
        return Forest([
            [cell == TREE_MARKER for cell in row]
            for row in puzzle_input.splitlines()
        ])

    def part1(self) -> int:
        return self.puzzle_data.count_horizontal_squares()

    def part2(self) -> int:
        return self.puzzle_data.count_rotated_squares()


if __name__ == "__main__":
    solver = Day03(use_example=False)
    print(solver.run())
