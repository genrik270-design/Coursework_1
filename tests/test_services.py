import json
from datetime import datetime
import pandas as pd

# Полный список импортируемых функций из модуля services
from src.services import (
    get_welcome_message,
    get_cards_analytics,
    get_top_transactions,
    get_cashback_category_analysis,
    investment_bank,
    search_transactions,
    search_phone_transactions,
    search_personal_transfers
)


def test_get_welcome_message():
    """Тестирование правильности смены приветствий по времени суток."""
    assert get_welcome_message(datetime(2020, 5, 20, 9, 0, 0)) == "Доброе утро"
    assert get_welcome_message(datetime(2020, 5, 20, 15, 0, 0)) == "Добрый день"
    assert get_welcome_message(datetime(2020, 5, 20, 20, 0, 0)) == "Добрый вечер"
    assert get_welcome_message(datetime(2020, 5, 20, 2, 0, 0)) == "Доброй ночи"


def test_get_cards_analytics():
    """Тест расчета общей суммы расходов и кешбэка по картам с русскими колонками."""
    # Создаем тестовый датафрейм с новыми русскими названиями колонок
    data = {
        'Номер карты': ['*1111', '*1111', '*2222'],
        'Сумма операции': [-1050.0, -200.0, -500.0],  # Траты (отрицательные значения)
        'Дата операции': ['2020-05-02', '2020-05-03', '2020-05-04']
    }
    df = pd.DataFrame(data)
    result = get_cards_analytics(df)

    # Проверяем, что посчитались обе карты
    assert len(result) == 2

    # Ищем в результатах карту 1111
    card_1111 = next(c for c in result if c['last_four'] == '1111')
    # Сумма расходов: 1050 + 200 = 1250
    assert card_1111['total_spent'] == 1250
    # Кешбэк: 1250 // 100 = 12 рублей
    assert card_1111['cashback'] == 12


def test_get_top_transactions():
    """Тест выбора топ-5 самых крупных платежей с русскими колонками."""
    data = {
        'Дата операции': [pd.Timestamp('2020-05-01')] * 6,
        'Сумма операции': [-100, -5000, -200, -10000, -50, -300],  # 6 разных расходов
        'Категория': ['Супермаркеты'] * 6,
        'Описание': ['Покупка'] * 6
    }
    df = pd.DataFrame(data)
    result = get_top_transactions(df)

    # Должно вернуться строго максимум 5 транзакций
    assert len(result) == 5
    # Первой должна идти самая крупная по модулю транзакция (-10000.0)
    assert result[0]['amount'] == -10000
    assert result[0]['category'] == 'Супермаркеты'


def test_get_cashback_category_analysis():
    """Тест анализа выгодности категорий повышенного кешбэка."""
    # Тестовые транзакции: 2 подходят (декабрь 2021), 1 не подходит (другой месяц)
    test_data = [
        {
            "Дата операции": "15.12.2021 10:00:00",
            "Категория": "Супермаркеты",
            "Сумма операции": -5000.0
        },
        {
            "Дата операции": "20.12.2021 12:00:00",
            "Категория": "Супермаркеты",
            "Сумма операции": -1500.0
        },
        {
            "Дата операции": "01.11.2021 14:00:00",
            "Категория": "Фастфуд",
            "Сумма операции": -300.0
        }
    ]

    # Вызываем сервис для декабря 2021 года
    response_json = get_cashback_category_analysis(test_data, 2021, 12)

    # Парсим итоговый JSON-ответ
    import json
    result = json.loads(response_json)

    # Проверяем структуру ответа
    assert "Супермаркеты" in result
    assert "Фастфуд" not in result  # Ноябрьская транзакция должна отсечься

    # Проверяем сумму кешбэка: (5000 + 1500) // 100 = 65
    assert result["Супермаркеты"] == 65


def test_investment_bank():
    """Тест округления расходов для Инвесткопилки."""
    test_txs = [
        {"Дата операции": "2021-12-15", "Сумма операции": -1712.0},  # До 1750 (limit 50) -> отложит 38
        {"Дата операции": "2021-12-20", "Сумма операции": -1500.0},  # Кратная сумма -> отложит 0
        {"Дата операции": "2021-11-01", "Сумма операции": -200.0}    # Другой месяц -> пропустит
    ]
    # Тестируем шаг 50 рублей за декабрь 2021
    assert investment_bank("2021-12", test_txs, 50) == 38.0

def test_search_transactions():
    """Тест простого поиска по категории и описанию."""
    test_txs = [
        {"Категория": "Супермаркеты", "Описание": "Покупка продуктов"},
        {"Категория": "Фастфуд", "Описание": "Макдоналдс ресторан"},
    ]
    res_json = search_transactions("продукт", test_txs)
    import json
    res = json.loads(res_json)
    assert len(res) == 1
    assert res[0]["Категория"] == "Супермаркеты"

def test_search_phone_transactions():
    """Тест регулярного выражения поиска транзакций с номерами телефонов."""
    test_txs = [
        {"Описание": "Перевод по номеру +7 921 11-22-33"},
        {"Описание": "Обычная покупка в магазине"}
    ]
    res = json.loads(search_phone_transactions(test_txs))
    assert len(res) == 1
    assert "+7 921 11-22-33" in res[0]["Описание"]

def test_search_personal_transfers():
    """Тест регулярного выражения поиска переводов физлицам."""
    test_txs = [
        {"Категория": "Переводы", "Описание": "Валерий А."},
        {"Категория": "Переводы", "Описание": "Оплата ЖКХ"},
        {"Категория": "Супермаркеты", "Описание": "Сергей З."} # Категория не 'Переводы'
    ]
    res = json.loads(search_personal_transfers(test_txs))
    assert len(res) == 1
    assert res[0]["Описание"] == "Валерий А."