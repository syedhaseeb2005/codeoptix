import unittest

from compiler.interpreter import RuntimeErrorTAC, execute_tac
from compiler.lexer import tokenize
from compiler.optimizer import optimize_tac
from compiler.parser import parse
from compiler.tac import format_tac, generate_tac


def compile_and_optimize(source: str):
    tac = generate_tac(parse(tokenize(source)))
    opt_result = optimize_tac(tac)
    return tac, opt_result


class TestOptimizer(unittest.TestCase):
    def assert_same_output(self, source: str):
        tac, opt_result = compile_and_optimize(source)
        out_before = execute_tac(tac)
        out_after = execute_tac(opt_result["optimized"])
        self.assertEqual(out_before, out_after)
        return tac, opt_result, out_after

    def test_01_main_demo(self):
        code = """
        x = 6;
        y = 7;
        a = 2 + 3;
        b = a * 4;
        c = x * y;
        d = x * y;
        unused = 9;
        print(b);
        """
        tac, opt_result, out = self.assert_same_output(code)
        self.assertEqual(out, ["20"])
        self.assertLess(opt_result["stats"]["after"], opt_result["stats"]["before"])

    def test_02_constant_folding_chain(self):
        code = """
        a = 1 + 2;
        b = a * 3;
        c = b + 4;
        d = c - 5;
        print(d);
        """
        _, opt_result, out = self.assert_same_output(code)
        self.assertEqual(out, ["8"])
        self.assertEqual(format_tac(opt_result["optimized"]), ["print 8"])

    def test_03_propagation_through_several_variables(self):
        code = """
        v1 = 10;
        v2 = v1;
        v3 = v2;
        v4 = v3 + 5;
        print(v4);
        """
        _, _, out = self.assert_same_output(code)
        self.assertEqual(out, ["15"])

    def test_04_cse_repeated_multiply(self):
        code = """
        x = 4;
        y = 5;
        c = x * y;
        d = x * y;
        z = c + d;
        print(z);
        """
        _, _, out = self.assert_same_output(code)
        self.assertEqual(out, ["40"])

    def test_05_cse_commutative_addition(self):
        code = """
        a = 3;
        b = 8;
        s1 = a + b;
        s2 = b + a;
        print(s1);
        print(s2);
        """
        _, _, out = self.assert_same_output(code)
        self.assertEqual(out, ["11", "11"])

    def test_06_dead_code_elimination_unused_vars(self):
        code = """
        u1 = 10;
        u2 = u1 * 2;
        u3 = u2 + 3;
        kept = 77;
        print(kept);
        """
        _, opt_result, out = self.assert_same_output(code)
        self.assertEqual(out, ["77"])
        self.assertEqual(format_tac(opt_result["optimized"]), ["print 77"])

    def test_07_division_by_zero_not_folded(self):
        code = """
        a = 10 / 0;
        print(a);
        """
        tac, opt_result = compile_and_optimize(code)
        lines = format_tac(opt_result["optimized"])
        # Division by zero must remain unfolded
        self.assertTrue(any("/ 0" in line for line in lines))
        with self.assertRaises(RuntimeErrorTAC):
            execute_tac(tac)
        with self.assertRaises(RuntimeErrorTAC):
            execute_tac(opt_result["optimized"])

    def test_08_reassignment_invalidates_cse(self):
        code = """
        x = 2;
        y = 3;
        r1 = x * y;
        x = 10;
        r2 = x * y;
        print(r1);
        print(r2);
        """
        _, _, out = self.assert_same_output(code)
        self.assertEqual(out, ["6", "30"])

    def test_09_print_statements_kept(self):
        code = """
        a = 1;
        print(a);
        print(a + 1);
        print(99);
        """
        _, opt_result, out = self.assert_same_output(code)
        self.assertEqual(out, ["1", "2", "99"])
        opt_lines = format_tac(opt_result["optimized"])
        self.assertEqual(len([l for l in opt_lines if l.startswith("print ")]), 3)

    def test_10_unary_minus_floats_and_modulo(self):
        code = """
        pi = 3.5;
        r = 2;
        area = pi * r;
        rem = 17 % 5;
        neg = -(rem + 3);
        print(area);
        print(neg);
        """
        _, _, out = self.assert_same_output(code)
        self.assertEqual(out, ["7", "-5"])

    def test_11_copy_propagation_with_reassignment(self):
        code = """
        x = 5;
        y = x;
        x = 12;
        print(y);
        print(x);
        """
        _, _, out = self.assert_same_output(code)
        self.assertEqual(out, ["5", "12"])

    def test_12_temp_name_collision_end_to_end(self):
        code = "t1 = 100; x = 2 + 3; print(t1); print(x);"
        _, _, out = self.assert_same_output(code)
        self.assertEqual(out, ["100", "5"])

    def test_13_dce_preserves_unused_division_by_zero(self):
        code = "a = 1 / 0; print(5);"
        tac, opt_result = compile_and_optimize(code)
        with self.assertRaises(RuntimeErrorTAC):
            execute_tac(tac)
        with self.assertRaises(RuntimeErrorTAC):
            execute_tac(opt_result["optimized"])


class TestAPISafety(unittest.TestCase):
    def setUp(self):
        from app import app
        self.client = app.test_client()

    def test_undefined_variable_returns_line_error(self):
        res = self.client.post("/api/compile", json={"code": "a = q + 1;\nprint(5);"}).get_json()
        self.assertFalse(res["ok"])
        self.assertEqual(res["line"], 1)
        self.assertIn("q", res["error"])

    def test_deep_expression_and_nested_brackets_no_internal_error(self):
        deep_expr = "a = " + " + ".join(["1"] * 1500) + ";"
        res1 = self.client.post("/api/compile", json={"code": deep_expr}).get_json()
        self.assertFalse(res1["ok"])
        self.assertNotIn("Internal error", res1["error"])

        nested = "a = " + ("(" * 2000) + "1" + (")" * 2000) + ";"
        res2 = self.client.post("/api/compile", json={"code": nested}).get_json()
        self.assertFalse(res2["ok"])
        self.assertNotIn("Internal error", res2["error"])

    def test_huge_integer_division_overflow_handled(self):
        huge = "a = " + ("9" * 500) + " / 7;\nprint(a);"
        res = self.client.post("/api/compile", json={"code": huge}).get_json()
        self.assertTrue(res["ok"])
        self.assertEqual(res["output_before"], res["output_after"])
        self.assertTrue(res["output_before"][0].startswith("Runtime Error:"))


if __name__ == "__main__":
    unittest.main()
