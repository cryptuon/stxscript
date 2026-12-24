"""
Tests for Phase 9: CLI functionality

Tests cover:
- Argument parsing
- Command handlers
- Build functionality
- Error handling
"""

import unittest
import sys
import os
import tempfile
import shutil
from pathlib import Path
from io import StringIO
from unittest.mock import patch, MagicMock

sys.path.insert(0, str(Path(__file__).parent.parent))

from stxscript.cli import (
    create_main_parser,
    setup_build_parser,
    setup_fmt_parser,
    setup_lint_parser,
    setup_new_parser,
)


class TestArgumentParsing(unittest.TestCase):
    """Test CLI argument parsing."""

    def test_create_main_parser(self):
        """Main parser should be created successfully."""
        parser = create_main_parser()
        self.assertIsNotNone(parser)

    def test_build_command_parsing(self):
        """Build command should parse input/output args."""
        parser = create_main_parser()
        args = parser.parse_args(['build', 'input.stx', 'output.clar'])

        self.assertEqual(args.command, 'build')
        self.assertEqual(args.input, 'input.stx')
        self.assertEqual(args.output, 'output.clar')

    def test_build_command_check_flag(self):
        """Build command should accept --check flag."""
        parser = create_main_parser()
        args = parser.parse_args(['build', 'input.stx', '--check'])

        self.assertEqual(args.command, 'build')
        self.assertTrue(args.check)

    def test_fmt_command_parsing(self):
        """Format command should parse files argument."""
        parser = create_main_parser()
        args = parser.parse_args(['fmt', 'src/', '--check'])

        self.assertEqual(args.command, 'fmt')
        self.assertEqual(args.files, ['src/'])
        self.assertTrue(args.check)

    def test_lint_command_parsing(self):
        """Lint command should parse files and format."""
        parser = create_main_parser()
        args = parser.parse_args(['lint', 'file.stx', '--format', 'json'])

        self.assertEqual(args.command, 'lint')
        self.assertEqual(args.files, ['file.stx'])
        self.assertEqual(args.format, 'json')

    def test_new_command_parsing(self):
        """New command should parse project name and template."""
        parser = create_main_parser()
        args = parser.parse_args(['new', 'my-project'])

        self.assertEqual(args.command, 'new')
        self.assertEqual(args.name, 'my-project')

    def test_verbose_flag(self):
        """Verbose flag should be parsed."""
        parser = create_main_parser()
        args = parser.parse_args(['--verbose', 'build', 'input.stx'])

        self.assertTrue(args.verbose)


class TestBuildCommand(unittest.TestCase):
    """Test the build command functionality."""

    def setUp(self):
        """Create temp directory for test files."""
        self.temp_dir = tempfile.mkdtemp()

    def tearDown(self):
        """Clean up temp directory."""
        shutil.rmtree(self.temp_dir)

    def test_build_simple_file(self):
        """Build command should transpile a simple file."""
        # Create test input file
        input_file = os.path.join(self.temp_dir, 'test.stx')
        output_file = os.path.join(self.temp_dir, 'test.clar')

        with open(input_file, 'w') as f:
            f.write('let x: int = 42;')

        # Import and run the build handler
        from stxscript.transpiler import StxScriptTranspiler

        transpiler = StxScriptTranspiler()
        with open(input_file, 'r') as f:
            source = f.read()

        result = transpiler.transpile(source)

        with open(output_file, 'w') as f:
            f.write(result)

        # Verify output was created
        self.assertTrue(os.path.exists(output_file))
        with open(output_file, 'r') as f:
            content = f.read()
        self.assertIn('define-data-var x', content)

    def test_build_with_error(self):
        """Build command should report errors gracefully."""
        input_file = os.path.join(self.temp_dir, 'error.stx')

        with open(input_file, 'w') as f:
            f.write('let x: int = "wrong type";')

        from stxscript.transpiler import StxScriptTranspiler, SemanticError

        transpiler = StxScriptTranspiler()
        with open(input_file, 'r') as f:
            source = f.read()

        with self.assertRaises(SemanticError):
            transpiler.transpile(source)


class TestWatchCommand(unittest.TestCase):
    def test_output_preserves_subdirectories_on_initial_build_and_rebuild(self):
        from stxscript.watcher import DevelopmentServer

        with tempfile.TemporaryDirectory() as directory:
            src = Path(directory) / "src"
            output = Path(directory) / "build"
            admin = src / "admin" / "settings.stx"
            user = src / "user" / "settings.stx"
            admin.parent.mkdir(parents=True)
            user.parent.mkdir(parents=True)
            admin.write_text("const VALUE: uint = 1u;")
            user.write_text("const VALUE: uint = 2u;")
            (src / "index.stx").write_text("const VALUE: uint = 3u;")

            # Capture the real event handler without starting an observer or waiting.
            with (
                patch("stxscript.watcher.Observer") as observer,
                patch("stxscript.watcher.time.sleep", side_effect=KeyboardInterrupt),
            ):
                DevelopmentServer(src, output_dir=output).start()
            handler = observer.return_value.schedule.call_args.args[0]

            def outputs():
                return {
                    p.relative_to(output).as_posix(): p.read_text() for p in output.rglob("*.clar")
                }

            expected = {
                "admin/settings.clar": "(define-constant VALUE u1)",
                "user/settings.clar": "(define-constant VALUE u2)",
                "index.clar": "(define-constant VALUE u3)",
            }
            self.assertEqual(outputs(), expected)

            admin.write_text("const VALUE: uint = 4u;")
            handler._build_file(admin)
            expected["admin/settings.clar"] = "(define-constant VALUE u4)"
            self.assertEqual(outputs(), expected)

    def test_simple_watcher_handles_absolute_events_for_a_relative_root(self):
        from stxscript.watcher import start_simple_watcher

        with tempfile.TemporaryDirectory() as directory:
            src = Path(directory) / "src"
            source = src / "nested" / "example.stx"
            source.parent.mkdir(parents=True)
            source.write_text("const VALUE: uint = 5u;")
            output = Path(directory) / "build"

            with (
                patch("stxscript.watcher.Observer") as observer,
                patch("stxscript.watcher.time.sleep", side_effect=KeyboardInterrupt),
            ):
                start_simple_watcher(Path(os.path.relpath(src)), output_dir=output)

            handler = observer.return_value.schedule.call_args.args[0]
            handler._build_file(source)
            self.assertEqual(
                (output / "nested" / "example.clar").read_text(), "(define-constant VALUE u5)"
            )


class TestContractRunnerSetupFailure(unittest.TestCase):
    def test_setup_failures_are_reported_and_suite_continues(self):
        from stxscript.testing import ContractTestCase, TestRunner

        for exc in (RuntimeError("setup failed"), AssertionError("setup failed")):
            with self.subTest(error=type(exc).__name__):
                events = []

                class FailingSetup(ContractTestCase):
                    def setUp(self):
                        events.append("setup")
                        if events == ["setup"]:
                            raise exc

                    def test_a_failure(self):
                        events.append("unexpected test body")

                    def test_b_success(self):
                        events.append("test body")

                    def tearDown(self):
                        events.append("teardown")
                        super().tearDown()

                result = TestRunner().run_suite(FailingSetup)
                self.assertEqual(
                    [test.name for test in result.tests], ["test_a_failure", "test_b_success"]
                )
                self.assertEqual([test.passed for test in result.tests], [False, True])
                self.assertIn("setup failed", result.tests[0].error)
                self.assertTrue(all(test.duration_ms >= 0 for test in result.tests))
                self.assertEqual(events, ["setup", "teardown", "setup", "test body", "teardown"])


class TestCheckCommand(unittest.TestCase):
    """Test the check command functionality."""

    def setUp(self):
        """Create temp directory for test files."""
        self.temp_dir = tempfile.mkdtemp()

    def tearDown(self):
        """Clean up temp directory."""
        shutil.rmtree(self.temp_dir)

    def test_check_valid_file(self):
        """Check command should validate correct code."""
        input_file = os.path.join(self.temp_dir, 'valid.stx')

        with open(input_file, 'w') as f:
            f.write('''
            function add(a: int, b: int): int {
                return a + b;
            }
            ''')

        from stxscript.transpiler import StxScriptTranspiler

        transpiler = StxScriptTranspiler()
        with open(input_file, 'r') as f:
            source = f.read()

        # Should not raise
        result = transpiler.transpile(source)
        self.assertIsNotNone(result)

    def test_check_invalid_file(self):
        """Check command should detect errors."""
        input_file = os.path.join(self.temp_dir, 'invalid.stx')

        with open(input_file, 'w') as f:
            f.write('''
            function add(a: int, b: int): int {
                return undefined_var;
            }
            ''')

        from stxscript.transpiler import StxScriptTranspiler, SemanticError

        transpiler = StxScriptTranspiler()
        with open(input_file, 'r') as f:
            source = f.read()

        with self.assertRaises(SemanticError) as context:
            transpiler.transpile(source)

        self.assertIn('undefined_var', str(context.exception))


class TestLintOutput(unittest.TestCase):
    def run_lint(self, sources, output_format="json"):
        from contextlib import redirect_stdout
        from stxscript.cli import handle_lint_command

        with tempfile.TemporaryDirectory() as directory:
            paths = []
            for index, source in enumerate(sources):
                path = Path(directory) / f"contract{index}.stx"
                path.write_text(source, encoding="utf-8")
                paths.append(str(path))
            args = create_main_parser().parse_args(["lint", *paths, "--format", output_format])
            output = StringIO()
            status = 0
            with redirect_stdout(output):
                try:
                    handle_lint_command(args)
                except SystemExit as exc:
                    status = exc.code
            return paths, status, output.getvalue()

    def test_json_error_output_identifies_both_files(self):
        import json

        paths, status, output = self.run_lint(["let x: int = ;", "let y: int = ;"])
        issues = json.loads(output)
        self.assertEqual(len(issues), 2)
        self.assertEqual([issue["file"] for issue in issues], paths)
        for issue in issues:
            self.assertEqual(issue["severity"], "error")
            self.assertTrue({"rule", "message", "severity", "line", "column"} <= issue.keys())
        self.assertEqual(status, 1)

    def test_json_warnings_and_clean_output_do_not_fail(self):
        import json

        paths, status, output = self.run_lint(["let x: int = 1; // " + "x" * 120])
        issues = json.loads(output)
        self.assertEqual(len(issues), 1)
        self.assertEqual(issues[0]["file"], paths[0])
        self.assertEqual(issues[0]["severity"], "warning")
        self.assertEqual(status, 0)

        _, status, output = self.run_lint(["let x: int = 1;"])
        self.assertEqual(json.loads(output), [])
        self.assertEqual(status, 0)

    def test_text_errors_still_fail(self):
        paths, status, output = self.run_lint(["let x: int = ;"], "text")
        self.assertIn(paths[0], output)
        self.assertEqual(status, 1)


class TestParserSubcommands(unittest.TestCase):
    """Test subparser configuration."""

    def test_build_parser_setup(self):
        """Build parser should have correct arguments."""
        import argparse
        parser = argparse.ArgumentParser()
        setup_build_parser(parser)

        # Parse with required args
        args = parser.parse_args(['input.stx'])
        self.assertEqual(args.input, 'input.stx')

    def test_fmt_parser_setup(self):
        """Format parser should have correct arguments."""
        import argparse
        parser = argparse.ArgumentParser()
        setup_fmt_parser(parser)

        args = parser.parse_args(['file1.stx', 'file2.stx', '--check'])
        self.assertEqual(args.files, ['file1.stx', 'file2.stx'])
        self.assertTrue(args.check)

    def test_lint_parser_setup(self):
        """Lint parser should have correct arguments."""
        import argparse
        parser = argparse.ArgumentParser()
        setup_lint_parser(parser)

        args = parser.parse_args(['src/', '--format', 'json', '--fix'])
        self.assertEqual(args.files, ['src/'])
        self.assertEqual(args.format, 'json')
        self.assertTrue(args.fix)

    def test_new_parser_setup(self):
        """New parser should have correct arguments."""
        import argparse
        parser = argparse.ArgumentParser()
        setup_new_parser(parser)

        args = parser.parse_args(['my-project'])
        self.assertEqual(args.name, 'my-project')


class TestLegacyMode(unittest.TestCase):
    """Test legacy command-line mode (stxscript input.stx output.clar)."""

    def test_legacy_args_detection(self):
        """Legacy args should be detected correctly."""
        # This tests the logic that determines legacy vs modern mode
        # Legacy mode: positional args that look like files

        # Check if a string looks like a file path
        def looks_like_file(arg):
            return arg.endswith('.stx') or arg.endswith('.clar')

        self.assertTrue(looks_like_file('input.stx'))
        self.assertTrue(looks_like_file('output.clar'))
        self.assertFalse(looks_like_file('build'))
        self.assertFalse(looks_like_file('--check'))


class TestTranspilerIntegration(unittest.TestCase):
    """Integration tests for transpiler through CLI-like usage."""

    def test_multiple_transpilations(self):
        """Multiple transpilations should work with cached parser."""
        from stxscript.transpiler import StxScriptTranspiler

        transpiler = StxScriptTranspiler()

        codes = [
            'let a: int = 1;',
            'let b: int = 2;',
            'function test(): int { return 3; }'
        ]

        for code in codes:
            result = transpiler.transpile(code)
            self.assertIsNotNone(result)

    def test_transpiler_reuse(self):
        """Transpiler instances should be reusable."""
        from stxscript.transpiler import StxScriptTranspiler

        transpiler = StxScriptTranspiler()

        # First transpilation
        result1 = transpiler.transpile('let x: int = 1;')
        self.assertIn('x', result1)

        # Second transpilation (same transpiler)
        result2 = transpiler.transpile('let y: int = 2;')
        self.assertIn('y', result2)



class TestBuildStdinAndCheck(unittest.TestCase):
    """Regression tests for build-from-stdin and --check suppression."""

    def run_build(self, argv, source):
        from stxscript.cli import main

        stdout, stderr = StringIO(), StringIO()
        with patch.object(sys, 'argv', argv), patch.object(
            sys, 'stdin', StringIO(source)
        ), patch.object(sys, 'stdout', stdout), patch.object(sys, 'stderr', stderr):
            main()
        return stdout.getvalue(), stderr.getvalue()

    def test_build_from_stdin_writes_exact_clarity_to_stdout(self):
        stdout, _ = self.run_build(
            ['stxscript', 'build', '-'], 'const A: uint = 1u;'
        )
        self.assertEqual(stdout.strip(), '(define-constant A u1)')

    def test_verbose_progress_goes_to_stderr_not_stdout(self):
        stdout, stderr = self.run_build(
            ['stxscript', '--verbose', 'build', '-'], 'const A: uint = 1u;'
        )
        self.assertEqual(stdout.strip(), '(define-constant A u1)')
        self.assertIn('Reading from stdin...', stderr)
        self.assertIn('Transpiling <stdin>...', stderr)
        self.assertNotIn('Reading from stdin...', stdout)

    def test_check_emits_no_clarity_and_preserves_existing_output(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            output = Path(tmpdir) / 'existing.clar'
            output.write_text('sentinel\n', encoding='utf-8')
            stdout, _ = self.run_build(
                ['stxscript', 'build', '-', str(output), '--check'],
                'const A: uint = 1u;',
            )
            self.assertEqual(stdout, '')
            self.assertEqual(output.read_text(encoding='utf-8'), 'sentinel\n')

    def test_invalid_stdin_exits_nonzero_with_stderr_diagnostic(self):
        from stxscript.cli import main

        stdout, stderr = StringIO(), StringIO()
        with patch.object(sys, 'argv', ['stxscript', 'build', '-']), patch.object(
            sys, 'stdin', StringIO('const A: uint = ;')
        ), patch.object(sys, 'stdout', stdout), patch.object(sys, 'stderr', stderr):
            with self.assertRaises(SystemExit) as raised:
                main()
        self.assertNotEqual(raised.exception.code, 0)
        self.assertEqual(stdout.getvalue(), '')
        self.assertTrue(stderr.getvalue().strip())



if __name__ == '__main__':
    unittest.main()
