"""
CodeOptix Flask Backend API.

Serves the static frontend from `public/` and exposes:
- GET  /             -> public/index.html
- POST /api/compile  -> runs lexer, parser, TAC generator, optimizer, and interpreter
- GET  /api/examples -> returns ready-made example programs

Exports `app` for Vercel serverless Python deployment.
"""

import os
from flask import Flask, jsonify, request, send_from_directory

from compiler.interpreter import RuntimeErrorTAC, execute_tac
from compiler.lexer import LexerError, tokenize
from compiler.optimizer import optimize_tac
from compiler.parser import ParserError, SemanticError, check_defined_variables, parse
from compiler.tac import format_tac, generate_tac


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PUBLIC_DIR = os.path.join(BASE_DIR, "public")

app = Flask(__name__, static_folder=PUBLIC_DIR, static_url_path="")


EXAMPLES = [
    {
        "id": "demo",
        "name": "Main Demo (Folding + CSE + DCE)",
        "code": (
            "x = 6;\n"
            "y = 7;\n"
            "a = 2 + 3;\n"
            "b = a * 4;\n"
            "c = x * y;\n"
            "d = x * y;\n"
            "unused = 9;\n"
            "print(b);"
        ),
    },
    {
        "id": "folding_chain",
        "name": "Constant Folding & Propagation Chain",
        "code": (
            "// Multi-step constant folding and propagation\n"
            "p = 10;\n"
            "q = p + 5;\n"
            "r = q * 2 - 4;\n"
            "s = -r;\n"
            "print(r);\n"
            "print(s);"
        ),
    },
    {
        "id": "cse_commutative",
        "name": "Commutative CSE & Reassignment",
        "code": (
            "x = 3;\n"
            "y = 4;\n"
            "sum1 = x + y;\n"
            "sum2 = y + x;\n"
            "print(sum1);\n"
            "print(sum2);\n"
            "x = 10;\n"
            "sum3 = x + y;\n"
            "print(sum3);"
        ),
    },
    {
        "id": "dce",
        "name": "Dead Code Elimination",
        "code": (
            "// Unused computations are removed in reverse order\n"
            "a = 100;\n"
            "b = a * 2;\n"
            "c = b + 50;\n"
            "live = 42;\n"
            "print(live);"
        ),
    },
    {
        "id": "floats_modulo",
        "name": "Floats, Modulo & Unary Minus",
        "code": (
            "pi = 3.14;\n"
            "r = 2;\n"
            "area = pi * r * r;\n"
            "rem = 17 % 5;\n"
            "neg = -(rem + 3);\n"
            "print(area);\n"
            "print(neg);"
        ),
    },
]


@app.route("/")
def index():
    return send_from_directory(PUBLIC_DIR, "index.html")


@app.route("/api/examples", methods=["GET"])
def get_examples():
    try:
        return jsonify({"ok": True, "examples": EXAMPLES})
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc), "line": 1})


@app.route("/api/compile", methods=["POST"])
def compile_code():
    try:
        data = request.get_json(silent=True) or {}
        code = data.get("code", "")
        if not isinstance(code, str):
            return jsonify({"ok": False, "error": "Field 'code' must be a string", "line": 1})

        # 1. Lexical Analysis
        tokens = tokenize(code)

        # 2. Syntax Analysis (AST) & Undefined Variable Check
        ast = parse(tokens)
        check_defined_variables(ast)

        # 3. Three Address Code Generation
        tac_instrs = generate_tac(ast)
        tac_lines = format_tac(tac_instrs)

        # 4. Optimization
        opt_result = optimize_tac(tac_instrs)
        optimized_instrs = opt_result["optimized"]
        optimized_lines = format_tac(optimized_instrs)

        # 5. Semantic Verification via TAC Interpreter
        try:
            output_before = execute_tac(tac_instrs)
        except RuntimeErrorTAC as err:
            output_before = [f"Runtime Error: {err}"]

        try:
            output_after = execute_tac(optimized_instrs)
        except RuntimeErrorTAC as err:
            output_after = [f"Runtime Error: {err}"]

        return jsonify(
            {
                "ok": True,
                "tokens": [t.to_dict() for t in tokens],
                "ast": ast.to_dict(),
                "tac": tac_lines,
                "steps": opt_result["steps"],
                "optimized": optimized_lines,
                "stats": opt_result["stats"],
                "output_before": output_before,
                "output_after": output_after,
            }
        )

    except (LexerError, ParserError, SemanticError) as err:
        return jsonify({"ok": False, "error": err.message, "line": err.line})
    except RecursionError:
        return jsonify(
            {
                "ok": False,
                "error": "Expression is too large or deeply nested (recursion limit exceeded).",
                "line": 1,
            }
        )
    except OverflowError:
        return jsonify(
            {
                "ok": False,
                "error": "Numeric overflow: number is too large to compute.",
                "line": 1,
            }
        )
    except Exception as exc:
        return jsonify({"ok": False, "error": f"Internal error: {exc}", "line": 1})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5050))
    app.run(debug=True, port=port)
