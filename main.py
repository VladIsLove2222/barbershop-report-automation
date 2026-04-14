"""
Главный скрипт — финальная версия.
Полностью автоматизирует закрытие смены барбершопа.
"""
import time
from pathlib import Path
from datetime import date

import pyperclip
import config
from src.excel_screenshot import make_plans_screenshots, copy_image_to_clipboard
import tempfile
from src import excel_writer
from src.yclients_client import YclientsClient
from src.report_formatter import ShiftSummary, format_shift_report


def ask_int(prompt: str, default: int | None = None) -> int:
    hint = f" [{default}]" if default is not None else ""
    while True:
        raw = input(f"{prompt}{hint}: ").strip()
        if raw == "" and default is not None:
            return default
        try:
            return int(raw)
        except ValueError:
            print("  Ошибка: нужно целое число.")


def choose_admin() -> str:
    admins = list(config.ADMIN_SIGNATURES.values())
    print("Кто на смене:")
    for i, sig in enumerate(admins, 1):
        print(f"  {i}) {sig}")
    while True:
        raw = input("Номер: ").strip()
        try:
            idx = int(raw)
            if 1 <= idx <= len(admins):
                return admins[idx - 1]
        except ValueError:
            pass
        print("  Неверный номер.")


def main() -> None:
    today = date.today()
    print(f"=== Отчёт за {today.strftime('%d.%m.%Y')} ===\n")

    client = YclientsClient()

    # 1. Спрашиваем перевод и расходы заранее
    #    (нужны для расчёта остатка кассы перед записью)
    print("--- Дополнительные суммы ---")
    transfer_sber = ask_int("Перевод Сбером был?", default=0)
    expenses = ask_int("Расходы были?", default=0)
    print()

    # 2. Касса — тихо: наличка из API, остаток с учётом расходов
    cash = client.get_cash_today(today)
    net_cash = cash - expenses
    new_balance = excel_writer.write_cashbox(today, net_cash)

    # 3. Журнал дезинфекции
    print("--- Дезинфекция ---")
    admin = choose_admin()
    stats_disinf = excel_writer.write_disinfection(today, admin)
    print(f"  Журнал обновлён. Строк: {stats_disinf['rows_filled']}, "
          f"подписей: {stats_disinf['images_inserted']}.")
    if stats_disinf['images_inserted'] == 0:
        print(f"  Картинка {admin}.png не найдена в {config.SIGNATURES_DIR}")
    print()

    # 4. Планы из yclients (за месяц)
    print("--- Планы (загрузка из yclients) ---")
    try:
        stats_by_master = client.get_master_stats(today)
    except Exception as e:
        print(f"  ОШИБКА yclients: {e}")
        return

    print("  Данные за месяц:")
    for name in config.MASTERS_ORDER:
        m = stats_by_master[name]
        print(f"    {name}: дни={m.work_days}, допы={m.extras}, "
              f"продажи={m.sales}, факт={m.actual} ₽")

    excel_writer.write_plans(today, list(stats_by_master.values()))
    print("  Таблица планов обновлена.\n")

    # 5. Текстовый отчёт
    print("--- Текстовый отчёт ---")
    try:
        day_summary = client.get_today_summary(today)
    except Exception as e:
        print(f"  ОШИБКА получения сводки за день: {e}")
        return

    summary = ShiftSummary(
        report_date=today,
        revenue_total=day_summary["revenue_total"],
        cash=cash,                          # для отчёта берём приход, не net
        transfer_sberbank=transfer_sber,
        cashbox_balance=new_balance,
        sales_sum=day_summary["sales_sum"],
        extras_sum=day_summary["extras_sum"],
        extras_titles=day_summary["extras_titles"],
        expenses=expenses,
    )

    if day_summary["revenue_total"] < cash + transfer_sber:
        print("  ⚠ Выручка из yclients меньше, чем наличные + перевод.")
        print("    Проверь, все ли записи закрыты в системе.")

    report_text = format_shift_report(summary)
    print("\n" + "=" * 40)
    print("ТЕКСТ ОТЧЁТА:")
    print("=" * 40)
    print(report_text)
    print("=" * 40)

    # Сначала кладём скриншоты, потом текст —
    # текст окажется первым в Win+V (последнее копирование)
    print("\nДелаю скриншоты планов...")
    try:
        long_png, short_png = make_plans_screenshots(
            config.PLANS_FILE,
            Path(tempfile.gettempdir()) / "barbershop_screenshots",
        )
        copy_image_to_clipboard(short_png)
        time.sleep(0.3)
        copy_image_to_clipboard(long_png)
        time.sleep(0.3)
        print(f"  Скриншоты готовы: {long_png.parent}")
    except Exception as e:
        print(f"  Не удалось сделать скриншоты: {e}")

    # Текст копируем последним — он будет первым в Win+V
    pyperclip.copy(report_text)

    print("\n=== Готово. ===")
    print("Win+V → выбери: текст / длинная таблица / короткая таблица")


if __name__ == "__main__":
    main()
