import time

from day01 import Day01


class AdventOfCode:
    def __init__(self, use_examples: bool = False):
        self.days = [Day01(use_examples),
                     ]

    def solve(self):
        for i, day in enumerate(self.days):
            start = time.perf_counter()
            part1, part2 = day.run()
            end = time.perf_counter()
            print(f"Day {i + 1}: Part 1: {part1}, Part 2: {part2}, in {(end - start) * 1000:.3f} ms" )


if __name__ == "__main__":
    aoc = AdventOfCode(use_examples=False)
    aoc.solve()