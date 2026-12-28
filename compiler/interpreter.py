"""
TAC Interpreter for CodeOptix.

Executes a list of Three Address Code (TAC) instructions and collects all
printed output. Used both to display program output in the UI and in tests to
verify that optimization preserves program semantics.

Time Complexity: O(n), where n is the number of TAC instructions.
"""

from typing import Any, Union

from compiler.tac import TACInstruction


class RuntimeErrorTAC(Exception):
    """Raised on runtime errors during TAC execution (e.g., undefined variable or division by zero)."""


def is_number(val: Any) -> bool:
    """Return True if val is an int or float (excluding bool)."""
    return isinstance(val, (int, float)) and not isinstance(val, bool)


def eval_binop(op: str, left: Union[int, float], right: Union[int, float]) -> Union[int, float]:
    """Evaluate a binary arithmetic operator consistently for interpreter & optimizer."""
    if op == "+":
        return left + right
    if op == "-":
        return left - right
    if op == "*":
        return left * right
    if op == "/":
        if right == 0:
            raise RuntimeErrorTAC("Division by zero")
        if isinstance(left, int) and isinstance(right, int) and left % right == 0:
            return left // right
        try:
            return left / right
        except OverflowError:
            raise RuntimeErrorTAC("Numeric overflow: integer division result is too large")
    if op == "%":
        if right == 0:
            raise RuntimeErrorTAC("Modulo by zero")
        return left % right
    raise RuntimeErrorTAC(f"Unsupported binary operator '{op}'")


def eval_unary(op: str, val: Union[int, float]) -> Union[int, float]:
    """Evaluate a unary operator."""
    if op == "uminus":
        return -val
    raise RuntimeErrorTAC(f"Unsupported unary operator '{op}'")


def _resolve(operand: Any, env: dict[str, Union[int, float]]) -> Union[int, float]:
    if is_number(operand):
        return operand
    if isinstance(operand, str):
        if operand not in env:
            raise RuntimeErrorTAC(f"Undefined variable '{operand}'")
        return env[operand]
    raise RuntimeErrorTAC(f"Invalid operand: {operand!r}")


def _format_output(val: Union[int, float]) -> str:
    if isinstance(val, float) and val.is_integer():
        return str(int(val))
    return str(val)


def execute_tac(instructions: list[TACInstruction]) -> list[str]:
    """Execute TAC instructions and return a list of printed output strings."""
    env: dict[str, Union[int, float]] = {}
    outputs: list[str] = []

    for instr in instructions:
        if instr.op == "print":
            val = _resolve(instr.arg1, env)
            outputs.append(_format_output(val))
        elif instr.op == "=":
            env[instr.result] = _resolve(instr.arg1, env)
        elif instr.op == "uminus":
            val = _resolve(instr.arg1, env)
            env[instr.result] = eval_unary("uminus", val)
        else:
            left = _resolve(instr.arg1, env)
            right = _resolve(instr.arg2, env)
            env[instr.result] = eval_binop(instr.op, left, right)

    return outputs
