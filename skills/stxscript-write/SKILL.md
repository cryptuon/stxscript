---
name: stxscript-write
description: Write, fix and transpile StxScript (.stx) contracts to Clarity for Stacks with the stxscript CLI - syntax, decorators, maps, Response/Optional helpers, and the constructs that still compile to invalid Clarity. Use when creating or editing a .stx file, when `stxscript build` or `stxscript check` reports an error, or when asked to turn TypeScript-style contract code into Clarity.
---

# Write a StxScript contract

StxScript is an experimental TypeScript-style language that the `stxscript` CLI (Python, v0.3.x) transpiles to Clarity. It covers a subset of Clarity, and some constructs that parse and pass `stxscript check` still generate Clarity that will not deploy. The `.clar` output is the product: always read it, and never deploy it without `clarinet check` and tests on the Clarity itself.

StxScript does not deploy, sign or broadcast anything. If the user asks you to deploy, hand them the `.clar` file and the Clarinet commands; do not handle mnemonics or private keys, and do not put them in prompts, files or commands.

## Commands

```sh
stxscript build contract.stx                 # Clarity to stdout; exit 1 on a syntax or type error
stxscript build contract.stx contract.clar   # write the output file
stxscript build src/ out/                    # a directory of .stx files
stxscript check contract.stx                 # parse + type check only
stxscript lint contract.stx --format json    # style/static warnings (exit 0 even with warnings)
```

- `stxscript check` on a path with no `.stx` files prints `No .stx files found to check` and exits 0. Check the message, not only the exit code.
- Warnings such as `Potential overflow in unsigned arithmetic` are printed for most `uint` arithmetic. They do not fail the build.
- `stxscript fmt` only fixes indentation and whitespace, and leaves a file that does not parse unchanged (exit 1). The v0.3.0 release still has the old formatter, which rewrites files into unparseable text: on v0.3.0 use `--check` only, and if a file has become one line of run-together words, restore it from git (#36).
- **Do not start from `stxscript new` templates.** In v0.3.0 the generated `src/*.stx` files do not parse (`map balances principal uint;`, `tx-sender`, `err(u"...")`). Start from the examples below or in the docs instead (#37).
- `stxscript test` runs Python tests against a Python-side simulator, not a Clarity VM. It is not evidence that the Clarity works.

## Shape of a contract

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

- Decorators: `@public` -> `define-public`, `@readonly` -> `define-read-only`, no decorator -> `define-private`. Give `@public` functions a `Response<T, E>` return type and return `ok(...)`/`err(...)` on every path: Clarity requires it, and StxScript does not enforce it yet.
- Names are converted to kebab-case (`balanceOf` -> `balance-of`); ALL_CAPS constants are kept as they are. `stxscript lint` suggests snake_case; ignore that warning, the generator handles camelCase.
- Literals: `1u` is `uint`, `1` is `int`, `'SP...` is a principal, `"..."` a string, `true`/`false`.
- Types: `int`, `uint`, `bool`, `principal`, `buffer<32>` (-> `(buff 32)`), `optional<T>`, `Response<T, E>`, `list<T>`, tuple types `{ a: uint, b: bool }`, `type Alias = uint;`.
- Maps: `map m<K, V>;` then `m.get(k)` (-> `map-get?`), `m.set(k, v)`, `m.delete(k)`, `m.has(k)` (-> `is-some (map-get? ...)`).
- Optional/Response: `x ?? d` -> `default-to`, `some(x)`, `none()`, `ok(x)`, `err(e)`, `try!(expr)`, `unwrap!(expr)`.
- `this` compiles to `tx-sender`. There is no `txSender` or `tx-sender` identifier in StxScript yet.
- Calls on an identifier that is not a declared map compile to `contract-call?`: `token.transfer(a, b)` -> `(contract-call? .token transfer a b)`.
- Local bindings: use the expression form `return let { y = x * 2u; z = y + 1u; } in z;`, which compiles to a Clarity `let`.
- A top-level typed lambda `const dbl = (x: uint): uint => x * 2u;` becomes a private function.
- Operators map to Clarity: `==` -> `is-eq`, `&`/`|`/`^`/`~`/`<<`/`>>` -> `bit-and` and friends.

The language pages in the docs (`documentation/docs/language/`) and `documentation/docs/reference/clarity-mapping.md` have more examples. Where they disagree with the compiler, the compiler wins: transpile a small sample and read the output.

## Constructs that compile to wrong or invalid Clarity (v0.3.0)

Avoid these, or hand-write the Clarity for that part. Each has an open issue in cryptuon/stxscript.

| Construct | What you get | Do instead |
|---|---|---|
| Reading a top-level `let` variable (#3) | the bare name, not `(var-get x)` | Writing with `x = ...;` does emit `var-set`; for reads, patch the `.clar` or use a map |
| `let`/`const` statement inside a function (#5) | `define-data-var`/`define-constant` inside the function (an untyped `let` also gets type `int`) | `return let { a = ...; } in expr;` |
| `if` without `else`, followed by more statements (#4) | the guard does not return early (the missing `else` becomes `(ok true)`) | `if (...) { return err(...); } else { ...; return ok(...); }` with a return in every branch |
| `for` / `while` (#6) | `fold` over an inline `lambda` | no loops; use list functions in hand-written Clarity |
| `match` (#7) | `(match x)` with all arms dropped | nested `if`/`else` |
| `string` type (#16) | bare `string` | patch to `(string-ascii N)` or `(string-utf8 N)` |
| `list<T>` type (#17) | `(list T)` with no maximum length | patch to `(list N T)` |
| `unwrap!(x)` / `x!` (#20) | a hard-coded error value (`(err u0)`, or `(err "Unwrap failed")` for `x!`) | `x ?? default`, or patch the error code |
| Generic functions `<T>` (#12) | type parameters lowered to `int` | concrete types |
| Stacks built-ins: `block-height`, `stx-transfer?`, hashing (#8, #26) | not available (`Undefined function`/`symbol`) | hand-written Clarity |
| `m.insert(k, v);` as a statement (#38) | `map-set` (overwrites) rather than `map-insert` | check the output; patch to `map-insert` if insert-only semantics matter |
| Tuple-typed `let` or tuple return types | `Type mismatch: cannot assign { ... } to { ... }` | return the fields separately, or patch the `.clar` |

## Debug loop

1. Write the contract to `contracts/<name>.stx` (or wherever the project keeps sources).
2. `stxscript build <file>` to stdout. Fix errors one at a time: syntax errors show the line and a caret; some type errors (`Return type mismatch`, `Undefined function`) have no line number, so search for the name in the message.
3. Read the whole Clarity output against the table above. A clean build is not valid Clarity.
4. Write the output with `stxscript build <file> <file>.clar`. If Clarinet is installed, add the contract to a Clarinet project and run `clarinet check`; otherwise tell the user that the output has not been checked by a Clarity tool.
5. If you patch the `.clar` by hand, say so: the next `stxscript build` overwrites the patch.
