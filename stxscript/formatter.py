"""
StxScript Code Formatter

The formatter only changes whitespace outside string literals and block
comments: it re-indents each line by bracket depth, strips trailing
whitespace, limits runs of blank lines and ends the file with one newline.
Before it returns, it parses the input and the output and refuses (raises
FormatterError) unless both give the same parse tree, so it cannot change
what a file means.
"""

from typing import List, Tuple
from lark import Lark
import os


class FormatterConfig:
    """Configuration options for the StxScript formatter"""

    def __init__(self, **kwargs):
        # Indentation settings
        self.indent_size = kwargs.get('indent_size', 4)
        self.use_tabs = kwargs.get('use_tabs', False)
        self.max_line_length = kwargs.get('max_line_length', 100)

        # Spacing settings
        self.space_before_paren = kwargs.get('space_before_paren', False)
        self.space_after_comma = kwargs.get('space_after_comma', True)
        self.space_around_operators = kwargs.get('space_around_operators', True)
        self.space_before_colon = kwargs.get('space_before_colon', False)
        self.space_after_colon = kwargs.get('space_after_colon', True)

        # Brace and block settings
        self.brace_style = kwargs.get('brace_style', 'same_line')  # 'same_line' or 'new_line'
        self.blank_lines_before_function = kwargs.get('blank_lines_before_function', 2)
        self.blank_lines_before_trait = kwargs.get('blank_lines_before_trait', 2)

        # Statement settings
        self.align_assignments = kwargs.get('align_assignments', False)
        self.sort_imports = kwargs.get('sort_imports', True)

    @classmethod
    def from_file(cls, config_path: str) -> 'FormatterConfig':
        """Load configuration from a file"""
        # TODO: Implement config file loading (JSON/TOML)
        return cls()


class StxScriptFormatter:
    """Whitespace-only formatter for StxScript source files"""

    OPENERS = "{(["
    CLOSERS = "})]"
    MAX_BLANK_LINES = 2

    def __init__(self, config: FormatterConfig = None):
        self.config = config or FormatterConfig()
        self.grammar_path = os.path.join(os.path.dirname(__file__), 'working_grammar.lark')

        with open(self.grammar_path, 'r') as f:
            grammar_content = f.read()

        self.parser = Lark(grammar_content, start='start', parser='lalr')

    def format(self, source_code: str) -> str:
        """Format StxScript source code.

        Raises FormatterError if the source does not parse, or if the
        formatted text would not parse to the same tree as the source.
        """
        try:
            original_tree = self.parser.parse(source_code)
        except Exception as e:
            raise FormatterError(f"Cannot format code that does not parse: {e}")

        formatted = self._reindent(source_code)

        try:
            formatted_tree = self.parser.parse(formatted)
        except Exception as e:
            raise FormatterError(f"Formatting would break the code, left unchanged: {e}")
        if formatted_tree != original_tree:
            raise FormatterError("Formatting would change the code, left unchanged")

        return formatted

    def format_file(self, file_path: str, in_place: bool = False) -> str:
        """Format a StxScript file"""
        with open(file_path, 'r') as f:
            source_code = f.read()

        formatted_code = self.format(source_code)

        if in_place:
            with open(file_path, 'w') as f:
                f.write(formatted_code)

        return formatted_code

    def _indent_unit(self) -> str:
        return "\t" if self.config.use_tabs else " " * self.config.indent_size

    def _reindent(self, source_code: str) -> str:
        """Re-indent lines by bracket depth without touching any token."""
        unit = self._indent_unit()
        out: List[str] = []
        depth = 0
        in_string = False
        in_block_comment = False
        blank_run = 0

        for line in source_code.splitlines():
            depth_before = depth
            continues_literal = in_string or in_block_comment
            leading_closers, depth, in_string, in_block_comment = self._scan(
                line, depth, in_string, in_block_comment
            )

            if continues_literal:
                # The line continues a string literal or block comment: keep
                # its leading whitespace, and keep trailing whitespace while
                # it is still inside a string (it is part of the value).
                out.append(line if in_string else line.rstrip())
                blank_run = 0
                continue

            text = line.lstrip() if in_string else line.strip()
            if not text:
                blank_run += 1
                if out and blank_run <= self.MAX_BLANK_LINES:
                    out.append("")
                continue

            blank_run = 0
            out.append(unit * max(depth_before - leading_closers, 0) + text)

        while out and out[-1] == "":
            out.pop()
        return "\n".join(out) + "\n" if out else ""

    def _scan(self, line: str, depth: int, in_string: bool,
              in_block_comment: bool) -> Tuple[int, int, bool, bool]:
        """Track bracket depth, string and comment state across one line.

        Returns the number of closing brackets that start the line, and the
        depth and string/comment state at the end of the line.
        """
        leading_closers = 0
        seen_code = in_string or in_block_comment
        i = 0
        while i < len(line):
            char = line[i]
            if in_block_comment:
                if line.startswith("*/", i):
                    in_block_comment = False
                    i += 2
                    continue
            elif in_string:
                if char == '"':
                    in_string = False
            elif line.startswith("//", i):
                break
            elif line.startswith("/*", i):
                in_block_comment = True
                seen_code = True
                i += 2
                continue
            elif char == '"':
                in_string = True
                seen_code = True
            elif char in self.OPENERS:
                depth += 1
                seen_code = True
            elif char in self.CLOSERS:
                depth = max(depth - 1, 0)
                if not seen_code:
                    leading_closers += 1
            elif not char.isspace():
                seen_code = True
            i += 1
        return leading_closers, depth, in_string, in_block_comment


class FormatterError(Exception):
    """Exception raised when formatting fails"""
    pass


def format_stxscript(source_code: str, config: FormatterConfig = None) -> str:
    """Convenience function to format StxScript code"""
    formatter = StxScriptFormatter(config)
    return formatter.format(source_code)


def format_file(file_path: str, config: FormatterConfig = None, in_place: bool = False) -> str:
    """Convenience function to format a StxScript file"""
    formatter = StxScriptFormatter(config)
    return formatter.format_file(file_path, in_place)