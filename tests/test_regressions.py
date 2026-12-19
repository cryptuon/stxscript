"""Regression tests for bugs fixed in the December 2026 review."""

import contextlib
import io
import os
import tempfile
import unittest
from argparse import Namespace
from pathlib import Path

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


class TestConstantNames(unittest.TestCase):
    def test_camel_case_declaration_matches_reference(self):
        code = """
        const maxSupply: uint = 1000000u;
        @readonly
        function getMax(): uint { return maxSupply; }
        """
        expected = """(define-constant max-supply u1000000)

(define-read-only (get-max)
  max-supply)"""
        self.assertEqual(StxScriptTranspiler().transpile(code).strip(), expected)

    def test_uppercase_constant_is_preserved(self):
        code = """
        const MAX_SUPPLY: uint = 1000000u;
        @readonly
        function getMax(): uint { return MAX_SUPPLY; }
        """
        expected = """(define-constant MAX_SUPPLY u1000000)

(define-read-only (get-max)
  MAX_SUPPLY)"""
        self.assertEqual(StxScriptTranspiler().transpile(code).strip(), expected)


class TestDataVariableReads(unittest.TestCase):
    def test_assignment_reads_and_writes(self):
        code = """
        let total: uint = 0u;
        @public
        function bump(a: uint): Response<uint, uint> {
            total = total + a;
            return ok(total);
        }
        """
        expected = """(define-data-var total uint u0)

(define-public (bump (a uint))
  (begin
  (var-set total (+ (var-get total) a))
  (ok (var-get total))
  ))"""
        self.assertEqual(StxScriptTranspiler().transpile(code), expected)

    def test_parameter_only_shadows_inside_its_function(self):
        code = """
        let itemCount: uint = 0u;
        const STEP: uint = 1u;
        function next(itemCount: uint): uint { return itemCount + STEP; }
        @readonly
        function current(): uint { return itemCount; }
        """
        expected = """(define-data-var item-count uint u0)

(define-constant STEP u1)

(define-private (next (item-count uint))
  (+ item-count STEP))

(define-read-only (current)
  (var-get item-count))"""
        self.assertEqual(StxScriptTranspiler().transpile(code), expected)

    def test_let_initializer_reads_outer_variable(self):
        code = """
        let total: uint = 0u;
        function snapshot(): uint {
            return let { total = total; saved = total; } in saved;
        }
        """
        expected = """(define-data-var total uint u0)

(define-private (snapshot)
  (let ((total (var-get total)) (saved total)) saved))"""
        self.assertEqual(StxScriptTranspiler().transpile(code), expected)

    def test_data_variables_do_not_leak_between_programs(self):
        transpiler = StxScriptTranspiler()
        transpiler.transpile("let value: uint = 0u;")
        code = "const value: uint = 1u; function read(): uint { return value; }"
        expected = """(define-constant value u1)

(define-private (read)
  value)"""
        self.assertEqual(transpiler.transpile(code), expected)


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

    def test_map_insert_statement_lowers_to_map_insert(self):
        code = """
        map owners<uint, principal>;

        @public
        function register(id: uint, who: principal): Response<bool, uint> {
            owners.insert(id, who);
            return ok(true);
        }
        """
        expected = """(define-map owners uint principal)

(define-public (register (id uint) (who principal))
  (begin
  (map-insert owners id who)
  (ok true)
  ))"""
        self.assertEqual(self.transpiler.transpile(code).strip(), expected)

    def test_calls_on_non_maps_are_still_contract_calls(self):
        code = """
        @public
        function pay(to: principal): Response<bool, uint> {
            return Token.transfer(to, 5u);
        }
        """
        result = self.transpiler.transpile(code)
        self.assertIn("(contract-call? .Token transfer to u5)", result)


class TestTupleTypes(unittest.TestCase):
    def setUp(self):
        self.transpiler = StxScriptTranspiler()

    def test_map_value_tuple_type(self):
        code = "map balances<principal, { amount: uint, locked: bool }>;"
        result = self.transpiler.transpile(code)
        self.assertEqual(result, "(define-map balances principal { amount: uint, locked: bool })")

    def test_function_parameter_tuple_type(self):
        code = "function example(p: { a: uint }): uint { return 1u; }"
        result = self.transpiler.transpile(code)
        self.assertEqual(result, "(define-private (example (p { a: uint }))\n  u1)")

    def test_nested_tuple_type(self):
        code = "map balances<principal, { entry: { amount: uint, locked: bool }, active: bool }>;"
        result = self.transpiler.transpile(code)
        self.assertEqual(
            result,
            "(define-map balances principal "
            "{ entry: { amount: uint, locked: bool }, active: bool })",
        )


class TestNoOnDiskParserCache(unittest.TestCase):
    def test_transpiling_does_not_write_a_pickle_into_the_package(self):
        StxScriptTranspiler().transpile("const A: uint = 1u;")
        package_dir = os.path.dirname(stxscript.__file__)
        self.assertFalse(os.path.exists(os.path.join(package_dir, ".parser_cache")))


README_EXAMPLE = """const MAX_SUPPLY: uint = 1000000u;

map balances<principal, uint>;

@readonly
function balanceOf(account: principal): uint {
    return balances.get(account) ?? 0u;
}

@public
function setBalance(account: principal, amount: uint): Response<bool, uint> {
    if (amount > MAX_SUPPLY) {
        return err(1u);
    } else {
        balances.set(account, amount);
        return ok(true);
    }
}"""

README_EXAMPLE_CLARITY = """(define-constant MAX_SUPPLY u1000000)

(define-map balances principal uint)

(define-read-only (balance-of (account principal))
  (default-to u0 (map-get? balances account)))

(define-public (set-balance (account principal) (amount uint))
  (if (> amount MAX_SUPPLY)
    (err u1)
    (begin
    (map-set balances account amount)
    (ok true)
    )))"""


class TestProjectTemplates(unittest.TestCase):
    """Every `stxscript new` template must transpile as generated (#37)."""

    def test_every_template_transpiles(self):
        from stxscript.scaffolding import TEMPLATES, create_project

        for name, template in TEMPLATES.items():
            with self.subTest(template=name), tempfile.TemporaryDirectory() as tmp:
                project = Path(tmp) / f"demo-{name}"
                create_project(project, name)
                sources = sorted(project.rglob("*.stx"))
                self.assertEqual(sources, [project / "src" / template.main_file])
                result = StxScriptTranspiler().transpile(sources[0].read_text())
                self.assertIn("(define-public ", result)
                self.assertIn("(define-read-only ", result)

    def test_new_command_points_at_the_generated_file(self):
        from stxscript.cli import handle_new_command
        from stxscript.scaffolding import TEMPLATES

        for name, template in TEMPLATES.items():
            with self.subTest(template=name), tempfile.TemporaryDirectory() as tmp:
                args = Namespace(name=f"demo-{name}", path=tmp, template=name, verbose=False)
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    handle_new_command(args)
                self.assertIn(f"stxscript build src/{template.main_file}", out.getvalue())
                self.assertTrue((Path(tmp) / f"demo-{name}" / "src" / template.main_file).is_file())


class TestReadmeExample(unittest.TestCase):
    def test_readme_example_output_is_unchanged(self):
        """The README shows this exact output; update both together."""
        result = StxScriptTranspiler().transpile(README_EXAMPLE)
        self.assertEqual(result.strip(), README_EXAMPLE_CLARITY)


if __name__ == "__main__":
    unittest.main()
