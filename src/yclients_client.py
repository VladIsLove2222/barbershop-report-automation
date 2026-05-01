
from datetime import date
from typing import Any
import requests

import config
from src.data_models import MasterStats


class YclientsClient:
    """Тонкая обёртка над REST API yclients."""

    def __init__(self) -> None:
        self.base = config.YCLIENTS_BASE_URL
        self.cid = config.YCLIENTS_COMPANY_ID
        self.headers = {
            "Accept": "application/vnd.yclients.v2+json",
            "Authorization": (
                f"Bearer {config.YCLIENTS_PARTNER_TOKEN}, "
                f"User {config.YCLIENTS_USER_TOKEN}"
            ),
            "Content-Type": "application/json",
        }

    # ---------- низкий уровень ----------

    def _get(self, path: str, params: dict | None = None) -> dict:
        """GET-запрос с единообразной обработкой ошибок."""
        url = f"{self.base}{path}"
        r = requests.get(url, headers=self.headers, params=params, timeout=60)
        r.raise_for_status()
        return r.json()

    # ---------- сотрудники ----------

    def get_staff_map(self) -> dict[str, int]:
        """Возвращает {имя_yclients: staff_id} для всех сотрудников."""
        data = self._get(f"/company/{self.cid}/staff")["data"]
        return {s["name"]: s["id"] for s in data}

    # ---------- записи ----------

    def get_records(self, start: date, end: date) -> list[dict]:
        """
        Все записи за период [start..end] с постраничной подгрузкой.
        Одна страница — максимум 200 записей (лимит yclients).
        """
        all_records: list[dict] = []
        page = 1
        while True:
            payload = self._get(
                f"/records/{self.cid}",
                params={
                    "start_date": start.isoformat(),
                    "end_date": end.isoformat(),
                    "count": 200,
                    "page": page,
                },
            )
            chunk = payload.get("data", []) or []
            all_records.extend(chunk)
            if len(chunk) < 200:
                break
            page += 1
        return all_records

    def get_schedule_dates(self, staff_id: int, start: date, end: date, min_hours: float = 6.0) -> set[date]:
        """Возвращает даты из расписания где суммарно отработано >= min_hours."""
        url = (
            f"{self.base}/company/{self.cid}/staff/schedule"
            f"?start_date={start.isoformat()}&end_date={end.isoformat()}"
            f"&staff_ids[]={staff_id}"
        )
        r = requests.get(url, headers=self.headers, timeout=60)
        r.raise_for_status()
        data = r.json().get("data", []) or []
    
        result = set()
        for day in data:
            total_minutes = 0
            for slot in day.get("slots", []):
                fh, fm = map(int, slot["from"].split(":"))
                th, tm = map(int, slot["to"].split(":"))
                total_minutes += (th * 60 + tm) - (fh * 60 + fm)
            if total_minutes / 60 >= min_hours:
                result.add(date.fromisoformat(day["date"]))
        return result
    # ---------- агрегация ----------

    def get_master_stats(self, today: date) -> dict[str, MasterStats]:
        """
        Собирает статистику по каждому мастеру с 1-го числа месяца по today.
        Возвращает {excel_name: MasterStats}. Ключи — только те имена,
        которые есть в config.YCLIENTS_TO_EXCEL_NAMES.
        """
        month_start = today.replace(day=1)
        records = self.get_records(month_start, today)

        # Инициализируем пустую статистику для всех наших мастеров
        stats: dict[str, MasterStats] = {
            excel_name: MasterStats(name=excel_name)
            for excel_name in config.MASTERS_ORDER
        }
        # Для подсчёта рабочих дней — set уникальных дат на мастера
        work_dates: dict[str, set[date]] = {
            name: set() for name in config.MASTERS_ORDER
        }

        # Нормализуем EXTRA_SERVICES к нижнему регистру один раз
        extra_markers = [e.lower() for e in config.EXTRA_SERVICES]

        unknown_staff: set[str] = set()

        for rec in records:
            y_name = rec.get("staff", {}).get("name", "")
            if y_name in config.YCLIENTS_TO_EXCEL_NAMES:
                excel_name = config.YCLIENTS_TO_EXCEL_NAMES[y_name]
                if excel_name is None:
                    continue  # админы/управляющие — тихо пропускаем
            else:
                if y_name:
                    unknown_staff.add(y_name)
                continue
            if excel_name not in stats:
                continue

            m = stats[excel_name]
            rec_date_str = rec.get("date", "")[:10]  # '2026-04-12'
            try:
                rec_date = date.fromisoformat(rec_date_str)
            except ValueError:
                continue

            # Рабочий день (вариант Б) — любая запись, даже отменённая
            work_dates[excel_name].add(rec_date)

            # Фактическая выручка — клиент пришёл (attendance 1 или 2).
            # Пропускаем 0 (ожидается) и -1 (не пришёл).
            if rec.get("attendance") in (1, 2):
                # Услуги
                for srv in rec.get("services", []) or []:
                    m.actual += int(srv.get("cost_to_pay") or srv.get("cost") or 0)

                # Товары — тоже в фактическую выручку
                for gt in rec.get("goods_transactions", []) or []:
                    m.actual += int(gt.get("cost") or gt.get("amount") or 0)

                # Допы — точное совпадение
                for srv in rec.get("services", []) or []:
                    title = (srv.get("title") or "").strip().lower()
                    if title in extra_markers:
                        m.extras += 1

                # Продажи (количество товаров)
                m.sales += len(rec.get("goods_transactions", []) or [])

        # Заливаем рабочие дни в итоговую статистику
                # Стало:
        staff_map = self.get_staff_map()
        yclients_name_by_excel = {v: k for k, v in config.YCLIENTS_TO_EXCEL_NAMES.items() if v}
        
        for excel_name, dates_set in work_dates.items():
            y_name = yclients_name_by_excel.get(excel_name)
            staff_id = staff_map.get(y_name) if y_name else None
            if staff_id:
                schedule_dates = self.get_schedule_dates(staff_id, month_start, today)
                stats[excel_name].work_days = len(dates_set & schedule_dates)
            else:
                stats[excel_name].work_days = len(dates_set)

        if unknown_staff:
            print("\n[yclients_client] ВНИМАНИЕ: неизвестные имена из API:")
            for name in sorted(unknown_staff):
                print(f"  • '{name}' — добавь в config.YCLIENTS_TO_EXCEL_NAMES")

        return stats

    def get_today_summary(self, today: date) -> dict:
        """
        Сводка за сегодня для текстового отчёта.
        Возвращает dict:
          revenue_total   — выручка за день (только attendance 1 или 2)
          sales_sum       — сумма проданных товаров за день
          extras_sum      — сумма доп-услуг за день
          extras_titles   — список названий доп-услуг (для скобок в отчёте)
        """
        records = self.get_records(today, today)

        extra_markers = [e.lower() for e in config.EXTRA_SERVICES]

        revenue_total = 0
        sales_sum = 0
        extras_sum = 0
        extras_titles: list[str] = []

        for rec in records:
            if rec.get("attendance") not in (1, 2):
                continue

            for srv in rec.get("services", []) or []:
                cost = int(srv.get("cost_to_pay") or srv.get("cost") or 0)
                revenue_total += cost

                title = (srv.get("title") or "").strip()
                if title.lower() in extra_markers:
                    extras_sum += cost
                    extras_titles.append(title)

            for gt in rec.get("goods_transactions", []) or []:
                sales_sum += int(gt.get("cost") or gt.get("amount") or 0)

        return {
            "revenue_total": revenue_total,
            "sales_sum": sales_sum,
            "extras_sum": extras_sum,
            "extras_titles": extras_titles,
        }

    def get_cash_today(self, today: date) -> int:
        """
        Сумма наличных поступлений за сегодня.
        Берёт из /transactions, фильтрует по account.is_cash == True
        и положительной сумме (приход, не возврат).
        """
        payload = self._get(
            f"/transactions/{self.cid}",
            params={
                "start_date": today.isoformat(),
                "end_date": today.isoformat(),
                "count": 200,
            },
        )
        transactions = payload.get("data", []) or []

        cash_total = 0
        for tx in transactions:
            account = tx.get("account") or {}
            if account.get("is_cash"):
                amount = int(tx.get("amount") or 0)
                if amount > 0:  # только приход, возвраты не учитываем
                    cash_total += amount

        return cash_total    


    
