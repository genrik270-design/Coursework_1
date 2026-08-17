import os
import json
from datetime import datetime, timedelta
import pandas as pd
from src.utils import logger


# Декоратор для автоматического сохранения результата отчета в JSON-файл
def save_report_to_file(filename=None):
    def decorator(func):
        def wrapper(*args, **kwargs):
            # Вызываем саму функцию отчета
            result_df = func(*args, **kwargs)

            # Переводим результат DataFrame в список словарей для JSON
            result_dict = result_df.to_dict(orient="records")

            # Если имя файла не передано, генерируем автоматически по дате
            nonlocal filename
            if not filename:
                os.makedirs("reports", exist_ok=True)
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"reports/report_{timestamp}.json"

            # Сохраняем в файл
            with open(filename, "w", encoding="utf-8") as f:
                json.dump(result_dict, f, ensure_ascii=False, indent=2)

            logger.info(f"Отчет успешно сохранен в файл: {filename}")
            return result_df

        return wrapper

    return decorator


@save_report_to_file()
def get_spending_by_category(df: pd.DataFrame, category: str, date_str: str = None) -> pd.DataFrame:
    """
    Возвращает транзакции по заданной категории за последние 3 месяца от указанной даты.
    """
    if df.empty or 'Категория' not in df.columns or 'Дата операции' not in df.columns:
        return pd.DataFrame()

    # Если дата не передана, берем текущую дату
    if date_str:
        end_date = pd.to_datetime(date_str, dayfirst=True)
    else:
        end_date = pd.Timestamp.now()

    # Вычисляем дату начала периода (3 месяца назад)
    start_date = end_date - timedelta(days=90)

    # Преобразуем колонку дат в формат datetime для фильтрации
    df['Дата операции'] = pd.to_datetime(df['Дата операции'], dayfirst=True, errors='coerce')

    # Фильтруем по категории и по диапазону дат (только расходы, где сумма < 0)
    mask = (
            (df['Категория'].str.lower() == category.lower()) &
            (df['Дата операции'] >= start_date) &
            (df['Дата операции'] <= end_date) &
            (df['Сумма операции'] < 0)
    )

    filtered_df = df[mask].copy()

    # Форматируем дату обратно в строку перед выводом
    if not filtered_df.empty:
        filtered_df['Сумма операции'] = filtered_df['Сумма операции'].round().astype(int)

        filtered_df['Дата операции'] = filtered_df['Дата операции'].dt.strftime('%d.%m.%Y %H:%M:%S')

    return filtered_df
