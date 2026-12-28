"""
TAC Optimizer for CodeOptix.

Runs four iterative optimization passes until a fixed point is reached:
1. Constant Folding: evaluates constant expressions at compile time (skipping /0 and %0).
2. Constant & Copy Propagation: substitutes known constants and variable copies.
3. Common Subexpression Elimination (CSE): reuses previously computed expressions,
   handling commutative operators (+ and *) and invalidating on reassignment.
4. Dead Code Elimination (DCE): removes unused assignments in reverse order,
   always preserving print statements.

Time Complexity:
- Each individual pass: O(n), where n is the number of TAC instructions.
- Whole optimizer: O(k * n), where k is the number of fixed-point iterations.
"""

from typing import Any

from compiler.interpreter import eval_binop, eval_unary, is_number
from compiler.tac import TACInstruction, format_tac


COMMUTATIVE_OPS = {"+", "*"}
BINARY_OPS = {"+", "-", "*", "/", "%"}


def _constant_folding(instructions: list[TACInstruction]) -> tuple[list[TACInstruction], list[dict]]:
    """Evaluate operations whose operands are both constants."""
    new_instrs: list[TACInstruction] = []
    changes: list[dict] = []

    for idx, instr in enumerate(instructions):
        updated = instr.copy()

        if instr.op == "uminus" and is_number(instr.arg1):
            folded = eval_unary("uminus", instr.arg1)
            updated = TACInstruction(op="=", arg1=folded, arg2=None, result=instr.result)
        elif instr.op in BINARY_OPS and is_number(instr.arg1) and is_number(instr.arg2):
            # Safely skip division/modulo by zero
            if instr.op in ("/", "%") and instr.arg2 == 0:
                new_instrs.append(updated)
                continue
            try:
                folded = eval_binop(instr.op, instr.arg1, instr.arg2)
            except Exception:
                # Leave overflow or other evaluation errors unfolded for runtime handling
                new_instrs.append(updated)
                continue
            updated = TACInstruction(op="=", arg1=folded, arg2=None, result=instr.result)

        if updated.format() != instr.format():
            changes.append(
                {
                    "index": idx,
                    "before": instr.format(),
                    "after": updated.format(),
                }
            )
        new_instrs.append(updated)

    return new_instrs, changes


def _constant_propagation(instructions: list[TACInstruction]) -> tuple[list[TACInstruction], list[dict]]:
    """Replace variables with known constant values or copied variables."""
    new_instrs: list[TACInstruction] = []
    changes: list[dict] = []
    env: dict[str, Any] = {}

    def resolve(arg: Any) -> Any:
        if isinstance(arg, str) and arg in env:
            return env[arg]
        return arg

    def invalidate(var_name: str) -> None:
        env.pop(var_name, None)
        # Invalidate any copy mapping that points to var_name
        stale_keys = [k for k, v in env.items() if isinstance(v, str) and v == var_name]
        for k in stale_keys:
            del env[k]

    for idx, instr in enumerate(instructions):
        updated = instr.copy()

        if instr.op == "print":
            updated.arg1 = resolve(instr.arg1)
        elif instr.op == "=":
            updated.arg1 = resolve(instr.arg1)
            if instr.result:
                invalidate(instr.result)
                env[instr.result] = updated.arg1
        elif instr.op == "uminus":
            updated.arg1 = resolve(instr.arg1)
            if instr.result:
                invalidate(instr.result)
        else:
            updated.arg1 = resolve(instr.arg1)
            updated.arg2 = resolve(instr.arg2)
            if instr.result:
                invalidate(instr.result)

        if updated.format() != instr.format():
            changes.append(
                {
                    "index": idx,
                    "before": instr.format(),
                    "after": updated.format(),
                }
            )
        new_instrs.append(updated)

    return new_instrs, changes


def _expr_key(op: str, arg1: Any, arg2: Any) -> tuple:
    """Build a canonical hashable key for CSE, normalizing commutative ops."""
    if op in COMMUTATIVE_OPS:
        pair = sorted([arg1, arg2], key=lambda x: (isinstance(x, str), str(x)))
        return (op, pair[0], pair[1])
    return (op, arg1, arg2)


def _common_subexpression_elimination(
    instructions: list[TACInstruction],
) -> tuple[list[TACInstruction], list[dict]]:
    """Reuse previously computed expressions when operands have not been reassigned."""
    new_instrs: list[TACInstruction] = []
    changes: list[dict] = []
    expr_table: dict[tuple, str] = {}

    def invalidate_var(var_name: str) -> None:
        stale = [
            key
            for key, res in expr_table.items()
            if res == var_name or key[1] == var_name or (len(key) > 2 and key[2] == var_name)
        ]
        for key in stale:
            del expr_table[key]

    for idx, instr in enumerate(instructions):
        updated = instr.copy()

        if instr.op in BINARY_OPS or instr.op == "uminus":
            key = _expr_key(instr.op, instr.arg1, instr.arg2)
            if key in expr_table:
                prev_result = expr_table[key]
                updated = TACInstruction(
                    op="=", arg1=prev_result, arg2=None, result=instr.result
                )
                if instr.result:
                    invalidate_var(instr.result)
            else:
                if instr.result:
                    invalidate_var(instr.result)
                    expr_table[key] = instr.result
        elif instr.op == "=" and instr.result:
            invalidate_var(instr.result)

        if updated.format() != instr.format():
            changes.append(
                {
                    "index": idx,
                    "before": instr.format(),
                    "after": updated.format(),
                }
            )
        new_instrs.append(updated)

    return new_instrs, changes


def _dead_code_elimination(
    instructions: list[TACInstruction],
) -> tuple[list[TACInstruction], list[dict]]:
    """Remove assignments whose results are never used (reverse pass)."""
    kept_reversed: list[TACInstruction] = []
    changes_reversed: list[dict] = []
    live: set[str] = set()

    for idx in range(len(instructions) - 1, -1, -1):
        instr = instructions[idx]

        if instr.op == "print":
            if isinstance(instr.arg1, str):
                live.add(instr.arg1)
            kept_reversed.append(instr.copy())
            continue

        # Keep any '/' or '%' instruction whose divisor is not a non-zero constant,
        # because it may raise a division/modulo-by-zero error at runtime.
        may_fail = instr.op in ("/", "%") and not (
            is_number(instr.arg2) and instr.arg2 != 0
        )

        if instr.result not in live and not may_fail:
            changes_reversed.append(
                {
                    "index": idx,
                    "before": instr.format(),
                    "after": "(removed)",
                }
            )
            continue

        live.discard(instr.result)
        if isinstance(instr.arg1, str):
            live.add(instr.arg1)
        if isinstance(instr.arg2, str):
            live.add(instr.arg2)
        kept_reversed.append(instr.copy())

    kept = list(reversed(kept_reversed))
    changes = list(reversed(changes_reversed))
    return kept, changes


PASSES = [
    ("Constant Folding", _constant_folding),
    ("Constant Propagation", _constant_propagation),
    ("Common Subexpression Elimination", _common_subexpression_elimination),
    ("Dead Code Elimination", _dead_code_elimination),
]


def optimize_tac(
    instructions: list[TACInstruction], max_iterations: int = 50
) -> dict:
    """
    Run all optimization passes iteratively until fixed point or max_iterations.

    Returns a dict with:
    - optimized: list[TACInstruction]
    - steps: list of per-pass snapshots and change logs
    - stats: before/after counts, iterations, and per-pass change counts
    """
    current = [instr.copy() for instr in instructions]
    before_count = len(current)
    steps: list[dict] = []
    per_pass_counts = {name: 0 for name, _ in PASSES}
    iterations = 0

    for iteration in range(1, max_iterations + 1):
        iterations = iteration
        changed_in_iteration = False

        for pass_name, pass_fn in PASSES:
            next_instrs, changes = pass_fn(current)
            if changes:
                changed_in_iteration = True
                per_pass_counts[pass_name] += len(changes)
                steps.append(
                    {
                        "pass": pass_name,
                        "iteration": iteration,
                        "tac": format_tac(next_instrs),
                        "changes": changes,
                    }
                )
            current = next_instrs

        if not changed_in_iteration:
            break

    after_count = len(current)
    return {
        "optimized": current,
        "steps": steps,
        "stats": {
            "before": before_count,
            "after": after_count,
            "iterations": iterations,
            "per_pass": per_pass_counts,
        },
    }
