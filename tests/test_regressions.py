"""Regression tests for bugs fixed in the December 2026 review."""

import ast
import contextlib
import io
import os
import tempfile
import unittest
from argparse import Namespace
from pathlib import Path

import stxscript
from stxscript import StxScriptTranspiler
from stxscript.transpiler import SemanticError


class TestSizedStrings(unittest.TestCase):
    def test_string_declarations(self):
        source = 'let greeting: string<32> = "Hello"; let label: utf8<16> = "Hi";'
        expected = """(define-data-var greeting (string-ascii 32) "Hello")

(define-data-var label (string-utf8 16) u"Hi")"""
        self.assertEqual(StxScriptTranspiler().transpile(source).strip(), expected)

    def test_escapes_count_as_one_character(self):
        source = r'let text: string<4> = "a\"b\\";'
        expected = r'(define-data-var text (string-ascii 4) "a\"b\\")'
        self.assertEqual(StxScriptTranspiler().transpile(source).strip(), expected)

    def test_utf8_argument_and_return(self):
        source = """
        function echo(s: utf8<2>): utf8<2> { return s; }
        function hello(): utf8<2> { return echo("Hi"); }
        """
        expected = """(define-private (echo (s (string-utf8 2)))
  s)

(define-private (hello)
  (echo u"Hi"))"""
        self.assertEqual(StxScriptTranspiler().transpile(source).strip(), expected)

    def test_utf8_response_counts_code_points(self):
        source = 'function fail(): Response<bool, utf8<1>> { return err("🌍"); }'
        expected = r"""(define-private (fail)
  (err u"\u{1f30d}"))"""
        self.assertEqual(StxScriptTranspiler().transpile(source).strip(), expected)

    def test_ascii_requires_ascii_characters(self):
        with self.assertRaisesRegex(SemanticError, "utf8<N>"):
            StxScriptTranspiler().transpile('let s: string<1> = "é";')

    def test_missing_size(self):
        for source in [
            'let s: string = "hi";',
            "function f(s: string): bool { return true; }",
            "function f(): Response<bool, string> { return ok(true); }",
        ]:
            with self.subTest(source=source), self.assertRaisesRegex(SemanticError, "string<N>"):
                StxScriptTranspiler().transpile(source)

    def test_oversized_literals(self):
        for source in [
            'let s: string<2> = "abc";',
            'let names: list<string<2>, 2> = ["ab", "long"];',
            'const S: utf8<1> = "世界";',
            'function f(): utf8<1> { return "Hi"; }',
            'let s: string<1> = ""; function f(): bool { s = "ab"; return true; }',
        ]:
            with self.subTest(source=source), self.assertRaisesRegex(SemanticError, "exceeds"):
                StxScriptTranspiler().transpile(source)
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


def _quiet_transpile(source):
    with contextlib.redirect_stderr(io.StringIO()):
        return StxScriptTranspiler().transpile(source)


def _transpiling_test_fixtures():
    """Every string constant in tests/*.py that transpiles on its own."""
    fixtures = []
    for path in sorted(Path(__file__).parent.glob("*.py")):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if not (isinstance(node, ast.Constant) and isinstance(node.value, str)):
                continue
            if ";" not in node.value and "function" not in node.value:
                continue
            try:
                clarity = _quiet_transpile(node.value)
            except Exception:
                continue
            fixtures.append((f"{path.name}:{node.lineno}", node.value, clarity))
    return fixtures


ISSUE_36_EXAMPLE = """map balances<principal, uint>;

@readonly
function balanceOf(who: principal): uint {
    return balances.get(who) ?? 0u;
}
"""

UNFORMATTED = (
    "map balances<principal, uint>;   \n\n\n\n\n@readonly\n"
    "function balanceOf(who: principal): uint {\n  return balances.get(who) ?? 0u;\n      }\n"
    "@public\nfunction f(a: uint): Response<uint, uint> {\nif (a > 1u) {\n// note\n"
    "return ok(a);\n} else {\n  return err(1u);\n}\n}"
)

FORMATTED = """map balances<principal, uint>;


@readonly
function balanceOf(who: principal): uint {
    return balances.get(who) ?? 0u;
}
@public
function f(a: uint): Response<uint, uint> {
    if (a > 1u) {
        // note
        return ok(a);
    } else {
        return err(1u);
    }
}
"""


class TestFormatter(unittest.TestCase):
    """`stxscript fmt` must not change what a file means (#36)."""

    def setUp(self):
        from stxscript.formatter import StxScriptFormatter
        self.formatter = StxScriptFormatter()

    def test_every_transpiling_fixture_keeps_its_clarity(self):
        fixtures = _transpiling_test_fixtures()
        self.assertGreater(len(fixtures), 50)
        for where, source, clarity in fixtures:
            with self.subTest(fixture=where):
                formatted = self.formatter.format(source)
                self.assertEqual(_quiet_transpile(formatted), clarity)
                self.assertEqual(self.formatter.format(formatted), formatted)

    def test_readme_example_keeps_its_clarity(self):
        formatted = self.formatter.format(README_EXAMPLE)
        self.assertEqual(_quiet_transpile(formatted).strip(), README_EXAMPLE_CLARITY)

    def test_formatted_file_is_left_as_is(self):
        self.assertEqual(self.formatter.format(ISSUE_36_EXAMPLE), ISSUE_36_EXAMPLE)

    def test_reindents_and_trims_whitespace(self):
        self.assertEqual(self.formatter.format(UNFORMATTED), FORMATTED)
        self.assertEqual(_quiet_transpile(FORMATTED), _quiet_transpile(UNFORMATTED))

    def test_strings_and_block_comments_are_not_touched(self):
        source = (
            "/* keep\n      this\n   layout */\n"
            "const GREETING: string = \"a  \n   b  \";\n"
        )
        self.assertEqual(self.formatter.format(source), source)

    def test_code_that_does_not_parse_is_refused(self):
        from stxscript.formatter import FormatterError
        with self.assertRaises(FormatterError):
            self.formatter.format("function x( {\n")


class TestFmtCommand(unittest.TestCase):
    def _run(self, path, check=False, diff=False):
        from stxscript.cli import handle_fmt_command
        args = Namespace(files=[str(path)], check=check, diff=diff, config=None, verbose=False)
        out, err = io.StringIO(), io.StringIO()
        code = 0
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                handle_fmt_command(args)
            except SystemExit as e:
                code = e.code
        return code, out.getvalue()

    def test_fmt_rewrites_file_and_keeps_clarity(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "contract.stx"
            path.write_text(UNFORMATTED)
            self.assertEqual(self._run(path, check=True)[0], 1)
            code, out = self._run(path, diff=True)
            self.assertEqual(code, 0)
            self.assertIn("+    return balances.get(who) ?? 0u;", out)
            self.assertEqual(path.read_text(), UNFORMATTED)
            self.assertEqual(self._run(path)[0], 0)
            self.assertEqual(path.read_text(), FORMATTED)
            self.assertEqual(self._run(path, check=True)[0], 0)

    def test_fmt_leaves_unparseable_file_unchanged(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "broken.stx"
            path.write_text("function x( {\n")
            self.assertEqual(self._run(path)[0], 1)
            self.assertEqual(path.read_text(), "function x( {\n")


if __name__ == "__main__":
    unittest.main()
