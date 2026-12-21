# Contributing to StxScript

Thank you for your interest in contributing to StxScript. This document provides guidelines and information for contributors.

## Code of Conduct

This project follows the [Cryptuon Code of Conduct](https://github.com/cryptuon/.github/blob/main/CODE_OF_CONDUCT.md). By participating, you are expected to uphold this code.

## Pick an issue

- All open work is on the public roadmap board: https://github.com/orgs/cryptuon/projects/1
- Labels: [`good first issue`](https://github.com/cryptuon/stxscript/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22) marks small, self-contained items; [`help wanted`](https://github.com/cryptuon/stxscript/issues?q=is%3Aissue+is%3Aopen+label%3A%22help+wanted%22) marks work the maintainers would welcome; [`agent-ready`](https://github.com/cryptuon/stxscript/issues?q=is%3Aissue+is%3Aopen+label%3Aagent-ready) marks issues that name the files involved and have "Done when" criteria, suitable for a coding agent.
- Comment on an issue to claim it before you start, keep each PR to one issue, and link it with `Fixes #N`.
- [`AGENTS.md`](AGENTS.md) lists the exact commands CI runs and the source layout.
- The organisation-wide guide is at https://github.com/cryptuon/.github/blob/main/CONTRIBUTING.md.
- Questions are welcome in [Discussions](https://github.com/cryptuon/stxscript/discussions). Security findings go in public issues with the `security` label by default; see [SECURITY.md](SECURITY.md) for the private option.

## Getting Started

### Prerequisites

- Python 3.10+
- [uv](https://docs.astral.sh/uv/) (recommended) or pip
- Git

### Development Setup

```bash
git clone https://github.com/cryptuon/stxscript.git
cd stxscript
uv venv && uv pip install -e ".[dev]"
```

### Running Tests

```bash
# All tests
uv run python -m pytest tests/

# With coverage
uv run python -m pytest tests/ --cov=stxscript

# Specific test file
uv run python -m pytest tests/test_transpiler.py -v
```

### Code Quality

```bash
uv run black stxscript/       # Format
uv run flake8 stxscript/      # Lint
uv run mypy stxscript/        # Type check
```

## How to Contribute

### Reporting Bugs

Open an issue with:

- Clear description of the problem
- Steps to reproduce
- Expected vs actual behavior
- StxScript version (`stxscript --version`)
- Python version and OS

### Suggesting Features

Open an issue with:

- Description of the feature
- Use case and motivation
- Example of how it would work (StxScript input and expected Clarity output)

### Submitting Changes

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/my-feature`
3. Make your changes
4. Add or update tests
5. Ensure all tests pass: `uv run python -m pytest tests/`
6. Format the code you changed with `uv run black <file>` (the codebase is not fully black-formatted yet, so do not reformat unrelated files)
7. Commit with a clear message
8. Push and open a pull request

### Commit Messages

Use conventional commit format:

```
<type>: <description>

[optional body]
```

Types:
- `feat` - New feature
- `fix` - Bug fix
- `docs` - Documentation changes
- `test` - Adding or updating tests
- `refactor` - Code refactoring
- `style` - Code style/formatting
- `chore` - Maintenance tasks

Examples:
```
feat: add buffer size validation to type checker
fix: correct kebab-case conversion for multi-word identifiers
docs: update CLI reference with new pkg commands
test: add property-based tests for expression parsing
```

## Development Guide

### Project Structure

```
stxscript/
├── stxscript/               # Main package
│   ├── transpiler.py        # Transpilation orchestrator
│   ├── working_grammar.lark # Production grammar (Lark LALR)
│   ├── ast_nodes.py         # AST node definitions
│   ├── ast_builder.py       # Parse tree → AST transformer
│   ├── semantic_analyzer.py # Type checking and validation
│   ├── clarity_generator.py # AST → Clarity code generation
│   ├── error_handler.py     # Error reporting with suggestions
│   ├── cli.py               # CLI with subcommands
│   ├── formatter.py         # Code formatter
│   ├── linter.py            # Static analysis
│   ├── lsp_server.py        # Language Server Protocol
│   ├── testing.py           # Contract testing framework
│   └── package_manager.py   # Dependency management
├── tests/                   # Test suite
├── documentation/           # User-facing docs (mkdocs)
└── vscode-extension/        # VS Code extension
```

### Adding a Language Feature

1. **Grammar**: Add rules to `stxscript/working_grammar.lark`
2. **AST Nodes**: Define nodes in `stxscript/ast_nodes.py`
3. **AST Builder**: Add transformer methods in `stxscript/ast_builder.py`
4. **Semantic Analysis**: Add checks in `stxscript/semantic_analyzer.py`
5. **Code Generation**: Add generation in `stxscript/clarity_generator.py`
6. **Tests**: Add test cases in `tests/`

### Testing Guidelines

- Test both successful transpilation and error cases
- Assert the exact expected Clarity output, not just a substring, and prefer inputs whose output is valid Clarity
- Use descriptive test method names: `test_for_loop_range_extraction`
- Add property-based tests for parser robustness when appropriate

```python
import unittest
from stxscript import StxScriptTranspiler

class TestNewFeature(unittest.TestCase):
    def setUp(self):
        self.transpiler = StxScriptTranspiler()

    def test_feature_produces_correct_clarity(self):
        stx_code = 'let x: uint = 42u;'
        result = self.transpiler.transpile(stx_code)
        self.assertIn('(define-data-var x uint u42)', result)
```

### Code Style

- Follow PEP 8
- Use type hints for function signatures
- Use Black for formatting (line length 100)
- Keep functions focused and testable

## Pull Request Checklist

Before submitting:

- [ ] Tests pass: `uv run python -m pytest tests/`
- [ ] Changed code formatted with black (no unrelated reformatting)
- [ ] CI lint passes: `flake8 stxscript tests --select=E9,F63,F7,F82`
- [ ] New tests added for new functionality
- [ ] Documentation updated if applicable
- [ ] Commit messages follow conventional format

## Releasing

Maintainers only. Move the `[Unreleased]` entries in `CHANGELOG.md` under a new `## [X.Y.Z] - YYYY-MM-DD` heading, bump the version in `pyproject.toml` (and the README version badge), and merge that to `main`.
Then tag the merge commit `vX.Y.Z` and push the tag (`git tag vX.Y.Z && git push origin vX.Y.Z`).
The release workflow creates the GitHub Release with that `CHANGELOG.md` section as its notes, and fails if the section is missing.

## License

By contributing to StxScript, you agree that your contributions will be licensed under the [MIT License](LICENSE).
