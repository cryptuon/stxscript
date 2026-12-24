import sys

import pytest

from stxscript import StxScriptTranspiler
from stxscript.cli import main
from stxscript.transpiler import SemanticError


@pytest.mark.parametrize("command", ["build", "check"])
def test_clarity_version_cli(command, tmp_path, monkeypatch, capsys):
    source = tmp_path / "verify.stx"
    source.write_text(
        "@readonly function verify(msg: buffer<32>, sig: buffer<64>, key: buffer<32>): bool "
        "{ return ed25519Verify(msg, sig, key); }"
    )
    argv = ["stxscript", command, str(source), "--clarity-version"]
    monkeypatch.setattr(sys, "argv", argv + ["4"])
    with pytest.raises(SystemExit) as exc:
        main()
    assert exc.value.code == 1
    output = capsys.readouterr()
    assert "ed25519-verify requires Clarity 6" in output.out + output.err
    assert "target is Clarity 4" in output.out + output.err

    monkeypatch.setattr(sys, "argv", argv + ["6"])
    main()
    if command == "build":
        assert capsys.readouterr().out.strip() == (
            "(define-read-only (verify (msg (buff 32)) (sig (buff 64)) (key (buff 32)))\n"
            "  (ed25519-verify msg sig key))"
        )


@pytest.mark.parametrize("name", ["secp256k1Decompress", "getBitcoinTxOutput", "verifyMerkleProof"])
def test_clarity_version_nested_builtin(name):
    with pytest.raises(SemanticError, match="requires Clarity 6"):
        StxScriptTranspiler(clarity_version=5).transpile(f"const X = print({name}(1u));")


@pytest.mark.parametrize(
    "expr", ['"a" + "b" + "c"', 'concat(concat("a", "b"), "c")', 'concat("a", "b", "c")']
)
def test_concat(expr):
    source = f"const X = {expr};"
    assert StxScriptTranspiler().transpile(source) == '(define-constant X (concat "a" "b" "c"))'
    for version in (4, 5):
        assert StxScriptTranspiler(clarity_version=version).transpile(source) == (
            '(define-constant X (concat (concat "a" "b") "c"))'
        )


@pytest.mark.parametrize("options, version", [([], 6), (["--clarity-version", "4"], 4)])
def test_clarity_version_new(options, version, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", ["stxscript", "new", "demo", *options])
    main()
    manifest = (tmp_path / "demo" / "Clarinet.toml").read_text()
    assert '[contracts.main]\npath = "contracts/main.clar"' in manifest
    assert f"clarity_version = {version}" in manifest


def test_concat_preserves_numeric_addition():
    assert StxScriptTranspiler().transpile("const X = 1u + 2u + 3u;") == (
        "(define-constant X (+ (+ u1 u2) u3))"
    )


def test_clarity_version_allowances():
    with pytest.raises(SemanticError, match="replaces with-stacking"):
        StxScriptTranspiler().transpile("const X = asContract(withStacking(1u), true);")
    for allowance in ("withStaking", "withPox"):
        with pytest.raises(SemanticError, match="requires Clarity 6"):
            StxScriptTranspiler(clarity_version=5).transpile(
                f"const X = asContract({allowance}(1u), true);"
            )


def test_concat_sized_string_parameters():
    source = (
        "@readonly function greet(a: string<3>, b: string<4>, c: string<5>): string<12> "
        "{ return a + b + c; }"
    )
    assert StxScriptTranspiler().transpile(source) == (
        "(define-read-only (greet (a (string-ascii 3)) (b (string-ascii 4)) (c (string-ascii 5)))\n"
        "  (concat a b c))"
    )
    assert StxScriptTranspiler(clarity_version=4).transpile(source) == (
        "(define-read-only (greet (a (string-ascii 3)) (b (string-ascii 4)) (c (string-ascii 5)))\n"
        "  (concat (concat a b) c))"
    )
