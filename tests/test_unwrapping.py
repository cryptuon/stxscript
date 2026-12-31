"""Unwrapping: unwrap-panic, caller fallbacks, unwrapErr and is* checks (#20)."""

import unittest

from stxscript import StxScriptTranspiler
from stxscript.transpiler import SemanticError


class TestUnwrapping(unittest.TestCase):
    def test_balance_lookup(self):
        for expression, expected in [
            ("balances.get(who)!", "(unwrap-panic (map-get? balances who))"),
            ("unwrapPanic(balances.get(who))", "(unwrap-panic (map-get? balances who))"),
            (
                "unwrap!(balances.get(who), err(404u))",
                "(unwrap! (map-get? balances who) (err u404))",
            ),
        ]:
            with self.subTest(expression=expression):
                code = f"""map balances<principal, uint>;
                @readonly
                function balanceOf(who: principal): Response<uint, uint> {{
                    return ok({expression});
                }}"""
                self.assertEqual(
                    StxScriptTranspiler().transpile(code).strip(),
                    f"""(define-map balances principal uint)

(define-read-only (balance-of (who principal))
  (ok {expected}))""",
                )

    def test_predicates_and_response_unwraps(self):
        for expression, result_type, expected in [
            ("isSome(balances.get(who))", "bool", "(is-some (map-get? balances who))"),
            ("isNone(balances.get(who))", "bool", "(is-none (map-get? balances who))"),
            ("isOk(r)", "bool", "(is-ok r)"),
            ("isErr(r)", "bool", "(is-err r)"),
            ("r!", "bool", "(unwrap-panic r)"),
            ("unwrapPanic(r)", "bool", "(unwrap-panic r)"),
            ("unwrapErr(r, 7u)", "uint", "(unwrap-err! r u7)"),
        ]:
            with self.subTest(expression=expression):
                code = f"""map balances<principal, uint>;
                function inspect(who: principal, r: Response<bool, uint>): {result_type} {{
                    return {expression};
                }}"""
                self.assertEqual(
                    StxScriptTranspiler().transpile(code).strip(),
                    f"""(define-map balances principal uint)

(define-private (inspect (who principal) (r (response bool uint)))
  {expected})""",
                )

    def test_user_function_named_like_builtin_keeps_its_name(self):
        code = """
        function unwrapErr(x: uint): uint { return x; }
        function g(): uint { return unwrapErr(1u); }
        """
        output = StxScriptTranspiler().transpile(code)
        self.assertIn("(unwrap-err u1)", output)
        self.assertNotIn("unwrap-err!", output)

    def test_invalid_unwrap_calls(self):
        for expression, message in [
            ("unwrap!(r)", "x!.*unwrap!"),
            ("unwrap!(r, missing)", "Undefined"),
            ("unwrap!(r, false)", "Early return type mismatch"),
            ("unwrapErr(r, false)", "Early return type mismatch"),
            ("unwrapErr(r)", "expects 2"),
            ("unwrapPanic(1u)", "Optional or Response"),
            ("isSome(r)", "Optional"),
            ("isOk(some(1u))", "Response"),
            ("isErr(r)", "Return type mismatch"),
            ("unwrapErr(r, 1u)", "Return type mismatch"),
        ]:
            with (
                self.subTest(expression=expression),
                self.assertRaisesRegex(SemanticError, message),
            ):
                StxScriptTranspiler().transpile(
                    f"function inspect(r: Response<uint, bool>): uint {{ return {expression}; }}"
                )


if __name__ == "__main__":
    unittest.main()
