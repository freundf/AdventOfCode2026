from __future__ import annotations

import heapq
from collections import deque
from dataclasses import dataclass
from enum import Enum, auto, StrEnum
from typing import NamedTuple

from util.solver import aoc_day, AdventSolver


class TokenType(Enum):
    Room = auto()
    Colon = auto()
    Quotes = auto()
    Ident = auto()
    Tile = auto()
    Newline = auto()
    DoubleNewline = auto()
    EOF = auto()
    

    def token(self, value: str = "", pos: int = 0):
        return Token(self, value, pos)


@dataclass
class Token:
    type: TokenType
    value: str
    pos: int = 0


class Lexer:
    def __init__(self, text: str):
        self.text = text
        self.pos = 0
        self.n = len(text)

    def next_token(self) -> Token:
        self._skip_whitespace()

        if self._done():
            return TokenType.EOF.token()

        start = self.pos
        ch = self.text[self.pos]
        match ch:
            case '\n':
                if self._peek(1) == '\n':
                    self.pos += 2
                    return TokenType.DoubleNewline.token()
                self.pos += 1
                return TokenType.Newline.token(ch, start)
            case '"':
                self.pos += 1
                return TokenType.Quotes.token(ch, start)
            case ':':
                self.pos += 1
                return TokenType.Colon.token(ch, start)
            case '#' | '.':
                self.pos += 1
                return TokenType.Tile.token(ch, start)
            case ch if ch.isdigit():
                self.pos += 1
                return TokenType.Ident.token(ch, self.pos)
            case ch if ch.isalpha():
                if ch + self._peek(3) == "Room":
                    self.pos += 4
                    return TokenType.Room.token("Room", start)
                self.pos += 1
                return TokenType.Ident.token(ch, self.pos)
            case _:
                raise SyntaxError(f"Unexpected character {ch!r} at position {self.pos}")

    def _matches(self, ch, keyword: str):
        return (ch + self._peek(len(keyword) - 1)) == keyword

    def _peek(self, n: int = 1) -> str:
        return self.text[self.pos + 1: self.pos + n + 1]

    def _skip_whitespace(self):
        while self.pos < self.n and self.text[self.pos] in (" ", "\t"):
            self.pos += 1

    def _done(self):
        return self.pos >= self.n


class Parser:
    def __init__(self, lexer: Lexer):
        self.lexer = lexer
        self.current_token = self.lexer.next_token()

    def _advance(self):
        tkn = self.current_token
        self.current_token = self.lexer.next_token()
        return tkn

    def _expect(self, *tkn_type: TokenType):
        if any(self.current_token.type == t for t in tkn_type):
            return self._advance()
        else:
            raise SyntaxError(
                f"Expected one of {list(map(lambda x: x.name, tkn_type))}, got {self.current_token.type.name} at {self.current_token.pos}")

    def parse(self) -> list[Room]:
        rooms = []
        while self.current_token.type != TokenType.EOF:
            rooms.append(self._parse_room())
        
        return rooms

    def _parse_room(self) -> Room:
        self._expect(TokenType.Room)
        self._expect(TokenType.Quotes)
        name = self._expect(TokenType.Ident).value
        self._expect(TokenType.Quotes)
        self._expect(TokenType.Colon)
        self._expect(TokenType.DoubleNewline)
        
        recursive_layout = []
        while self.current_token.type != TokenType.DoubleNewline:
            recursive_line = []
            while self.current_token.type not in (TokenType.Newline, TokenType.DoubleNewline):
                recursive_line.append(self._expect(TokenType.Ident).value)
            recursive_layout.append(recursive_line)
            if self.current_token.type == TokenType.Newline:
                self._advance()
        
        self._advance()
        mundane_layout = []
        while self.current_token.type not in (TokenType.EOF, TokenType.DoubleNewline):
            mundane_line = []
            while self.current_token.type not in (TokenType.EOF, TokenType.Newline, TokenType.DoubleNewline):
                mundane_line.append(Tile(self._expect(TokenType.Tile).value))
            mundane_layout.append(mundane_line)
            if self.current_token.type == TokenType.Newline:
                self._advance()
            
        self._advance()
        self._expect(TokenType.Newline, TokenType.EOF)
        
        return Room(name, recursive_layout, mundane_layout)


class Position(NamedTuple):
    x: int
    y: int
    
    def __add__(self, other):
        return Position(self.x + other.x, self.y + other.y)
    
    
class Direction(Enum):
    UP = Position(0, -1)
    DOWN = Position(0, 1)
    LEFT = Position(-1, 0)
    RIGHT = Position(1, 0)
    
    @property
    def opposite(self):
        match self:
            case Direction.UP:
                return Direction.DOWN
            case Direction.DOWN:
                return Direction.UP
            case Direction.LEFT:
                return Direction.RIGHT
            case Direction.RIGHT:
                return Direction.LEFT
        
    def __lt__(self, other):
        return self.value < other.value
    

class Tile(StrEnum):
    Wall = '#'
    Empty = '.'


class Room:
    def __init__(self, name: str, recursive_layout: list[list[str]], mundane_layout: list[list[Tile]]):
        self.name = name
        self.recursive_layout = recursive_layout
        self.mundane_layout = mundane_layout
        self.size = len(self.recursive_layout)
        center = self.size // 2
        self.openings = {
            Direction.UP: Position(center, 0),
            Direction.DOWN: Position(center, self.size - 1),
            Direction.LEFT: Position(0, center),
            Direction.RIGHT: Position(self.size - 1, center)
        }
        self._mundane_path_lengths: dict[tuple[Direction, Direction], int | None] = {
            (x, x): 0 for x in Direction
        }
        self._recursive_path_lengths: dict[tuple[int, Direction, Direction], int | None] = dict()
        self.recursive_rooms: dict[str, Room] = dict()
 
    def add_recursive_room(self, room: Room):
        self.recursive_rooms[room.name] = room

    def _get_mundane(self, pos: Position) -> Tile | None:
        if pos.x < 0 or pos.x >= self.size or pos.y < 0 or pos.y >= self.size:
            return None
        return self.mundane_layout[pos.y][pos.x]
    
    def _get_recursive(self, pos: Position) -> str | None:
        if pos.x < 0 or pos.x >= self.size or pos.y < 0 or pos.y >= self.size:
            return None
        return self.recursive_layout[pos.y][pos.x]
    
    def _start_cells(self, d_from: Direction) -> list[Position]:
        match d_from:
            case Direction.LEFT:
                return [Position(0, y) for y in range(self.size)]
            case Direction.RIGHT:
                return [Position(self.size - 1, y) for y in range(self.size)]
            case Direction.UP:
                return [Position(x, 0) for x in range(self.size)]
            case Direction.DOWN:
                return [Position(x, self.size - 1) for x in range(self.size)]
        return []

    def _reaches_exit_edge(self, pos: Position, d_to: Direction) -> bool:
        match d_to:
            case Direction.LEFT:
                return pos.x == 0
            case Direction.RIGHT:
                return pos.x == self.size - 1
            case Direction.UP:
                return pos.y == 0
            case Direction.DOWN:
                return pos.y == self.size - 1
        return False
    
    def path_length(self, d_from: Direction, d_to: Direction, recursion_depth: int = 0) -> int | None:
        if recursion_depth <= 0:
            return self.mundane_path_length(d_from, d_to)
        
        key = (recursion_depth, d_from, d_to)
        if key in self._recursive_path_lengths:
            return self._recursive_path_lengths[key]
        
        pq = []
        best = {}
        
        for cell in self._start_cells(d_from):
            sub_room = self._get_recursive(cell)
            if sub_room is None or sub_room not in self.recursive_rooms:
                continue
            state = (cell.x, cell.y, d_from)
            if 0 < best.get(state, float('inf')):
                best[state] = 0
                heapq.heappush(pq, (0, cell.x, cell.y, d_from))
                
        while pq:
            cost, x, y, entry_side = heapq.heappop(pq)
            if cost > best.get((x, y, entry_side), cost):
                continue
            
            pos = Position(x, y)
            sub_room_name = self._get_recursive(pos)
            if sub_room_name is None:
                continue
            sub_room = self.recursive_rooms[sub_room_name]

            for exit_side in Direction:
                inside_cost = sub_room.path_length(entry_side, exit_side, recursion_depth - 1)
                if inside_cost is None:
                    continue

                total_inside = cost + inside_cost

                if exit_side == d_to and self._reaches_exit_edge(pos, d_to):
                    self._recursive_path_lengths[key] = total_inside
                    return total_inside

                next_pos = pos + exit_side.value
                next_sub_name = self._get_recursive(next_pos)
                if next_sub_name is None or next_sub_name not in self.recursive_rooms:
                    continue

                next_entry = exit_side.opposite
                next_cost = total_inside + 1
                next_state = (next_pos.x, next_pos.y, next_entry)
                if next_cost < best.get(next_state, float("inf")):
                    best[next_state] = next_cost
                    heapq.heappush(
                        pq, (next_cost, next_pos.x, next_pos.y, next_entry)
                    )

        self._recursive_path_lengths[key] = None
        return None
        
    def mundane_path_length(self, d_from: Direction, d_to: Direction) -> int | None:
        if (d_from, d_to) in self._mundane_path_lengths:
            return self._mundane_path_lengths[(d_from, d_to)]
        
        start = self.openings[d_from]
        seen = { start }
        queue = deque([(start, 0)])
        while queue:
            current, steps = queue.popleft()
            
            for direction in Direction:
                next_pos = current + direction.value
                if next_pos == self.openings[d_to]:
                    self._mundane_path_lengths[(d_from, d_to)] = steps + 1
                    return steps + 1
                
                if next_pos not in seen and self._get_mundane(next_pos) == Tile.Empty:
                    seen.add(next_pos)
                    queue.append((next_pos, steps + 1))
                    
            seen.add(current)
            
        self._mundane_path_lengths[(d_from, d_to)] = None
        return None
                    
                

PuzzleData = list[Room]
@aoc_day(2026, 12)
class Day12(AdventSolver):
    def preprocess(self, puzzle_input: str) -> PuzzleData:
        rooms = Parser(Lexer(puzzle_input)).parse()
        for r1 in rooms:
            for r2 in rooms:
                r1.add_recursive_room(r2)
                
        return rooms
        
    def part1(self) -> int:
        start_room = next((r for r in self.puzzle_data if r.name == 'T'), None)
        return start_room.path_length(Direction.LEFT, Direction.RIGHT, 9)
    
    def part2(self) -> int:
        pass
    
    
if __name__ == "__main__":
    solver = Day12(use_example=False)
    print(solver.run())
    