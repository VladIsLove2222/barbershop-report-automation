"""
Базовые юнит-тесты для excel_writer.
Запуск: pytest tests/

Тесты создают временные файлы и проверяют запись.
Реальные рабочие файлы НЕ трогаются.
"""
from datetime import date, datetime
from pathlib import Path

import pytest
from openpyxl import Workbook, load_workbook


from src import excel_writer
from src.data_models import MasterStats
import config


@pytest.fixture
def temp_cashbox(tmp_path, monkeypatch):
    """Создаёт временный файл КАССА с одной строкой."""
    path = tmp_path / "cashbox.xlsx"
    wb = Workbook()
    ws = wb.active
    ws["A1"] = "8 апреля"
    ws["B1"] = "вечер"
    ws["C1"] = 20000
    wb.save(path)
    monkeypatch.setattr(config, "CASHBOX_FILE", path)
    return path


@pytest.fixture
def temp_lates(tmp_path, monkeypatch):
    """Создаёт временный файл Опоздания с тестовыми данными."""
    path = tmp_path / "lates.xlsx"
    wb = Workbook()
    ws = wb.active
    ws["A1"] = "Дата"
    ws["B1"] = "Мастер"
    ws["C1"] = "Комментарий"
    # Текущий месяц
    ws["A2"] = date(2026, 4, 5)
    ws["B2"] = "Мастер"
    ws["A3"] = date(2026, 4, 7)
    ws["B3"] = "Мастер"
    ws["A4"] = date(2026, 4, 8)
    ws["B4"] = "Мастер"
    # Прошлый месяц — не должен учитываться
    ws["A5"] = date(2026, 3, 25)
    ws["B5"] = "Мастер"
    wb.save(path)
    monkeypatch.setattr(config, "LATE_FILE", path)
    return path


def test_cashbox_adds_new_row(temp_cashbox):
    """Касса: новая строка + остаток = старый + наличные."""
    new_balance = excel_writer.write_cashbox(date(2026, 4, 9), 1890)

    assert new_balance == 21890

    wb = load_workbook(temp_cashbox)
    ws = wb.active
    assert ws.max_row == 2
    assert ws["A2"].value == "9 апреля"
    assert ws["B2"].value == "вечер"
    assert ws["C2"].value == 21890


def test_count_lates_only_current_month(temp_lates):
    """Опоздания: считаются только в пределах текущего месяца."""
    counts = excel_writer.count_lates_this_month(date(2026, 4, 11))

    assert counts["Мастер"] == 2
    assert counts["Мастер"] == 1
    assert counts["Мастер"] == 0  # прошлый месяц не считается


def test_format_date_ru():
    """Проверка форматирования даты по-русски."""
    assert excel_writer.format_date_ru(date(2026, 4, 9)) == "9 апреля"
    assert excel_writer.format_date_ru(date(2026, 1, 1)) == "1 января"
    assert excel_writer.format_date_ru(date(2026, 12, 31)) == "31 декабря"


def test_parse_journal_date_text():
    """Парсер журнальных дат формата '12.апр'."""
    assert excel_writer._parse_journal_date("12.апр", 2026) == date(2026, 4, 12)
    assert excel_writer._parse_journal_date("1.янв", 2026) == date(2026, 1, 1)
    assert excel_writer._parse_journal_date("31.дек", 2026) == date(2026, 12, 31)
    assert excel_writer._parse_journal_date(" 5.МАЙ ", 2026) == date(2026, 5, 5)


def test_parse_journal_date_invalid():
    """Парсер не падает на кривых значениях."""
    assert excel_writer._parse_journal_date(None, 2026) is None
    assert excel_writer._parse_journal_date("", 2026) is None
    assert excel_writer._parse_journal_date("abc", 2026) is None
    assert excel_writer._parse_journal_date("32.апр", 2026) is None  # нет 32 апреля


def test_parse_journal_date_native():
    """Парсер корректно обрабатывает datetime и date на входе."""
    assert excel_writer._parse_journal_date(date(2026, 4, 12), 2026) == date(2026, 4, 12)
    assert excel_writer._parse_journal_date(
        datetime(2026, 4, 12, 10, 30), 2026
    ) == date(2026, 4, 12)
