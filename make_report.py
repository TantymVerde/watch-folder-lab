# -*- coding: utf-8 -*-
"""
Сборка отчёта практической работы (планировщик + автотесты) в DOCX.
Использует парсер из ИБ_практикум/md2docx.py, но со своим титульным листом.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "ИБ_практикум"))

from md2docx import (
    add_body_paragraph,
    add_code_block,
    add_field,
    add_inline,
    add_placeholder,
    add_table,
    is_separator,
    set_run_font,
    setup_document,
    split_row,
)
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt

DOCX = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / "ОТЧЕТ_ПР_Планировщик_и_тесты.docx"
MD = Path(__file__).resolve().parent / "ОТЧЕТ_ПР_Планировщик_и_тесты.md"


def add_title_page(doc):
    def center(text, size=14, bold=False, space_before=0, space_after=0):
        p = doc.add_paragraph()
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.space_before = Pt(space_before)
        p.paragraph_format.space_after = Pt(space_after)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(text)
        set_run_font(run, size=Pt(size), bold=bold)
        return p

    center("МИНИСТЕРСТВО НАУКИ И ВЫСШЕГО ОБРАЗОВАНИЯ", 13)
    center("РОССИЙСКОЙ ФЕДЕРАЦИИ", 13, space_after=6)
    center("________________________________________________", 13, space_after=6)
    center("(наименование образовательной организации)", 10, space_after=6)
    center("Кафедра ____________________________________", 13, space_after=120)

    center("ОТЧЁТ", 20, bold=True, space_after=6)
    center("по практической работе", 14, space_after=6)
    center("«Запуск по расписанию. Планировщик", 16, bold=True, space_after=0)
    center("и окружение запуска.", 16, bold=True, space_after=0)
    center("Автоматическая проверка при", 16, bold=True, space_after=0)
    center("изменении кода»", 16, bold=True, space_after=18)
    center("Вариант 1. Новые и пропавшие файлы", 14, space_after=120)

    for label, value in (
        ("Выполнила:", "студентка группы __________ Козявина Д. П."),
        ("Проверил:", "____________________________________"),
        ("Дата выполнения:", "«24» декабря 2026 г."),
    ):
        p = doc.add_paragraph()
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.space_after = Pt(6)
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.left_indent = Cm(7.0)
        run = p.add_run(label)
        set_run_font(run, bold=True)
        run2 = p.add_run(" " + value)
        set_run_font(run2)

    for _ in range(6):
        center("", 12)
    center("2026", 14, space_after=0)

    doc.add_page_break()


def add_toc(doc):
    p = doc.add_paragraph()
    p.paragraph_format.first_line_indent = Cm(0)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("СОДЕРЖАНИЕ")
    set_run_font(run, size=Pt(16), bold=True)
    p.paragraph_format.space_after = Pt(12)

    p2 = doc.add_paragraph()
    p2.paragraph_format.first_line_indent = Cm(0)
    add_field(p2, 'TOC \\o "1-3" \\h \\z \\u')
    doc.add_page_break()


def convert(md_path, docx_path):
    text = Path(md_path).read_text(encoding="utf-8")
    lines = text.split("\n")

    doc = setup_document()
    add_title_page(doc)
    add_toc(doc)

    i = 0
    n = len(lines)
    first_heading_seen = False

    while i < n:
        line = lines[i]
        stripped = line.strip()

        # --- блок кода ---
        if stripped.startswith("```"):
            lang = stripped[3:].strip()
            i += 1
            buf = []
            while i < n and not lines[i].strip().startswith("```"):
                buf.append(lines[i])
                i += 1
            i += 1
            add_code_block(doc, buf, lang)
            continue

        # --- пустая строка ---
        if not stripped:
            i += 1
            continue

        # --- горизонтальная линия ---
        if re.match(r"^-{3,}$", stripped) or re.match(r"^\*{3,}$", stripped):
            i += 1
            continue

        # --- таблица ---
        if stripped.startswith("|") and i + 1 < n and is_separator(lines[i + 1]):
            rows = [split_row(stripped)]
            i += 2
            while i < n and lines[i].strip().startswith("|"):
                rows.append(split_row(lines[i]))
                i += 1
            add_table(doc, rows)
            continue

        # --- заголовки ---
        m = re.match(r"^(#{1,4})\s+(.*)$", stripped)
        if m:
            level = len(m.group(1))
            title = m.group(2).strip()
            title = re.sub(r"\*\*(.+?)\*\*", r"\1", title)
            title = re.sub(r"`(.+?)`", r"\1", title)
            if not first_heading_seen and level <= 2:
                first_heading_seen = True
                if level == 1 and "ПРАКТИЧЕСКАЯ" in title.upper():
                    i += 1
                    continue
            if level == 1:
                doc.add_heading(title, level=1)
            elif level == 2:
                doc.add_heading(title, level=2)
            else:
                doc.add_heading(title, level=3)
            i += 1
            continue

        # --- цитата (примечания) ---
        if stripped.startswith(">"):
            buf = []
            while i < n and lines[i].strip().startswith(">"):
                buf.append(lines[i].strip().lstrip(">").strip())
                i += 1
            joined = " ".join(x for x in buf if x)
            if "СКРИНШОТ" in joined:
                ph = re.sub(r"^.*?СКРИНШОТ:\s*", "", joined)
                ph = ph.replace("[[", "").replace("]]", "").strip()
                ph = re.sub(r"`(.+?)`", r"\1", ph)
                add_placeholder(doc, "МЕСТО ДЛЯ СКРИНШОТА: " + ph)
            else:
                p = doc.add_paragraph()
                p.paragraph_format.first_line_indent = Cm(1.25)
                p.paragraph_format.left_indent = Cm(0.75)
                p.paragraph_format.line_spacing = 1.15
                p.paragraph_format.space_before = Pt(6)
                p.paragraph_format.space_after = Pt(6)
                p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
                add_inline(p, joined, base_size=Pt(12))
            continue

        # --- маркированный список ---
        if re.match(r"^[-*]\s+", stripped):
            body = re.sub(r"^[-*]\s+", "", stripped)
            p = doc.add_paragraph(style="List Bullet")
            p.paragraph_format.first_line_indent = Cm(0)
            p.paragraph_format.left_indent = Cm(1.25)
            p.paragraph_format.line_spacing = 1.5
            p.paragraph_format.space_after = Pt(0)
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            add_inline(p, body)
            i += 1
            continue

        # --- нумерованный список ---
        m = re.match(r"^(\d+)[.)]\s+(.*)$", stripped)
        if m:
            body = re.sub(r"^(\d+)[.)]\s+", "", stripped)
            p = doc.add_paragraph(style="List Number")
            p.paragraph_format.first_line_indent = Cm(0)
            p.paragraph_format.left_indent = Cm(1.25)
            p.paragraph_format.line_spacing = 1.5
            p.paragraph_format.space_after = Pt(0)
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            add_inline(p, body)
            i += 1
            continue

        # --- обычный абзац (склеиваем перенесённые строки markdown) ---
        buf = [stripped]
        while i + 1 < n:
            nxt = lines[i + 1].strip()
            if not nxt or nxt.startswith(("#", "|", ">", "-", "*", "```")) \
                    or re.match(r"^\d+[.)]\s+", nxt) or re.match(r"^-{3,}$", nxt):
                break
            buf.append(nxt)
            i += 1
        add_body_paragraph(doc, " ".join(buf))
        i += 1

    for p in doc.paragraphs:
        pf = p.paragraph_format
        if p.style.name in ("List Number", "List Bullet"):
            pf.space_before = Pt(0)
            pf.space_after = Pt(0)
            pf.line_spacing = 1.5
        elif p.style.name == "Normal" and p.text.strip():
            pf.space_before = Pt(0)
            pf.space_after = Pt(0)

    doc.save(docx_path)
    return docx_path


if __name__ == "__main__":
    out = convert(MD, DOCX)
    print("Готово:", out)