import abc
from collections import deque
from dataclasses import dataclass
from enum import Enum, auto

from util.solver import aoc_day, AdventSolver


class TokenType(Enum):
    LBracket = auto()
    RBracket = auto()
    Star = auto()
    Slash = auto()
    Arrow = auto()
    Octal = auto()
    Backspace = auto()
    Digit = auto()
    EOF = auto()

    def token(self, value: str = "", pos: int = 0):
        return Token(self, value, pos)

@dataclass
class Token:
    type: TokenType
    value: str
    pos: int = 0


class ButtonLexer:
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
            case '[':
                self.pos += 1
                return TokenType.LBracket.token(ch, self.pos)
            case ']':
                self.pos += 1
                return TokenType.RBracket.token(ch, self.pos)
            case '*':
                self.pos += 1
                return TokenType.Star.token(ch, self.pos)
            case '/':
                self.pos += 1
                return TokenType.Slash.token(ch, self.pos)
            case '-' if self._peek() == '>':
                self.pos += 2
                return TokenType.Arrow.token('->', self.pos)
            case 'o' if self._peek(2) == 'ct':
                self.pos += 3
                return TokenType.Octal.token(ch, self.pos)
            case 'b' if self._peek(3) == 'ksp':
                self.pos += 4
                return TokenType.Backspace.token(ch, self.pos)
            case ch if ch.isnumeric():
                self.pos += 1
                while self._peek().isnumeric():
                    self.pos += 1
                    ch += self.text[self.pos]
                return TokenType.Digit.token(ch, self.pos)
            case _:
                raise SyntaxError(f"Unexpected character {ch!r} at position {self.pos}")

    def _peek(self, n: int = 1) -> str:
            return self.text[self.pos + 1 : self.pos + n + 1]

    def _skip_whitespace(self):
        while self.pos < self.n and self.text[self.pos].isspace():
            self.pos += 1

        self._done = self.pos >= self.n


class ButtonParser:
    def __init__(self, lexer: ButtonLexer):
        self.lexer = lexer
        self.current_token = self.lexer.next_token()

    def _advance(self):
        tkn = self.current_token
        self.current_token = self.lexer.next_token()
        return tkn

    def _expect(self, tkn_type: TokenType):
        if self.current_token.type == tkn_type:
            return self._advance()
        else:
            raise SyntaxError(f"Expected {tkn_type.name}, got {self.current_token.type.name}")

    def parse(self):
        buttons: list[Button] = []
        while self.current_token.type != TokenType.EOF:
            btn = self._parse_button()
            buttons.append(btn)

        return buttons

    def _parse_button(self):
        self._expect(TokenType.LBracket)
        tkn = self.current_token
        self._advance()

        match tkn.type:
            case TokenType.Digit:
                if self.current_token.type == TokenType.Arrow:
                    self._advance()
                    right = self._expect(TokenType.Digit)
                    self._expect(TokenType.RBracket)
                    return ArrowButton(tkn.value, right.value)

                self._expect(TokenType.RBracket)
                return DigitButton(int(tkn.value))

            case TokenType.Star:
                digit = self._expect(TokenType.Digit)
                self._expect(TokenType.RBracket)
                return StarButton(int(digit.value))

            case TokenType.Slash:
                digit = self._expect(TokenType.Digit)
                self._expect(TokenType.RBracket)
                return SlashButton(int(digit.value))

            case TokenType.Octal:
                self._expect(TokenType.RBracket)
                return OctalButton()

            case TokenType.Backspace:
                self._expect(TokenType.RBracket)
                return BackspaceButton()

            case _:
                raise SyntaxError(f"Unexpected token {tkn.type.name}")


class Button(abc.ABC):
    @abc.abstractmethod
    def apply(self, value: int) -> int:
        pass

@dataclass(frozen=True)
class DigitButton(Button):
    digit: int

    def apply(self, value: int) -> int:
        return value * 10 + self.digit

@dataclass(frozen=True)
class StarButton(Button):
    digit: int

    def apply(self, value: int) -> int:
        return value * self.digit

@dataclass(frozen=True)
class SlashButton(Button):
    digit: int

    def apply(self, value: int) -> int:
        return value // self.digit

@dataclass(frozen=True)
class ArrowButton(Button):
    digit_from: str
    digit_to: str

    def apply(self, value: int) -> int:
        updated = str(value).replace(self.digit_from, self.digit_to)
        return int(updated) if updated else 0

@dataclass(frozen=True)
class OctalButton(Button):
    def apply(self, value: int) -> int:
        return int(oct(value)[2:])

@dataclass(frozen=True)
class BackspaceButton(Button):
    def apply(self, value: int) -> int:
        return value // 10


class FancyMicrowave:
    MAX_VALUE = 9999

    def __init__(self):
        self.value = 0

    def press_buttons(self, buttons: list[Button]):
        for button in buttons:
            self.press_button(button)
        return self.value

    def press_button(self, button: Button):
        new_value = button.apply(self.value)
        if new_value <= self.MAX_VALUE:
            self.value = new_value
        return self.value


    def reachable_numbers(self, buttons: list[Button], max_depth: int | None = None) -> set[int]:
        old_value = self.value
        queue = deque([(self.value, 0)])
        found = {self.value}

        while queue:
            current, depth = queue.popleft()
            if max_depth is not None and depth >= max_depth:
                continue

            for btn in buttons:
                self.value = current
                self.press_button(btn)
                if self.value not in found:
                    found.add(self.value)
                    queue.append((self.value, depth + 1))

        self.value = old_value
        return found


PuzzleData = list[Button]
@aoc_day(2026, 5)
class Day05(AdventSolver):
    def preprocess(self, puzzle_input: str) -> PuzzleData:
        return ButtonParser(ButtonLexer(puzzle_input)).parse()

    def part1(self):
        return sum(FancyMicrowave().reachable_numbers(self.puzzle_data, max_depth=3))


    def part2(self):
        microwave = FancyMicrowave()
        return sum(microwave.reachable_numbers(self.puzzle_data))


if __name__ == '__main__':
    solver = Day05(use_example=False)
    print(solver.run())