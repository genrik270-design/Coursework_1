import pandas as pd
import json
from unittest.mock import patch, MagicMock
from datetime import datetime
import pytest
from src.views import get_date_range, get_main_page_response, fetch_currency_data


def test_get_date_range_success():
    """Тест успешного определения диапазона дат."""
    start, end = get_date_range("20.05.2020")
    assert start.strftime('%d.%m.%Y') == "01.05.2020"
    assert end.strftime('%d.%m.%Y') == "20.05.2020"


def test_get_date_range_invalid_format():
    """Тест на генерацию ошибки при неверном формате даты."""
    with pytest.raises(ValueError):
        get_date_range("2020-05-20")


def test_get_main_page_response_invalid_date():
    """Тест возврата JSON-ошибки при некорректной дате."""
    response_json = get_main_page_response("broken_date", pd.DataFrame())
    data = json.loads(response_json)

    assert "error" in data
    assert "Неверный формат" in data["error"]

@patch('requests.get')
def test_fetch_currency_data_mocked(mock_get):
    """Тест получения валют с подменой ответа сервера (Mock)."""
    fake_response = MagicMock()
    fake_response.status_code = 200
    fake_response.json.return_value = {
        "Valute": {
            "USD": {"Value": 74.50}
        }
    }
    mock_get.return_value = fake_response

    start = datetime(2020, 5, 1)
    end = datetime(2020, 5, 1)
    result = fetch_currency_data(start, end, ["USD"])

    assert "USD" in result
    assert len(result["USD"]) == 1
    assert result["USD"][0]["rate"] == 74.50
