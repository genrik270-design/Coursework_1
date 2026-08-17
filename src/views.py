import csv
import json
import os
from datetime import datetime, timedelta

import pandas as pd
import requests

from src.services import (
    get_cards_analytics,
    get_top_transactions,
    get_welcome_message
)
from src.utils import logger

# Путь к файлу настроек
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SETTINGS_FILE = os.path.join(BASE_DIR, 'user_settings.json')


def load_user_settings():
    """Загружает список валют и акций из файла конфигурации."""
    if not os.path.exists(SETTINGS_FILE):
        return {
            "user_currencies": ["USD", "EUR"],
            "user_stocks": ["AAPL", "AMZN", "GOOGL", "MSFT", "TSLA"]
        }
    with open(SETTINGS_FILE, 'r', encoding='utf-8') as f:
        return json.load(f)


def get_date_range(date_str):
    """Принимает дату в формате 'DD.MM.YYYY' и возвращает диапазон."""
    end_date = datetime.strptime(date_str, '%d.%m.%Y')
    start_date = end_date.replace(day=1)
    return start_date, end_date


def fetch_currency_data(start_date, end_date, currencies):
    """Получает архивные курсы валют ЦБ РФ за указанный период (без зависаний)."""
    currency_history = {curr: [] for curr in currencies}

    current_date = datetime(start_date.year, start_date.month, start_date.day)
    target_end = datetime(end_date.year, end_date.month, end_date.day)

    while current_date <= target_end:
        date_req = current_date.strftime('%Y/%m/%d')
        url = f"https://cbr-xml-daily.ru{date_req}/daily_json.js"

        try:
            response = requests.get(url, timeout=2)
            if response.status_code == 200:
                data = response.json()
                valute_data = data.get('Valute', {})

                for curr in currencies:
                    if curr in valute_data:
                        currency_history[curr].append({
                            "date": current_date.strftime('%d.%m.%Y'),
                            "rate": valute_data[curr]['Value']
                        })
        except requests.RequestException:
            pass

        current_date += timedelta(days=1)

    return currency_history


def fetch_stock_data(start_date, end_date, stocks):
    """Получает исторические данные акций из Yahoo Finance за период."""
    stock_history = {ticker: [] for ticker in stocks}
    period1 = int(start_date.timestamp())
    period2 = int(end_date.timestamp()) + 86400

    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
    }

    for ticker in stocks:
        url = f"https://yahoo.com{ticker}?period1={period1}&period2={period2}&interval=1d&events=history"

        try:
            response = requests.get(url, headers=headers, timeout=2)
            if response.status_code == 200:
                decoded_content = response.content.decode('utf-8')
                cr = csv.reader(decoded_content.splitlines(), delimiter=',')
                next(cr)

                for row in cr:
                    if len(row) >= 5:
                        date_obj = datetime.strptime(row, '%Y-%m-%d')
                        stock_history[ticker].append({
                            "date": date_obj.strftime('%d.%m.%Y'),
                            "close_price": float(row)
                        })
        except (requests.RequestException, ValueError):
            continue

    return stock_history


def get_main_page_response(date_time_str: str, df: pd.DataFrame) -> str:
    """
    Главная функция для генерации JSON-ответа страницы «Главная».
    Принимает формат YYYY-MM-DD HH:MM:SS и уже готовый DataFrame с транзакциями.
    """
    try:
        dt_obj = datetime.strptime(date_time_str, "%Y-%m-%d %H:%M:%S")
        logger.info(f"Запрос главной страницы на дату: {date_time_str}")
    except ValueError:
        logger.error(f"Неверный формат даты-времени: {date_time_str}")
        return json.dumps({"error": "Неверный формат. Используйте YYYY-MM-DD HH:MM:SS"}, ensure_ascii=False)

    start_date = datetime(dt_obj.year, dt_obj.month, 1)
    end_date = datetime(dt_obj.year, dt_obj.month, dt_obj.day)

    if not df.empty and 'Дата операции' in df.columns:
        df_copy = df.copy()
        df_copy['Дата операции'] = pd.to_datetime(df_copy['Дата операции'], dayfirst=True, errors='coerce')
        mask = (df_copy['Дата операции'] >= start_date) & (df_copy['Дата операции'] <= end_date)
        df_filtered = df_copy[mask]
    else:
        df_filtered = pd.DataFrame(
            columns=['Дата операции', 'Номер карты', 'Сумма операции', 'Категория', 'Описание']
        )

    settings = load_user_settings()
    currencies = settings.get("user_currencies", ["USD", "EUR"])
    stocks = settings.get("user_stocks", ["AAPL", "MSFT"])

    response_data = {
        "greeting": get_welcome_message(dt_obj),
        "cards": get_cards_analytics(df_filtered),
        "top_transactions": get_top_transactions(df_filtered),
        "currencies": fetch_currency_data(start_date, end_date, currencies),
        "stocks": fetch_stock_data(start_date, end_date, stocks)
    }

    return json.dumps(response_data, indent=2, ensure_ascii=False)
