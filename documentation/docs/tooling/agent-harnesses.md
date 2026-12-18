# Coding Agents (Claude Code, Codex, Cursor, Gemini)

Install the `stxscript` CLI once, then give your coding agent the StxScript skills or rules. The
agent writes a `.stx` contract, transpiles it with `stxscript build`, reads the generated Clarity
against StxScript's known gaps, and runs `clarinet check` when Clarinet is installed. The skills
tell it which constructs still compile to invalid Clarity, so it avoids them or says so.

!!! warning "Nothing here deploys a contract"
    StxScript and its agent skills only write `.stx` and `.clar` files. They never deploy, sign or
    broadcast a transaction, and they never ask for a mnemonic or private key. Deploy with
    Clarinet yourself, on devnet or testnet first, after reviewing the Clarity.

## What you get

| Harness | What you get | Setup |
|---|---|---|
| Claude Code | Two skills, `/stxscript:review` and `/stxscript:doctor` | [Plugin](#claude-code) |
| OpenAI Codex CLI | The same skills | [Plugin](#codex) |
| Cursor, Gemini CLI, VS Code agent mode | Project rules | [Snippet](#a-snippet-for-your-projects-agentsmd) |

StxScript has no MCP server. Agents drive the `stxscript` CLI from the shell, which every harness
above can do.

## Install stxscript

StxScript is not on PyPI yet. Install the CLI from GitHub (Python 3.10 or later):

```bash
uv tool install git+https://github.com/cryptuon/stxscript
# or: pipx install git+https://github.com/cryptuon/stxscript
stxscript --version
```

For checking the generated Clarity, also install [Clarinet](https://docs.hiro.so/tools/clarinet).
It is optional, but without it nothing checks that the output is valid Clarity.

## Claude Code

From your shell:

```bash
claude plugin marketplace add cryptuon/stxscript
claude plugin install stxscript@stxscript
```

or inside a session:

```text
/plugin marketplace add cryptuon/stxscript
/plugin install stxscript@stxscript
```

The marketplace is the stxscript repository itself (`.claude-plugin/marketplace.json`). Start a
new session in your project and run `/stxscript:doctor` to check the setup.

| Component | Name | Use |
|---|---|---|
| Skill | `stxscript-write` | Write and debug `.stx` files: syntax, CLI, constructs that do not compile correctly yet, and workarounds |
| Skill | `stxscript-review` | Review the generated Clarity for invalid output and lost guards, with a report template |
| Command | `/stxscript:review <file.stx>` | Transpile a contract and review the output |
| Command | `/stxscript:doctor` | Check that `stxscript` works and whether Clarinet is installed, without writing files |

Claude loads the skills when a request matches them, so "write a StxScript contract that keeps a
balance per principal" is enough.

To try a local checkout without installing it: `claude --plugin-dir /path/to/stxscript`.

## Codex

Codex reads the same marketplace file:

```bash
codex plugin marketplace add cryptuon/stxscript
codex plugin add stxscript@stxscript
```

This installs the `stxscript-write` and `stxscript-review` skills (listed as
`stxscript:stxscript-write` and so on). Pick one from `/skills` or by typing `$`, or describe the
task and let Codex choose. The slash commands are Claude Code only.

To add the skills without the plugin, copy them into your user skills folder:

```bash
git clone --depth 1 https://github.com/cryptuon/stxscript /tmp/stxscript-src
mkdir -p ~/.agents/skills && cp -R /tmp/stxscript-src/skills/stxscript-* ~/.agents/skills/
```

The `AGENTS.md` at the root of the stxscript repository is for agents changing StxScript itself,
not for writing contracts with it. For that, use the skills or the snippet below.

## Cursor, Gemini CLI and VS Code

These harnesses do not load the plugin. Add the snippet below to your project's `AGENTS.md`
(Cursor, Codex, and Gemini CLI or Antigravity when configured to read it), `GEMINI.md` (Gemini
CLI), `.cursor/rules/stxscript.mdc` (Cursor) or `.github/copilot-instructions.md` (VS Code agent
mode). For editor support, install the [VS Code extension and language server](ide-setup.md).

### A snippet for your project's AGENTS.md

```markdown
## Writing Clarity contracts with StxScript

StxScript (`stxscript` CLI, v0.3.x) is experimental and covers a subset of Clarity. The generated
`.clar` is the product: read all of it after every build.

1. Transpile with `stxscript build contract.stx` (stdout) or `stxscript build contract.stx
   contract.clar`. Exit code 1 means a syntax or type error.
2. Avoid constructs that compile to invalid or different Clarity: `let`/`const` inside a function
   (use `return let { a = ...; } in expr;`), `if` without `else` (put a return in every branch),
   `for`/`while`, `match`, the `string` and `list<T>` types, and generic functions. Reading a
   top-level `let` does not emit `var-get`.
3. `this` compiles to `tx-sender`; `stx-transfer?`, `block-height` and hashing are not available.
4. In v0.3.0, do not run `stxscript fmt` without `--check` (it corrupts files there) and do not
   start from `stxscript new` templates (they do not parse in v0.3.0).
5. Run `clarinet check` on the output if Clarinet is installed; otherwise say the Clarity is
   unchecked. Never deploy, sign or broadcast, and never handle keys or mnemonics.
```

## Worked example

**User:** Write a StxScript contract where anyone can deposit to a principal's balance, rejecting
zero amounts.

**Agent** writes `contracts/vault.stx`, with a return in both branches of the guard so the early
return survives transpilation:

```typescript
const ERR_ZERO: uint = 100u;

map balances<principal, uint>;

@readonly
function balanceOf(who: principal): uint {
    return balances.get(who) ?? 0u;
}

@public
function deposit(who: principal, amount: uint): Response<bool, uint> {
    if (amount == 0u) {
        return err(ERR_ZERO);
    } else {
        balances.set(who, (balances.get(who) ?? 0u) + amount);
        return ok(true);
    }
}
```

runs `stxscript build contracts/vault.stx` (stxscript 0.3.0), and reads the output:

```lisp
(define-constant ERR_ZERO u100)

(define-map balances principal uint)

(define-read-only (balance-of (who principal))
  (default-to u0 (map-get? balances who)))

(define-public (deposit (who principal) (amount uint))
  (if (is-eq amount u0)
    (err ERR_ZERO)
    (begin
    (map-set balances who (+ (default-to u0 (map-get? balances who)) amount))
    (ok true)
    )))
```

and reports that the output uses none of the known-invalid constructs, that the guard returns
`(err u100)` before any write, that the contract records balances but moves no STX (StxScript
cannot emit `stx-transfer?` yet), and whether `clarinet check` was run.

## Troubleshooting

| Symptom | Fix |
|---|---|
| `stxscript: command not found` | Install it (see [Install stxscript](#install-stxscript)). GUI apps may not see your shell's `PATH`; `uv tool` puts it in `~/.local/bin`. |
| `stxscript check` says `No .stx files found to check` and exits 0 | The path has no `.stx` files. Pass the file or its directory. |
| A `.stx` file has become one long line of run-together words | `stxscript fmt` from v0.3.0 rewrote it ([#36](https://github.com/cryptuon/stxscript/issues/36)). Restore it from git, and on v0.3.0 use `stxscript fmt --check` only. |
| `Undefined symbol 'txSender'` | Use `this`, which compiles to `tx-sender`. |
| `Type mismatch: cannot assign { ... } to { ... }` | Tuple-typed locals and returns are not supported yet; return the fields separately. |
