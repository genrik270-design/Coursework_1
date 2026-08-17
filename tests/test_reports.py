import os
import json
import pandas as pd
import pytest
from src.reports import get_spending_by_category, save_report_to_file


def test_get_spending_by_category_success():
    """Тест успешной фильтрации расходов по категории за последние 3 месяца."""
    # Создаем тестовые данные (две транзакции подходят по дате, одна — слишком старая)
    data = {
        'Дата операции': ['2021-12-15 10:00:00', '2021-11-01 12:00:00', '2021-05-01 14:00:00'],
        'Категория': ['Супермаркеты', 'Супермаркеты', 'Супермаркеты'],
        'Сумма операции': [-500.0, -1200.0, -300.0]  # Расходы
    }
    df = pd.DataFrame(data)

    # Запускаем функцию отчета на дату конца декабря 2021 года
    result_df = get_spending_by_category(df, "Супермаркеты", "31.12.2021 23:59:59")

    # Должно остаться ровно 2 транзакции (майская отсекается, так как прошло больше 3 месяцев)
    assert len(result_df) == 2
    # Проверяем, что суммы расходов верны
    assert float(result_df.iloc[0]['Сумма операции']) == -500
    assert float(result_df.iloc[1]['Сумма операции']) == -1200


def test_get_spending_by_category_empty():
    """Тест работы отчета, если подходящих категорий или данных нет."""
    data = {
        'Дата операции': ['2021-12-15 10:00:00'],
        'Категория': ['Фастфуд'],
        'Сумма операции': [-150.0]
    }
    df = pd.DataFrame(data)

    # Ищем категорию, которой нет в диапазоне
    result_df = get_spending_by_category(df, "Супермаркеты", "31.12.2021 23:59:59")
    assert result_df.empty


def test_save_report_to_file_decorator(tmp_path):
    """Тест работы декоратора сохранения файла с использованием временной папки tmp_path."""
    # tmp_path — это встроенная фикстура pytest, создающая безопасную временную папку
    test_file = tmp_path / "test_report.json"

    # Оборачиваем тестовую мини-функцию нашим декоратором, передавая путь к временному файлу
    @save_report_to_file(filename=str(test_file))
    def sample_function():
        return pd.DataFrame([{"Категория": "Тест", "Сумма": -100}])

    # Вызываем обернутую функцию
    sample_function()

    # Проверяем, появился ли файл на диске во временной папке
    assert os.path.exists(test_file)

    # Читаем файл и проверяем корректность структуры записанного JSON
    with open(test_file, "r", encoding="utf-8") as f:
        saved_data = json.load(f)

    assert len(saved_data) == 1
    assert saved_data[0]["Категория"] == "Тест"
