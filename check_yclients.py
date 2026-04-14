"""
Проверочный скрипт: убеждаемся, что токены yclients рабочие.
Запуск: python check_yclients.py

Делает один безопасный GET-запрос — список сотрудников филиала.
"""
import sys
import requests

import config


def main() -> int:
    if not config.YCLIENTS_PARTNER_TOKEN:
        print("ERROR: YCLIENTS_PARTNER_TOKEN не задан в .env")
        return 1
    if not config.YCLIENTS_USER_TOKEN:
        print("ERROR: YCLIENTS_USER_TOKEN не задан в .env")
        return 1
    if not config.YCLIENTS_COMPANY_ID:
        print("ERROR: YCLIENTS_COMPANY_ID не задан в .env")
        return 1

    headers = {
        "Accept": "application/vnd.yclients.v2+json",
        "Authorization": (
            f"Bearer {config.YCLIENTS_PARTNER_TOKEN}, "
            f"User {config.YCLIENTS_USER_TOKEN}"
        ),
        "Content-Type": "application/json",
    }

    url = f"{config.YCLIENTS_BASE_URL}/company/{config.YCLIENTS_COMPANY_ID}/staff"
    print(f"Запрос: GET {url}")

    try:
        response = requests.get(url, headers=headers, timeout=10)
    except requests.RequestException as e:
        print(f"ERROR: сеть не отвечает — {e}")
        return 2

    print(f"Статус: {response.status_code}")

    if response.status_code == 200:
        data = response.json()
        staff = data.get("data", [])
        print(f"\nУСПЕХ. Найдено сотрудников: {len(staff)}")
        print("\nСписок (имя — должность):")
        for s in staff:
            name = s.get("name", "?")
            specialization = s.get("specialization", "?")
            print(f"  • {name} — {specialization}")
        return 0
    elif response.status_code == 401:
        print("\nERROR 401: токены неверные.")
        print("Проверь YCLIENTS_PARTNER_TOKEN и YCLIENTS_USER_TOKEN в .env")
        return 3
    elif response.status_code == 403:
        print("\nERROR 403: токены ок, но прав не хватает.")
        print("Проверь, что в кабинете yclients включены права:")
        print("  • Доступ к разделу Сотрудники")
        return 4
    else:
        print(f"\nНеожиданный статус: {response.status_code}")
        print(f"Ответ: {response.text[:500]}")
        return 5


if __name__ == "__main__":
    sys.exit(main())
