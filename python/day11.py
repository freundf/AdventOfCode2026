from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto
from typing import Callable
from unittest import case

from util.solver import aoc_day, AdventSolver


class TokenType(Enum):
    Acc = auto()
    Plus = auto()
    Minus = auto()
    If = auto()
    LessThan = auto()
    GreaterThan = auto()
    Equal = auto()
    Number = auto()
    EOF = auto()

    def token(self, value: str = "", pos: int = 0):
        return Token(self, value, pos)

@dataclass
class Token:
    type: TokenType
    value: str
    pos: int = 0


class Lexer:
    KEYWORDS = {
        "acc": TokenType.Acc,
        "if": TokenType.If,
    }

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
            case "+":
                self.pos += 1
                return TokenType.Plus.token(ch, self.pos)
            case "-":
                self.pos += 1
                return TokenType.Minus.token(ch, self.pos)
            case "<":
                self.pos += 1
                return TokenType.LessThan.token(ch, self.pos)
            case ">":
                self.pos += 1
                return TokenType.GreaterThan.token(ch, self.pos)
            case "=":
                self.pos += 1
                return TokenType.Equal.token(ch, self.pos)
            case ch if ch.isdigit():
                while self._peek().isdigit():
                    self.pos += 1
                    ch += self.text[self.pos]
                self.pos += 1
                return TokenType.Number.token(ch, self.pos)
            case ch if ch.isalpha():
                while not self._done() and self.text[self.pos].isalpha():
                    self.pos += 1
                word = self.text[start:self.pos]
                token_type = self.KEYWORDS.get(word)
                if not token_type:
                    raise SyntaxError(f"Unexpected character {ch!r} at position {self.pos}")
                return token_type.token(word, start)
            case _:
                raise SyntaxError(f"Unexpected character {ch!r} at position {self.pos}")

    def _matches(self, ch, keyword: str):
        return (ch + self._peek(len(keyword) - 1)) == keyword

    def _peek(self, n: int = 1) -> str:
        return self.text[self.pos + 1: self.pos + n + 1]

    def _skip_whitespace(self):
        while self.pos < self.n and self.text[self.pos].isspace():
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

    def parse(self) -> list[Instruction]:
        instructions = []
        while self.current_token.type != TokenType.EOF:
            instructions.append(self._parse_instruction())

        return instructions

    def _parse_instruction(self):
        self._expect(TokenType.Acc)
        self._expect(TokenType.Equal)
        tkn = self.current_token
        self._advance()

        match tkn.type:
            case TokenType.Acc:
                self._expect(TokenType.Plus)
                if self.current_token.type == TokenType.Minus:
                    self._advance()
                    x = -int(self._expect(TokenType.Number).value)
                else:
                    x = int(self._expect(TokenType.Number).value)
                if self.current_token.type != TokenType.If:
                    return Instruction(Op.Add, x)
                self._expect(TokenType.If)
                self._expect(TokenType.Acc)
                t = self._advance()
                if self.current_token.type == TokenType.Minus:
                    self._advance()
                    y = -int(self._expect(TokenType.Number).value)
                else:
                    y = int(self._expect(TokenType.Number).value)
                match t.type:
                    case TokenType.LessThan:
                        return Instruction(Op.Add, x, GuardOp.LT, y)
                    case TokenType.GreaterThan:
                        return Instruction(Op.Add, x, GuardOp.GT, y)
                    case _:
                        raise SyntaxError(f"Unexpected token {t.type.name} at {t.pos}")
            
            case TokenType.Number | TokenType.Minus:
                if tkn.type == TokenType.Minus:
                    x = -int(self._expect(TokenType.Number).value)
                else:
                    x = int(tkn.value)
                self._expect(TokenType.Minus)
                self._expect(TokenType.Acc)
                if self.current_token.type != TokenType.If:
                    return Instruction(Op.Sub, x)
                self._expect(TokenType.If)
                self._expect(TokenType.Acc)
                t = self._advance()
                if self.current_token.type == TokenType.Minus:
                    self._advance()
                    y = -int(self._expect(TokenType.Number).value)
                else:
                    y = int(self._expect(TokenType.Number).value)
                match t.type:
                    case TokenType.LessThan:
                        return Instruction(Op.Sub, x, GuardOp.LT, y)
                    case TokenType.GreaterThan:
                        return Instruction(Op.Sub, x, GuardOp.GT, y)
                    case _:
                        raise SyntaxError(f"Unexpected token {t.type.name} at {t.pos}")

            case _:
                raise SyntaxError(f"Unexpected token {tkn.type.name} at {tkn.pos}")



class Op(Enum):
    Add = auto()
    Sub = auto()
    
class GuardOp(Enum):
    LT = auto()
    GT = auto()

@dataclass
class Instruction:
    op: Op
    x: int
    guard_op: GuardOp | None = None
    y: int | None = None
    
    def apply(self, acc: int) -> int:
        if not self._passes_guard(acc):
            return acc
        
        match self.op:
            case Op.Add:
                return acc + self.x
            case Op.Sub:
                return self.x - acc
            case _:
                raise SyntaxError(f"Unexpected op {self.op}")
                
    def _passes_guard(self, acc: int) -> bool:
        match self.guard_op:
            case GuardOp.LT:
                return acc < self.y
            case GuardOp.GT:
                return acc > self.y
            case _:
                return True
        
    def inverse_apply(self, interval: Interval) -> Interval:
        match self.op:
            case Op.Add:
                return Interval(interval.a - self.x, interval.b - self.x)
            case Op.Sub:
                return Interval(self.x - interval.b, self.x - interval.a)
            case _:
                raise SyntaxError(f"Unexpected op {self.op}")
            
            
    def reverse(self, intervals: list[Interval]) -> list[Interval]:
        next_intervals = []
        for i in intervals:
            if self.guard_op == GuardOp.LT:
                j = i.intersect(Interval(self.y, None))
                if j:
                    next_intervals.append(j)
            elif self.guard_op == GuardOp.GT:
                j = i.intersect(Interval(None, self.y))
                if j:
                    next_intervals.append(j)
                    
            inverse = self.inverse_apply(i)
            if self.guard_op == GuardOp.LT:
                valid_inv = inverse.intersect(Interval(None, self.y - 1))
            elif self.guard_op == GuardOp.GT:
                valid_inv = inverse.intersect(Interval(self.y + 1, None))
            else:
                valid_inv = inverse
    
            if valid_inv:
                next_intervals.append(valid_inv)
                
        return merge_intervals(next_intervals)
    
    
@dataclass
class Interval:
    a: int | None
    b: int | None
    
    def intersect(self, other: Interval) -> Interval | None:
        a = self.a if other.a is None else max(self.a, other.a)
        b = self.b if other.b is None else min(self.b, other.b)
        return Interval(a, b) if a <= b else None
    
    def __len__(self) -> int:
        return self.b - self.a + 1
    
def merge_intervals(intervals: list[Interval]) -> list[Interval]:
    if not intervals:
        return []
    intervals.sort(key=lambda i: i.a)
    merged = [intervals[0]]
    for i in intervals[1:]:
        last = merged[-1]
        if i.a <= last.b + 1:
            merged[-1] = Interval(last.a, max(i.b, last.b))
        else:
            merged.append(i)
    return merged
    
PuzzleData = [Instruction]
@aoc_day(2026, "11_extra")
class Day11(AdventSolver):
    def preprocess(self, puzzle_input: str) -> PuzzleData:
        return Parser(Lexer(puzzle_input)).parse()
    
    def part1(self) -> int:
        acc = 2026
        for instr in self.puzzle_data:
            acc = instr.apply(acc)
            
        return acc
    
    def part2(self) -> int:
        acc = [Interval(2026, 2026)]
        for instr in reversed(self.puzzle_data):
            acc = instr.reverse(acc)
            
        return sum(len(i) for i in acc)
        
        
if __name__ == '__main__':
    solver = Day11(use_example=False)
    print(solver.run())