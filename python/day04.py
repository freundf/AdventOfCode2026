from dataclasses import dataclass

from util.solver import aoc_day, AdventSolver


@dataclass(frozen=True)
class Barcode:
    pattern: str

    def min_instructions(self) -> int:
        for period in range(1, len(self.pattern) + 1):
            if self._supports_period(period):
                return period
        return len(self.pattern)

    def _supports_period(self, period: int) -> bool:
        for offset in range(period):
            expected_color: str | None = None
            for idx in range(offset, len(self.pattern), period):
                ch = self.pattern[idx]
                if ch == "?":
                    continue
                if expected_color is None:
                    expected_color = ch
                elif expected_color != ch:
                    return False
        return True

PuzzleData = str
@aoc_day(2026, 4)
class Day04(AdventSolver):
    def preprocess(self, puzzle_input: str) -> PuzzleData:
        return puzzle_input
    
    def part1(self):
        barcodes = [Barcode(x) for x in self.puzzle_data]
        return sum(barcode.min_instructions() for barcode in barcodes)
    
    def part2(self):
        return Barcode("".join(self.puzzle_data.splitlines())).min_instructions()
    
    

if __name__ == '__main__':
    solver = Day04(use_example=False)
    print(solver.run())