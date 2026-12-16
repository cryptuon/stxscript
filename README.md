# StxScript

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![Version](https://img.shields.io/badge/version-0.3.0-green.svg)](https://github.com/cryptuon/stxscript)
[![CI](https://github.com/cryptuon/stxscript/actions/workflows/ci.yml/badge.svg)](https://github.com/cryptuon/stxscript/actions/workflows/ci.yml)

**[🌐 Site](https://stxscript.cryptuon.com/) · [📚 Docs](https://docs.cryptuon.com/stxscript/) · [🔬 Cryptuon Research](https://github.com/cryptuon)**

Experimental TypeScript-style transpiler that emits Clarity smart contracts for Stacks, the Bitcoin L2.

Write contracts with familiar syntax (static types, decorators) and get readable Clarity output. StxScript is experimental: it covers a subset of Clarity, and some supported-looking constructs still generate Clarity that will not deploy. Always run `clarinet check` on the output. See [Limitations & coverage](#limitations--coverage).

**Token:** none. This project has no token, and none is planned. The token template is for your own contracts.

## Why this matters in 2026

Bitcoin is becoming a settlement layer for real applications, and Stacks is the L2 that gives Bitcoin an expressive, decidable smart-contract language: Clarity. As Bitcoin DeFi, RWA settlement, and Bitcoin-secured L2s grow, the bottleneck is people who can write Clarity. Clarity is deliberately Lisp-like and interpreted-on-chain for safety and decidability — powerful, but unfamiliar to the millions of developers who already write TypeScript.

StxScript is a **chain-abstraction / developer-tooling** layer for that gap. It gives the large TypeScript developer base an ergonomic, typed path to Clarity: familiar `function`/`const`/`match` syntax and static types up front, with predictable, reviewable Clarity as the compiled output. The Clarity you ship is what auditors read — StxScript is a front-end for authoring, not a runtime you have to trust in production.

- **For Bitcoin DeFi / RWA teams** — move faster on Stacks without hiring exclusively for Clarity experience.
- **For TypeScript developers** — a low-friction on-ramp to Bitcoin-secured smart contracts.
- **Honest framing** — StxScript covers a growing subset of Clarity, not 100%. See [Limitations & coverage](#limitations--coverage) and [ROADMAP.md](ROADMAP.md).

## Quick Start

```bash
# Install from GitHub (not yet published to PyPI)
pip install git+https://github.com/cryptuon/stxscript.git

# Transpile a contract
stxscript build contract.stx contract.clar

# Create a new project
stxscript new my-token --template token
```

## Overview

StxScript provides a multi-stage transpilation pipeline:

1. **Parsing** - Lark-based LALR grammar
2. **AST Generation** - Typed abstract syntax tree
3. **Semantic Analysis** - Type checking, scope validation, trait compliance
4. **Code Generation** - Clarity output

### Language Example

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

## Language Features

Parsed by the grammar today. Items marked *(in progress)* parse but do not yet generate valid Clarity; see [Limitations & coverage](#limitations--coverage).

- **Variables and constants** with `let` and `const` (reading a top-level `let` does not yet emit `var-get`: *in progress*)
- **Functions** with `@public`, `@readonly` decorators
- **Type system** - int, uint, bool, string, principal, buffer, Optional, Response, List, Map, tuples
- **Type aliases** - `type Amount = uint;` (generics parse but are lowered to `int`: *in progress*)
- **Control flow** - if/else; match, for and while *(in progress)*
- **Lambda expressions** - a top-level typed lambda `const dbl = (x: uint): uint => x * 2u;` compiles to a private function; lambdas without a return type, or inside functions, are not supported yet
- **Traits and interfaces** - trait definitions and `@implements` contracts
- **Maps** - declaration and get/set/delete operations
- **Error handling** - Response types, unwrap (`!`), default (`??`), `try!`
- **Imports** - module system with contract calls
- **Bitwise operations** - `&`, `|`, `^`, `~`, `<<`, `>>`

## StxScript vs. writing raw Clarity

StxScript is not a replacement for understanding Clarity — it is a faster, safer way to author it. An honest comparison:

| Concern | Writing raw Clarity | StxScript |
|---------|---------------------|-----------|
| Syntax familiarity | Lisp/S-expressions; new for most devs | TypeScript-style `function`, `const`, `match`, decorators |
| Type errors | Surfaced at `clarinet check` / deploy time | Caught earlier by static analysis before code generation |
| Onboarding a TS team | Learn a new paradigm first | Productive on familiar syntax; learn Clarity semantics gradually |
| Audit surface | You audit what you wrote | You audit the generated Clarity — output stays readable and reviewable |
| Feature coverage | 100% of Clarity, always | Growing subset of Clarity (see limitations) |
| Runtime trust | None added | None added — StxScript is compile-time only; nothing ships to chain but Clarity |
| Toolchain | Clarinet, Clarity LSP | StxScript CLI + LSP + VS Code extension, emits Clarity for Clarinet |

The tradeoff is deliberate: you trade full, immediate access to every Clarity primitive for ergonomics, static typing, and a shorter path from a TypeScript background to a deployable contract. When StxScript doesn't yet cover a construct, you drop down to hand-written Clarity — the output is designed to be edited.

## CLI Commands

| Command | Description |
|---------|-------------|
| `stxscript build <input> [output]` | Transpile StxScript to Clarity |
| `stxscript fmt <files>` | Format code |
| `stxscript lint <files>` | Static analysis |
| `stxscript check <files>` | Syntax validation |
| `stxscript new <name>` | Create new project (basic/token/nft/defi templates) |
| `stxscript watch <path>` | Watch mode with auto-rebuild |
| `stxscript doc <input>` | Generate documentation |
| `stxscript test [path]` | Run contract tests |
| `stxscript pkg <command>` | Package management (init/add/remove/install/list) |

## Python API

```python
from stxscript import StxScriptTranspiler

transpiler = StxScriptTranspiler()

# Basic transpilation
clarity = transpiler.transpile('let balance: uint = 1000u;')
print(clarity)  # (define-data-var balance uint u1000)

# With error handling
result = transpiler.transpile_with_error_handling(code)
if result['success']:
    print(result['code'])
else:
    print(result['errors'])
```

## IDE Support

- **VS Code Extension** - syntax highlighting, snippets, integrated LSP
- **LSP Server** - diagnostics, autocomplete, hover info, go-to-definition
- **Vim/Neovim, Sublime, Emacs** - LSP client configuration available

Run the language server:
```bash
stxscript-lsp
```

## Coding agents

The repository is also a Claude Code and Codex plugin. Its skills teach an agent the syntax, the constructs that still compile to invalid Clarity, and how to review the output:

```bash
claude plugin marketplace add cryptuon/stxscript && claude plugin install stxscript@stxscript
codex plugin marketplace add cryptuon/stxscript && codex plugin add stxscript@stxscript
```

Setup for Cursor, Gemini CLI and VS Code is in [Coding Agents](documentation/docs/tooling/agent-harnesses.md); [`llms.txt`](llms.txt) is the index for agents.

## Limitations & coverage

StxScript compiles a growing subset of Clarity. Being specific about what it does *not* do yet is part of keeping the generated output audit-ready:

- **Clarity feature coverage is partial.** Constants, maps (`get`/`set`/`delete`), read-only/public/private functions, if/else with returns on both branches, Response/Optional helpers, traits and bitwise operators generate the Clarity you would expect.
- **Known invalid output (in progress).** These parse but currently produce Clarity that `clarinet check` rejects or that means something different:
  - reading a top-level `let` variable emits the bare name instead of `(var-get ...)`;
  - `let`/`const` inside a function emit `define-data-var` / `define-constant` instead of a `let` binding;
  - an `if` without `else` followed by more statements does not return early (Clarity has no early return; this needs `asserts!`);
  - `for`/`while` lower to `fold` over an inline `lambda`, which Clarity does not have;
  - `match` keeps only the subject and drops the arms;
  - generic type parameters are lowered to `int`.
- **No Stacks built-ins yet.** `tx-sender`, `block-height`/`stacks-block-height`, `stx-transfer?` and similar are not exposed, so most real token contracts still need hand-written Clarity. No Clarity version is targeted explicitly; built-ins added in Clarity 4 (epoch 3.3, November 2025) and later are not covered.
- **Output review is on you.** StxScript does not replace an audit. Treat the generated `.clar` as the source of truth, and run `clarinet check` and your tests on it.
- **Not a formal verifier.** StxScript performs static type checking and linting; it does not prove functional correctness.

For the current coverage matrix, milestones, and production-readiness plan, see **[ROADMAP.md](ROADMAP.md)**.

## Documentation

Full documentation is available in the `documentation/` directory, built with mkdocs-material:

```bash
# Serve docs locally
cd documentation && mkdocs serve
```

- [Getting Started](documentation/docs/guide/getting-started.md) - Installation and first contract
- [Language Overview](documentation/docs/language/overview.md) - Language reference
- [CLI Reference](documentation/docs/reference/cli.md) - All CLI commands
- [Examples](documentation/docs/examples.md) - Contract examples
- [Testing](documentation/docs/tooling/testing.md) - Contract testing framework
- [API Reference](documentation/docs/reference/api.md) - Python API
- [IDE Setup](documentation/docs/tooling/ide-setup.md) - VS Code extension and LSP
- [Coding Agents](documentation/docs/tooling/agent-harnesses.md) - Claude Code / Codex plugin and agent rules
- [Contributing](CONTRIBUTING.md) - How to contribute

## Development

### Setup

```bash
git clone https://github.com/cryptuon/stxscript.git
cd stxscript
uv venv && uv pip install -e ".[dev]"
```

### Testing

```bash
# Run all tests
uv run python -m pytest tests/

# Run with coverage
uv run python -m pytest tests/ --cov=stxscript

# Run specific test file
uv run python -m pytest tests/test_transpiler.py -v
```

### Code Quality

```bash
uv run black stxscript/
uv run flake8 stxscript/
uv run mypy stxscript/
```

### Building Documentation

```bash
cd documentation
uv run mkdocs build    # Build static site
uv run mkdocs serve    # Local dev server at http://127.0.0.1:8000
```

## Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/my-feature`
3. Make changes and add tests
4. Run the test suite: `uv run python -m pytest tests/`
5. Submit a pull request

See [Contributing Guide](documentation/docs/contributing.md) for details.

## Contributors

Thanks to everyone who has contributed. Pick an issue labelled [`good first issue`](https://github.com/cryptuon/stxscript/issues?q=is%3Aopen+label%3A%22good+first+issue%22)
or browse the [roadmap board](https://github.com/orgs/cryptuon/projects/1) to join them.

[![Contributors](https://contrib.rocks/image?repo=cryptuon/stxscript)](https://github.com/cryptuon/stxscript/graphs/contributors)

See the [org-wide contributors wall](https://github.com/cryptuon/.github/blob/main/CONTRIBUTORS.md).

## License

MIT License. See [LICENSE](LICENSE) for details.

## Links

- [GitHub Repository](https://github.com/cryptuon/stxscript)
- [Issue Tracker](https://github.com/cryptuon/stxscript/issues)
- [Stacks Blockchain](https://www.stacks.co/)
- [Clarity Language](https://docs.stacks.co/docs/clarity/)

---

## Part of Cryptuon Research

`stxscript` is one of [20 open-source blockchain-infrastructure projects](https://www.cryptuon.com/projects) from **[Cryptuon Research](https://www.cryptuon.com)** — blockchain theory, shipped as protocols.

**Related projects:** [SolScript](https://solscript.cryptuon.com/) · [Zig-EVM](https://zig-evm.cryptuon.com/) · [commit-reveal](https://commit-reveal.cryptuon.com/)

Docs: [docs.cryptuon.com/stxscript](https://docs.cryptuon.com/stxscript/) · Contact: [contact@cryptuon.com](mailto:contact@cryptuon.com)
