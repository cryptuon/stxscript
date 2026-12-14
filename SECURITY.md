# Security Policy

## Reporting a vulnerability

Please report security problems privately. Do not open a public issue, discussion or pull request for them.

1. **Preferred:** use GitHub private vulnerability reporting. Open the repository's **Security** tab and click **Report a vulnerability** (https://github.com/cryptuon/stxscript/security/advisories/new).
2. **Fallback:** email **contact@cryptuon.com** if you cannot use GitHub.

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

We will work with you to confirm the issue, prepare a fix and agree on a disclosure date. Please give us a reasonable window before publishing details, and do not test against other people's contracts or funds.

## Supported versions

StxScript is experimental (0.x). Fixes go to `main` and the next release; older versions are not patched.

## Bounty

There is no bug bounty. Valid reports are credited in release notes unless you prefer otherwise.
