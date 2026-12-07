from collections import defaultdict, deque
from dataclasses import dataclass

from util.solver import AdventSolver, aoc_day

@dataclass(frozen=True)
class Light:
    id: int
    neighbors: set[int]

    @classmethod
    def from_str(cls, line: str) -> "Light":
        light_id, neighbors = line.split("-")
        neighbors = neighbors.split(",")
        return cls(int(light_id), set(map(int, neighbors)))

class LightGrid:
    def __init__(self, lights: list[Light]):
        self.lights = defaultdict(set)
        for light in lights:
            self.lights[light.id].update(light.neighbors)
            for neighbor in light.neighbors:
                self.lights[neighbor].add(light.id)

        self.corners = list(filter(lambda x: len(self.lights[x]) == 2, self.lights.keys()))

    def find_center(self) -> int:
        queue = deque(self.corners)
        marked = set(self.corners)
        visited = []

        while queue:
            current = queue.popleft()
            visited.append(current)
            for neighbor in self.lights[current]:
                if neighbor not in marked:
                    queue.append(neighbor)
                    marked.add(neighbor)

        return visited[-1]

    def find_distance(self, start: int, end: int) -> int:
        queue = deque([(start, 0)])
        marked = { start }
        while queue:
            current, distance = queue.popleft()
            for neighbor in self.lights[current]:
                if neighbor == end:
                    return distance + 1
                if neighbor not in marked:
                    queue.append((neighbor, distance + 1))
                    marked.add(neighbor)

        return -1


    def trilaterate(self, z: int, *points: list[tuple[int, tuple[int, int]]]) -> list[tuple[int, int]]:
        distances = [self.find_distance(z, a) for a, _ in points]
        positions = [a[1] for a in points]

        min_x = max(x - d for (x, _), d in zip(positions, distances))
        max_x = min(x + d for (x, _), d in zip(positions, distances))
        min_y = max(y - d for (_, y), d in zip(positions, distances))
        max_y = min(y + d for (_, y), d in zip(positions, distances))

        pos = []
        for x in range(min_x, max_x + 1):
            for y in range(min_y, max_y + 1):
                if all(abs(x - a) + abs(y - b) == d for (a, b), d in zip(positions, distances)):
                    pos.append((x, y))

        return pos


PuzzleData = LightGrid
@aoc_day(2026, 6)
class Day06(AdventSolver):
    def preprocess(self, puzzle_input: str) -> PuzzleData:
        return LightGrid(
            [ Light.from_str(line) for line in puzzle_input.splitlines() ]
        )

    def part1(self):
        return self.puzzle_data.find_center()

    def part2(self):
        target = 2026
        a = (1, (47, 30))
        b = (2, (29, 59))
        c = (3, (56, 35))
        points = [a, b, c]
        for light in list(self.puzzle_data.lights.keys()):
            pos = self.puzzle_data.trilaterate(light, a, b, c)
            if len(pos) == 1:
                target_pos = self.puzzle_data.trilaterate(target, *points, (light, pos[0]))
                if len(target_pos) == 1:
                    return target_pos[0]

        return -1




if __name__ == '__main__':
    solver = Day06(use_example=False)
    print(solver.run())