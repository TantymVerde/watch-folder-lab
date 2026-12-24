# -*- coding: utf-8 -*-
"""Слежение за учебной папкой «Входящие».

Вариант 1: новые и пропавшие файлы.
Каждый запуск скрипт сравнивает список файлов в папке со списком,
сохранённым при прошлом запуске, и дописывает запись в «Отчёт.txt».

Запуск:
    python watch_folder.py Входящие
"""

import json
import sys
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
REPORT_PATH = BASE_DIR / "Отчёт.txt"
STATE_PATH = BASE_DIR / "Состояние.json"

EXIT_OK = 0
EXIT_ERROR = 1
EXIT_NO_FOLDER = 3


def list_visible_files(folder):
    """Возвращает отсортированный список имён файлов без скрытых."""
    return sorted(
        item.name
        for item in folder.iterdir()
        if item.is_file() and not item.name.startswith(".")
    )


def load_state():
    """Читает сведения о прошлых проверках; при ошибке считает, что их нет."""
    try:
        data = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(data, dict):
        return {}
    folders = data.get("folders")
    return folders if isinstance(folders, dict) else {}


def save_state(folders):
    STATE_PATH.write_text(
        json.dumps({"folders": folders}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def append_report(header, lines):
    """Дописывает запись в отчёт, не перезаписывая прежние."""
    entry = header + "\n\n" + "\n".join(lines) + "\n\n"
    prefix = ""
    if REPORT_PATH.exists() and REPORT_PATH.stat().st_size > 0:
        existing = REPORT_PATH.read_text(encoding="utf-8")
        if not existing.endswith("\n\n"):
            prefix = "\n" if existing.endswith("\n") else "\n\n"
    with REPORT_PATH.open("a", encoding="utf-8") as report:
        report.write(prefix + entry)


def make_header(folder_name):
    return f"{datetime.now():%d.%m.%Y %H:%M} — папка «{folder_name}»"


def check_folder(folder):
    """Основная проверка. Возвращает код возврата."""
    folder_name = folder.name
    header = make_header(folder_name)

    if not folder.is_dir():
        append_report(header, [
            f"Папка «{folder_name}» не найдена. Проверьте, что она существует "
            "рядом со скриптом."
        ])
        return EXIT_NO_FOLDER

    current = list_visible_files(folder)
    state = load_state()
    previous = state.get(folder_name)

    if previous is None:
        append_report(header, [
            f"Первая проверка. Файлов в папке: {len(current)}."
        ])
    else:
        appeared = sorted(set(current) - set(previous))
        disappeared = sorted(set(previous) - set(current))
        lines = []
        if appeared:
            lines.append("Появились: " + ", ".join(appeared))
        if disappeared:
            lines.append("Исчезли: " + ", ".join(disappeared))
        if not lines:
            lines.append("Ничего не изменилось.")
        append_report(header, lines)

    state[folder_name] = current
    save_state(state)
    return EXIT_OK


def main(argv=None):
    args = sys.argv[1:] if argv is None else list(argv)
    if not args:
        append_report(
            f"{datetime.now():%d.%m.%Y %H:%M} — папка не указана",
            ["Не указано имя папки. Пример: python watch_folder.py Входящие"],
        )
        return EXIT_ERROR

    folder_arg = Path(args[0])
    folder = folder_arg if folder_arg.is_absolute() else BASE_DIR / folder_arg
    try:
        return check_folder(folder)
    except Exception as error:
        append_report(
            f"{datetime.now():%d.%m.%Y %H:%M} — папка «{folder.name}»",
            [f"Не удалось выполнить проверку: {error}"],
        )
        return EXIT_ERROR


if __name__ == "__main__":
    sys.exit(main())
