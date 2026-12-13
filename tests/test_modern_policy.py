"""Unittests de domínio sem carregar Qt nem VLC (CI Linux)."""
import ast
from pathlib import Path
import unittest

from modern.policy import (
    FocusSession, EXIT_PHRASE, MODES,
    valid_exit_phrase, normalize_exit_phrase,
)


class FocusDomainTests(unittest.TestCase):
    def test_default(self):
        session = FocusSession()
        self.assertTrue(session.always_on_top)
        self.assertEqual(session.goal_minutes, 25)

    def test_no_skipping_ahead_during_focus(self):
        session = FocusSession("Intenso", 0)
        session.record(2000, True, now=10)
        session.record(3000, True, now=11)
        self.assertEqual(session.permitted_seek(900000), 3000)
        self.assertEqual(session.permitted_seek(1000), 1000)
        self.assertFalse(session.may_advance_chapter())

    def test_normal_has_free_seeking(self):
        session = FocusSession("Normal", 30)
        self.assertEqual(session.permitted_seek(500000), 500000)
        self.assertTrue(session.may_advance_chapter())

    def test_wall_clock_does_not_count_pauses(self):
        session = FocusSession("Intenso", 25)
        session.record(1000, True, now=10)
        session.record(1000, False, now=20)
        session.record(2000, True, now=21)
        self.assertEqual(session.watched_seconds, 1)

    def test_goal_does_not_auto_complete(self):
        session = FocusSession("Intenso", 1)
        session.watched_seconds = 61
        self.assertTrue(session.reached_goal)
        self.assertFalse(session.can_end_without_phrase)

    def test_early_exit_requires_exact_phrase(self):
        session = FocusSession()
        self.assertFalse(session.early_exit(EXIT_PHRASE.lower()))
        self.assertFalse(session.early_exit(EXIT_PHRASE[:-1]))
        self.assertFalse(session.early_exit(""))
        self.assertEqual(session.interruptions, 0)
        self.assertTrue(session.early_exit(EXIT_PHRASE))
        self.assertEqual(session.interruptions, 1)

    def test_custom_phrase_belongs_to_session(self):
        custom = "Para encerrar este vídeo agora preciso escrever uma frase longa que eu mesmo escolhi nas configurações."
        first = FocusSession("Intenso", 25, custom)
        self.assertFalse(first.early_exit(EXIT_PHRASE))
        self.assertFalse(first.early_exit(custom[:-1]))
        self.assertTrue(first.early_exit(custom))
        self.assertEqual(first.interruptions, 1)
        self.assertEqual(FocusSession().exit_phrase, EXIT_PHRASE)

    def test_custom_phrase_validation(self):
        self.assertFalse(valid_exit_phrase("Apenas uma palavra"))
        self.assertFalse(valid_exit_phrase("x" * 501))
        self.assertTrue(valid_exit_phrase(EXIT_PHRASE))
        self.assertEqual(normalize_exit_phrase(" A   frase\npersonalizada   aqui "),
                         "A frase personalizada aqui")
        with self.assertRaises(ValueError):
            FocusSession(exit_phrase="curta")


    def test_completion_needs_no_phrase(self):
        session = FocusSession()
        session.mark_completed()
        self.assertTrue(session.early_exit(""))

    def test_modes_distinct_behavior_and_goal(self):
        normal = FocusSession("Normal", 1)
        light = FocusSession("Leve", 1)
        medium = FocusSession("Moderado", 1)
        intense = FocusSession("Intenso", 1)
        self.assertFalse(normal.is_focus)
        self.assertFalse(normal.ends_at_goal)
        self.assertFalse(normal.requires_pause_confirmation)
        self.assertFalse(light.always_on_top)
        self.assertTrue(light.ends_at_goal)
        self.assertFalse(light.requires_pause_confirmation)
        self.assertTrue(medium.ends_at_goal)
        self.assertTrue(medium.requires_pause_confirmation)
        self.assertTrue(intense.always_on_top)
        self.assertFalse(intense.ends_at_goal)
        self.assertTrue(intense.requires_pause_confirmation)
        self.assertFalse(FocusSession("Leve", 0).ends_at_goal)

    def test_modes(self):
        self.assertEqual(len(MODES), 4)
        with self.assertRaises(ValueError):
            FocusSession("Banido")
        with self.assertRaises(ValueError):
            FocusSession("Intenso", 300)


class ModernDesignTests(unittest.TestCase):
    def test_syntax_all_modern_modules(self):
        for source in Path("modern").glob("*.py"):
            with self.subTest(source=source):
                ast.parse(source.read_text(encoding="utf-8"), filename=str(source))

    def test_dark_tokens_and_single_accent(self):
        from modern.theme import T, qss
        self.assertEqual(T.bg, "#0D0F14")
        self.assertEqual(T.card, "#1C212B")
        self.assertEqual(T.accent, "#D7F178")
        theme_text = qss()
        self.assertIn('QPushButton#Primary', theme_text)
        self.assertIn("QPlainTextEdit", theme_text)
        self.assertIn("QSlider::handle:horizontal", theme_text)

    def test_keyboard_escape_remains_available(self):
        src = Path("modern/app.py").read_text(encoding="utf-8")
        self.assertIn('"Escape", self._request_exit', src)
        self.assertIn('Ctrl+Alt+Del', Path("modern/README.md").read_text(encoding="utf-8"))
        self.assertIn("ConfirmExitDialog(self, phrase=current_session.exit_phrase)", src)
        self.assertIn("QShortcut", src)
        self.assertIn('self.settings.setValue("exit_phrase", dialog.saved_phrase)', src)
        self.assertIn("FocusSession(self.selected_mode, self.minutes.value(), self.exit_phrase)", src)
        for removed in (
            "Estudar com menos distrações", "Prepare a sessão",
            "Foco sem abrir mão da segurança", "FOCUS / SEU ESPAÇO",
            "Pronto para começar", "vNext · interface Qt",
            "Sessão acompanhada com revisões livres para trás",
        ):
            self.assertNotIn(removed, src)

    def test_qt_controls_have_library_integration(self):
        ui = Path("modern/app.py").read_text(encoding="utf-8")
        player = Path("modern/player.py").read_text(encoding="utf-8")
        for required in (
            "_timeline_release", "_track_menu", "_subtitle_menu",
            "video_surface", "self.speed", "self.volume", "_set_topmost"
        ):
            self.assertIn(required, ui)
        for required in ("set_hwnd", "video_get_spu_description", "audio_get_track_description",
                         "video_take_snapshot", "audio_set_volume"):
            self.assertIn(required, player)

    def test_compact_launcher_without_history_or_title(self):
        src = Path("modern/app.py").read_text(encoding="utf-8")
        self.assertIn("self.resize(615, 316)", src)
        self.assertIn("self.setMinimumSize(590, 300)", src)
        self.assertIn("window.show()", src)
        self.assertNotIn("window.showMaximized()", src)
        self.assertNotIn('label("Focus Player"', src)
        self.assertNotIn("Histórico", src)
        self.assertNotIn("_history_file", src)
        self.assertNotIn("_save_history", src)
        self.assertIn('glyph="sliders"', src)

    def test_settings_has_mode_duration_guidance(self):
        src = Path("modern/widgets.py").read_text(encoding="utf-8")
        for term in (
            'self.tabs.addTab(explanations, "Modos e duração")',
            "Normal", "Leve", "Moderado", "Intenso",
            "Como funciona a Duração", "não é contabilizado",
            "até o vídeo terminar", "tempo",
        ):
            self.assertIn(term, src)

    def test_branded_icon_source_matches_theme(self):
        svg = Path("assets/focus-player.svg").read_text(encoding="utf-8")
        for color in ("#151922", "#D7F178", "#F2F3F5"):
            self.assertIn(color, svg)
        from scripts.build_icon import make_png
        for size in (16, 48, 256):
            data = make_png(size)
            self.assertTrue(data.startswith(b"\\x89PNG"))
            self.assertGreater(len(data), 200)

    def test_text_editor_refuses_clipboard(self):
        editor = Path("modern/widgets.py").read_text(encoding="utf-8")
        self.assertIn("insertFromMimeData", editor)
        self.assertIn("QKeySequence.StandardKey.Paste", editor)
        self.assertIn("if self.typed.toPlainText() == self.phrase", editor)
        self.assertIn("class SettingsDialog(QDialog):", editor)
        self.assertIn("self.saved_phrase = candidate", editor)
        self.assertIn("QDialog, QFileDialog", Path("modern/app.py").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
