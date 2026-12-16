---
description: Check that the stxscript CLI is installed and transpiles a sample contract, without writing any files
allowed-tools: Bash(command -v stxscript), Bash(stxscript --version), Bash(command -v clarinet), Bash(clarinet --version)
---

Check the StxScript setup and report each step as ok or failed, with the fix for anything that failed. Do not create, format or modify any file in the project.

1. Run `command -v stxscript` and `stxscript --version`. If it is missing, the fix is `uv tool install git+https://github.com/cryptuon/stxscript` (or `pipx install git+https://github.com/cryptuon/stxscript`; StxScript is not on PyPI yet, and needs Python 3.10+). Stop here if it is missing.
2. Transpile a sample from stdin, so no file is written. Run this and check that the output contains `define-read-only (balance-of` and `default-to u0 (map-get? balances who)`:

   ```sh
   printf 'map balances<principal, uint>;\n\n@readonly\nfunction balanceOf(who: principal): uint {\n    return balances.get(who) ?? 0u;\n}\n' | stxscript build /dev/stdin
   ```

3. Check that type errors are reported. This must exit with status 1 and print `Return type mismatch: expected bool, got uint`; quote the message:

   ```sh
   printf '@readonly\nfunction f(x: uint): bool {\n    return x;\n}\n' | stxscript build /dev/stdin
   ```

4. Run `command -v clarinet`. If it is present, report `clarinet --version`. If not, report that generated Clarity cannot be checked locally and that Clarinet is the tool for that (https://docs.hiro.so/tools/clarinet). This is a warning, not a failure.

Do not run `stxscript fmt` (in v0.3.0 it rewrites files in place into unparseable text) or `stxscript new` as part of this check.
