"""if without else: asserts! guards and rejected early returns (#4)."""

import unittest

from stxscript import StxScriptTranspiler
from stxscript.transpiler import SemanticError


class TestIfGuards(unittest.TestCase):
    def test_guard_before_write(self):
        code = """
        let t: uint = 0u;
        @public
        function mint(a: uint): Response<bool, uint> {
            if (t + a > 100u) { return err(1u); }
            t = t + a;
            return ok(true);
        }
        """
        expected = """(define-data-var t uint u0)

(define-public (mint (a uint))
  (begin
  (asserts! (not (> (+ (var-get t) a) u100)) (err u1))
  (var-set t (+ (var-get t) a))
  (ok true)
  ))"""
        self.assertEqual(StxScriptTranspiler().transpile(code), expected)

    def test_conditional_write_without_return(self):
        code = """
        let t: uint = 0u;
        function f(b: bool): uint {
            if (b) { t = 1u; }
            return t;
        }
        """
        expected = """(define-data-var t uint u0)

(define-private (f (b bool))
  (begin
  (if b (begin
    (var-set t u1)
    true) false)
  (var-get t)
  ))"""
        self.assertEqual(StxScriptTranspiler().transpile(code), expected)

    def test_unsupported_returns(self):
        for body in (
            "return ok(true);",
            "t = 1u; return err(1u);",
            "if (b) { return err(1u); } else { return ok(true); }",
        ):
            with self.subTest(body=body):
                code = f"""
                let t: uint = 0u;
                function f(b: bool): Response<bool, uint> {{
                    if (b) {{ {body} }}
                    return ok(false);
                }}
                """
                with self.assertRaises(SemanticError) as caught:
                    StxScriptTranspiler().transpile(code)
                self.assertEqual(
                    [error.message for error in caught.exception.errors],
                    ["An if without else can only return early with a single return err(...);"],
                )

    def test_nested_side_effect_if_is_not_a_final_if(self):
        code = """
        let t: uint = 0u;
        function f(a: bool, b: bool): Response<bool, uint> {
            if (a) { if (b) { t = 1u; } } else { t = 2u; }
            return ok(true);
        }
        """
        self.assertIn("(var-set t u1)", StxScriptTranspiler().transpile(code))

    def test_final_if_in_tail_branch_requires_else(self):
        code = """
        function f(a: bool, b: bool): uint {
            if (a) { if (b) { return 1u; } } else { return 2u; }
        }
        """
        with self.assertRaises(SemanticError) as caught:
            StxScriptTranspiler().transpile(code)
        messages = [error.message for error in caught.exception.errors]
        self.assertIn("A final if requires an else branch", messages)

    def test_final_if_requires_else(self):
        code = "function f(b: bool): uint { if (b) { return 1u; } }"
        with self.assertRaises(SemanticError) as caught:
            StxScriptTranspiler().transpile(code)
        self.assertEqual(caught.exception.errors[0].message, "A final if requires an else branch")


if __name__ == "__main__":
    unittest.main()
