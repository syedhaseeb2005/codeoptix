"""
CodeOptix Compiler Package.

Contains the five phases of the CodeOptix compiler pipeline:
- lexer: Tokenizes source code into tokens.
- parser: Builds an Abstract Syntax Tree (AST) via recursive descent.
- tac: Generates Three Address Code (TAC) from the AST.
- optimizer: Performs constant folding, constant propagation, CSE, and DCE.
- interpreter: Executes TAC instructions to verify semantic equivalence.
"""
