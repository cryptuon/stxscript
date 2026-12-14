"""Regression tests for bugs fixed in the December 2026 review."""

import os
import unittest

import stxscript
from stxscript import StxScriptTranspiler


class TestReadOnlyDecorator(unittest.TestCase):
    def test_readonly_decorator_emits_define_read_only(self):
        code = """
        @readonly
        function getValue(): uint {
            return 42u;
        }
        """
        result = StxScriptTranspiler().transpile(code)
        self.assertIn("(define-read-only (get-value)", result)
        self.assertNotIn("define-private", result)

    def test_undecorated_function_is_private(self):
        result = StxScriptTranspiler().transpile("function helper(x: uint): uint { return x; }")
        self.assertIn("(define-private (helper", result)


class TestMapMethods(unittest.TestCase):
    def setUp(self):
        self.transpiler = StxScriptTranspiler()

    def test_map_get_lowers_to_map_get(self):
        code = """
        map balances<principal, uint>;
        @readonly
        function balanceOf(who: principal): uint {
            return balances.get(who) ?? 0u;
        }
        """
        result = self.transpiler.transpile(code)
        self.assertIn("(default-to u0 (map-get? balances who))", result)
        self.assertNotIn("contract-call?", result)

    def test_map_set_lowers_to_map_set(self):
        code = """
        map balances<principal, uint>;
        @public
        function setBalance(who: principal, amount: uint): Response<bool, uint> {
            balances.set(who, amount);
            return ok(true);
        }
        """
        result = self.transpiler.transpile(code)
        self.assertIn("(map-set balances who amount)", result)
        self.assertNotIn("contract-call?", result)

    def test_calls_on_non_maps_are_still_contract_calls(self):
        code = """
        @public
        function pay(to: principal): Response<bool, uint> {
            return Token.transfer(to, 5u);
        }
        """
        result = self.transpiler.transpile(code)
        self.assertIn("(contract-call? .Token transfer to u5)", result)


class TestNoOnDiskParserCache(unittest.TestCase):
    def test_transpiling_does_not_write_a_pickle_into_the_package(self):
        StxScriptTranspiler().transpile("const A: uint = 1u;")
        package_dir = os.path.dirname(stxscript.__file__)
        self.assertFalse(os.path.exists(os.path.join(package_dir, ".parser_cache")))


if __name__ == "__main__":
    unittest.main()
