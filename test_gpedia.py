"""Offline tests for slug resolution and article formatting."""

import importlib.machinery
import importlib.util
import os
import unittest


def load_gpedia():
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gpedia")
    loader = importlib.machinery.SourceFileLoader("gpedia", path)
    spec = importlib.util.spec_from_loader("gpedia", loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


gpedia = load_gpedia()


class SlugTests(unittest.TestCase):
    def test_lowercase_name_titlecases_each_word(self):
        candidates = gpedia.slug_candidates("marcus aurelius")
        self.assertIn("Marcus_Aurelius", candidates)
        self.assertLess(
            candidates.index("Marcus_aurelius"),
            candidates.index("Marcus_Aurelius"),
        )

    def test_quantum_prefers_lowercase_tail_before_full_title_case(self):
        candidates = gpedia.slug_candidates("quantum mechanics")
        self.assertLess(
            candidates.index("Quantum_mechanics"),
            candidates.index("Quantum_Mechanics"),
        )

    def test_typed_title_case_still_tries_the_high_view_casing(self):
        candidates = gpedia.slug_candidates("Quantum Mechanics")
        self.assertEqual(candidates[0], "Quantum_Mechanics")
        self.assertIn("Quantum_mechanics", candidates)

    def test_world_war_2_includes_roman_slug(self):
        candidates = gpedia.slug_candidates("world war 2")
        self.assertIn("World_War_II", candidates)
        self.assertIn("World_War_2", candidates)
        self.assertLess(candidates.index("World_War_2"), candidates.index("World_War_II"))

    def test_already_roman_title_is_preserved(self):
        self.assertIn("World_War_II", gpedia.slug_candidates("world war ii"))

    def test_ampersand_token_tries_uppercase(self):
        self.assertIn("AT&T", gpedia.slug_candidates("at&t"))
        self.assertEqual(gpedia.slug_candidates("AT&T")[0], "AT&T")

    def test_short_lowercase_token_tries_uppercase(self):
        self.assertIn("USA", gpedia.slug_candidates("usa"))

    def test_does_not_uppercase_a_normal_word(self):
        self.assertNotIn("STOICISM", gpedia.slug_candidates("stoicism"))
        self.assertIn("Stoicism", gpedia.slug_candidates("stoicism"))


class SearchPickTests(unittest.TestCase):
    def test_prefers_the_higher_view_exact_title(self):
        hits = [
            {
                "slug": "Quantum_Mechanics",
                "title": "Quantum Mechanics",
                "viewCount": "0",
                "relevanceScore": 1000000,
            },
            {
                "slug": "Quantum_mechanics",
                "title": "Quantum mechanics",
                "viewCount": "1775595",
                "relevanceScore": 1000000,
            },
        ]
        chosen = gpedia.pick_exact_hit(hits, "quantum mechanics")
        self.assertEqual(chosen["slug"], "Quantum_mechanics")

    def test_roman_numeral_query_matches_the_spelled_title(self):
        hits = [
            {
                "slug": "World_War_II",
                "title": "World War II",
                "viewCount": "999",
                "relevanceScore": 10,
            }
        ]
        chosen = gpedia.pick_exact_hit(hits, "world war 2")
        self.assertEqual(chosen["slug"], "World_War_II")

    def test_hyphenated_title_matches_spaced_query(self):
        hits = [{"slug": "Catch-22", "title": "Catch-22", "viewCount": "10", "relevanceScore": 1000000}]
        chosen = gpedia.pick_exact_hit(hits, "catch 22")
        self.assertEqual(chosen["slug"], "Catch-22")

    def test_weak_hit_is_not_an_exact_match(self):
        hits = [
            {
                "slug": "micro_modern_world_war_2",
                "title": "Micro Modern World War 2",
                "viewCount": "0",
                "relevanceScore": 2102,
            }
        ]
        self.assertIsNone(gpedia.pick_exact_hit(hits, "world war 2"))

    def test_ampersand_title_matches_lowercase_query(self):
        hits = [{"slug": "AT&T", "title": "AT&T", "viewCount": "0", "relevanceScore": 1000000}]
        self.assertEqual(gpedia.pick_exact_hit(hits, "at&t")["slug"], "AT&T")


class FormatTests(unittest.TestCase):
    SAMPLE = {
        "title": "Stoicism",
        "slug": "Stoicism",
        "content": (
            "# Stoicism\n\n"
            "![Marcus Aurelius](./_assets_/bust.jpg)  \n"
            "The path to *eudaimonia*.[](https://plato.stanford.edu/entries/stoicism/) "
            "Virtue is **sufficient**.\n"
        ),
        "citations": [
            {
                "id": "1",
                "title": "Stoicism - Stanford Encyclopedia of Philosophy",
                "url": "https://plato.stanford.edu/entries/stoicism/",
                "description": "",
                "favicon": "",
            }
        ],
    }

    def test_preview_becomes_readable_markdown(self):
        page = gpedia.normalize_preview(self.SAMPLE)
        markdown = page["content_markdown"]
        self.assertNotIn("# Stoicism", markdown)
        self.assertNotIn("./_assets_", markdown)
        self.assertIn("Marcus Aurelius", markdown)
        self.assertIn("[1]", markdown)
        self.assertNotIn("](http", markdown)
        self.assertIn("*eudaimonia*", markdown)
        self.assertIn("**sufficient**", markdown)
        self.assertEqual(page["references_count"], 1)
        self.assertEqual(page["references"][0]["number"], 1)
        self.assertEqual(page["references"][0]["url"], "https://plato.stanford.edu/entries/stoicism/")
        self.assertIn("eudaimonia", page["content_text"])
        self.assertNotIn("**", page["content_text"])
        self.assertEqual(page["url"], "https://grokipedia.com/page/Stoicism")
        self.assertGreater(page["word_count"], 0)

    def test_short_limit_counts_words(self):
        page = gpedia.normalize_preview(self.SAMPLE, word_limit=2)
        self.assertLessEqual(page["word_count"], 3)
        self.assertTrue(page["content_markdown"].rstrip().endswith("..."))

    def test_character_limit(self):
        page = gpedia.normalize_preview(self.SAMPLE, char_limit=12)
        self.assertLessEqual(len(page["content_markdown"]), 12)
        self.assertLessEqual(len(page["content_text"]), 12)

    def test_infobox_is_omitted_and_terminal_hides_link_urls(self):
        raw = (
            "# World War II\n"
            "<!--Infobox Start [Wars]-->\n"
            "| name = World War II\n"
            "<!--Infobox End-->\n\n"
            "**World War II** was a [total war](https://example.com/war)."
        )
        page = gpedia.normalize_preview(
            {"title": "World War II", "slug": "World_War_II", "content": raw, "citations": []}
        )
        self.assertNotIn("Infobox", page["content_markdown"])
        self.assertNotIn("| name", page["content_markdown"])
        self.assertIn("[total war](https://example.com/war)", page["content_markdown"])
        rendered = gpedia.format_markdown(page["content_markdown"])
        self.assertIn("total war", rendered)
        self.assertNotIn("example.com", rendered)
        self.assertNotIn("**", rendered)

    def test_citation_ids_are_not_footnote_numbers(self):
        raw = "Lead.[](https://example.com/a) Later.[](https://example.com/b) Again.[](https://example.com/a)"
        page = gpedia.normalize_preview(
            {
                "title": "Example",
                "slug": "Example",
                "content": raw,
                "citations": [
                    {"id": "654", "title": "Source A", "url": "https://example.com/a"},
                    {"id": "", "title": "total war", "url": "https://grokipedia.com/page/Total_war"},
                    {"id": "777", "title": "https://example.com/b", "url": "https://example.com/b"},
                ],
            }
        )
        markdown = page["content_markdown"]
        self.assertIn("[1]", markdown)
        self.assertIn("[2]", markdown)
        self.assertNotIn("[654]", markdown)
        self.assertNotIn("[777]", markdown)
        self.assertEqual([ref["number"] for ref in page["references"]], [1, 2])
        self.assertEqual(page["references"][0]["title"], "Source A")
        self.assertEqual(page["references"][1]["title"], "")
        self.assertEqual(markdown.count("[1]"), 2)

    def test_character_clip_does_not_leave_a_partial_link(self):
        raw = "Allies, [Soviet Union](https://grokipedia.com/page/Soviet_Union) and more."
        page = gpedia.normalize_preview(
            {"title": "Example", "slug": "Example", "content": raw, "citations": []},
            char_limit=24,
        )
        self.assertNotIn("](http", page["content_markdown"])
        self.assertNotIn("[Soviet", page["content_markdown"])
        self.assertTrue(page["content_markdown"].startswith("Allies,"))

    def test_bold_is_applied_before_italic(self):
        rendered = gpedia.format_markdown("**bold** and *italic*")
        self.assertIn("bold", rendered)
        self.assertIn("italic", rendered)
        self.assertNotIn("**", rendered)
        self.assertNotIn("*bold*", rendered)
        self.assertNotIn("*italic*", rendered)

    def test_help_has_no_api_flag(self):
        import io
        from contextlib import redirect_stdout

        buffer = io.StringIO()
        with redirect_stdout(buffer):
            with self.assertRaises(SystemExit) as caught:
                gpedia.main(["--help"])
        self.assertEqual(caught.exception.code, 0)
        help_text = buffer.getvalue()
        self.assertNotIn("--api", help_text)
        self.assertIn("--markdown", help_text)


if __name__ == "__main__":
    unittest.main()
