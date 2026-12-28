import unittest

from compiler.lexer import LexerError, tokenize


class TestLexer(unittest.TestCase):
    def test_basic_tokens(self):
        tokens = tokenize("a = 2 + 3;\nprint(a);")
        types = [t.type for t in tokens]
        self.assertEqual(
            types,
            [
                "IDENT",
                "ASSIGN",
                "NUMBER",
                "PLUS",
                "NUMBER",
                "SEMI",
                "PRINT",
                "LPAREN",
                "IDENT",
                "RPAREN",
                "SEMI",
                "EOF",
            ],
        )
        self.assertEqual(tokens[0].value, "a")
        self.assertEqual(tokens[2].value, 2)
        self.assertEqual(tokens[6].line, 2)

    def test_floats_and_operators(self):
        tokens = tokenize("x = 3.14 * (10 - 2) / 4 % 3;")
        numbers = [t.value for t in tokens if t.type == "NUMBER"]
        self.assertEqual(numbers, [3.14, 10, 2, 4, 3])
        ops = [t.type for t in tokens if t.type in ("STAR", "MINUS", "SLASH", "PERCENT")]
        self.assertEqual(ops, ["STAR", "MINUS", "SLASH", "PERCENT"])

    def test_comments_ignored(self):
        code = "// header comment\na = 5; // inline comment\n// trailing\nprint(a);"
        tokens = tokenize(code)
        types = [t.type for t in tokens]
        self.assertEqual(
            types,
            ["IDENT", "ASSIGN", "NUMBER", "SEMI", "PRINT", "LPAREN", "IDENT", "RPAREN", "SEMI", "EOF"],
        )
        self.assertEqual(tokens[4].line, 4)

    def test_unknown_character_error(self):
        with self.assertRaises(LexerError) as ctx:
            tokenize("a = 1;\nb = 2 @ 3;")
        self.assertEqual(ctx.exception.line, 2)
        self.assertIn("@", ctx.exception.message)

    def test_malformed_float_error(self):
        with self.assertRaises(LexerError) as ctx:
            tokenize("a = 3.;")
        self.assertEqual(ctx.exception.line, 1)

    def test_unicode_digit_rejected(self):
        with self.assertRaises(LexerError) as ctx:
            tokenize("a = ²;")
        self.assertEqual(ctx.exception.line, 1)
        self.assertIn("²", ctx.exception.message)


if __name__ == "__main__":
    unittest.main()
