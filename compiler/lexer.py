"""
Lexical Analyzer (Lexer) for CodeOptix.

Converts raw source code into a stream of typed tokens, tracking line numbers
for clear error reporting. Ignores whitespace and single-line `//` comments.

Time Complexity: O(n), where n is the number of characters in the source code.
"""

from dataclasses import dataclass
from typing import Union


TOKEN_TYPES = (
    "NUMBER",
    "IDENT",
    "PLUS",
    "MINUS",
    "STAR",
    "SLASH",
    "PERCENT",
    "LPAREN",
    "RPAREN",
    "ASSIGN",
    "SEMI",
    "PRINT",
    "EOF",
)

SINGLE_CHAR_TOKENS = {
    "+": "PLUS",
    "-": "MINUS",
    "*": "STAR",
    "/": "SLASH",
    "%": "PERCENT",
    "(": "LPAREN",
    ")": "RPAREN",
    "=": "ASSIGN",
    ";": "SEMI",
}


class LexerError(Exception):
    """Raised when the lexer encounters an invalid character or malformed literal."""

    def __init__(self, message: str, line: int):
        super().__init__(message)
        self.message = message
        self.line = line


@dataclass
class Token:
    """Represents a single lexical token."""

    type: str
    value: Union[int, float, str]
    line: int

    def to_dict(self) -> dict:
        return {
            "type": self.type,
            "value": self.value,
            "line": self.line,
        }


def _is_ascii_digit(ch: str) -> bool:
    """Return True only for ASCII digits 0-9 (rejects Unicode digits like ²)."""
    return "0" <= ch <= "9"


def _is_ident_start(ch: str) -> bool:
    """Return True for ASCII letters or underscore."""
    return ("a" <= ch <= "z") or ("A" <= ch <= "Z") or ch == "_"


def _is_ident_char(ch: str) -> bool:
    """Return True for ASCII letters, digits, or underscore."""
    return _is_ident_start(ch) or _is_ascii_digit(ch)


def tokenize(source: str) -> list[Token]:
    """Scan `source` and return a list of Token objects ending with EOF."""
    tokens: list[Token] = []
    i = 0
    n = len(source)
    line = 1

    while i < n:
        ch = source[i]

        # Track newlines for accurate error line numbers
        if ch == "\n":
            line += 1
            i += 1
            continue

        # Skip other whitespace
        if ch in (" ", "\t", "\r"):
            i += 1
            continue

        # Skip single-line comments starting with //
        if ch == "/" and i + 1 < n and source[i + 1] == "/":
            i += 2
            while i < n and source[i] != "\n":
                i += 1
            continue

        # Numeric literals (integer or float, ASCII digits only)
        if _is_ascii_digit(ch):
            start = i
            has_dot = False
            while i < n and (_is_ascii_digit(source[i]) or source[i] == "."):
                if source[i] == ".":
                    if has_dot:
                        raise LexerError(
                            f"Invalid number literal '{source[start:i + 1]}'", line
                        )
                    has_dot = True
                i += 1

            lexeme = source[start:i]
            if lexeme.endswith("."):
                raise LexerError(
                    f"Malformed float literal '{lexeme}' (expected digits after '.')",
                    line,
                )
            try:
                value: Union[int, float] = float(lexeme) if has_dot else int(lexeme)
            except ValueError:
                raise LexerError(
                    f"Number literal on line {line} is too large to parse", line
                )
            tokens.append(Token("NUMBER", value, line))
            continue

        # Identifiers and keywords
        if _is_ident_start(ch):
            start = i
            while i < n and _is_ident_char(source[i]):
                i += 1
            word = source[start:i]
            if word == "print":
                tokens.append(Token("PRINT", word, line))
            else:
                tokens.append(Token("IDENT", word, line))
            continue

        # Single-character operators and punctuation
        if ch in SINGLE_CHAR_TOKENS:
            tokens.append(Token(SINGLE_CHAR_TOKENS[ch], ch, line))
            i += 1
            continue

        raise LexerError(f"Unexpected character '{ch}'", line)

    tokens.append(Token("EOF", "", line))
    return tokens
