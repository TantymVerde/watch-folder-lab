# -*- coding: utf-8 -*-
"""Автоматические тесты для watch_folder.py."""

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import watch_folder


class WatchFolderTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.folder = self.root / "Входящие"
        self.folder.mkdir()
        self.report = self.root / "Отчёт.txt"
        self.state = self.root / "Состояние.json"

        self.patchers = [
            mock.patch.object(watch_folder, "BASE_DIR", self.root),
            mock.patch.object(watch_folder, "REPORT_PATH", self.report),
            mock.patch.object(watch_folder, "STATE_PATH", self.state),
        ]
        for patcher in self.patchers:
            patcher.start()

    def tearDown(self):
        for patcher in reversed(self.patchers):
            patcher.stop()
        self.temp.cleanup()

    def report_text(self):
        return self.report.read_text(encoding="utf-8")

    def test_first_run_lists_visible_files(self):
        (self.folder / "Пример.txt").write_text("текст", encoding="utf-8")
        (self.folder / "договор.docx").write_text("текст", encoding="utf-8")
        (self.folder / ".скрытый").write_text("текст", encoding="utf-8")
        (self.folder / "Архив").mkdir()

        code = watch_folder.main(["Входящие"])

        self.assertEqual(code, 0)
        text = self.report_text()
        self.assertIn("— папка «Входящие»", text)
        self.assertIn("Первая проверка. Файлов в папке: 2.", text)
        self.assertNotIn(".скрытый", text)

    def test_repeated_run_reports_no_changes(self):
        (self.folder / "Пример.txt").write_text("текст", encoding="utf-8")

        self.assertEqual(watch_folder.main(["Входящие"]), 0)
        self.assertEqual(watch_folder.main(["Входящие"]), 0)

        text = self.report_text()
        self.assertIn("Ничего не изменилось.", text)
        self.assertEqual(text.count("— папка «Входящие»"), 2)

    def test_changed_folder_reports_appeared_and_disappeared(self):
        (self.folder / "Пример.txt").write_text("текст", encoding="utf-8")
        watch_folder.main(["Входящие"])

        (self.folder / "Пример.txt").unlink()
        (self.folder / "договор.docx").write_text("текст", encoding="utf-8")

        self.assertEqual(watch_folder.main(["Входящие"]), 0)
        text = self.report_text()
        self.assertIn("Появились: договор.docx", text)
        self.assertIn("Исчезли: Пример.txt", text)

    def test_missing_folder_returns_code_3(self):
        self.folder.rmdir()

        code = watch_folder.main(["Входящие"])

        self.assertEqual(code, 3)
        text = self.report_text()
        self.assertIn("Папка «Входящие» не найдена", text)
        self.assertFalse(self.state.exists())

    def test_relative_path_uses_script_folder(self):
        (self.folder / "Пример.txt").write_text("текст", encoding="utf-8")
        other = self.root / "другое_место"
        other.mkdir()
        previous = os.getcwd()
        os.chdir(other)
        try:
            code = watch_folder.main(["Входящие"])
        finally:
            os.chdir(previous)

        self.assertEqual(code, 0)
        self.assertIn("Первая проверка", self.report_text())


if __name__ == "__main__":
    unittest.main()
