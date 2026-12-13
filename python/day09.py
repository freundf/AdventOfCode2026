import sys
from collections import deque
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


OFFSET_TO_TRACE = {
        frozenset(((0, -1), (0, 1))): Trace.Vertical,
        frozenset(((-1, 0), (1, 0))): Trace.Horizontal,
        frozenset(((1, 0), (0, 1))): Trace.CornerDownRight,
        frozenset(((-1, 0), (0, 1))): Trace.CornerDownLeft,
        frozenset(((1, 0), (0, -1))): Trace.CornerUpRight,
        frozenset(((-1, 0), (0, -1))): Trace.CornerUpLeft,
    }


class UnionFind:
    def __init__(self, items: list[tuple[int, int]]):
        self.parent: dict[tuple[int, int], tuple[int, int]] = {
            item: item for item in items
        }
        self.num_components: int = len(items)

    def find(self, item: tuple[int, int]) -> tuple[int, int]:
        root = item
        while self.parent[root] != root:
            root = self.parent[root]

        curr = item
        while self.parent[curr] != root:
            nxt = self.parent[curr]
            self.parent[curr] = root
            curr = nxt

        return root

    def union(self, a: tuple[int, int], b: tuple[int, int]) -> bool:
        root_a = self.find(a)
        root_b = self.find(b)
        if root_a == root_b:
            return False

        self.parent[root_b] = root_a
        self.num_components -= 1
        return True

    def connected(self, a: tuple[int, int], b: tuple[int, int]) -> bool:
        return self.find(a) == self.find(b)
    

class Mainboard:
    def __init__(self, traces: list[list[Trace]]):
        self.traces = {
            (x, y): t
            for y, row in enumerate(traces)
            for x, t in enumerate(row)
        }
        self.width = len(traces[0])
        self.height = len(traces)

    def _decide_edge(
            self,
            a: tuple[int, int],
            b: tuple[int, int],
            connect: bool,
            connected: dict[tuple[int, int], set[tuple[int, int]]],
            undecided: dict[tuple[int, int], set[tuple[int, int]]],
            segments: UnionFind,
            pending: deque[tuple[int, int]],
    ) -> None:
        if b not in undecided[a]:
            return

        undecided[a].remove(b)
        undecided[b].remove(a)

        if connect:
            connected[a].add(b)
            connected[b].add(a)
            segments.union(a, b)

        pending.extend((a, b))

        for pos in (a, b):
            if len(connected[pos]) == 2:
                offsets = frozenset(
                    (nb[0] - pos[0], nb[1] - pos[1]) for nb in connected[pos]
                )
                self.traces[pos] = OFFSET_TO_TRACE[offsets]

    def _propagate_local_rules(
            self,
            connected: dict[tuple[int, int], set[tuple[int, int]]],
            undecided: dict[tuple[int, int], set[tuple[int, int]]],
            segments: UnionFind,
            pending: deque[tuple[int, int]],
    ) -> None:
        while pending:
            pos = pending.popleft()
            c_len = len(connected[pos])
            u_len = len(undecided[pos])

            if c_len == 2:
                for other in list(undecided[pos]):
                    self._decide_edge(
                        pos, other, False, connected, undecided, segments, pending
                    )
            elif c_len + u_len == 2:
                for other in list(undecided[pos]):
                    self._decide_edge(
                        pos, other, True, connected, undecided, segments, pending
                    )

    def _block_premature_loops(
            self,
            non_obs: list[tuple[int, int]],
            connected: dict[tuple[int, int], set[tuple[int, int]]],
            undecided: dict[tuple[int, int], set[tuple[int, int]]],
            segments: UnionFind,
            pending: deque[tuple[int, int]],
    ) -> bool:
        if segments.num_components <= 1:
            return False

        changed = False
        for pos in non_obs:
            for other in list(undecided[pos]):
                if segments.connected(pos, other):
                    self._decide_edge(
                        pos, other, False, connected, undecided, segments, pending
                    )
                    changed = True
        return changed

    def _solve_board(self, single_loop: bool) -> None:
        non_obs = [
            pos for pos, trace in self.traces.items() if trace != Trace.Obstruction
        ]
        connected: dict[tuple[int, int], set[tuple[int, int]]] = {
            pos: set() for pos in non_obs
        }
        undecided: dict[tuple[int, int], set[tuple[int, int]]] = {
            (x, y): {
                (x + dx, y + dy)
                for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0))
                if (x + dx, y + dy) in connected
            }
            for x, y in non_obs
        }
        segments = UnionFind(non_obs)
        pending: deque[tuple[int, int]] = deque(non_obs)

        for pos in non_obs:
            trace = self.traces[pos]
            if trace != Trace.Damaged:
                targets = {fn(pos) for fn in trace.transitions}
                for other in list(undecided[pos]):
                    self._decide_edge(
                        pos, other, other in targets,
                        connected, undecided, segments, pending,
                    )

        self._propagate_local_rules(connected, undecided, segments, pending)

        if single_loop:
            while self._block_premature_loops(
                    non_obs, connected, undecided, segments, pending
            ):
                self._propagate_local_rules(connected, undecided, segments, pending)

    def fill_unambiguous_traces(self):
        self._solve_board(single_loop=False)

    def fill_traces(self) -> bool:
        self._solve_board(single_loop=True)
        return all(t != Trace.Damaged for t in self.traces.values())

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
        return self.puzzle_data.get_print_time()

    def part2(self):
        self.puzzle_data.fill_traces()
        self.puzzle_data.write_board('9_out.txt')
        return self.puzzle_data.get_print_time()


if __name__ == "__main__":
    day09 = Day09()
    print(day09.run())
