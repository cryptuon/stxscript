# Security Policy

## Reporting a vulnerability

StxScript is pre-launch. Security findings are tracked in **public issues** on purpose, so that fixes and discussion stay visible.

1. **Default:** open an issue with the `security` label: https://github.com/cryptuon/stxscript/issues/new
2. **If a finding must stay private** (for example, it affects a contract someone has already deployed), use **[Report a vulnerability](https://github.com/cryptuon/stxscript/security/advisories/new)** instead, or email **contact@cryptuon.com** if you cannot use GitHub.

Please include:

- A description of the problem and its impact
- Steps to reproduce or a proof of concept (for example, StxScript input and the Clarity it produces)
- The affected version or commit
- Any mitigation you know of

We aim to acknowledge reports within a few working days.

## What counts as a security issue here

StxScript is a compiler, so the most serious problems are:

- **Miscompilation**: StxScript input that produces Clarity which deploys but behaves differently from what the source says (for example a check that is silently dropped). Contracts can hold real value, so these are security bugs even though the bug is in a developer tool.
- Code execution or file writes triggered by transpiling, formatting, linting or opening a file in the language server.
- Problems in the package manager (`stxscript pkg`) such as path traversal or fetching code from unexpected locations.

Generated Clarity that is simply rejected by `clarinet check` is a normal bug; please open a public issue for those.

## Coordinated disclosure

We will work with you to confirm the issue, prepare a fix and agree on a disclosure date. If you reported privately, please give us a reasonable window before publishing details, and do not test against other people's contracts or funds.

## Supported versions

StxScript is experimental (0.x). Fixes go to `main` and the next release; older versions are not patched.

## Bounty

There is no bug bounty. Valid reports are credited in release notes unless you prefer otherwise.
