import heapq
from collections import deque
from enum import StrEnum, Enum
from typing import NamedTuple

from util.solver import aoc_day, AdventSolver


class GridTile(StrEnum):
    Path = '.'
    Crystal = '#'
    Robot = '@'
    Shelter = 'S'


class Coord(NamedTuple):
    x: int
    y: int

    def __add__(self, other):
        return Coord(self.x + other.x, self.y + other.y)

    def manhattan_distance(self, other):
        return abs(self.x - other.x) + abs(self.y - other.y)


class Direction(Enum):
    Up = Coord(0, -1)
    Down = Coord(0, 1)
    Left = Coord(-1, 0)
    Right = Coord(1, 0)

    def __lt__(self, other):
        return self.value < other.value


class Grid:
    def __init__(self, grid: list[list[GridTile]]) -> None:
        self.grid = grid
        self.shelters = self._get_shelters()

    def get(self, coord: Coord) -> GridTile:
        return self.grid[coord.y][coord.x]

    def set(self, coord: Coord, val: GridTile | str):
        self.grid[coord.y][coord.x] = val

    def get_robots(self) -> list[Coord]:
        robots = []
        for y, row in enumerate(self.grid):
            for x, tile in enumerate(row):
                if tile == GridTile.Robot:
                    robots.append(Coord(x, y))
        return robots

    def _get_shelters(self):
        robots = []
        for y, row in enumerate(self.grid):
            for x, tile in enumerate(row):
                if tile == GridTile.Shelter:
                    robots.append(Coord(x, y))
        return robots

    def find_path(self, start: Coord) -> list[Direction] | None:
        visited = set()
        queue = deque([(start, [])])
        while queue:
            current, instructions = queue.popleft()
            for direction in Direction.__members__.values():
                next_pos = current + direction.value
                if self.get(next_pos) == GridTile.Shelter:
                    return instructions + [direction]

                if next_pos not in visited and self.get(next_pos) not in (GridTile.Crystal, GridTile.Robot):
                    queue.append((next_pos, instructions + [direction]))

            visited.add(current)

        return None

    def min_shelter_distance(self, pos: Coord) -> int:
        return min(pos.manhattan_distance(s) for s in self._get_shelters())

    def find_path_broadcast(self, starts: tuple[Coord, ...]) -> list[Direction] | None:
        shelter_dist = self.compute_shelter_distances()
        inf = len(self.grid) * len(self.grid[0]) + 1

        def heuristic(positions: tuple[Coord, ...]) -> int | None:
            best = 0
            for pos in positions:
                d = shelter_dist.get(pos, inf)
                if d == inf:
                    return None
                if d > best:
                    best = d
            return best

        start_h = heuristic(starts)
        if start_h is None:
            return None
        if start_h == 0:
            return []
        
        visited = {starts}
        pq = []
        heapq.heappush(
            pq, (
                start_h,
                0,
                (starts, [])
            )
        )
        while pq:
            _, g, (current, instructions) = heapq.heappop(pq)
            for direction in Direction.__members__.values():
                actual_pos = tuple(
                    (c + direction.value) if self.can_move_robot(c, direction) else c
                    for c in current
                )
                if all(self.get(pos) == GridTile.Shelter for pos in actual_pos):
                    return instructions + [direction]

                if actual_pos not in visited:
                    g_new = g + 1
                    h_new = heuristic(actual_pos) + g_new
                    if h_new is None:
                        continue
                    visited.add(actual_pos)
                    heapq.heappush(
                        pq, (
                            h_new,
                            g_new,
                            (actual_pos, instructions + [direction])
                        )
                    )

        return None

    def compute_shelter_distances(self) -> dict[Coord, int]:
        dist: dict[Coord, int] = {}
        queue: deque[Coord] = deque()

        for y, row in enumerate(self.grid):
            for x, tile in enumerate(row):
                if tile == GridTile.Shelter:
                    c = Coord(x, y)
                    dist[c] = 0
                    queue.append(c)

        while queue:
            curr = queue.popleft()
            next_d = dist[curr] + 1
            for direction in Direction.__members__.values():
                nxt = curr + direction.value
                if (
                        0 <= nxt.y < len(self.grid)
                        and 0 <= nxt.x < len(self.grid[0])
                        and self.get(nxt) != GridTile.Crystal
                        and nxt not in dist
                ):
                    dist[nxt] = next_d
                    queue.append(nxt)

        return dist

    def can_move_robot(self, robot: Coord, direction: Direction) -> bool:
        return self.get(robot + direction.value) != GridTile.Crystal

    def move_robot(self, robot: Coord, direction: Direction) -> bool:
        if self.get(robot) != GridTile.Robot:
            return False

        if self.get(robot + direction.value) == GridTile.Crystal:
            return False

        self.set(robot + direction.value, GridTile.Robot)
        self.set(robot, GridTile.Path)
        return True

    def find_robot_paths(self) -> list[list[Direction]]:
        paths = []
        for robot in self.get_robots():
            paths.append(self.find_path(robot))

        return paths

    def find_robot_paths_broadcast(self) -> list[Direction]:
        return self.find_path_broadcast(tuple(self.get_robots()))

    def write_grid(self, filename: str) -> None:
        lines = [
            "".join(t.value for t in row)
            for row in self.grid
        ]
        with open(filename, 'a') as f:
            f.writelines(f"{line}\n" for line in lines)
            f.write("\n")


PuzzleData = [Grid]


@aoc_day(2026, 10)
class Day10(AdventSolver):
    def preprocess(self, puzzle_input: str) -> PuzzleData:
        return [
            Grid([
                [GridTile(x) for x in line]
                for line in grid.splitlines()
            ])
            for grid in puzzle_input.split("\n\n")
        ]

    def part1(self) -> int:
        paths = [grid.find_robot_paths() for grid in self.puzzle_data]
        result = 1
        for grid in paths:
            result *= sum(len(path) for path in grid)

        return result

    def part2(self) -> int:
        paths = [grid.find_robot_paths_broadcast() for grid in self.puzzle_data]
        result = 1
        for path in paths:
            result *= len(path)

        for grid, path in zip(self.puzzle_data, paths):
            for direction in path:
                for robot in grid.get_robots():
                    grid.move_robot(robot, direction)
            grid.write_grid("10_out.txt")

        return result


if __name__ == "__main__":
    solver = Day10(use_example=False)
    print(solver.run())
