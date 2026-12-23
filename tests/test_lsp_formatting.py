"""Regression tests for document formatting through the language server."""

from types import SimpleNamespace
from unittest.mock import patch

import pytest
from lsprotocol import types as lsp

from stxscript.formatter import StxScriptFormatter
from stxscript.lsp_server import format_document, initialize


def format_source(source, units=lambda text: len(text.encode("utf-16-le")) // 2):
    doc = SimpleNamespace(source=source, position_codec=SimpleNamespace(client_num_units=units))
    workspace = SimpleNamespace(get_text_document=lambda uri: doc)
    params = lsp.DocumentFormattingParams(
        text_document=lsp.TextDocumentIdentifier(uri="file:///sample.stx"),
        options=lsp.FormattingOptions(tab_size=4, insert_spaces=True),
    )
    with patch("stxscript.lsp_server.server", SimpleNamespace(workspace=workspace)):
        return format_document(params)


@pytest.mark.parametrize(
    "source,end_line,end_character",
    [
        ("const A: uint = 1u;  ", 0, 21),
        ("const A: uint = 1u;  \n", 1, 0),
        ("const A: uint = 1u;  \r\n", 1, 0),
        ("const A: uint = 1u; // 😀  ", 0, 27),
    ],
)
def test_full_document_format(source, end_line, end_character):
    edits = format_source(source)
    assert len(edits) == 1
    edit = edits[0]
    assert edit.new_text == StxScriptFormatter().format(source)
    assert edit.range.start == lsp.Position(line=0, character=0)
    assert edit.range.end == lsp.Position(line=end_line, character=end_character)


def test_invalid_or_already_formatted_has_no_edits():
    assert format_source("const A: uint = ;") == []
    assert format_source("const A: uint = 1u;\n") == []


def test_formatting_is_advertised():
    assert initialize(None).capabilities.document_formatting_provider is True


def test_utf8_client_position():
    source = "const A: uint = 1u; // 😀  "
    (edit,) = format_source(source, units=lambda line: len(line.encode("utf-8")))
    assert edit.range.end == lsp.Position(line=0, character=29)
