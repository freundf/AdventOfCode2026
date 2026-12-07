from abc import ABC, abstractmethod
from collections import deque
from dataclasses import dataclass
from enum import Enum, auto
from typing import NamedTuple


from util.solver import AdventSolver, aoc_day

class TokenType(Enum):
    Ident = auto()
    Number = auto()
    Is = auto()
    At = auto()
    Between = auto()
    From = auto()
    And = auto()
    Comma = auto()
    Plus = auto()
    Minus = auto()
    EOF = auto()

    def token(self, value: str = "", pos: int = 0):
        return Token(self, value, pos)


@dataclass
class Token:
    type: TokenType
    value: str
    pos: int = 0


class InstructionLexer:
    def __init__(self, text: str):
        self.text = text
        self.pos = 0
        self.n = len(text)
        self._done = False

    def next_token(self) -> Token:
        self._skip_whitespace()

        if self._done:
            return TokenType.EOF.token()

        ch = self.text[self.pos]
        match ch:
            case ",":
                self.pos += 1
                return TokenType.Comma.token(ch, self.pos)
            case "+":
                self.pos += 1
                return TokenType.Plus.token(ch, self.pos)
            case "-":
                self.pos += 1
                return TokenType.Minus.token(ch, self.pos)
            case ch if ch.isdigit():
                while self._peek().isdigit():
                    self.pos += 1
                    ch += self.text[self.pos]
                self.pos += 1
                return TokenType.Number.token(ch, self.pos)
            case ch if self._matches(ch, "is"):
                self.pos += 2
                return TokenType.Is.token("is", self.pos)
            case ch if self._matches(ch, "at"):
                self.pos += 2
                return TokenType.At.token("at", self.pos)
            case ch if self._matches(ch, "between"):
                self.pos += 7
                return TokenType.Between.token("between", self.pos)
            case ch if self._matches(ch, "from"):
                self.pos += 4
                return TokenType.From.token("from", self.pos)
            case ch if self._matches(ch, "and"):
                self.pos += 3
                return TokenType.And.token("and", self.pos)
            case ch if ch.isalpha():
                while self._peek().isalpha():
                    self.pos += 1
                    ch += self.text[self.pos]
                self.pos += 1
                return TokenType.Ident.token(ch, self.pos)
            case _:
                raise SyntaxError(f"Unexpected character {ch!r} at position {self.pos}")

    def _matches(self, ch, keyword: str):
        return (ch + self._peek(len(keyword) - 1)) == keyword

    def _peek(self, n: int = 1) -> str:
        return self.text[self.pos + 1: self.pos + n + 1]

    def _skip_whitespace(self):
        while self.pos < self.n and self.text[self.pos].isspace():
            self.pos += 1

        self._done = self.pos >= self.n


class InstructionParser:
    def __init__(self, lexer: InstructionLexer):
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
            raise SyntaxError(f"Expected one of {list(map(lambda x: x.name, tkn_type))}, got {self.current_token.type.name} at {self.current_token.pos}")

    def parse(self):
        instructions: list[Instruction] = []
        while self.current_token.type != TokenType.EOF:
            instructions.append(self._parse_instruction())

        return instructions

    def _parse_instruction(self):
        ident = self._expect(TokenType.Ident)
        self._expect(TokenType.Is)
        tkn = self.current_token
        self._advance()

        match tkn.type:
            case TokenType.At:
                x = self._expect(TokenType.Number)
                self._expect(TokenType.Comma)
                y = self._expect(TokenType.Number)
                return PositionInstruction(ident=ident.value, pos=Position(int(x.value), int(y.value)))

            case TokenType.Between:
                a = self._expect(TokenType.Ident)
                self._expect(TokenType.And)
                b = self._expect(TokenType.Ident)
                return BetweenInstruction(ident=ident.value, refs=(a.value, b.value))

            case TokenType.Plus | TokenType.Minus:
                sign_1 = tkn
                val_1 = self._expect(TokenType.Number)
                self._expect(TokenType.Comma)
                sign_2 = self._expect(TokenType.Plus, TokenType.Minus)
                val_2 = self._expect(TokenType.Number)
                self._expect(TokenType.From)
                ref = self._expect(TokenType.Ident)
                x = int(val_1.value) if sign_1.type == TokenType.Plus else -int(val_1.value)
                y = int(val_2.value) if sign_2.type == TokenType.Plus else -int(val_2.value)
                return MoveInstruction(ident=ident.value, ref=ref.value, dx=x, dy=y)

            case _:
                raise SyntaxError(f"Unexpected token {tkn.type.name} at {tkn.pos}")


class Position(NamedTuple):
    x: int
    y: int

@dataclass(frozen=True)
class Instruction(ABC):
    ident: str
    @abstractmethod
    def execute(self, *positions: Position) -> Position:
        pass

@dataclass(frozen=True)
class PositionInstruction(Instruction):
    pos: Position

    def execute(self, *positions: Position) -> Position:
        return self.pos

@dataclass(frozen=True)
class MoveInstruction(Instruction):
    ref: str
    dx: int
    dy: int

    def execute(self, *positions: Position) -> Position:
        return Position(positions[0].x + self.dx, positions[0].y + self.dy)

@dataclass(frozen=True)
class BetweenInstruction(Instruction):
    refs: (str, str)
    def execute(self, *positions: Position) -> Position:
        return Position(
            (positions[0].x + positions[1].x) // 2,
            (positions[0].y + positions[1].y) // 2,
        )

class LocationFinder:
    def __init__(self, instructions: list[Instruction]):
        self.instructions = { i.ident: i for i in instructions }

    def _build_instruction_chain(self, start: Instruction) -> list[str]:
        instructions = []
        queue = deque([start])
        while queue:
            current = queue.popleft()
            instructions.append(current.ident)
            match current:
                case MoveInstruction(_, ref, _, _):
                    queue.append(self.instructions.get(ref))
                case BetweenInstruction(_, refs):
                    queue.append(self.instructions.get(refs[0]))
                    queue.append(self.instructions.get(refs[1]))


        return instructions

    def find(self, name: str) -> Position | None:
        start = self.instructions[name]
        if not start:
            return None
        instruction_chain = self._build_instruction_chain(start)
        points = {}
        for instr in instruction_chain[::-1]:
            i = self.instructions[instr]
            match i:
                case PositionInstruction():
                    points[i.ident] = i.execute()
                case MoveInstruction(_, ref):
                    points[i.ident] = i.execute(points[ref])
                case BetweenInstruction(_, refs):
                    points[i.ident] = i.execute(points[refs[0]], points[refs[1]])
        return points[name]



PuzzleData = list[Instruction]
@aoc_day(2026, 7)
class Day07(AdventSolver):
    def preprocess(self, puzzle_input: str) -> PuzzleData:
        return InstructionParser(InstructionLexer(puzzle_input)).parse()

    def part1(self):
        shovel = "SHOVEL"
        pos = LocationFinder(self.puzzle_data).find(shovel)
        return pos.x, pos.y

    def part2(self):
        return -1


if __name__ == '__main__':
    solver = Day07(use_example=False)
    print(solver.run())