---
description: Transpile a StxScript contract and review the generated Clarity for known StxScript gaps
argument-hint: <path to a .stx file>
---

Review this StxScript contract and the Clarity generated from it: $ARGUMENTS

Follow the stxscript-review skill from start to finish: regenerate the Clarity with `stxscript build` (to stdout; do not overwrite a committed `.clar` without asking), check it for invalid Clarity, check that guards, responses, unwraps and map writes kept their meaning, run `clarinet check` if Clarinet is installed, and report with the skill's template. If no file was given, ask for one. Do not deploy anything.
