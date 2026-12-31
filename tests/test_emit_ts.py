from pathlib import Path

import pytest

from stxscript.cli import create_main_parser, handle_build_command, handle_new_command

GOLDEN = Path(__file__).parent / "golden"


def test_emit_ts_token(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    parser = create_main_parser()
    handle_new_command(parser.parse_args(["new", "demo", "--template", "token"]))
    handle_build_command(
        parser.parse_args(["build", "demo/src/token.stx", "out.clar", "--emit-ts", "out.ts"])
    )
    assert Path("out.clar").is_file()
    assert Path("out.ts").read_text() == (GOLDEN / "token.ts").read_text()


def test_emit_ts_nested(tmp_path):
    source = tmp_path / "nested.stx"
    source.write_text(
        """
        function hidden(arg: Map<uint, bool>): bool { return true; }
        @readonly
        function checkRows(rows: list<{ myName: string<32>, data: optional<buffer<12>>, flag: bool, value: int }, 8>): bool {
            return true;
        }
    """
    )
    output = tmp_path / "client" / "nested.ts"
    handle_build_command(
        create_main_parser().parse_args(["build", str(source), "--emit-ts", str(output)])
    )
    assert output.read_text() == (GOLDEN / "nested.ts").read_text()


def test_emit_ts_unsupported(tmp_path, capsys):
    source = tmp_path / "bad.stx"
    source.write_text(
        "@readonly function bad(arg: optional<Map<uint, bool>>): bool { return true; }"
    )
    output = tmp_path / "bad.ts"
    args = create_main_parser().parse_args(["build", str(source), "--emit-ts", str(output)])
    with pytest.raises(SystemExit, match="1"):
        handle_build_command(args)
    error = capsys.readouterr().err
    assert "bad.arg" in error and "Map<uint, bool>" in error
    assert not output.exists()


def test_emit_ts_preserves_clarity(tmp_path, capsys):
    source = tmp_path / "counter.stx"
    source.write_text("@readonly function getCount(): uint { return 0u; }")
    parser = create_main_parser()
    output = tmp_path / "counter.clar"
    handle_build_command(
        parser.parse_args(
            ["build", str(source), str(output), "--emit-ts", str(tmp_path / "count.ts")]
        )
    )
    expected = "(define-read-only (get-count)\n  u0)"
    assert output.read_text() == expected

    with pytest.raises(SystemExit, match="1"):
        handle_build_command(
            parser.parse_args(["build", str(source), str(output), "--emit-ts", str(output)])
        )
    assert "separate output path" in capsys.readouterr().err
    assert output.read_text() == expected


def test_emit_ts_sized_strings(tmp_path):
    source = tmp_path / "names.stx"
    source.write_text(
        "@public function setName(name: string<20>, label: utf8<40>): Response<bool, uint> "
        "{ return ok(true); }"
    )
    output = tmp_path / "names.ts"
    handle_build_command(
        create_main_parser().parse_args(["build", str(source), "--emit-ts", str(output)])
    )
    ts = output.read_text()
    assert "args: { name: string; label: string }" in ts
    assert "functionArgs: [stacks.Cl.stringAscii(args.name), stacks.Cl.stringUtf8(args.label)]" in ts
