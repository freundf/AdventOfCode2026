import sys
from enum import Enum
from typing import NamedTuple, Callable

from util.solver import aoc_day, AdventSolver

sys.setrecursionlimit(10 ** 6)

class Neighbors(NamedTuple):
    up: bool | None
    down: bool | None
    left: bool | None
    right: bool | None


def transition_func(dx, dy) -> Callable[[tuple[int, int]], tuple[int, int]]:
    return lambda t: (t[0] + dx, t[1] + dy)


class Trace(Enum):
    value: str
    allowed_neighbors: Neighbors
    print_time: int
    transitions: list[Callable[[tuple[int, int]], tuple[int, int]]]

    def __new__(cls, value: str, neighbors: Neighbors, print_time: int,
                transitions: list[Callable[[tuple[int, int]], tuple[int, int]]]):
        obj = object.__new__(cls)
        obj._value_ = value
        obj.allowed_neighbors = neighbors
        obj.print_time = print_time
        obj.transitions = transitions
        return obj

    @classmethod
    def candidates_from_neighbors(cls, neighbors: Neighbors) -> list["Trace"]:
        matches = [
            member
            for member in cls
            if member not in (cls.Obstruction, cls.Damaged)
               and all(
                obs is None or req == obs
                for req, obs in zip(member.allowed_neighbors, neighbors)
            )
        ]
        return matches

    @classmethod
    def from_neighbors(cls, neighbors: Neighbors):
        matches = cls.candidates_from_neighbors(neighbors)
        return matches[0] if len(matches) == 1 else None

    Obstruction = ('#', Neighbors(False, False, False, False), 0, [])
    Damaged = ('.', Neighbors(None, None, None, None), 0, [])
    Vertical = ('|', Neighbors(True, True, False, False), 2, [transition_func(0, -1), transition_func(0, 1)])
    Horizontal = ('-', Neighbors(False, False, True, True), 3, [transition_func(-1, 0), transition_func(1, 0)])
    CornerDownRight = ('F', Neighbors(False, True, False, True), 5, [transition_func(1, 0), transition_func(0, 1)])
    CornerDownLeft = ('7', Neighbors(False, True, True, False), 7, [transition_func(-1, 0), transition_func(0, 1)])
    CornerUpRight = ('L', Neighbors(True, False, False, True), 11, [transition_func(1, 0), transition_func(0, -1)])
    CornerUpLeft = ('J', Neighbors(True, False, True, False), 13, [transition_func(-1, 0), transition_func(0, -1)])


class Mainboard:
    def __init__(self, traces: list[list[Trace]]):
        self.traces = {
            (x, y): t
            for y, row in enumerate(traces)
            for x, t in enumerate(row)
        }
        self.width = len(traces[0])
        self.height = len(traces)

    def _neighbors(self, x: int, y: int) -> Neighbors:
        up_tile = self.traces.get((x, y - 1), Trace.Obstruction)
        down_tile = self.traces.get((x, y + 1), Trace.Obstruction)
        left_tile = self.traces.get((x - 1, y), Trace.Obstruction)
        right_tile = self.traces.get((x + 1, y), Trace.Obstruction)

        return Neighbors(
            up=up_tile.allowed_neighbors.down,
            down=down_tile.allowed_neighbors.up,
            left=left_tile.allowed_neighbors.right,
            right=right_tile.allowed_neighbors.left,
        )

    def _possible_repairs(
            self, pos, must_connect_to, must_not_connect_to = None
    ) -> list[Trace]:
        """Return candidate traces at `pos` that link back to `must_connect_to`."""
        valid: list[Trace] = []
        for candidate in Trace:
            if candidate in (Trace.Obstruction, Trace.Damaged):
                continue
            targets = [fn(pos) for fn in candidate.transitions]
            if must_connect_to not in targets:
                continue
            if must_not_connect_to is not None and must_not_connect_to in targets:
                continue
            # Ensure every outgoing connection leads to an in-bounds non-obstruction tile
            if any(
                    self.traces.get(t) in (None, Trace.Obstruction)
                    for t in targets
            ):
                continue
            valid.append(candidate)
        return valid


    """
    def _possible_repairs(self, pos: tuple[int, int]) -> list[Trace]:
        current_trace = self.traces.get(pos)
        if current_trace is None:
            return []
        if current_trace != Trace.Damaged:
            return [current_trace]

        return Trace.candidates_from_neighbors(self._neighbors(pos[0], pos[1]))
    """
    
    def _oob(self, pos: tuple[int, int]) -> bool:
        return self.width <= pos[0] < 0 or self.height <= pos[1] < 0

    def fill_traces(self) -> bool:
        self.fill_unambiguous_traces()

    def fill_unambiguous_traces(self):
        damaged = {
            pos for pos, trace in self.traces.items() if trace == Trace.Damaged
        }
        while damaged:
            x, y = damaged.pop()
            if self.traces[(x, y)] != Trace.Damaged:
                continue

            trace = Trace.from_neighbors(self._neighbors(x, y))
            if trace is not None:
                self.traces[(x, y)] = trace
                for nx, ny in ((x, y + 1), (x, y - 1), (x - 1, y), (x + 1, y)):
                    if self.traces.get((nx, ny)) == Trace.Damaged:
                        damaged.add((nx, ny))

    def get_print_time(self):
        time = 0
        for (i, j), trace in self.traces.items():
            time += trace.print_time * (1 + j + 1000 * i)

        return time
    
    def write_board(self, filename) -> None:
        lines = [
            "".join(self.traces[(x, y)]._value_ for x in range(self.width))
            for y in range(self.height)
        ]
        with open(filename, 'w') as f:
            f.writelines(f"{line}\n" for line in lines)


@aoc_day(2026, 9)
class Day09(AdventSolver):
    def preprocess(self, puzzle_input: str) -> Mainboard:
        return Mainboard([
            [Trace(x) for x in line] for line in puzzle_input.splitlines()
        ])

    def part1(self):
        self.puzzle_data.fill_unambiguous_traces()
        self.puzzle_data.write_board('9_out.txt')
        return self.puzzle_data.get_print_time()

    def part2(self):
        self.puzzle_data.fill_traces()
        return self.puzzle_data.get_print_time()


if __name__ == "__main__":
    day09 = Day09()
    print(day09.run())
