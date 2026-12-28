import unittest

from compiler.lexer import tokenize
from compiler.parser import parse
from compiler.tac import format_tac, generate_tac


class TestTAC(unittest.TestCase):
    def test_tac_generation(self):
        code = "a = 2 + 3 * 4;\nprint(a);"
        tac = generate_tac(parse(tokenize(code)))
        lines = format_tac(tac)
        self.assertEqual(
            lines,
            [
                "t1 = 3 * 4",
                "t2 = 2 + t1",
                "a = t2",
                "print a",
            ],
        )

    def test_unary_minus_tac(self):
        code = "x = -5;\nprint(x);"
        tac = generate_tac(parse(tokenize(code)))
        lines = format_tac(tac)
        self.assertEqual(
            lines,
            [
                "t1 = -5",
                "x = t1",
                "print x",
            ],
        )

    def test_temp_name_collision_avoided(self):
        code = "t1 = 100;\nx = 2 + 3;\nprint(t1);\nprint(x);"
        tac = generate_tac(parse(tokenize(code)))
        lines = format_tac(tac)
        self.assertEqual(
            lines,
            [
                "t1 = 100",
                "t2 = 2 + 3",
                "x = t2",
                "print t1",
                "print x",
            ],
        )


if __name__ == "__main__":
    unittest.main()
