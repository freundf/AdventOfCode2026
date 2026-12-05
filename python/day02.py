from collections import defaultdict, Counter
import heapq
from enum import StrEnum
from itertools import cycle
from operator import itemgetter
from typing import Iterable

from util.solver import AdventSolver, aoc_day



class WaypointColor(StrEnum):
    RED = "r"
    ORANGE = "o"
    YELLOW = "y"
    GREEN = "g"
    BLUE = "b"
    VIOLET = "v"
    
    
WAYPOINT_PATTERN: tuple[WaypointColor, ...] = (
    WaypointColor.RED,
    WaypointColor.ORANGE,
    WaypointColor.YELLOW,
    WaypointColor.GREEN,
    WaypointColor.BLUE,
    WaypointColor.VIOLET,
)

class Track:
    def __init__(self, pattern: tuple[WaypointColor, ...]):
        self.pattern = pattern
    
    @property
    def length(self) -> int:
        return len(self.pattern)
    
    def distance(self, current: WaypointColor, target: WaypointColor) -> int:
        current_index = self.pattern.index(current)
        target_index = self.pattern.index(target)
        return ((target_index - current_index - 1) % self.length) + 1
    
class Robot:
    def __init__(self, track: Track, start_color: WaypointColor) -> None:
        self.track = track
        self.position = start_color
        self.total_distance = 0
        
    def step(self, target: WaypointColor) -> None:
        self.total_distance += self.track.distance(self.position, target)
        self.position = target
        
    def get_total_distance(self) -> int:
        return self.total_distance


Puzzle_Data = list[WaypointColor]

@aoc_day(2026, 2)
class Day02(AdventSolver):

    def preprocess(self, puzzle_input: str) -> Puzzle_Data:
        return [WaypointColor(x) for x in puzzle_input]

    def part1(self) -> int:
        track = Track(WAYPOINT_PATTERN)
        robot = Robot(track, WaypointColor.RED)
        for waypoint in self.puzzle_data:
            robot.step(waypoint)
            
        return robot.get_total_distance()

    def part2(self) -> int:
        rank = [WaypointColor.RED, WaypointColor.VIOLET, WaypointColor.BLUE, WaypointColor.GREEN, WaypointColor.YELLOW, WaypointColor.ORANGE ]
        self.puzzle_data.sort(key=lambda x: rank.index(x))
        
        track = Track(WAYPOINT_PATTERN)
        robot = Robot(track, WaypointColor.RED)
        for waypoint in self.puzzle_data:
            robot.step(waypoint)
            
        return robot.get_total_distance()
    

if __name__ == "__main__":
    solver = Day02(use_example=False)
    print(solver.run())
