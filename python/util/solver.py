from abc import ABC, abstractmethod
from typing import Any


class AdventSolver(ABC):
    year: int | None = None
    day: int | None = None

    def __init__(self, use_example: bool = False):
        self.use_example: bool = use_example
        self.input = self.read_input()
        self.puzzle_data: Any = self.preprocess(self.input)

    def reset(self):
        self.puzzle_data = self.preprocess(self.input)

    @abstractmethod
    def part1(self) -> int:
        pass

    @abstractmethod
    def part2(self) -> int:
        pass

    @abstractmethod
    def preprocess(self, puzzle_input: str) -> Any:
        pass

    def run(self) -> (int, int):
        part1 = self.part1()
        self.reset()
        part2 = self.part2()
        return part1, part2

    def read_input(self) -> Any:
        directory = "../input" if not self.use_example else "../input/example"
        with open(f"{directory}/{self.day}.txt", "r") as f:
            return f.read()


def aoc_day(year: int, day: int):
    def wrapper(cls):
        cls.day = day
        cls.year = year
        return cls
    return wrapper
