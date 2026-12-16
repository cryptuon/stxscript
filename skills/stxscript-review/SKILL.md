---
name: stxscript-review
description: Review a StxScript contract and the Clarity that stxscript generated from it - check that the .clar is valid Clarity, that it means what the .stx says, and that access control and error paths survived transpilation. Use before a .clar produced by StxScript is committed, tested or deployed, or when asked whether StxScript output is correct or safe.
---

# Review StxScript output

StxScript is experimental. A `.stx` file that builds cleanly can still produce Clarity that does not deploy, or that deploys and does something different from the source. Review the generated Clarity, not the StxScript: the Clarity is what runs on chain and what an auditor reads. Say which checks you could not do.

This review is not an audit. Never deploy, sign or broadcast anything as part of it, and never ask for or handle keys or mnemonics.

## 1. Regenerate the output

Run `stxscript build <file>.stx` and compare with the committed `.clar`. If they differ, the `.clar` was hand-patched or is stale; find out which before reviewing either. Note the StxScript version (`stxscript --version`).

## 2. Is it Clarity?

Search the output for these, each a known gap in v0.3.0 (see the `stxscript-write` skill for the source constructs that produce them):

- `define-data-var` or `define-constant` anywhere but the top level (locals, #5).
- A top-level data var referenced by bare name instead of `(var-get name)` (#3).
- `lambda` or `fold` produced from a `for`/`while` loop (#6).
- `(match x)` with no arms (#7).
- Bare `string` as a type (#16) or `(list T)` without a maximum length (#17).
- `int` where the source had a generic type parameter (#12), or where an untyped local `let` held a `uint`.

If Clarinet is installed, add the contract to a Clarinet project and run `clarinet check`; report its output verbatim. If it is not installed, say the output was only inspected by eye.

## 3. Does it mean what the source says?

- **Guards:** every `if (...) { return err(...); }` without an `else` loses its early return (#4); the following code runs anyway. In the output, each guard must be an `if` whose other branch contains the rest of the function, or an `asserts!`.
- **Public functions** must return a `(response ...)` on every path. Look for branches that return a bare value.
- **Unwraps:** `unwrap!`/`x!` use a hard-coded error (#20). Check that callers can tell failures apart.
- **Map writes:** `m.insert(k, v);` emits `map-set` (#38), which overwrites an existing entry. If the code relies on insert-only semantics (for example "register once"), that check is gone.
- **Read-only functions** must not write state (`var-set`, `map-set`, `map-delete`); StxScript does not reject this yet (#25).
- **Caller identity:** `this` compiles to `tx-sender`. Check whether the contract should use `contract-caller` instead; StxScript cannot emit it.

## 4. What is missing?

- Stacks built-ins (`stx-transfer?`, `block-height`, hashing, `contract-caller`) are not available in StxScript (#8, #26), so anything that needs them was hand-written or is absent. Hand-written Clarity is overwritten by the next `stxscript build`.
- Traits: `@implements` and trait-typed parameters do not yet emit a working `impl-trait`/`use-trait` (#21, #22). A "SIP-010 token" written in StxScript is not SIP-010 compliant until those land (#30).
- `stxscript test` runs a Python simulator, not the Clarity VM: passing tests there say nothing about the `.clar`.

## Write the review

```text
Source:     <file>.stx (stxscript <version>)
Output:     <file>.clar  [regenerated: identical | differs: <how>]
Clarity:    [clarinet check passed | failed: <message> | not run: Clarinet not installed]
Invalid:    <constructs from section 2, with line numbers in the .clar, or "none found">
Semantics:  <guards, responses, unwraps, map writes, read-only writes, caller identity>
Missing:    <built-ins or traits the contract needs but does not have>
Verdict:    <ready for Clarinet tests | needs fixes listed above | should be hand-written in Clarity>
```
