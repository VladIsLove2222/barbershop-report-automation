"""Форматирование отчёта смены для Telegram."""
import config
from datetime import date
from dataclasses import dataclass


@dataclass
class ShiftSummary:
    report_date: date
    revenue_total: int
    cash: int
    transfer_sberbank: int
    cashbox_balance: int     # уже с учётом расходов
    sales_sum: int
    extras_sum: int
    extras_titles: list[str]
    expenses: int


def format_shift_report(s: ShiftSummary) -> str:
    """Текст отчёта смены.

    Правила:
      Безнал   = Выручка − Наличка − Перевод
      Терминал = Безнал, если перевод 0
                 Безнал − Перевод, если перевод != 0
      Сумма в кассе передана уже уменьшенной на расходы (логика в main.py).
    """
    cashless = s.revenue_total - s.cash - s.transfer_sberbank

    if s.transfer_sberbank == 0:
        terminal = cashless
    else:
        terminal = cashless - s.transfer_sberbank

    extras_str = ""
    if s.extras_titles:
        uniq = []
        for t in s.extras_titles:
            short = config.EXTRA_SERVICE_SHORTNAMES.get(t, t)
            if short not in uniq:
                uniq.append(short)
        extras_str = " (" + ") (".join(uniq) + ")"

    lines = [
        f"{s.report_date.strftime('%d.%m')}",
        f"Выручка-{s.revenue_total}",
        f"Наличными-{s.cash}",
        f"Безнал (терминал+кр код+ сбер)-{cashless}",
        f"Терминал-{terminal}",
        f"Переводом (Сбербанк)-{s.transfer_sberbank}",
        f"Сумма в касса- {s.cashbox_balance}",
        f"Продажи-{s.sales_sum}",
        f"Сумма доп-{s.extras_sum}{extras_str}",
        f"Расходы: {s.expenses}",
    ]
    return "\n".join(lines)
