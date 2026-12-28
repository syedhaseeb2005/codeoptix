# CodeOptix: Intelligent Compiler Optimization and Visualization System

A university Compiler Construction project built with Python (Flask) and vanilla HTML/CSS/JavaScript.

## Supported Language Grammar

```text
program    -> statement* EOF
statement  -> IDENT '=' expr ';'
            | 'print' '(' expr ')' ';'
expr       -> term (('+' | '-') term)*
term       -> factor (('*' | '/' | '%') factor)*
factor     -> NUMBER | IDENT | '(' expr ')' | '-' factor
```

- Supports integer and floating-point literals, identifiers, `print(expr);`, unary minus, and `//` single-line comments.
- **Arithmetic Semantics:** Arithmetic follows Python, not C — for example, `-7 % 3 = 2` and `7 / 2 = 3.5` (exact integer division such as `6 / 2` returns `3`).

## Compiler Pipeline

```text
Source Code
    │
    ▼
[1. Lexer]         compiler/lexer.py        O(n)     -> Tokens (with line numbers)
    │
    ▼
[2. Parser]        compiler/parser.py       O(n)     -> AST + Undefined Variable Check
    │
    ▼
[3. TAC Gen]       compiler/tac.py          O(n)     -> Three Address Code (t1, t2, ...)
    │
    ▼
[4. Optimizer]     compiler/optimizer.py    O(k * n) -> Fixed-Point Iterative Passes:
    │                                                   1. Constant Folding
    │                                                   2. Constant & Copy Propagation
    │                                                   3. Common Subexpression Elimination
    │                                                   4. Dead Code Elimination
    ▼
[5. Interpreter]   compiler/interpreter.py  O(n)     -> Verifies Output Before == Output After
```

## Running Locally

```bash
cd codeoptix
pip install -r requirements.txt
python app.py
```

Open `http://127.0.0.1:5050` in your browser.

## Running Tests

```bash
cd codeoptix
python -m unittest discover -s tests -v
```

## Deploying to Vercel from GitHub

1. Push the `codeoptix/` project to a GitHub repository (if `codeoptix/` is a subfolder, set **Root Directory** to `codeoptix` in Vercel).
2. Log in to [Vercel](https://vercel.com) and click **Add New... -> Project**.
3. Import your GitHub repository.
4. Leave **Framework Preset** as **Other** (Vercel automatically detects `app.py` exporting `app`, `.python-version` = `3.12`, and `requirements.txt` = `flask` with zero extra config).
5. Click **Deploy**. Once finished, Vercel provides a live HTTPS URL for the app.
