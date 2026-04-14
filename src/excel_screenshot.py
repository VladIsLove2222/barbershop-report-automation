"""
Скриншоты диапазонов из Excel-файла через COM-автоматизацию (Windows + MS Excel).
Возвращает PIL.Image, готовый к копированию в буфер обмена.
"""
from pathlib import Path
import io
import time

import win32com.client as win32
from PIL import Image, ImageWin
import win32clipboard


def _excel_range_to_png(file_path: Path, sheet_name: str | None,
                        cell_range: str, output_png: Path) -> Path:
    """
    Открывает Excel, выделяет диапазон, копирует как картинку,
    сохраняет в PNG.
    """
    excel = win32.gencache.EnsureDispatch("Excel.Application")
    excel.Visible = False
    excel.DisplayAlerts = False

    wb = None
    try:
        wb = excel.Workbooks.Open(str(file_path), ReadOnly=True)
        ws = wb.Worksheets(sheet_name) if sheet_name else wb.ActiveSheet
        rng = ws.Range(cell_range)

        # CopyPicture: 1 = xlScreen, 2 = xlBitmap
        rng.CopyPicture(Format=2)
        time.sleep(0.3)  # дать буферу прийти в себя

        # Достаём из буфера обмена через PIL
        img = _grab_image_from_clipboard()
        if img is None:
            raise RuntimeError("Не удалось получить картинку из буфера Excel")

        img.save(output_png, "PNG")
        return output_png
    finally:
        if wb is not None:
            wb.Close(SaveChanges=False)
        excel.Quit()


def _grab_image_from_clipboard() -> Image.Image | None:
    """Достаёт картинку из системного буфера в PIL.Image."""
    win32clipboard.OpenClipboard()
    try:
        if win32clipboard.IsClipboardFormatAvailable(win32clipboard.CF_DIB):
            data = win32clipboard.GetClipboardData(win32clipboard.CF_DIB)
            stream = io.BytesIO()
            # CF_DIB не содержит BMP-заголовка — добавляем его
            stream.write(b"BM" + (len(data) + 14).to_bytes(4, "little") +
                         b"\x00\x00\x00\x00" + (54).to_bytes(4, "little"))
            stream.write(data)
            stream.seek(0)
            return Image.open(stream).convert("RGB")
    finally:
        win32clipboard.CloseClipboard()
    return None


def make_plans_screenshots(plans_file: Path, out_dir: Path) -> tuple[Path, Path]:
    """
    Делает 2 скриншота из подсчета планов:
      long  — диапазон B2:K7 (с общим планом и фактом)
      short — диапазон B2:I7 (без последних 2 столбцов)
    Возвращает (long_path, short_path).
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    long_png = out_dir / "plans_long.png"
    short_png = out_dir / "plans_short.png"

    _excel_range_to_png(plans_file, None, "B2:K7", long_png)
    _excel_range_to_png(plans_file, None, "B2:I7", short_png)

    return long_png, short_png


def copy_image_to_clipboard(png_path: Path) -> None:
    """Кладёт PNG в системный буфер как картинку."""
    img = Image.open(png_path).convert("RGB")
    output = io.BytesIO()
    img.save(output, "BMP")
    data = output.getvalue()[14:]  # отрезаем BMP-заголовок, остаётся DIB
    output.close()

    win32clipboard.OpenClipboard()
    try:
        win32clipboard.EmptyClipboard()
        win32clipboard.SetClipboardData(win32clipboard.CF_DIB, data)
    finally:
        win32clipboard.CloseClipboard()
