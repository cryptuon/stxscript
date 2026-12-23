<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset=".github/assets/banner-dark.svg">
    <img src=".github/assets/banner-light.svg" alt="StxScript: a TypeScript-style transpiler that emits Clarity for Stacks" width="100%">
  </picture>
</p>

<p align="center">
  <a href="https://github.com/cryptuon/stxscript/actions/workflows/ci.yml"><img src="https://github.com/cryptuon/stxscript/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue.svg" alt="License: MIT"></a>
  <a href="#status"><img src="https://img.shields.io/badge/status-experimental-orange.svg" alt="Status: experimental"></a>
  <a href="#status"><img src="https://img.shields.io/badge/token-none-lightgrey.svg" alt="Token: none"></a>
  <a href="https://github.com/cryptuon/stxscript/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22"><img src="https://img.shields.io/github/issues/cryptuon/stxscript/good%20first%20issue?label=good%20first%20issues" alt="Good first issues"></a>
  <a href="https://github.com/cryptuon/stxscript/discussions"><img src="https://img.shields.io/github/discussions/cryptuon/stxscript?label=discussions" alt="Discussions"></a>
  <a href="https://www.python.org/downloads/"><img src="https://img.shields.io/badge/python-3.10%2B-3776AB.svg" alt="Python 3.10+"></a>
</p>

<p align="center">
  <a href="https://docs.cryptuon.com/stxscript/">Docs</a> ·
  <a href="https://stxscript.cryptuon.com/">Website</a> ·
  <a href="https://github.com/orgs/cryptuon/projects/1">Roadmap board</a> ·
  <a href="https://github.com/cryptuon/stxscript/discussions">Discussions</a> ·
  <a href="CONTRIBUTING.md">Contributing</a> ·
  <a href="https://github.com/cryptuon/talent">Talent hub</a>
</p>

# StxScript

Experimental TypeScript-style transpiler that emits Clarity smart contracts for Stacks, the Bitcoin L2.

You write contracts with familiar syntax (static types, `function`/`const`, decorators) and get readable Clarity out. It is aimed at TypeScript developers who want to write for Stacks, and at teams who want static type checks before `clarinet check`. The scarce resource on Stacks is people who can write Clarity, a deliberately Lisp-like, decidable language ([Clarity docs](https://docs.stacks.co/docs/clarity/)); StxScript is a compile-time front-end for authoring it, not a runtime you have to trust. Only Clarity goes on chain.

<p align="center"><img src=".github/assets/terminal.svg" alt="Terminal session: scaffolding a token contract with stxscript new, compiling it with stxscript build, and the Clarity it produces" width="860"></p>

## Status

StxScript is experimental (v0.3.0). It covers a subset of Clarity, and some constructs that parse still generate Clarity that will not deploy. **Always run `clarinet check` on the output.** It is not published to PyPI yet; install from GitHub.

| | |
|---|---|
| **Works** | Constants, data variables (`let` at top level, read with `var-get`), maps (`get`/`set`/`delete`), read-only/public/private functions, if/else with returns on both branches, Response/Optional helpers, traits, bitwise operators, top-level typed lambdas, sized strings (`string<N>`, `utf8<N>`), explicit Clarity version targeting (4, 5, 6; default 6), typed TypeScript call helpers (`--emit-ts`), the CLI, LSP and VS Code extension |
| **In progress** | `let`/`const` inside functions, `if` without `else`, `for`/`while`, `match`, generics, bounded `list` types, Stacks built-ins (see [Limitations & coverage](#limitations--coverage)) |
| **Planned** | PyPI release, Clarinet integration, source maps ([ROADMAP.md](ROADMAP.md)) |

**Token:** none. This project has no token, and none is planned. The token template is for your own contracts.

## How it works

`StxScriptTranspiler` in [`stxscript/transpiler.py`](stxscript/transpiler.py) runs a four-stage pipeline. The CLI, watcher, test runner and language server all go through it; the formatter, linter and doc generator parse with the same grammar.

```mermaid
flowchart LR
    SRC["contract.stx"] --> P["Lark LALR parser: working_grammar.lark"]
    P --> AST["AST builder: ast_builder.py + ast_nodes.py"]
    AST --> SEM["Semantic analyzer: semantic_analyzer.py"]
    SEM --> GEN["Clarity generator: clarity_generator.py"]
    GEN --> OUT["contract.clar"]
    OUT -.-> CHK["clarinet check (run by you, not in CI yet)"]
    SEM -. errors .-> ERR["error_handler.py"]

    subgraph entry ["Entry points"]
        CLI["stxscript CLI: cli.py"]
        LSP["stxscript-lsp: lsp_server.py"]
        VSC["VS Code extension: vscode-extension/"]
    end
    CLI --> P
    VSC --> LSP
    LSP --> SEM

    subgraph tooling ["Tooling"]
        FMT["formatter.py / linter.py / doc_generator.py"]
        TST["testing.py (Python-side simulator, not a Clarity VM)"]
    end
    FMT --> P
    CLI --> FMT
    CLI --> TST
```

Construct by construct:

| StxScript construct | Clarity it becomes | Status |
|---|---|---|
| `const X: uint = 1u;` | `define-constant` | ✅ works |
| `map m<K, V>;` and `m.get` / `m.set` / `m.delete` | `define-map`, `map-get?`, `map-set`, `map-delete` | ✅ works |
| `@public` / `@readonly` / plain `function` | `define-public` / `define-read-only` / `define-private` | ✅ works |
| `if` / `else` returning on both branches | `if` | ✅ works |
| `ok` / `err`, `??`, `!`, `try!` | Response/Optional helpers (`default-to`, `unwrap!`, `try!`) | ✅ works ([hard-coded unwrap errors: #20](https://github.com/cryptuon/stxscript/issues/20)) |
| `trait` | `define-trait` | ✅ works |
| `@implements` | `impl-trait` with a real trait reference | 🚧 in progress ([#21](https://github.com/cryptuon/stxscript/issues/21)) |
| `&`, `\|`, `^`, `~`, `<<`, `>>` | bitwise operators | ✅ works |
| top-level typed lambda | private function | ✅ works |
| top-level `let`, read and assigned | `define-data-var`, `var-get`, `var-set` | ✅ works |
| `this` | `tx-sender` | ✅ works |
| `let` / `const` inside a function | should be a `let` binding | 🚧 in progress |
| `if` without `else`, then more statements | only a single `return err(...);` can return early | 🚧 in progress |
| `for` / `while` | lowered to `fold` over an inline lambda (invalid) | 🚧 in progress |
| `match` | arms are dropped | 🚧 in progress |
| generic type parameters | lowered to `int` | 🚧 in progress ([#12](https://github.com/cryptuon/stxscript/issues/12)) |
| `string<N>`, `utf8<N>` | `(string-ascii N)`, `(string-utf8 N)`; bare `string` is rejected | ✅ works ([#16](https://github.com/cryptuon/stxscript/issues/16)) |
| `list<T>` | needs a max length | 🚧 in progress ([#17](https://github.com/cryptuon/stxscript/issues/17)) |
| `contract-caller`, `block-height`, `stx-transfer?` | other Stacks built-ins | 📋 planned |

## Example

**StxScript input:**
```typescript
const MAX_SUPPLY: uint = 1000000u;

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
}
```

**Clarity output** (actual output of `stxscript build` at v0.3.0):
```lisp
(define-constant MAX_SUPPLY u1000000)

(define-map balances principal uint)

(define-read-only (balance-of (account principal))
  (default-to u0 (map-get? balances account)))

(define-public (set-balance (account principal) (amount uint))
  (if (> amount MAX_SUPPLY)
    (err u1)
    (begin
    (map-set balances account amount)
    (ok true)
    )))
```

## Features

| Feature | Status | Link |
|---|---|---|
| Transpile `.stx` to Clarity (`stxscript build`) | ✅ works | [CLI reference](documentation/docs/reference/cli.md) |
| Static type checking, scopes, trait compliance | ✅ works | [`semantic_analyzer.py`](stxscript/semantic_analyzer.py) |
| Formatter (`fmt`, whitespace-only) and linter (`lint`) | ✅ works | [Formatter & linter](documentation/docs/tooling/formatter-linter.md) |
| Project templates (`new`: basic/token/nft/defi) | ✅ works | [Project setup](documentation/docs/guide/project-setup.md) |
| Watch mode, doc generator, package manager | ✅ works | [CLI reference](documentation/docs/reference/cli.md) |
| Contract tests (`test`, Python-side simulator, not a Clarity VM) | ✅ works | [Testing](documentation/docs/tooling/testing.md) |
| LSP: diagnostics, completion, hover, go-to-definition | ✅ works | [IDE setup](documentation/docs/tooling/ide-setup.md) |
| LSP document formatting | 🚧 in progress | [#27](https://github.com/cryptuon/stxscript/issues/27) |
| VS Code extension (from source) | ✅ works | [`vscode-extension/`](vscode-extension/) |
| VS Code extension on the marketplaces | 📋 planned | [#52](https://github.com/cryptuon/stxscript/issues/52) |
| Claude Code / Codex plugin and skills | ✅ works | [Coding agents](documentation/docs/tooling/agent-harnesses.md) |
| `clarinet check` on generated output in CI | 📋 planned | [ROADMAP.md](ROADMAP.md) |
| Explicit Clarity version targeting (`--clarity-version 4\|5\|6`, default 6; version-gated built-ins) | ✅ works | [#44](https://github.com/cryptuon/stxscript/issues/44) |
| Typed `@stacks/transactions` call helpers (`build --emit-ts`) | ✅ works | [Emit TypeScript helpers](documentation/docs/tooling/emit-ts.md) |
| SIP-010 token end to end | 📋 planned | [#30](https://github.com/cryptuon/stxscript/issues/30) |
| PyPI release | 📋 planned | [ROADMAP.md](ROADMAP.md) |

## Quick start

Prerequisites: Python 3.10 to 3.13 (CI tests all four) and `pip` or [uv](https://docs.astral.sh/uv/). [Clarinet](https://github.com/hirosystems/clarinet) is optional but recommended for checking output.

```bash
# Install from GitHub (not yet published to PyPI)
pip install git+https://github.com/cryptuon/stxscript.git

# Transpile a contract
stxscript build contract.stx contract.clar

# Create a new project
stxscript new my-token --template token
```

From a clone (what CI runs):

```bash
git clone https://github.com/cryptuon/stxscript.git
cd stxscript
uv venv && uv pip install -e ".[dev]"     # or: pip install -e ".[dev]"
uv run python -m pytest tests/
uv run flake8 stxscript tests --count --select=E9,F63,F7,F82 --show-source --statistics
```

## Project layout

```
stxscript/            the transpiler package
  working_grammar.lark  Lark LALR grammar used by the pipeline
  ast_builder.py        parse tree -> AST (ast_nodes.py holds the dataclasses)
  semantic_analyzer.py  type checking, scopes, built-in symbol table
  clarity_generator.py  AST -> Clarity text
  transpiler.py         public StxScriptTranspiler API
  cli.py, lsp_server.py the stxscript and stxscript-lsp commands
  grammars/, legacy/    old grammar and transpiler, unused by the pipeline
tests/                pytest suite (test_regressions.py pins fixed bugs and the README example)
vscode-extension/     VS Code syntax highlighting, snippets and LSP client
skills/, commands/, .claude-plugin/   Claude Code / Codex plugin for agents using StxScript
documentation/        mkdocs-material site published at docs.cryptuon.com/stxscript
docs/                 older Markdown docs and the completed development history
```

## Contributing

New contributors are welcome, and the issues are written to be picked up:

- Start with a [good first issue](https://github.com/cryptuon/stxscript/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22), or one labelled [`agent-ready`](https://github.com/cryptuon/stxscript/issues?q=is%3Aissue+is%3Aopen+label%3Aagent-ready) (each names the files involved and has "Done when" criteria).
- See all open work on the [roadmap board](https://github.com/orgs/cryptuon/projects/1), and ask questions in [Discussions](https://github.com/cryptuon/stxscript/discussions).
- Read [AGENTS.md](AGENTS.md) (commands, layout, conventions) and [CONTRIBUTING.md](CONTRIBUTING.md) (PR flow). Clarity output is the product: changes to code generation come with a test that asserts the exact Clarity.
- Looking for longer-term involvement? See the [Cryptuon talent hub](https://github.com/cryptuon/talent).

Cryptuon Research is community-driven, with no company behind it; any mainnet deployment or token happens only by community consensus (see the [charter](https://github.com/cryptuon/.github/blob/main/CHARTER.md)).

## Contributors

Thanks to everyone who has contributed. Pick an issue labelled [`good first issue`](https://github.com/cryptuon/stxscript/issues?q=is%3Aopen+label%3A%22good+first+issue%22)
or browse the [roadmap board](https://github.com/orgs/cryptuon/projects/1) to join them.

[![Contributors](https://contrib.rocks/image?repo=cryptuon/stxscript)](https://github.com/cryptuon/stxscript/graphs/contributors)

See the [org-wide contributors wall](https://github.com/cryptuon/.github/blob/main/CONTRIBUTORS.md).

---

## Reference

### Limitations & coverage

StxScript compiles a growing subset of Clarity. Being specific about what it does *not* do yet is part of keeping the generated output audit-ready:

- **Clarity feature coverage is partial.** Constants, maps (`get`/`set`/`delete`), read-only/public/private functions, if/else with returns on both branches, Response/Optional helpers, traits and bitwise operators generate the Clarity you would expect.
- **Guards.** Before more statements, `if (cond) { return err(x); }` lowers to `(asserts! (not cond) (err x))`. Other early returns and a final `if` require an explicit `else`.
- **Known invalid output (in progress).** These parse but currently produce Clarity that `clarinet check` rejects or that means something different:
  - `let`/`const` inside a function emit `define-data-var` / `define-constant` instead of a `let` binding;
  - `for`/`while` lower to `fold` over an inline `lambda`, which Clarity does not have;
  - `match` keeps only the subject and drops the arms;
  - generic type parameters are lowered to `int`;
  - `list<T>` emits `(list T)` without the maximum length Clarity requires.
- **Almost no Stacks built-ins yet.** Only `this` (compiled to `tx-sender`) is exposed; `contract-caller`, `block-height`/`stacks-block-height`, `stx-transfer?` and similar are not, so most real token contracts still need hand-written Clarity ([#8](https://github.com/cryptuon/stxscript/issues/8)). Output targets an explicit Clarity version (`--clarity-version`, 4, 5 or 6, default 6), and a small set of newer built-ins is exposed and gated by version (for example `restrictAssets`, `asContract`, `ed25519Verify`, `verifyMerkleProof`); using one above the target version is a compile error.
- **Output review is on you.** StxScript does not replace an audit. Treat the generated `.clar` as the source of truth, and run `clarinet check` and your tests on it.
- **Not a formal verifier.** StxScript performs static type checking and linting; it does not prove functional correctness.

For the current coverage matrix, milestones, and production-readiness plan, see **[ROADMAP.md](ROADMAP.md)**.

### Language features

Parsed by the grammar today. Items marked *(in progress)* parse but do not yet generate valid Clarity; see [Limitations & coverage](#limitations--coverage).

- **Variables and constants** with `let` and `const` (top-level `let` becomes a data variable read with `var-get`; `let`/`const` inside a function: *in progress*)
- **Functions** with `@public`, `@readonly` decorators
- **Type system** - int, uint, bool, sized strings (`string<N>` for ASCII, `utf8<N>` for UTF-8), principal, buffer, Optional, Response, List *(no max length yet: in progress)*, Map, tuples
- **Type aliases** - `type Amount = uint;` (generics parse but are lowered to `int`: *in progress*)
- **Control flow** - if/else; match, for and while *(in progress)*
- **Lambda expressions** - a top-level typed lambda `const dbl = (x: uint): uint => x * 2u;` compiles to a private function; lambdas without a return type, or inside functions, are not supported yet
- **Traits and interfaces** - trait definitions and `@implements` contracts
- **Maps** - declaration and get/set/delete operations
- **Error handling** - Response types, unwrap (`!`), default (`??`), `try!`
- **Imports** - module system with contract calls
- **Bitwise operations** - `&`, `|`, `^`, `~`, `<<`, `>>`

### StxScript vs. writing raw Clarity

StxScript is not a replacement for understanding Clarity: it is a faster way to author it. An honest comparison:

| Concern | Writing raw Clarity | StxScript |
|---------|---------------------|-----------|
| Syntax familiarity | Lisp/S-expressions; new for most devs | TypeScript-style `function`, `const`, `match`, decorators |
| Type errors | Surfaced at `clarinet check` / deploy time | Caught earlier by static analysis before code generation |
| Onboarding a TS team | Learn a new paradigm first | Productive on familiar syntax; learn Clarity semantics gradually |
| Audit surface | You audit what you wrote | You audit the generated Clarity; output stays readable and reviewable |
| Feature coverage | 100% of Clarity, always | Growing subset of Clarity (see limitations) |
| Runtime trust | None added | None added: StxScript is compile-time only; nothing ships to chain but Clarity |
| Toolchain | Clarinet, Clarity LSP | StxScript CLI + LSP + VS Code extension, emits Clarity for Clarinet |

The tradeoff is deliberate: you trade full, immediate access to every Clarity primitive for ergonomics, static typing, and a shorter path from a TypeScript background to a deployable contract. When StxScript doesn't yet cover a construct, you drop down to hand-written Clarity; the output is designed to be edited.

### CLI commands

| Command | Description |
|---------|-------------|
| `stxscript build <input> [output]` | Transpile StxScript to Clarity (`--clarity-version`, `--emit-ts <path>`) |
| `stxscript fmt <files>` | Format code |
| `stxscript lint <files>` | Static analysis |
| `stxscript check <files>` | Syntax validation |
| `stxscript new <name>` | Create new project (basic/token/nft/defi templates) |
| `stxscript watch <path>` | Watch mode with auto-rebuild |
| `stxscript doc <input>` | Generate documentation |
| `stxscript test [path]` | Run contract tests |
| `stxscript pkg <command>` | Package management (init/add/remove/install/list) |

### Python API

```python
from stxscript import StxScriptTranspiler

transpiler = StxScriptTranspiler()

# Basic transpilation
clarity = transpiler.transpile('let balance: uint = 1000u;')
print(clarity)  # (define-data-var balance uint u1000)

# With error handling
code = 'let balance: uint = 1000u;'
result = transpiler.transpile_with_error_handling(code)
if result['success']:
    print(result['clarity'])
else:
    print(result['error'])
```

### IDE support

- **VS Code Extension** - syntax highlighting, snippets, integrated LSP
- **LSP Server** - diagnostics, autocomplete, hover info, go-to-definition
- **Vim/Neovim, Sublime, Emacs** - LSP client configuration available

Run the language server:
```bash
stxscript-lsp
```

### Coding agents

The repository is also a Claude Code and Codex plugin. Its skills teach an agent the syntax, the constructs that still compile to invalid Clarity, and how to review the output:

```bash
claude plugin marketplace add cryptuon/stxscript && claude plugin install stxscript@stxscript
codex plugin marketplace add cryptuon/stxscript && codex plugin add stxscript@stxscript
```

Setup for Cursor, Gemini CLI and VS Code is in [Coding Agents](documentation/docs/tooling/agent-harnesses.md); [`llms.txt`](llms.txt) is the index for agents.

### Development

```bash
# Run all tests
uv run python -m pytest tests/

# Run with coverage
uv run python -m pytest tests/ --cov=stxscript

# Run specific test file
uv run python -m pytest tests/test_transpiler.py -v

# Build sdist + wheel (CI installs the wheel and imports it)
python -m build
```

`black`, the full `flake8` rule set and `mypy` are configured but not enforced yet (`uv run black stxscript/`, `uv run flake8 stxscript/`, `uv run mypy stxscript/`). Do not reformat files you are not otherwise changing.

### Documentation

Full documentation is in the `documentation/` directory, built with mkdocs-material and published at [docs.cryptuon.com/stxscript](https://docs.cryptuon.com/stxscript/):

```bash
cd documentation
uv run mkdocs build    # Build static site
uv run mkdocs serve    # Local dev server at http://127.0.0.1:8000
```

- [Getting Started](documentation/docs/guide/getting-started.md) - Installation and first contract
- [Language Overview](documentation/docs/language/overview.md) - Language reference
- [CLI Reference](documentation/docs/reference/cli.md) - All CLI commands
- [Examples](documentation/docs/examples.md) - Contract examples
- [Testing](documentation/docs/tooling/testing.md) - Contract testing framework
- [API Reference](documentation/docs/reference/api.md) - Python API
- [IDE Setup](documentation/docs/tooling/ide-setup.md) - VS Code extension and LSP
- [Coding Agents](documentation/docs/tooling/agent-harnesses.md) - Claude Code / Codex plugin and agent rules
- [Contributing](documentation/docs/contributing.md) - Contributor guide in the docs site

### Links

- [GitHub Repository](https://github.com/cryptuon/stxscript)
- [Issue Tracker](https://github.com/cryptuon/stxscript/issues)
- [Stacks Blockchain](https://www.stacks.co/)
- [Clarity Language](https://docs.stacks.co/docs/clarity/)

## License

MIT License. See [LICENSE](LICENSE) for details.

---

## Part of Cryptuon Research

`stxscript` is one of [20 open-source blockchain-infrastructure projects](https://www.cryptuon.com/projects) from **[Cryptuon Research](https://www.cryptuon.com)**: blockchain theory, shipped as protocols.

**Related projects:** [SolScript](https://solscript.cryptuon.com/) · [Zig-EVM](https://zig-evm.cryptuon.com/) · [commit-reveal](https://commit-reveal.cryptuon.com/)

Docs: [docs.cryptuon.com/stxscript](https://docs.cryptuon.com/stxscript/) · Contact: [contact@cryptuon.com](mailto:contact@cryptuon.com)
