from math import sqrt, ceil
from collections import defaultdict
from dataclasses import dataclass

from util.solver import AdventSolver, aoc_day

@dataclass
class Password:
    seed: str

    def _extend(self, n: int) -> str:
        i = 1
        while len(self.seed) < n:
            for x in reversed(self.seed[i - 1 : 2 * i - 1]):
                self.seed += x
            i += 1

        return self.seed

    def get(self, start, length: int) -> str:
        return self._extend(start + length)[start - 1 : start + length - 1]

    def get_closed(self, start, length: int) -> str:
        pw = ""
        for position in range(start, start + length):
            while position > len(self.seed):
                offset = position - len(self.seed)
                step = ceil(-0.5 + sqrt(0.25 + 2 * offset))
                prev_end = step * (step - 1) // 2
                pos_in_step = offset - prev_end
                position = 2 * step - pos_in_step
            pw += self.seed[position - 1]
        return pw

PuzzleData = tuple[str, int, int]
@aoc_day(2026, 8)
class Day08(AdventSolver):
    def preprocess(self, puzzle_input: str) -> PuzzleData:
        lines = puzzle_input.splitlines()
        seed = lines[0].split(" ")[1]
        start = lines[1].split(" ")[2]
        length = lines[2].split(" ")[2]
        return seed, int(start), int(length)


    def part1(self):
        return Password(self.puzzle_data[0]).get(self.puzzle_data[1], self.puzzle_data[2])

    def part2(self):
        return Password(self.puzzle_data[0]).get_closed(self.puzzle_data[1] + 100_000_000_000_000, self.puzzle_data[2])


if __name__ == '__main__':
    solver = Day08(use_example=False)
    print(solver.run())