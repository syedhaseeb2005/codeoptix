import unittest

from compiler.lexer import tokenize
from compiler.parser import ParserError, SemanticError, check_defined_variables, parse


class TestParser(unittest.TestCase):
    def test_precedence_and_associativity(self):
        ast = parse(tokenize("a = 2 + 3 * 4 - 5;"))
        assign = ast.children[0]
        self.assertEqual(assign.type, "Assign")
        # ((2 + (3 * 4)) - 5)
        sub_node = assign.children[1]
        self.assertEqual(sub_node.type, "BinOp")
        self.assertEqual(sub_node.value, "-")
        add_node = sub_node.children[0]
        self.assertEqual(add_node.value, "+")
        mul_node = add_node.children[1]
        self.assertEqual(mul_node.value, "*")

    def test_unary_minus_and_parentheses(self):
        ast = parse(tokenize("x = -(2 + 3); print(x);"))
        assign = ast.children[0]
        unary = assign.children[1]
        self.assertEqual(unary.type, "UnaryOp")
        self.assertEqual(unary.value, "-")
        self.assertEqual(unary.children[0].value, "+")
        self.assertEqual(ast.children[1].type, "Print")

    def test_ast_json_serializable(self):
        ast = parse(tokenize("a = 1; print(a);"))
        d = ast.to_dict()
        self.assertEqual(d["type"], "Program")
        self.assertEqual(len(d["children"]), 2)

    def test_missing_semicolon_error(self):
        with self.assertRaises(ParserError) as ctx:
            parse(tokenize("a = 2 + 3\nb = 4;"))
        self.assertEqual(ctx.exception.line, 1)
        self.assertIn(";", ctx.exception.message)

    def test_missing_rparen_error(self):
        with self.assertRaises(ParserError) as ctx:
            parse(tokenize("print(a;"))
        self.assertEqual(ctx.exception.line, 1)

    def test_undefined_variable_error_with_line(self):
        ast = parse(tokenize("x = 1;\na = q + 1;\nprint(5);"))
        with self.assertRaises(SemanticError) as ctx:
            check_defined_variables(ast)
        self.assertEqual(ctx.exception.line, 2)
        self.assertIn("q", ctx.exception.message)


if __name__ == "__main__":
    unittest.main()
