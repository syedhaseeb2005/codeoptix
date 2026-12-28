"""
Three Address Code (TAC) Generator for CodeOptix.

Walks the AST and emits linear Three Address Code instructions using fresh
temporaries (t1, t2, ...). Each instruction has fields: op, arg1, arg2, result.

Time Complexity: O(n), where n is the number of nodes in the AST.
"""

from dataclasses import dataclass
from typing import Any, Optional

from compiler.parser import ASTNode


@dataclass
class TACInstruction:
    """Represents a single Three Address Code instruction."""

    op: str
    arg1: Any = None
    arg2: Any = None
    result: Optional[str] = None

    def copy(self) -> "TACInstruction":
        return TACInstruction(self.op, self.arg1, self.arg2, self.result)

    def to_dict(self) -> dict:
        return {
            "op": self.op,
            "arg1": self.arg1,
            "arg2": self.arg2,
            "result": self.result,
        }

    def format(self) -> str:
        """Return a human-readable TAC line."""
        if self.op == "print":
            return f"print {self.arg1}"
        if self.op == "=":
            return f"{self.result} = {self.arg1}"
        if self.op == "uminus":
            return f"{self.result} = -{self.arg1}"
        return f"{self.result} = {self.arg1} {self.op} {self.arg2}"


class TACGenerator:
    """Generates Three Address Code from an AST."""

    def __init__(self):
        self.instructions: list[TACInstruction] = []
        self.temp_counter = 0
        self.used_names: set[str] = set()

    def _collect_identifiers(self, node: ASTNode) -> None:
        """Collect all user identifier names so temporaries never collide with them."""
        if node.type == "Identifier" and isinstance(node.value, str):
            self.used_names.add(node.value)
        for child in node.children:
            self._collect_identifiers(child)

    def new_temp(self) -> str:
        while True:
            self.temp_counter += 1
            candidate = f"t{self.temp_counter}"
            if candidate not in self.used_names:
                return candidate

    def generate(self, ast: ASTNode) -> list[TACInstruction]:
        """Walk the Program AST and return the list of TACInstruction objects."""
        self.instructions = []
        self.temp_counter = 0
        self.used_names = set()
        self._collect_identifiers(ast)
        for stmt in ast.children:
            self._gen_statement(stmt)
        return self.instructions

    def _gen_statement(self, node: ASTNode) -> None:
        if node.type == "Assign":
            target = node.children[0].value
            rhs = self._gen_expr(node.children[1])
            self.instructions.append(
                TACInstruction(op="=", arg1=rhs, arg2=None, result=target)
            )
        elif node.type == "Print":
            arg = self._gen_expr(node.children[0])
            self.instructions.append(
                TACInstruction(op="print", arg1=arg, arg2=None, result=None)
            )
        else:
            raise ValueError(f"Unknown statement AST node type: {node.type}")

    def _gen_expr(self, node: ASTNode) -> Any:
        if node.type in ("Number", "Identifier"):
            return node.value

        if node.type == "UnaryOp":
            operand = self._gen_expr(node.children[0])
            temp = self.new_temp()
            self.instructions.append(
                TACInstruction(op="uminus", arg1=operand, arg2=None, result=temp)
            )
            return temp

        if node.type == "BinOp":
            left = self._gen_expr(node.children[0])
            right = self._gen_expr(node.children[1])
            temp = self.new_temp()
            self.instructions.append(
                TACInstruction(op=node.value, arg1=left, arg2=right, result=temp)
            )
            return temp

        raise ValueError(f"Unknown expression AST node type: {node.type}")


def generate_tac(ast: ASTNode) -> list[TACInstruction]:
    """Convenience function to generate TAC from an AST."""
    return TACGenerator().generate(ast)


def format_tac(instructions: list[TACInstruction]) -> list[str]:
    """Format a list of TACInstruction objects as readable text lines."""
    return [instr.format() for instr in instructions]
