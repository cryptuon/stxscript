"""HTML documentation output must escape values taken from source files."""

import unittest

from stxscript.doc_generator import (
    DocFunction,
    DocMap,
    DocumentationData,
    DocumentationGenerator,
    DocVariable,
)

MARKUP = '<b class="x">&\'</b>'
ESCAPED = '&lt;b class=&quot;x&quot;&gt;&amp;&#x27;&lt;/b&gt;'


def _doc(name=MARKUP):
    func = DocFunction(
        name=MARKUP,
        parameters=[{'name': MARKUP, 'type': MARKUP}],
        return_type=MARKUP,
        description=MARKUP,
        examples=[MARKUP],
        access=MARKUP,
    )
    var = DocVariable(name=MARKUP, type=MARKUP, value=None, description=MARKUP,
                      is_constant=False, access='public')
    map_item = DocMap(name=MARKUP, key_type=MARKUP, value_type=MARKUP, description=MARKUP)
    return DocumentationData(
        name=name, description=MARKUP, functions=[func], variables=[var],
        maps=[map_item], traits=[], source_file=MARKUP, generated_date='2026-12-31',
    )


class TestDocHtmlEscaping(unittest.TestCase):
    def setUp(self):
        self.generator = DocumentationGenerator.__new__(DocumentationGenerator)

    def test_index_escapes_names_and_descriptions(self):
        html = self.generator._create_html_index([_doc()])
        self.assertNotIn(MARKUP, html)
        self.assertNotIn('<b class', html)
        self.assertIn(ESCAPED, html)

    def test_index_href_is_url_encoded(self):
        html = self.generator._create_html_index([_doc(name='a"b c?d#e')])
        self.assertIn('href="a%22b%20c%3Fd%23e.html"', html)
        self.assertIn('>a&quot;b c?d#e</a>', html)

    def test_contract_page_escapes_all_source_values(self):
        html = self.generator._create_html_contract_page(_doc())
        self.assertNotIn(MARKUP, html)
        self.assertNotIn('<b class', html)
        self.assertIn(ESCAPED, html)

    def test_plain_values_render_unchanged(self):
        doc = _doc(name='token')
        doc.description = 'A simple token'
        html = self.generator._create_html_index([doc])
        self.assertIn('<li><a href="token.html">token</a> - A simple token</li>', html)


if __name__ == '__main__':
    unittest.main()
