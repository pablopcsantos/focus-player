"""CI regressions for one focus behavior, three translations and app assets."""
import ast
import re
from pathlib import Path
import unittest

from modern.i18n import LANGUAGES, TRANSLATIONS, default_exit_phrase, is_default_exit_phrase, translate
from modern.policy import FocusSession, EXIT_PHRASE, normalize_exit_phrase, valid_exit_phrase


class FocusPolicyTests(unittest.TestCase):
    def test_one_default_focus_behavior(self):
        s = FocusSession()
        self.assertEqual(s.goal_minutes, 25)
        self.assertFalse(hasattr(s, "mode"))
        self.assertFalse(s.completed)
        self.assertFalse(s.reached_goal)

    def test_review_watched_content_only(self):
        s = FocusSession(0)
        s.record(2000, True, now=10)
        s.record(3000, True, now=11)
        self.assertEqual(s.permitted_seek(900000), 3000)
        self.assertEqual(s.permitted_seek(1000), 1000)
        self.assertEqual(s.permitted_seek(-100), 0)

    def test_pause_does_not_count_towards_goal(self):
        s = FocusSession(1)
        s.record(1000, True, now=10)
        s.record(1000, False, now=20)
        s.record(2000, True, now=21)
        self.assertEqual(s.watched_seconds, 1)

    def test_goal_does_not_end_video(self):
        s = FocusSession(1)
        s.watched_seconds = 61
        self.assertTrue(s.reached_goal)
        self.assertFalse(s.completed)
        self.assertFalse(FocusSession(0).reached_goal)

    def test_early_exit_requires_configured_text(self):
        s = FocusSession(exit_phrase=EXIT_PHRASE)
        self.assertFalse(s.early_exit(""))
        self.assertFalse(s.early_exit(EXIT_PHRASE[:-1]))
        self.assertTrue(s.early_exit(EXIT_PHRASE))
        self.assertEqual(s.interruptions, 1)
        s = FocusSession(exit_phrase=default_exit_phrase("es"))
        self.assertFalse(s.early_exit(default_exit_phrase("en")))
        self.assertTrue(s.early_exit(default_exit_phrase("es")))
        s.mark_completed()
        self.assertTrue(s.early_exit(""))

    def test_validated_phrase_length(self):
        self.assertFalse(valid_exit_phrase("small"))
        self.assertTrue(valid_exit_phrase(EXIT_PHRASE))
        self.assertEqual(normalize_exit_phrase(" A    B\n C "), "A B C")
        with self.assertRaises(ValueError):
            FocusSession(exit_phrase="short")
        with self.assertRaises(ValueError):
            FocusSession(241)


class TranslationTests(unittest.TestCase):
    def test_full_translation_key_coverage(self):
        self.assertEqual(set(LANGUAGES), {"pt-BR", "es", "en"})
        master = set(TRANSLATIONS["pt-BR"])
        for lang in LANGUAGES:
            self.assertEqual(set(TRANSLATIONS[lang]), master)
            for key in master:
                self.assertTrue(translate(lang, key).strip() if "{" not in TRANSLATIONS[lang][key] else TRANSLATIONS[lang][key])
            self.assertTrue(valid_exit_phrase(default_exit_phrase(lang)))
            self.assertTrue(is_default_exit_phrase(default_exit_phrase(lang)))

    def test_switches_standard_labels(self):
        self.assertEqual(translate("pt-BR", "settings"), "Configurações")
        self.assertEqual(translate("es", "settings"), "Configuración")
        self.assertEqual(translate("en", "settings"), "Settings")
        self.assertEqual(translate("en", "duration"), "Duration")
        self.assertEqual(translate("es", "save"), "Guardar")
        self.assertIn("20", translate("en", "time_studied", time="20:00"))

    def test_simple_visual_theme(self):
        from modern.theme import T, qss
        self.assertEqual(T.bg, "#0D0F14")
        self.assertEqual(T.accent, "#D7F178")
        self.assertIn("QSlider::handle:horizontal", qss())


class RepositoryTests(unittest.TestCase):
    def test_parse_all_sources(self):
        for file in list(Path("modern").glob("*.py")) + list(Path("scripts").glob("*.py")):
            with self.subTest(file=file):
                ast.parse(file.read_text(encoding="utf-8"), filename=str(file))

    def test_old_techniques_removed(self):
        self.assertFalse(Path("src").exists(), "Old Win32 player should be removed")
        self.assertFalse(Path("security").exists(), "AppLocker audit assets should be removed")
        self.assertFalse(Path("packaging").exists(), "Obsolete MSIX prototype should be removed")
        self.assertFalse(Path("CMakeLists.txt").exists(), "Old native build is unused")
        source = Path("modern/app.py").read_text(encoding="utf-8")
        for removed in ("MODES", "selected_mode", "mode_buttons", "_set_mode", "_history_file",
                        "_save_history", "FocusPlayer-Foco"):
            self.assertNotIn(removed, source)
        self.assertIn("WindowStaysOnTopHint", source)
        self.assertIn("showFullScreen()", source)
        self.assertIn("ConfirmExitDialog", source)

    def test_icon_small_centered_triangle(self):
        svg = Path("assets/focus-player.svg").read_text(encoding="utf-8")
        self.assertIn('M112 98 L160 128 L112 158', svg)
        self.assertIn("#151922", svg)
        self.assertIn("#D7F178", svg)
        self.assertIn('stroke-width="20"', svg)
        hero = Path("assets/store/hero.svg").read_text(encoding="utf-8")
        self.assertIn('viewBox="0 0 1920 1080"', hero)
        self.assertIn("M112 98 L160 128 L112 158", hero)
        self.assertNotIn("<text", hero)
        self.assertNotIn("<image", hero)
        a,b,c=(112,98),(160,128),(112,158)
        self.assertEqual((sum(x for x,y in (a,b,c))/3,
                          sum(y for x,y in (a,b,c))/3), (128,128))
        from scripts.build_icon import make_png
        self.assertTrue(make_png(16).startswith(b"\x89PNG\r\n\x1a\n"))
        self.assertTrue(make_png(32).startswith(b"\x89PNG\r\n\x1a\n"))


if __name__ == "__main__":
    unittest.main()
