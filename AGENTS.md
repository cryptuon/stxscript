# AGENTS.md

Notes for coding agents (and humans) working on StxScript, an experimental TypeScript-style language and transpiler that emits Clarity smart contracts for Stacks. Written in Python.

This file is for changing StxScript. If you are an agent *using* StxScript to write a contract, read the skills in [`skills/`](skills/) (`stxscript-write`, `stxscript-review`) and [Coding agents](documentation/docs/tooling/agent-harnesses.md) instead.

## Commands

These match `.github/workflows/ci.yml` (Python 3.10 to 3.13).

```sh
pip install -e ".[dev]"                     # or: uv venv && uv pip install -e ".[dev]"
flake8 stxscript tests --count --select=E9,F63,F7,F82 --show-source --statistics
python -m pytest tests/                     # all tests
python -m pytest tests/test_regressions.py  # one file
python -m build                             # sdist + wheel (CI installs the wheel and imports it)
stxscript build contract.stx contract.clar  # transpile one file
```

CI also fails if the test run leaves the git tree dirty, so tests must not write files into the repository.

`black` and the full `flake8` rule set are configured in `pyproject.toml` but are not enforced yet: most files would be reformatted. Do not reformat files you are not otherwise changing.

If you have Clarinet installed, check generated output with `clarinet check` in a Clarinet project. CI does not do this yet.

## Layout

- `stxscript/working_grammar.lark`: the Lark LALR grammar actually used by the transpiler, formatter, linter and doc generator.
- `stxscript/ast_builder.py`: Lark parse tree to AST (`ast_nodes.py` holds the dataclasses).
- `stxscript/semantic_analyzer.py`: type checking, scopes, built-in symbol table.
- `stxscript/clarity_generator.py`: AST to Clarity text. Most "wrong Clarity" bugs live here.
- `stxscript/transpiler.py`: public `StxScriptTranspiler` API; ties parser, analyzer and generator together.
- `stxscript/cli.py`: the `stxscript` command (build, fmt, lint, check, new, watch, doc, test, pkg).
- `stxscript/lsp_server.py`: the `stxscript-lsp` language server (pygls).
- `stxscript/formatter.py`, `linter.py`, `doc_generator.py`, `scaffolding.py`, `package_manager.py`, `testing.py`, `watcher.py`: tooling behind the CLI subcommands. `testing.py` is a Python-side simulator, not a Clarity VM.
- `stxscript/grammars/` and `stxscript/legacy/`: old grammars and the previous transpiler. Unused by the current pipeline.
- `tests/`: pytest suite. `tests/test_regressions.py` pins fixed bugs and the README example output.
- `vscode-extension/`: VS Code syntax highlighting, snippets and LSP client (TypeScript).
- `.claude-plugin/`, `skills/`, `commands/`: the Claude Code plugin and its marketplace entry, also read by Codex. The skills are for agents *using* StxScript. Keep each `SKILL.md` short, and keep its list of known-invalid constructs in step with the open issues and the "Limitations & coverage" section of `README.md`: when a fix lands, update both. `tests/test_plugin_files.py` checks the manifests and frontmatter; `claude plugin validate .` checks them fully. `llms.txt` is the index for agents; update its links when docs move.
- `documentation/`: the mkdocs-material site published at https://docs.cryptuon.com/stxscript/. `docs/` holds older Markdown docs.

## Conventions

- Clarity output is the product. When you change code generation, add a test that asserts the exact Clarity for a small input, not just a substring such as `"fold"`.
- Operand and naming rules: identifiers are converted with `to_kebab_case` (camelCase to kebab-case; ALL_CAPS constants are kept).
- If the README example output changes, update `README.md` and `tests/test_regressions.py` together.
- Do not add on-disk caches inside the package directory. The Lark parser is cached in memory only (a pickled cache was removed for security reasons).
- Keep GitHub Actions pinned by commit SHA, as in `ci.yml`.
- Tests must not need network access, Clarinet or a Stacks node.

## Do not touch

- Claims in `README.md` and `ROADMAP.md` about coverage or output validity. Do not mark a construct as supported unless a test shows the generated Clarity is valid.
- Release and publishing setup (there is no publish workflow yet; adding one needs the maintainer to configure PyPI trusted publishing).
- `uv.lock` beyond what your change needs.

## Picking work

- Look for issues labelled [`agent-ready`](https://github.com/cryptuon/stxscript/issues?q=is%3Aissue+is%3Aopen+label%3Aagent-ready): they name the files involved and list "Done when" criteria.
- All open work is on the roadmap board: https://github.com/orgs/cryptuon/projects/1
- Comment on the issue to claim it, keep the PR to one issue, and link it with `Fixes #N`.
- See `CONTRIBUTING.md` for the PR flow.
