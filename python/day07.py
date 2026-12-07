from abc import ABC, abstractmethod
from collections import deque, defaultdict
from dataclasses import dataclass
from enum import Enum, auto
from typing import NamedTuple

from z3 import Solver, Int, sat, Or, unsat, Real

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
            raise SyntaxError(
                f"Expected one of {list(map(lambda x: x.name, tkn_type))}, got {self.current_token.type.name} at {self.current_token.pos}")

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
        self.instructions = list(instructions)
        self.adj: dict[str, set[str]] = defaultdict(set)

        for inst in self.instructions:
            nodes = [inst.ident]
            if isinstance(inst, MoveInstruction):
                nodes.append(inst.ref)
            elif isinstance(inst, BetweenInstruction):
                nodes.extend(inst.refs)

            for u in nodes:
                for v in nodes:
                    if u != v:
                        self.adj[u].add(v)

    def _connected_component(self, start_name: str) -> set[str]:
        visited = {start_name}
        queue = deque([start_name])
        while queue:
            curr = queue.popleft()
            for nxt in self.adj.get(curr, ()):
                if nxt not in visited:
                    visited.add(nxt)
                    queue.append(nxt)
        return visited

    def _relevant_instructions(self, component: set[str]) -> list[Instruction]:
        relevant = []
        for inst in self.instructions:
            if inst.ident in component:
                relevant.append(inst)
            elif isinstance(inst, MoveInstruction) and inst.ref in component:
                relevant.append(inst)
            elif isinstance(inst, BetweenInstruction) and (
                    inst.refs[0] in component or inst.refs[1] in component
            ):
                relevant.append(inst)
        return relevant

    def find(self, name: str) -> Position | None:
        component = self._connected_component(name)
        relevant = self._relevant_instructions(component)

        solver = Solver()
        vars_x: dict[str, Real] = {}
        vars_y: dict[str, Real] = {}

        def coord_vars(ident: str) -> tuple[Int, Int]:
            if ident not in vars_x:
                vars_x[ident] = Real(f"{ident}_x")
                vars_y[ident] = Real(f"{ident}_y")
            return vars_x[ident], vars_y[ident]

        for inst in relevant:
            ix, iy = coord_vars(inst.ident)
            if isinstance(inst, PositionInstruction):
                solver.add(ix == inst.pos.x, iy == inst.pos.y)
            elif isinstance(inst, MoveInstruction):
                rx, ry = coord_vars(inst.ref)
                solver.add(ix == rx + inst.dx, iy == ry + inst.dy)
            elif isinstance(inst, BetweenInstruction):
                a, b = inst.refs
                ax, ay = coord_vars(a)
                bx, by = coord_vars(b)
                solver.add(
                    ix == (ax + bx) / 2,
                    iy == (ay + by) / 2
                )
            else:
                raise TypeError(f"Unsupported instruction: {type(inst).__name__}")

        if name not in vars_x or solver.check() != sat:
            return None

        model = solver.model()
        x, y = model.eval(vars_x[name]), model.eval(vars_y[name])
        if hasattr(x, "as_long") and hasattr(y, "as_long"):
            return Position(x.as_long(), y.as_long())
        return None


PuzzleData = list[Instruction]


@aoc_day(2026, 7)
class Day07(AdventSolver):
    def preprocess(self, puzzle_input: str) -> PuzzleData:
        return InstructionParser(InstructionLexer(puzzle_input)).parse()

    def part1(self):
        shovel = "SHOVEL"
        pos = LocationFinder(self.puzzle_data).find(shovel)
        if not pos:
            return -1, -1
        return pos.x, pos.y

    def part2(self):
        barrel_of_quantum_uncertainty = "X"
        pos = LocationFinder(self.puzzle_data).find(barrel_of_quantum_uncertainty)
        if not pos:
            return -1, -1
        return pos.x, pos.y


if __name__ == '__main__':
    solver = Day07(use_example=False)
    print(solver.run())
