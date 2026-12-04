"""HTML builders of the chat UI. Uses a stub for Streamlit only when it is not installed."""
import sys
import types as T
import unittest
from unittest.mock import MagicMock

import _path  # noqa: F401

try:
    import streamlit  # noqa: F401
except ImportError:
    sys.modules['streamlit'] = MagicMock()
    sys.modules['streamlit.components'] = MagicMock()
    sys.modules['streamlit.components.v1'] = MagicMock()

if 'google.genai' not in sys.modules:
    try:
        import google.genai  # noqa: F401
    except ImportError:
        import test_chat_ai  # noqa: F401  (installs the SDK stubs)

import chat_tools  # noqa: E402
import chat_ui  # noqa: E402


class HtmlTests(unittest.TestCase):
    def test_direction_per_message(self):
        self.assertIn('dir="rtl"', chat_ui.bidi('أهلا بيك'))
        self.assertIn('dir="ltr"', chat_ui.bidi('Hello there'))
        self.assertIn('dir="rtl"', chat_ui.bidi('اشتري Milk 1L و Eggs 12pc'))

    def test_model_html_is_escaped(self):
        self.assertNotIn('<script', chat_ui.bidi('hi <script>alert(1)</script>'))

    def test_product_cards(self):
        st = {}
        show = chat_tools.make_tools(st)[-1]
        show(['P001', 'P002'])
        html = chat_ui.product_cards(st['cards'])
        self.assertIn('Milk 1L', html)
        self.assertIn('باقة توفّر', html)       # P001 has bundles
        self.assertEqual(html.count('<img') + html.count('aria-hidden="true"'), 2)  # photo or emoji, one per card

    def test_basket_card(self):
        st = {}
        chat_tools.make_tools(st)[4](['P001', 'P013', 'P022'])
        html = chat_ui.basket_card(st['basket'])
        self.assertIn('الإجمالي', html)
        self.assertIn('وفّرت', html)


if __name__ == '__main__':
    unittest.main()
