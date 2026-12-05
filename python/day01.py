from collections import defaultdict
import heapq
from operator import itemgetter
from typing import Iterable

from util.solver import AdventSolver, aoc_day


@aoc_day(2026, 1)
class Day01(AdventSolver):

    def preprocess(self, puzzle_input: str) -> Iterable[tuple[int, int]]:
        ids = [int(line) for line in puzzle_input.splitlines()]
        counts = defaultdict(int)
        for x in ids:
            counts[x] += 1
            
        return counts.items()

    def part1(self) -> int:
        most_common = heapq.nlargest(3, self.puzzle_data, key=itemgetter(1))
        total = 1
        for x, _ in most_common:
            total *= x
            
        return total

    def part2(self) -> int:
        least_common = heapq.nsmallest(3, self.puzzle_data, key=itemgetter(1))
        total = 1
        for x, _ in least_common:
            total *= x

        return total
    
    
if __name__ == "__main__":
    solver = Day01(use_example=False)
    print(solver.run())
