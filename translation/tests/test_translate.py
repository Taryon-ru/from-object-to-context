import importlib.util
import unittest
from pathlib import Path

MODULE_PATH = Path(__file__).parents[1] / "translate.py"
spec = importlib.util.spec_from_file_location("translator", MODULE_PATH)
translator = importlib.util.module_from_spec(spec)
assert spec.loader
spec.loader.exec_module(translator)


class MarkdownProtectionTests(unittest.TestCase):
    def test_round_trip_preserves_code_links_html_and_urls(self):
        source = "# Заголовок\n\nТекст `inline` [ссылка](https://example.com/a) <span>тег</span>.\n\n```ts\nconst x = 1;\n```\n"
        protected, tokens = translator.protect_markdown(source)
        self.assertEqual(translator.restore_markdown(protected, tokens), source)

    def test_missing_token_is_rejected(self):
        protected, tokens = translator.protect_markdown("`code`\n")
        with self.assertRaises(ValueError):
            translator.restore_markdown(protected.replace("ZXQPROTECTED000001QXZ", ""), tokens)

    def test_duplicate_token_is_rejected(self):
        protected, tokens = translator.protect_markdown("`code`\n")
        with self.assertRaises(ValueError):
            translator.restore_markdown(protected + " ZXQPROTECTED000001QXZ", tokens)

    def test_structure_detects_heading_and_table_changes(self):
        self.assertNotEqual(translator.structural_signature("# Title\n| A | B |\n"), translator.structural_signature("## Title\n| A | B | C |\n"))


if __name__ == "__main__":
    unittest.main()
