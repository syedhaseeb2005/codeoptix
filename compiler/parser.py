"""
Recursive Descent Parser for CodeOptix.

Builds an Abstract Syntax Tree (AST) from a token stream according to:
    program    -> statement* EOF
    statement  -> IDENT '=' expr ';' | 'print' '(' expr ')' ';'
    expr       -> term (('+'|'-') term)*
    term       -> factor (('*'|'/'|'%') factor)*
    factor     -> NUMBER | IDENT | '(' expr ')' | '-' factor

Time Complexity: O(n), where n is the number of tokens.
"""

from dataclasses import dataclass, field
from typing import Any, Optional

from compiler.lexer import Token


class ParserError(Exception):
    """Raised when the token stream violates the language grammar."""

    def __init__(self, message: str, line: int):
        super().__init__(message)
        self.message = message
        self.line = line


class SemanticError(Exception):
    """Raised when a variable is used before it has been assigned."""

    def __init__(self, message: str, line: int):
        super().__init__(message)
        self.message = message
        self.line = line


@dataclass
class ASTNode:
    """Represents a node in the Abstract Syntax Tree."""

    type: str
    value: Any = None
    children: list["ASTNode"] = field(default_factory=list)
    line: int = 1

    def to_dict(self) -> dict:
        return {
            "type": self.type,
            "value": self.value,
            "children": [child.to_dict() for child in self.children],
        }


class Parser:
    """Recursive descent parser producing an ASTNode tree."""

    def __init__(self, tokens: list[Token]):
        self.tokens = tokens
        self.pos = 0

    def current(self) -> Token:
        return self.tokens[self.pos]

    def previous(self) -> Token:
        return self.tokens[max(0, self.pos - 1)]

    def advance(self) -> Token:
        tok = self.tokens[self.pos]
        if tok.type != "EOF":
            self.pos += 1
        return tok

    def expect(self, token_type: str, error_msg: Optional[str] = None) -> Token:
        tok = self.current()
        if tok.type == token_type:
            return self.advance()

        # Report missing semicolons on the line of the previous token when at EOF/next line
        err_line = self.previous().line if token_type == "SEMI" and self.pos > 0 else tok.line
        msg = error_msg or f"Expected {token_type}, got {tok.type} ('{tok.value}')"
        raise ParserError(msg, err_line)

    def parse(self) -> ASTNode:
        """program -> statement* EOF"""
        statements: list[ASTNode] = []
        while self.current().type != "EOF":
            statements.append(self.statement())
        return ASTNode(type="Program", value=None, children=statements, line=1)

    def statement(self) -> ASTNode:
        """statement -> IDENT '=' expr ';' | 'print' '(' expr ')' ';'"""
        tok = self.current()

        if tok.type == "IDENT":
            ident_tok = self.advance()
            self.expect("ASSIGN", f"Expected '=' after identifier '{ident_tok.value}'")
            expr_node = self.expr()
            self.expect("SEMI", "Expected ';' after assignment statement")
            target = ASTNode(type="Identifier", value=ident_tok.value, line=ident_tok.line)
            return ASTNode(
                type="Assign",
                value="=",
                children=[target, expr_node],
                line=ident_tok.line,
            )

        if tok.type == "PRINT":
            print_tok = self.advance()
            self.expect("LPAREN", "Expected '(' after 'print'")
            expr_node = self.expr()
            self.expect("RPAREN", "Expected ')' after print argument")
            self.expect("SEMI", "Expected ';' after print statement")
            return ASTNode(
                type="Print",
                value="print",
                children=[expr_node],
                line=print_tok.line,
            )

        raise ParserError(
            f"Expected statement (assignment or print), got {tok.type} ('{tok.value}')",
            tok.line,
        )

    def expr(self) -> ASTNode:
        """expr -> term (('+'|'-') term)*"""
        node = self.term()
        while self.current().type in ("PLUS", "MINUS"):
            op_tok = self.advance()
            right = self.term()
            node = ASTNode(
                type="BinOp",
                value=op_tok.value,
                children=[node, right],
                line=op_tok.line,
            )
        return node

    def term(self) -> ASTNode:
        """term -> factor (('*'|'/'|'%') factor)*"""
        node = self.factor()
        while self.current().type in ("STAR", "SLASH", "PERCENT"):
            op_tok = self.advance()
            right = self.factor()
            node = ASTNode(
                type="BinOp",
                value=op_tok.value,
                children=[node, right],
                line=op_tok.line,
            )
        return node

    def factor(self) -> ASTNode:
        """factor -> NUMBER | IDENT | '(' expr ')' | '-' factor"""
        tok = self.current()

        if tok.type == "NUMBER":
            self.advance()
            return ASTNode(type="Number", value=tok.value, line=tok.line)

        if tok.type == "IDENT":
            self.advance()
            return ASTNode(type="Identifier", value=tok.value, line=tok.line)

        if tok.type == "LPAREN":
            self.advance()
            inner = self.expr()
            self.expect("RPAREN", "Expected closing ')'")
            return inner

        if tok.type == "MINUS":
            op_tok = self.advance()
            operand = self.factor()
            return ASTNode(
                type="UnaryOp",
                value="-",
                children=[operand],
                line=op_tok.line,
            )

        raise ParserError(
            f"Unexpected token {tok.type} ('{tok.value}') in expression",
            tok.line,
        )


def parse(tokens: list[Token]) -> ASTNode:
    """Convenience function to parse a list of tokens into an AST."""
    return Parser(tokens).parse()


def check_defined_variables(ast: ASTNode) -> None:
    """
    Verify that every variable is assigned before it is used.

    Raises SemanticError with the exact line number if an undefined variable
    is referenced in an expression or print statement.
    """
    defined: set[str] = set()

    def check_expr(node: ASTNode) -> None:
        if node.type == "Identifier":
            if node.value not in defined:
                raise SemanticError(f"Undefined variable '{node.value}'", node.line)
            return
        for child in node.children:
            check_expr(child)

    for stmt in ast.children:
        if stmt.type == "Assign":
            # Check RHS before marking the target variable as defined
            check_expr(stmt.children[1])
            defined.add(stmt.children[0].value)
        elif stmt.type == "Print":
            check_expr(stmt.children[0])
