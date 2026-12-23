#!/usr/bin/env python3
"""
StxScript CLI - Command-line interface for transpiling StxScript to Clarity.
"""

import argparse
import difflib
import sys
import os
import time
import json
from pathlib import Path
from typing import List, Optional, Dict
from .clarity_version import CLARITY_VERSIONS, DEFAULT_CLARITY_VERSION
from .transpiler import StxScriptTranspiler
from .ts_generator import generate_ts
from .formatter import StxScriptFormatter, FormatterConfig, format_file
from .linter import StxScriptLinter, LintConfig, lint_file
from .error_handler import create_helpful_error_message


def create_main_parser():
    """Create the main argument parser with subcommands."""
    parser = argparse.ArgumentParser(
        description="StxScript - Modern TypeScript-inspired language for Stacks blockchain",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  stxscript build contract.stx              # Transpile to Clarity
  stxscript fmt src/                        # Format all files in directory
  stxscript lint contract.stx               # Check code quality
  stxscript new my-contract                 # Create new project
  stxscript watch src/                      # Watch for changes

For more information, visit: https://github.com/cryptuon/stxscript
        """.strip()
    )

    parser.add_argument(
        '--version',
        action='version',
        version='StxScript 0.3.0 (Phase 10: Ecosystem & Tooling)'
    )

    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='Verbose output'
    )

    # Create subparsers for different commands
    subparsers = parser.add_subparsers(
        dest='command',
        help='Available commands',
        metavar='COMMAND'
    )

    # Build command (default/legacy behavior)
    build_parser = subparsers.add_parser(
        'build',
        help='Transpile StxScript to Clarity',
        description='Transpile StxScript source code to Clarity smart contracts'
    )
    setup_build_parser(build_parser)

    # Format command
    fmt_parser = subparsers.add_parser(
        'fmt',
        help='Format StxScript code',
        description='Format StxScript code according to style guidelines'
    )
    setup_fmt_parser(fmt_parser)

    # Lint command
    lint_parser = subparsers.add_parser(
        'lint',
        help='Analyze code quality',
        description='Run static analysis and check code quality'
    )
    setup_lint_parser(lint_parser)

    # New project command
    new_parser = subparsers.add_parser(
        'new',
        help='Create new StxScript project',
        description='Create a new StxScript project with scaffolding'
    )
    setup_new_parser(new_parser)

    # Watch command
    watch_parser = subparsers.add_parser(
        'watch',
        help='Watch for file changes',
        description='Watch for file changes and auto-rebuild'
    )
    setup_watch_parser(watch_parser)

    # Check command
    check_parser = subparsers.add_parser(
        'check',
        help='Check syntax and types',
        description='Check syntax and type validity without generating output'
    )
    setup_check_parser(check_parser)

    # Doc command
    doc_parser = subparsers.add_parser(
        'doc',
        help='Generate documentation',
        description='Generate documentation from StxScript code'
    )
    setup_doc_parser(doc_parser)

    # Test command
    test_parser = subparsers.add_parser(
        'test',
        help='Run contract tests',
        description='Run StxScript contract tests'
    )
    setup_test_parser(test_parser)

    # Package manager command
    pkg_parser = subparsers.add_parser(
        'pkg',
        help='Package management',
        description='Manage StxScript packages and dependencies'
    )
    setup_pkg_parser(pkg_parser)

    return parser


def add_clarity_version(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--clarity-version",
        type=int,
        choices=CLARITY_VERSIONS,
        default=DEFAULT_CLARITY_VERSION,
        help="Target Clarity version (default: %(default)s)",
    )


def setup_build_parser(parser: argparse.ArgumentParser):
    """Setup the build command parser."""
    add_clarity_version(parser)
    parser.add_argument(
        'input',
        help='Input StxScript file or directory'
    )

    parser.add_argument(
        'output',
        nargs='?',
        help='Output Clarity file or directory (defaults to stdout for single files)'
    )

    parser.add_argument(
        '--check',
        action='store_true',
        help='Check syntax only, don\'t generate output'
    )

    parser.add_argument(
        "--emit-ts", type=Path, metavar="PATH", help="Write typed @stacks/transactions helpers"
    )

    parser.add_argument(
        '--optimize',
        action='store_true',
        help='Enable code optimizations'
    )


def setup_fmt_parser(parser: argparse.ArgumentParser):
    """Setup the format command parser."""
    parser.add_argument(
        'files',
        nargs='+',
        help='Files or directories to format'
    )

    parser.add_argument(
        '--check',
        action='store_true',
        help='Check if files are formatted (exit 1 if not)'
    )

    parser.add_argument(
        '--diff',
        action='store_true',
        help='Show diff of formatting changes'
    )

    parser.add_argument(
        '--config',
        help='Path to formatter config file'
    )


def setup_lint_parser(parser: argparse.ArgumentParser):
    """Setup the lint command parser."""
    parser.add_argument(
        'files',
        nargs='+',
        help='Files or directories to lint'
    )

    parser.add_argument(
        '--fix',
        action='store_true',
        help='Automatically fix issues where possible'
    )

    parser.add_argument(
        '--config',
        help='Path to linter config file'
    )

    parser.add_argument(
        '--format',
        choices=['text', 'json'],
        default='text',
        help='Output format'
    )


def setup_new_parser(parser: argparse.ArgumentParser):
    """Setup the new project command parser."""
    add_clarity_version(parser)
    parser.add_argument(
        'name',
        help='Project name'
    )

    parser.add_argument(
        '--template',
        choices=['basic', 'nft', 'token', 'defi'],
        default='basic',
        help='Project template to use'
    )

    parser.add_argument(
        '--path',
        help='Directory to create project in (defaults to current directory)'
    )


def setup_watch_parser(parser: argparse.ArgumentParser):
    """Setup the watch command parser."""
    parser.add_argument(
        'path',
        nargs='?',
        default='.',
        help='Directory to watch (defaults to current directory)'
    )

    parser.add_argument(
        '--output',
        help='Output directory for transpiled files'
    )

    parser.add_argument(
        '--ignore',
        action='append',
        help='Patterns to ignore (can be used multiple times)'
    )


def setup_check_parser(parser: argparse.ArgumentParser):
    """Setup the check command parser."""
    add_clarity_version(parser)
    parser.add_argument(
        'files',
        nargs='+',
        help='Files or directories to check'
    )


def setup_doc_parser(parser: argparse.ArgumentParser):
    """Setup the documentation command parser."""
    parser.add_argument(
        'input',
        help='Input StxScript file or directory'
    )

    parser.add_argument(
        '--output',
        default='docs/',
        help='Output directory for documentation'
    )

    parser.add_argument(
        '--format',
        choices=['html', 'markdown'],
        default='html',
        help='Documentation format'
    )


def setup_test_parser(parser: argparse.ArgumentParser):
    """Setup the test command parser."""
    parser.add_argument(
        'path',
        nargs='?',
        default='tests',
        help='Test directory or file (defaults to tests/)'
    )

    parser.add_argument(
        '--pattern',
        default='test_*.py',
        help='Test file pattern (default: test_*.py)'
    )

    parser.add_argument(
        '--coverage',
        action='store_true',
        help='Enable coverage tracking'
    )

    parser.add_argument(
        '--json',
        action='store_true',
        help='Output results as JSON'
    )


def setup_pkg_parser(parser: argparse.ArgumentParser):
    """Setup the package manager command parser."""
    pkg_subparsers = parser.add_subparsers(
        dest='pkg_command',
        help='Package manager commands',
        metavar='PKG_COMMAND'
    )

    # pkg init
    init_parser = pkg_subparsers.add_parser(
        'init',
        help='Initialize a new package'
    )
    init_parser.add_argument(
        '--name',
        help='Package name (defaults to directory name)'
    )

    # pkg add
    add_parser = pkg_subparsers.add_parser(
        'add',
        help='Add a dependency'
    )
    add_parser.add_argument(
        'package',
        help='Package name to add'
    )
    add_parser.add_argument(
        '--version',
        help='Version requirement (e.g., ^1.0.0)'
    )
    add_parser.add_argument(
        '--dev',
        action='store_true',
        help='Add as development dependency'
    )

    # pkg remove
    remove_parser = pkg_subparsers.add_parser(
        'remove',
        help='Remove a dependency'
    )
    remove_parser.add_argument(
        'package',
        help='Package name to remove'
    )
    remove_parser.add_argument(
        '--dev',
        action='store_true',
        help='Remove from development dependencies'
    )

    # pkg install
    pkg_subparsers.add_parser(
        'install',
        help='Install all dependencies'
    )

    # pkg list
    pkg_subparsers.add_parser(
        'list',
        help='List installed packages'
    )


def main():
    """Enhanced main CLI entry point with subcommands."""
    parser = create_main_parser()

    # Handle legacy usage (no subcommand)
    if len(sys.argv) == 1:
        parser.print_help()
        return

    # Check if first argument looks like a file (legacy mode)
    if len(sys.argv) > 1 and not sys.argv[1].startswith('-') and sys.argv[1] not in [
        'build', 'fmt', 'lint', 'new', 'watch', 'check', 'doc', 'test', 'pkg'
    ]:
        # Legacy mode - treat as build command
        sys.argv.insert(1, 'build')

    args = parser.parse_args()

    # Route to appropriate command handler
    try:
        if args.command == 'build' or args.command is None:
            handle_build_command(args)
        elif args.command == 'fmt':
            handle_fmt_command(args)
        elif args.command == 'lint':
            handle_lint_command(args)
        elif args.command == 'new':
            handle_new_command(args)
        elif args.command == 'watch':
            handle_watch_command(args)
        elif args.command == 'check':
            handle_check_command(args)
        elif args.command == 'doc':
            handle_doc_command(args)
        elif args.command == 'test':
            handle_test_command(args)
        elif args.command == 'pkg':
            handle_pkg_command(args)
        else:
            parser.print_help()

    except KeyboardInterrupt:
        print("\nAborted by user", file=sys.stderr)
        sys.exit(130)
    except Exception as e:
        if args.verbose:
            raise
        else:
            print(f"Error: {e}", file=sys.stderr)
            sys.exit(1)


def handle_build_command(args):
    """Handle the build command."""
    # Handle input
    try:
        if args.input == '-':
            # Read from stdin
            if args.verbose:
                print("Reading from stdin...", file=sys.stderr)
            stx_code = sys.stdin.read()
            input_name = "<stdin>"
        else:
            # Read from file
            input_path = Path(args.input)
            if not input_path.exists():
                print(f"Error: File '{args.input}' not found", file=sys.stderr)
                sys.exit(1)

            if args.verbose:
                print(f"Reading from {args.input}...", file=sys.stderr)

            with open(input_path, 'r', encoding='utf-8') as f:
                stx_code = f.read()
            input_name = str(input_path)

    except IOError as e:
        print(f"Error reading input: {e}", file=sys.stderr)
        sys.exit(1)

    # Transpile
    try:
        transpiler = StxScriptTranspiler(clarity_version=args.clarity_version)

        if args.verbose:
            print(f"Transpiling {input_name}...", file=sys.stderr)

        result = transpiler.transpile_with_error_handling(stx_code)

        if not result.get("success", True):
            print(result["error"], file=sys.stderr)
            sys.exit(1)

        clarity_code = result if isinstance(result, str) else result.get("clarity", "")

        if args.check:
            if args.verbose:
                print("Syntax check passed!", file=sys.stderr)
            return

    except Exception as e:
        error_message = create_helpful_error_message(e, stx_code)
        print(error_message, file=sys.stderr)
        sys.exit(1)

    # Handle output
    try:
        if args.emit_ts:
            for path in (args.input, args.output):
                if path and path != "-" and args.emit_ts.resolve() == Path(path).resolve():
                    raise ValueError("--emit-ts requires a separate output path")
            ts_code = generate_ts(transpiler.parse_only(stx_code))
            args.emit_ts.parent.mkdir(parents=True, exist_ok=True)
            args.emit_ts.write_text(ts_code, encoding="utf-8")

        if args.output:
            # Write to file
            output_path = Path(args.output)
            output_path.parent.mkdir(parents=True, exist_ok=True)

            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(clarity_code)

            if args.verbose:
                print(f"Generated {args.output}", file=sys.stderr)
        else:
            # Write to stdout
            print(clarity_code, end='')

    except ValueError as e:
        print(f"Error generating TypeScript: {e}", file=sys.stderr)
        sys.exit(1)
    except IOError as e:
        print(f"Error writing output: {e}", file=sys.stderr)
        sys.exit(1)


def handle_fmt_command(args):
    """Handle the format command."""
    try:
        config = FormatterConfig()
        if args.config:
            config = FormatterConfig.from_file(args.config)

        files_to_format = []
        for file_pattern in args.files:
            path = Path(file_pattern)
            if path.is_file() and path.suffix == '.stx':
                files_to_format.append(path)
            elif path.is_dir():
                files_to_format.extend(path.rglob('*.stx'))

        if not files_to_format:
            print("No .stx files found to format", file=sys.stderr)
            return

        formatter = StxScriptFormatter(config)
        changes_made = False
        failed = False

        for file_path in files_to_format:
            try:
                original_content = file_path.read_text(encoding='utf-8')
                formatted_content = formatter.format(original_content)

                if original_content != formatted_content:
                    changes_made = True

                    if args.check:
                        print(f"❌ {file_path} needs formatting")
                    elif args.diff:
                        sys.stdout.writelines(difflib.unified_diff(
                            original_content.splitlines(keepends=True),
                            formatted_content.splitlines(keepends=True),
                            fromfile=str(file_path),
                            tofile=f"{file_path} (formatted)",
                        ))
                    else:
                        # Write formatted content
                        file_path.write_text(formatted_content, encoding='utf-8')
                        if args.verbose:
                            print(f"✅ Formatted {file_path}")
                else:
                    if args.verbose:
                        print(f"✓ {file_path} already formatted")

            except Exception as e:
                failed = True
                print(f"Error formatting {file_path}: {e}", file=sys.stderr)

        if failed or (args.check and changes_made):
            sys.exit(1)

    except Exception as e:
        print(f"Error in format command: {e}", file=sys.stderr)
        sys.exit(1)


def handle_lint_command(args):
    """Handle the lint command."""
    try:
        config = LintConfig()
        if args.config:
            # TODO: Load config from file
            pass

        files_to_lint = []
        for file_pattern in args.files:
            path = Path(file_pattern)
            if path.is_file() and path.suffix == '.stx':
                files_to_lint.append(path)
            elif path.is_dir():
                files_to_lint.extend(path.rglob('*.stx'))

        if not files_to_lint:
            print("No .stx files found to lint", file=sys.stderr)
            return

        all_issues = []

        for file_path in files_to_lint:
            try:
                issues = lint_file(str(file_path), config)
                all_issues.extend((str(file_path), issue) for issue in issues)

                if args.format == 'text':
                    if issues:
                        print(f"\n📂 {file_path}:")
                        for issue in issues:
                            print(f"  {issue}")
                    elif args.verbose:
                        print(f"✅ {file_path}: No issues found")

            except Exception as e:
                print(f"Error linting {file_path}: {e}", file=sys.stderr)

        # Summary
        error_count = sum(1 for _, issue in all_issues if issue.severity.value == 'error')
        if args.format == 'text':
            warning_count = sum(1 for _, issue in all_issues if issue.severity.value == 'warning')

            print(f"\n📊 Found {len(all_issues)} issues: {error_count} errors, {warning_count} warnings")

        elif args.format == 'json':
            print(json.dumps([{
                'file': file_path,
                'rule': issue.rule,
                'message': issue.message,
                'severity': issue.severity.value,
                'line': issue.line,
                'column': issue.column
            } for file_path, issue in all_issues], indent=2))

        if error_count > 0:
            sys.exit(1)

    except Exception as e:
        print(f"Error in lint command: {e}", file=sys.stderr)
        sys.exit(1)


def handle_new_command(args):
    """Handle the new project command."""
    from .scaffolding import TEMPLATES, create_project
    try:
        project_path = Path(args.path) / args.name if args.path else Path(args.name)

        if project_path.exists():
            print(f"Error: Directory '{project_path}' already exists", file=sys.stderr)
            sys.exit(1)

        version = getattr(args, "clarity_version", DEFAULT_CLARITY_VERSION)
        create_project(project_path, args.template, args.verbose, clarity_version=version)
        main_file = TEMPLATES[args.template].main_file
        print(f"✅ Created new StxScript project: {project_path}")
        print(f"\nGet started:")
        print(f"  cd {args.name}")
        output = Path(main_file).with_suffix(".clar")
        print(f"  stxscript build src/{main_file} contracts/{output} --clarity-version {version}")

    except Exception as e:
        print(f"Error creating project: {e}", file=sys.stderr)
        sys.exit(1)


def handle_watch_command(args):
    """Handle the watch command."""
    try:
        from .watcher import start_watcher
        watch_path = Path(args.path)

        if not watch_path.exists():
            print(f"Error: Path '{watch_path}' does not exist", file=sys.stderr)
            sys.exit(1)

        print(f"👁️  Watching {watch_path} for changes...")
        print("Press Ctrl+C to stop")

        start_watcher(
            watch_path=watch_path,
            output_dir=Path(args.output) if args.output else None,
            ignore_patterns=args.ignore or [],
            verbose=args.verbose
        )

    except Exception as e:
        print(f"Error in watch mode: {e}", file=sys.stderr)
        sys.exit(1)


def handle_check_command(args):
    """Handle the check command."""
    try:
        files_to_check = []
        for file_pattern in args.files:
            path = Path(file_pattern)
            if path.is_file() and path.suffix == '.stx':
                files_to_check.append(path)
            elif path.is_dir():
                files_to_check.extend(path.rglob('*.stx'))

        if not files_to_check:
            print("No .stx files found to check", file=sys.stderr)
            return

        transpiler = StxScriptTranspiler(clarity_version=args.clarity_version)
        all_passed = True

        for file_path in files_to_check:
            try:
                source_code = file_path.read_text(encoding='utf-8')
                result = transpiler.transpile_with_error_handling(source_code)

                if result.get("success", True):
                    if args.verbose:
                        print(f"✅ {file_path}: Check passed")
                else:
                    print(f"❌ {file_path}:")
                    print(result["error"])
                    all_passed = False

            except Exception as e:
                error_message = create_helpful_error_message(e, file_path.read_text())
                print(f"❌ {file_path}:")
                print(error_message)
                all_passed = False

        if not all_passed:
            sys.exit(1)
        else:
            print(f"✅ All {len(files_to_check)} files passed checks")

    except Exception as e:
        print(f"Error in check command: {e}", file=sys.stderr)
        sys.exit(1)


def handle_doc_command(args):
    """Handle the documentation command."""
    try:
        from .doc_generator import generate_documentation

        input_path = Path(args.input)
        output_path = Path(args.output)

        if not input_path.exists():
            print(f"Error: Input path '{input_path}' does not exist", file=sys.stderr)
            sys.exit(1)

        output_path.mkdir(parents=True, exist_ok=True)

        generate_documentation(
            input_path=input_path,
            output_path=output_path,
            format=args.format,
            verbose=args.verbose
        )

        print(f"📚 Generated documentation in {output_path}")

    except Exception as e:
        print(f"Error generating documentation: {e}", file=sys.stderr)
        sys.exit(1)


def handle_test_command(args):
    """Handle the test command."""
    try:
        from .testing import run_tests

        test_path = Path(args.path)

        if not test_path.exists():
            print(f"Error: Test path '{test_path}' does not exist", file=sys.stderr)
            sys.exit(1)

        if args.verbose:
            print(f"Running tests from {test_path}...", file=sys.stderr if args.json else sys.stdout)

        # Run the tests
        success = run_tests(str(test_path), args.pattern, json_output=args.json)

        if not success:
            sys.exit(1)

    except Exception as e:
        print(f"Error running tests: {e}", file=sys.stderr)
        sys.exit(1)


def handle_pkg_command(args):
    """Handle the package manager command."""
    try:
        from .package_manager import (
            PackageManager,
            init_project,
            install_packages,
            add_package,
            remove_package
        )

        pm = PackageManager(".")

        if args.pkg_command == 'init':
            pm.init(name=args.name)

        elif args.pkg_command == 'add':
            pm.load()
            pm.add(args.package, args.version, args.dev)

        elif args.pkg_command == 'remove':
            pm.load()
            pm.remove(args.package, args.dev)

        elif args.pkg_command == 'install':
            pm.install()

        elif args.pkg_command == 'list':
            pm.load()
            packages = pm.list()
            if packages:
                print("\n📦 Installed packages:")
                for name, version, status in packages:
                    status_icon = "✓" if status == "installed" else "✗"
                    print(f"  {status_icon} {name} {version} ({status})")
            else:
                print("No packages installed")

        else:
            print("Usage: stxscript pkg <init|add|remove|install|list>")
            print("\nCommands:")
            print("  init              Initialize a new package")
            print("  add <package>     Add a dependency")
            print("  remove <package>  Remove a dependency")
            print("  install           Install all dependencies")
            print("  list              List installed packages")

    except Exception as e:
        print(f"Error in package manager: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()
