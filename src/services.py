import json
import re
from typing import List, Dict, Any
from datetime import datetime
import pandas as pd
from src.utils import logger


def get_welcome_message(dt_obj: datetime) -> str:
    """Возвращает приветствие в зависимости от времени суток."""
    hour = dt_obj.hour
    if 5 <= hour < 12:
        return "Доброе утро"
    elif 12 <= hour < 18:
        return "Добрый день"
    elif 18 <= hour < 23:
        return "Добрый вечер"
    else:
        return "Доброй ночи"


def get_cards_analytics(df: pd.DataFrame) -> list:
    """Расчет расходов и кешбэка по картам (суммы округлены до целых)."""
    try:
        if df.empty or 'Сумма операции' not in df.columns or 'Номер карты' not in df.columns:
            return []

        expenses = df[df['Сумма операции'] < 0].copy()
        expenses['Сумма операции'] = expenses['Сумма операции'].abs()

        grouped = expenses.groupby('Номер карты')['Сумма операции'].sum().reset_index()

        cards_list = []
        for _, row in grouped.iterrows():
            card_str = str(row['Номер карты'])
            card = card_str[-4:] if len(card_str) >= 4 else card_str

            # Округляем общую сумму расходов до целого числа
            total_spent = int(round(float(row['Сумма операции'])))
            cashback = int(total_spent // 100)

            cards_list.append({
                "last_four": card,
                "total_spent": total_spent,  # Теперь целое число
                "cashback": cashback
            })
        return cards_list
    except Exception as e:
        logger.error(f"Ошибка при расчете аналитики по картам: {e}")
        return []


def get_top_transactions(df: pd.DataFrame) -> list:
    """Топ-5 транзакций по сумме платежа (суммы округлены до целых)."""
    try:
        if df.empty or 'Сумма операции' not in df.columns:
            return []

        expenses = df[df['Сумма операции'] < 0].copy()
        expenses['abs_amount'] = expenses['Сумма операции'].abs()

        top_5 = expenses.sort_values(by='abs_amount', ascending=False).head(5)

        result = []
        for _, row in top_5.iterrows():
            date_val = row.get('Дата операции', '')
            if isinstance(date_val, pd.Timestamp):
                date_str = date_val.strftime('%d.%m.%Y')
            else:
                date_str = str(date_val).split()[0] if date_val else ''

            result.append({
                "date": date_str,
                # Округляем сумму конкретной транзакции до целого числа
                "amount": int(round(float(row['Сумма операции']))),  # Теперь целое число
                "category": row.get('Категория', 'Разное'),
                "description": row.get('Описание', '')
            })
        return result
    except Exception as e:
        logger.error(f"Ошибка при поиске топ-5 транзакций: {e}")
        return []


def get_cashback_category_analysis(data: list, year: int, month: int) -> str:
    """
    Анализирует выгодность категорий повышенного кешбэка за указанный год и месяц.
    Использует элементы функционального программирования (filter, map).
    Суммы округляются до целых чисел.
    """
    if not data:
        return json.dumps({}, ensure_ascii=False)

    # 1. Функциональная фильтрация транзакций по году, месяцу и наличию расхода (Сумма операции < 0)
    def is_target_transaction(tx):
        try:
            # Парсим дату транзакции. Учитываем, что она может быть строкой или Timestamp
            date_val = tx.get('Дата операции')
            if not date_val:
                return False

            # Превращаем в строку для единообразия и забираем только дату YYYY-MM-DD
            date_str = str(date_val).split()[0]

            # Определяем разделитель дат (- или .)
            if '.' in date_str:
                tx_date = datetime.strptime(date_str, '%d.%m.%Y')
            else:
                tx_date = datetime.strptime(date_str, '%Y-%m-%d')

            amount = float(tx.get('Сумма операции', 0))
            category = tx.get('Категория')

            return tx_date.year == year and tx_date.month == month and amount < 0 and pd.notna(category)
        except (ValueError, TypeError):
            return False

    # Применяем встроенную функцию filter()
    filtered_transactions = list(filter(is_target_transaction, data))

    # 2. Вычисляем кешбэк по категориям
    # Для повышенного кешбэка обычно закладывают логику (например, 5% или стандартный 1%, возьмем 1% как в ТЗ ранее)
    # Посчитаем общую сумму трат по каждой категории с помощью словаря
    category_totals = {}
    for tx in filtered_transactions:
        category = tx.get('Категория')
        amount = abs(float(tx.get('Сумма операции', 0)))
        category_totals[category] = category_totals.get(category, 0) + amount

    # 3. Функциональное преобразование (map) сумм в округленный кешбэк (1 рубль на 100 рублей трат)
    # Превращаем обратно в словарь результатов согласно требуемому JSON формату
    analysis_result = {
        category: int(round(total_spent // 100))
        for category, total_spent in category_totals.items()
        if int(round(total_spent // 100)) > 0
    }

    # Возвращаем строго JSON-строку по ТЗ
    return json.dumps(analysis_result, ensure_ascii=False, indent=2)


# 1. СЕРВИС: Инвесткопилка
def investment_bank(month: str, transactions: List[Dict[str, Any]], limit: int) -> float:
    """
    Рассчитывает сумму, отложенную в Инвесткопилку за указанный месяц (YYYY-MM)
    на основе шага округления (limit).
    """
    try:
        total_saved = 0.0
        for tx in transactions:
            date_val = tx.get('Дата операции')
            if not date_val:
                continue

            # Приводим дату к формату YYYY-MM для сравнения
            tx_date_str = str(date_val).split()[0]
            if '-' in tx_date_str:
                tx_month = tx_date_str[:7]  # Получаем YYYY-MM из YYYY-MM-DD
            else:
                dt = datetime.strptime(tx_date_str, '%d.%m.%Y')
                tx_month = dt.strftime('%Y-%m')

            if tx_month != month:
                continue

            # Берем только расходы (отрицательные суммы)
            amount = float(tx.get('Сумма операции', 0))
            if amount >= 0:
                continue

            abs_amount = abs(amount)

            # Если трата уже кратна лимиту, в копилку идет 0
            if abs_amount % limit == 0:
                continue

            # Вычисляем сумму округления в большую сторону
            rounded_amount = ((abs_amount // limit) + 1) * limit
            saved = rounded_amount - abs_amount
            total_saved += saved

        return round(total_saved, 2)
    except Exception as e:
        logger.error(f"Ошибка в сервисе Инвесткопилка: {e}")
        return 0.0


# 2. СЕРВИС: Простой поиск
def search_transactions(query: str, transactions: List[Dict[str, Any]]) -> str:
    """
    Возвращает JSON-ответ со всеми транзакциями,
    содержащими поисковый запрос в описании или категории (без учета регистра).
    """
    if not query:
        return json.dumps([], ensure_ascii=False)

    query_lower = query.lower()
    result = []

    for tx in transactions:
        category = str(tx.get('Категория', '')).lower()
        description = str(tx.get('Описание', '')).lower()

        if query_lower in category or query_lower in description:
            # Преобразуем Timestamp в строку перед выдачей в JSON, если это необходимо
            tx_clean = tx.copy()
            if isinstance(tx_clean.get('Дата операции'), pd.Timestamp):
                tx_clean['Дата операции'] = tx_clean['Дата операции'].strftime('%d.%m.%Y %H:%M:%S')
            result.append(tx_clean)

    return json.dumps(result, ensure_ascii=False, indent=2)


# 3. СЕРВИС: Поиск по телефонным номерам
def search_phone_transactions(transactions: List[Dict[str, Any]]) -> str:
    """
    Возвращает JSON со всеми транзакциями, содержащими в описании мобильные номера.
    """
    # Регулярное выражение для поиска российских номеров (например: +7 921 11-22-33 или +7 995 555-55-55)
    phone_pattern = re.compile(r'\+7\s?\d{3}\s?\d{3}-?\d{2}-?\d{2}|\+7\s?\d{3}\s?\d{2}-?\d{2}-?\d{2}')
    result = []

    for tx in transactions:
        description = str(tx.get('Описание', ''))
        if phone_pattern.search(description):
            tx_clean = tx.copy()
            if isinstance(tx_clean.get('Дата операции'), pd.Timestamp):
                tx_clean['Дата операции'] = tx_clean['Дата операции'].strftime('%d.%m.%Y %H:%M:%S')
            result.append(tx_clean)

    return json.dumps(result, ensure_ascii=False, indent=2)


# 4. СЕРВИС: Поиск переводов физическим лицам
def search_personal_transfers(transactions: List[Dict[str, Any]]) -> str:
    """
    Возвращает JSON со всеми транзакциями переводов физлицам.
    Категория — 'Переводы', в описании есть Имя и Первая буква фамилии с точкой (Валерий А.).
    """
    # Регулярное выражение: Слово с заглавной буквы (Имя), пробел, заглавная буква и точка (Инициал)
    transfer_pattern = re.compile(r'[А-ЯЁ][а-яё]+\s[А-ЯЁ]\.')
    result = []

    for tx in transactions:
        category = str(tx.get('Категория', ''))
        description = str(tx.get('Описание', ''))

        if category == 'Переводы' and transfer_pattern.search(description):
            tx_clean = tx.copy()
            if isinstance(tx_clean.get('Дата операции'), pd.Timestamp):
                tx_clean['Дата операции'] = tx_clean['Дата операции'].strftime('%d.%m.%Y %H:%M:%S')
            result.append(tx_clean)

    return json.dumps(result, ensure_ascii=False, indent=2)
