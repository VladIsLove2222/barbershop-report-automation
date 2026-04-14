
from datetime import date, datetime
from openpyxl import load_workbook
from openpyxl.drawing.image import Image as XLImage
from openpyxl.utils import get_column_letter

import config
from src.data_models import MasterStats


RU_MONTHS = {
    1: "января", 2: "февраля", 3: "марта", 4: "апреля",
    5: "мая", 6: "июня", 7: "июля", 8: "августа",
    9: "сентября", 10: "октября", 11: "ноября", 12: "декабря",
}

RU_MONTH_SHORT = {
    "янв": 1, "фев": 2, "мар": 3, "апр": 4, "май": 5, "июн": 6,
    "июл": 7, "авг": 8, "сен": 9, "окт": 10, "ноя": 11, "дек": 12,
}


def format_date_ru(d: date) -> str:
    """Форматирует дату как '9 апреля' (для .xlsx)."""
    return f"{d.day} {RU_MONTHS[d.month]}"


def _month_short_ru(month: int) -> str:
    """4 → 'апр'."""
    return {v: k for k, v in RU_MONTH_SHORT.items()}[month]


def _parse_journal_date(value, year: int) -> date | None:
    """
    Парсит дату из журнала дезинфекции.
    Поддерживает: '12.апр' (текст), datetime, date.
    """
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        parts = value.strip().lower().split(".")
        if len(parts) == 2 and parts[0].isdigit() and parts[1] in RU_MONTH_SHORT:
            try:
                return date(year, RU_MONTH_SHORT[parts[1]], int(parts[0]))
            except ValueError:
                return None
    return None


def _insert_signature_image(ws, row_idx: int, column: int,
                            signature_name: str) -> bool:
    
    
    img_path = config.SIGNATURES_DIR / f"{signature_name}.png"
    if not img_path.exists():
        return False

    img = XLImage(str(img_path))
    img.width = 100
    img.height = 40
    anchor = f"{get_column_letter(column)}{row_idx}"
    ws.add_image(img, anchor)
    return True


def write_cashbox(today: date, cash_today: int) -> int:
    """Дописывает строку в .xlsx. Новый остаток = последний + наличка."""
    wb_data = load_workbook(config.CASHBOX_FILE, data_only=True)
    ws_data = wb_data.active

    last_balance = 0
    for row in range(ws_data.max_row, 0, -1):
        val = ws_data.cell(row=row, column=3).value
        if val is not None:
            last_balance = int(val)
            break

    new_balance = last_balance + cash_today

    wb = load_workbook(config.CASHBOX_FILE)
    ws = wb.active
    new_row = ws.max_row + 1
    ws.cell(row=new_row, column=1, value=format_date_ru(today))
    ws.cell(row=new_row, column=2, value="вечер")
    ws.cell(row=new_row, column=3, value=new_balance)
    wb.save(config.CASHBOX_FILE)

    return new_balance


def write_disinfection(today: date, admin_signature: str) -> dict:
    """
    Заполняет 3 строки журнала за today + вставляет подпись-картинку.
    Возвращает {'rows_filled': N, 'images_inserted': N}.
    """
    wb = load_workbook(config.DISINFECTION_FILE)
    ws = wb.active

    matching_rows = []
    for row_idx in range(2, ws.max_row + 1):
        parsed = _parse_journal_date(
            ws.cell(row=row_idx, column=2).value, today.year
        )
        if parsed == today:
            matching_rows.append(row_idx)

    while len(matching_rows) < 3:
        new_row = ws.max_row + 1
        ws.cell(row=new_row, column=2,
                value=f"{today.day}.{_month_short_ru(today.month)}")
        matching_rows.append(new_row)

    images_inserted = 0
    for idx, row_idx in enumerate(matching_rows[:3]):
        entry = config.DISINFECTION_TEMPLATE[idx]
        ws.cell(row=row_idx, column=1, value=idx + 1)
        ws.cell(row=row_idx, column=3, value=entry["object"])
        ws.cell(row=row_idx, column=4, value=entry["method"])
        ws.cell(row=row_idx, column=5, value=entry["agent"])
        ws.cell(row=row_idx, column=6, value=entry["amount"])
        ws.cell(row=row_idx, column=7, value=admin_signature)
        if _insert_signature_image(ws, row_idx, column=8,
                                    signature_name=admin_signature):
            images_inserted += 1

    wb.save(config.DISINFECTION_FILE)
    return {"rows_filled": len(matching_rows[:3]),
            "images_inserted": images_inserted}


def count_lates_this_month(today: date) -> dict[str, int]:
    """Опоздания мастеров с начала месяца до today."""
    wb = load_workbook(config.LATE_FILE, data_only=True)
    ws = wb.active

    month_start = today.replace(day=1)
    counts = {name: 0 for name in config.MASTERS_ORDER}

    for row in ws.iter_rows(min_row=2, values_only=True):
        if not row or not row[0]:
            continue
        raw_date = row[0]
        if isinstance(raw_date, datetime):
            row_date = raw_date.date()
        elif isinstance(raw_date, date):
            row_date = raw_date
        else:
            continue
        master = (row[1] or "").strip()
        if month_start <= row_date <= today and master in counts:
            counts[master] += 1

    return counts


def write_plans(today: date, masters: list[MasterStats]) -> None:
    lates = count_lates_this_month(today)
    masters_by_name = {m.name: m for m in masters}

    wb = load_workbook(config.PLANS_FILE)
    ws = wb.active
    ws["B2"] = today

    for idx, master_name in enumerate(config.MASTERS_ORDER):
        row = 3 + idx
        m = masters_by_name.get(master_name)

        # ВСЕГДА обновляем имя, план и опоздания — они "расчётные"
        ws.cell(row=row, column=2, value=master_name)
        ws.cell(row=row, column=4, value=config.MASTERS_PLAN[master_name])
        ws.cell(row=row, column=9, value=lates.get(master_name, 0))

        # Данные из API обновляем ТОЛЬКО если у мастера реально были 
        # записи за месяц. Иначе не трогаем — значит в Excel уже есть 
        # правильные значения с прошлого раза.
        if m is not None and (m.work_days > 0 or m.actual > 0):
            ws.cell(row=row, column=3, value=m.work_days)
            ws.cell(row=row, column=7, value=m.extras)
            ws.cell(row=row, column=8, value=m.sales)
            ws.cell(row=row, column=11, value=m.actual)

    wb.save(config.PLANS_FILE)