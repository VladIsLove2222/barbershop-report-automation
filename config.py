import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()


BASE_DIR = Path(r"")

CASHBOX_FILE = BASE_DIR / ".xlsx"
LATE_FILE = BASE_DIR / ".xlsx"
DISINFECTION_FILE = BASE_DIR / ".xlsx"
PLANS_FILE = BASE_DIR / ".xlsx"


SIGNATURES_DIR = BASE_DIR / "signatures"

# ==================== МАСТЕРА И ПЛАНЫ ====================
# Обновляется в начале каждого месяца.
# Порядок словаря определяет порядок строк в таблице планов (3-7).
MASTERS_PLAN = {
    "Мастер 1":  17800,
    "Мастер 2":  18000,
    "Мастер 3":  14300,
    "Мастер 4":  12500,
    "Матсре 5":  10000,
}
MASTERS_ORDER = list(MASTERS_PLAN.keys())

# ==================== УСЛУГИ-ДОПЫ ====================
# Точные названия доп-услуг из yclients.
# Сравнение идёт по полному совпадению title (регистр не важен).
EXTRA_SERVICES = [
    "Удаление волос воском",
    "Скрабирование кожи головы",
    "Уход за кожей лица",
]

# ==================== ДЕЗИНФЕКЦИЯ ====================
# Шаблон 3 ежедневных записей в журнале дезинфекции.
DISINFECTION_TEMPLATE = [
    {"object": "влажная уборка всех зон", "method": "протирание",
     "agent": "аламинол 5%", "amount": "450 мл"},
    {"object": "инструменты", "method": "замачивание",
     "agent": "аламинол 5%", "amount": "готовый раствор"},
    {"object": "влажная уборка всех зон", "method": "протирание",
     "agent": "аламинол 5%", "amount": "450 мл"},
]

# ==================== МАППИНГ ИМЁН ИЗ YCLIENTS ====================
# yclients хранит сотрудников как "Фамилия Имя", а в Excel у нас
# привычные сокращения. Скрипт переводит имена через этот словарь.
#
# Ключ   — имя из поля staff.name в ответе yclients API.
# Значение — имя из MASTERS_PLAN / MASTERS_ORDER.
#
# Если при работе скрипт встретит неизвестное имя — выдаст warning
# и не сможет сопоставить данные по этому мастеру.
YCLIENTS_TO_EXCEL_NAMES = {
    "Фамилия Имя":    "Сокращенное имя",   
    "Фамилия Имя":     "Сокращенное имя",         
    "Фамилия Имя":  "Сокращенное имя",         
    "Фамилия Имя":   "Сокращенное имя", 
    "Фамилия Имя":     "Сокращенное имя",         
     # Админы — их записи пропускаем без предупреждения
    "Фамилия Имя": None,
    "Фамилия Имя":   None,
    "Фамилия Имя":     None,
}

# Маппинг имени из yclients → подпись в журнале.
# Ключ — имя как отдаёт yclients в поле staff.name.
# Значение — формат подписи и имя PNG-файла в SIGNATURES_DIR.
ADMIN_SIGNATURES = {
    "Фамилия Имя":   "Сокращенное имя",
    "Фамилия Имя": "Сокращенное имя",
    "Фамилия Имя":     "Сокращенное имя",
}

# Короткие названия услуг для скобок в текстовом отчёте
EXTRA_SERVICE_SHORTNAMES = {
    "Удаление волос воском":     "воск",
    "Скрабирование кожи головы": "скраб",
    "Уход за кожей лица":        "уход",
}
# ==================== YCLIENTS API ====================
YCLIENTS_PARTNER_TOKEN = os.getenv("YCLIENTS_PARTNER_TOKEN", "")
YCLIENTS_USER_TOKEN = os.getenv("YCLIENTS_USER_TOKEN", "")
YCLIENTS_COMPANY_ID = int(os.getenv("YCLIENTS_COMPANY_ID", "0"))

YCLIENTS_BASE_URL = "https://api.yclients.com/api/v1"

# ==================== TELEGRAM (на будущее) ====================
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")
