import pandas as pd
from src.utils import read_transactions_excel
from src.views import get_main_page_response


def main() -> None:
    # Путь к нашему скачанному файлу
    path = "../data/operations.xlsx"

    print("Начинаем чтение транзакций...")
    data = read_transactions_excel(path)

    if data:
        print(f"Успешно прочитано транзакций: {len(data)}")
        print("Пример первой транзакции:")
        print(data[0])  # Выводим только первую строку для проверки

        # -----------------------------------------------------------------
        # Генерируем полную аналитику для Главной страницы (Задание 2)
        # -----------------------------------------------------------------
        print("\n" + "=" * 50)
        test_datetime = "2021-12-31 16:44:00"
        print(f"Генерируем JSON-ответ для Главной страницы на дату: {test_datetime}...")

        # Вызываем функцию из views.py
        df_transactions = pd.DataFrame(data)
        json_result = get_main_page_response(test_datetime, df_transactions)
        print(json_result)
        # -----------------------------------------------------------------
        # Генерируем Кастомный Отчет по Категории (Задание 3)
        # -----------------------------------------------------------------
        print("\n" + "=" * 50)
        print("Генерируем отчет по категории 'Супермаркеты' за 3 месяца...")

        from src.reports import get_spending_by_category
        # Превращаем прочитанные данные обратно в DataFrame для функции отчета
        df_for_report = pd.DataFrame(data)

        # Запускаем генерацию отчета на дату конца декабря 2021 года
        report_df = get_spending_by_category(df_for_report, "Супермаркеты", "31.12.2021 23:59:59")

        print(f"Найдено транзакций для отчета: {len(report_df)}")
        if not report_df.empty:
            print("Пример транзакции из отчета:")
            print(report_df.head(1).to_dict(orient="records"))

    else:
        print("Не удалось прочитать данные.")

        # -----------------------------------------------------------------
        # Тестируем Сервис: Выгодные категории кешбэка (Задание 4)
        # -----------------------------------------------------------------
        print("\n" + "=" * 50)
        print("Анализ выгодных категорий повышенного кешбэка за декабрь 2021...")

        from src.services import get_cashback_category_analysis

        # Передаем исходный список словарей data, год и месяц
        cashback_json = get_cashback_category_analysis(data, 2021, 12)
        print(cashback_json)


if __name__ == "__main__":
    main()
