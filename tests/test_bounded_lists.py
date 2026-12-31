"""Bounded list types (#17)."""

import unittest

from stxscript import StxScriptTranspiler
from stxscript.transpiler import SemanticError


class TestBoundedLists(unittest.TestCase):
    def test_list_declaration_index_and_length(self):
        code = """
        let scores: list<uint, 10> = [1u, 2u, 3u];
        @readonly
        function first(): optional<uint> { return scores[0]; }
        @readonly
        function count(): uint { return scores.length; }
        """
        expected = """(define-data-var scores (list 10 uint) (list u1 u2 u3))

(define-read-only (first)
  (element-at? (var-get scores) u0))

(define-read-only (count)
  (len (var-get scores)))"""
        self.assertEqual(StxScriptTranspiler().transpile(code), expected)

    def test_missing_bound(self):
        with self.assertRaisesRegex(Exception, "Syntax Error"):
            StxScriptTranspiler().transpile("let scores: list<uint> = [1u];")

    def test_oversized_literal(self):
        with self.assertRaisesRegex(SemanticError, "Type mismatch"):
            StxScriptTranspiler().transpile("let scores: list<uint, 1> = [1u, 2u];")

    def test_index_requires_optional_result(self):
        code = "function first(xs: list<uint, 2>): uint { return xs[0u]; }"
        with self.assertRaisesRegex(SemanticError, "got optional<uint>"):
            StxScriptTranspiler().transpile(code)

    def test_negative_index(self):
        code = "function first(xs: list<uint, 2>): optional<uint> { return xs[-1]; }"
        with self.assertRaisesRegex(SemanticError, "non-negative"):
            StxScriptTranspiler().transpile(code)

    def test_non_literal_index_must_be_uint(self):
        ok = "function at(xs: list<uint, 2>, i: uint): optional<uint> { return xs[i]; }"
        self.assertIn("(element-at? xs i)", StxScriptTranspiler().transpile(ok))
        bad = "function at(xs: list<uint, 2>, i: int): optional<uint> { return xs[i]; }"
        with self.assertRaisesRegex(SemanticError, "must be a uint"):
            StxScriptTranspiler().transpile(bad)

    def test_length_respects_receiver_type(self):
        code = """
        function size(): uint { return "abc".length; }
        function field(x: { length: uint }): uint { return x.length; }
        """
        expected = """(define-private (size)
  (len "abc"))

(define-private (field (x { length: uint }))
  (get length x))"""
        self.assertEqual(StxScriptTranspiler().transpile(code), expected)


if __name__ == "__main__":
    unittest.main()
