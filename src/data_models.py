
from dataclasses import dataclass, field
from datetime import date


@dataclass
class MasterStats:
    """Статистика одного мастера за месяц на текущую дату."""
    name: str
    work_days: int = 0      # полных рабочих дней с начала месяца
    extras: int = 0         # количество доп-услуг
    sales: int = 0          # количество продаж товаров
    actual: int = 0         # фактическая выручка за месяц
    lates: int = 0          # количество опозданий за месяц


@dataclass
class ShiftReport:
    """Полный отчёт за смену."""
    report_date: date
    cash_today: int                              # наличные за смену
    new_balance: int = 0                         # касса после обновления
    admin_signature: str = ""                    # подпись для журнала
    masters: list[MasterStats] = field(default_factory=list)
