import logging
import os
import pandas as pd
from typing import Any, Dict, List

os.makedirs("logs", exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler("logs/main.log", encoding="utf-8"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


def read_transactions_excel(file_path: str) -> List[Dict[str, Any]]:
    """Читает финансовые транзакции из Excel-файла и возвращает список словарей."""
    try:
        # Читаем файл Excel в объект DataFrame
        df = pd.read_excel(file_path)

        # Заменяем пустые ячейки (NaN) на None, чтобы с ними было удобно работать
        df = df.astype(object).where(pd.notnull(df), None)

        # Превращаем таблицу в список словарей
        transactions = df.to_dict(orient="records")
        return transactions

    except FileNotFoundError:
        print(f"Ошибка: Файл не найден по пути {file_path}")
        return []
    except Exception as e:
        print(f"Произошла ошибка при чтении файла: {e}")
        return []
