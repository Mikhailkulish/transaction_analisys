import pytest
import json
import os
from datetime import datetime
from unittest.mock import patch, Mock
import sys

# Добавляем путь для импорта
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from views import main_info


@pytest.fixture
def mock_utils_functions():
    """Фикстура для мока всех функций из utils"""
    with patch('views.get_time_for_greeting') as mock_greeting:
        with patch('views.get_data_time') as mock_date_range:
            with patch('views.get_path_and_period') as mock_period:
                with patch('views.get_card_with_spend') as mock_card:
                    with patch('views.get_top_transactions') as mock_top:
                        with patch('views.get_currency') as mock_currency:
                            with patch('views.get_stock') as mock_stock:
                                yield {
                                    'greeting': mock_greeting,
                                    'date_range': mock_date_range,
                                    'period': mock_period,
                                    'card': mock_card,
                                    'top': mock_top,
                                    'currency': mock_currency,
                                    'stock': mock_stock
                                }


@pytest.fixture
def sample_dataframe():
    """Фикстура с примером DataFrame"""
    import pandas as pd
    return pd.DataFrame({
        "Дата операции": ["15.01.2024 10:30:00", "20.01.2024 15:45:00"],
        "Сумма операции": [-1000.50, -2500.00],
        "Категория": ["Супермаркеты", "Аптеки"],
        "Номер карты": ["****1234", "****5678"]
    })


def test_main_info_success(mock_utils_functions, sample_dataframe) -> None:
    """Тест успешного выполнения main_info"""
    # Настраиваем моки
    mock_utils_functions['greeting'].return_value = "Добрый день"
    mock_utils_functions['date_range'].return_value = ["01.01.2024 00:00:00", "15.01.2024 10:30:00"]
    mock_utils_functions['period'].return_value = sample_dataframe
    mock_utils_functions['card'].return_value = [
        {"last_digits": "1234", "total_spent": -1000.50, "cashback": 10}
    ]
    mock_utils_functions['top'].return_value = [
        {"date": "2024-01-15", "amount": "-1000.50", "category": "Супермаркеты", "description": "Покупка"}
    ]
    mock_utils_functions['currency'].return_value = [
        {"currency": "USD", "rate": "91.5"},
        {"currency": "EUR", "rate": "99.8"}
    ]
    mock_utils_functions['stock'].return_value = [
        {"stock": "SBER", "price": 280.50},
        {"stock": "GAZP", "price": 160.75}
    ]

    with patch('os.path.dirname', return_value='/fake/path/src'):
        with patch('os.path.abspath', return_value='/fake/path/src'):
            result = main_info("2024-01-15 10:30:00")

    # Проверяем, что результат - валидный JSON
    result_dict = json.loads(result)

    # Проверяем структуру ответа
    assert "greeting" in result_dict
    assert "cards" in result_dict
    assert "top_transactions" in result_dict
    assert "currency_rates" in result_dict
    assert "stock_prices" in result_dict

    # Проверяем значения
    assert result_dict["greeting"] == "Добрый день"
    assert len(result_dict["cards"]) == 1
    assert len(result_dict["top_transactions"]) == 1
    assert len(result_dict["currency_rates"]) == 2
    assert len(result_dict["stock_prices"]) == 2

    # Проверяем вызовы моков
    mock_utils_functions['greeting'].assert_called_once()
    mock_utils_functions['date_range'].assert_called_once_with("2024-01-15 10:30:00")
    mock_utils_functions['period'].assert_called_once()
    mock_utils_functions['card'].assert_called_once()
    mock_utils_functions['top'].assert_called_once()
    mock_utils_functions['currency'].assert_called_once()
    mock_utils_functions['stock'].assert_called_once()


def test_main_info_with_empty_data(mock_utils_functions) -> None:
    """Тест с пустыми данными"""
    import pandas as pd
    empty_df = pd.DataFrame()

    mock_utils_functions['greeting'].return_value = "Добрый вечер"
    mock_utils_functions['date_range'].return_value = ["01.01.2024 00:00:00", "15.01.2024 10:30:00"]
    mock_utils_functions['period'].return_value = empty_df
    mock_utils_functions['card'].return_value = []
    mock_utils_functions['top'].return_value = []
    mock_utils_functions['currency'].return_value = []
    mock_utils_functions['stock'].return_value = []

    with patch('os.path.dirname', return_value='/fake/path/src'):
        with patch('os.path.abspath', return_value='/fake/path/src'):
            result = main_info("2024-01-15 10:30:00")

    result_dict = json.loads(result)

    assert result_dict["greeting"] == "Добрый вечер"
    assert result_dict["cards"] == []
    assert result_dict["top_transactions"] == []
    assert result_dict["currency_rates"] == []
    assert result_dict["stock_prices"] == []


def test_main_info_date_range_format(mock_utils_functions, sample_dataframe) -> None:
    """Тест правильности формата передачи даты"""
    mock_utils_functions['greeting'].return_value = "Доброе утро"
    mock_utils_functions['date_range'].return_value = ["01.03.2024 00:00:00", "15.03.2024 10:30:00"]
    mock_utils_functions['period'].return_value = sample_dataframe
    mock_utils_functions['card'].return_value = []
    mock_utils_functions['top'].return_value = []
    mock_utils_functions['currency'].return_value = []
    mock_utils_functions['stock'].return_value = []

    with patch('os.path.dirname', return_value='/fake/path/src'):
        with patch('os.path.abspath', return_value='/fake/path/src'):
            result = main_info("2024-03-15 10:30:00")

    # Проверяем, что get_data_time вызван с правильным форматом
    mock_utils_functions['date_range'].assert_called_with("2024-03-15 10:30:00")

    result_dict = json.loads(result)
    assert result_dict["greeting"] == "Доброе утро"


def test_main_info_error_handling(mock_utils_functions) -> None:
    """Тест обработки ошибок"""
    mock_utils_functions['greeting'].side_effect = Exception("Test error")

    with patch('os.path.dirname', return_value='/fake/path/src'):
        with patch('os.path.abspath', return_value='/fake/path/src'):
            with pytest.raises(Exception) as exc_info:
                main_info("2024-01-15 10:30:00")

            assert "Test error" in str(exc_info.value)


def test_main_info_file_path_construction(mock_utils_functions, sample_dataframe) -> None:
    """Тест правильности формирования пути к файлу"""
    mock_utils_functions['greeting'].return_value = "Добрый день"
    mock_utils_functions['date_range'].return_value = ["01.01.2024 00:00:00", "15.01.2024 10:30:00"]
    mock_utils_functions['period'].return_value = sample_dataframe
    mock_utils_functions['card'].return_value = []
    mock_utils_functions['top'].return_value = []
    mock_utils_functions['currency'].return_value = []
    mock_utils_functions['stock'].return_value = []

    with patch('os.path.dirname', return_value='/project/src'):
        with patch('os.path.abspath', side_effect=lambda x: x):
            result = main_info("2024-01-15 10:30:00")

    # Проверяем, что get_path_and_period был вызван с правильным путем
    args, _ = mock_utils_functions['period'].call_args
    assert 'data' in args[0]
    assert 'operations.xlsx' in args[0]

    result_dict = json.loads(result)
    assert result_dict["greeting"] == "Добрый день"


def test_main_info_with_logging_mock(mock_utils_functions, sample_dataframe) -> None:
    """Тест с моком логирования"""
    mock_utils_functions['greeting'].return_value = "Добрый день"
    mock_utils_functions['date_range'].return_value = ["01.01.2024 00:00:00", "15.01.2024 10:30:00"]
    mock_utils_functions['period'].return_value = sample_dataframe
    mock_utils_functions['card'].return_value = []
    mock_utils_functions['top'].return_value = []
    mock_utils_functions['currency'].return_value = []
    mock_utils_functions['stock'].return_value = []

    with patch('os.path.dirname', return_value='/fake/path/src'):
        with patch('os.path.abspath', return_value='/fake/path/src'):
            with patch('views.logger') as mock_logger:
                result = main_info("2024-01-15 10:30:00")

                # Проверяем вызовы логирования
                assert mock_logger.info.call_count >= 5

                result_dict = json.loads(result)
                assert result_dict["greeting"] == "Добрый день"


def test_main_info_json_structure(mock_utils_functions, sample_dataframe) -> None:
    """Тест структуры JSON ответа"""
    mock_utils_functions['greeting'].return_value = "Доброй ночи"
    mock_utils_functions['date_range'].return_value = ["01.01.2024 00:00:00", "15.01.2024 10:30:00"]
    mock_utils_functions['period'].return_value = sample_dataframe
    mock_utils_functions['card'].return_value = [
        {"last_digits": "1234", "total_spent": -1500.00, "cashback": 15},
        {"last_digits": "5678", "total_spent": -2500.00, "cashback": 25}
    ]
    mock_utils_functions['top'].return_value = [
        {"date": "2024-01-15", "amount": "-2500.00", "category": "Аптеки", "description": "Лекарства"},
        {"date": "2024-01-10", "amount": "-1500.00", "category": "Супермаркеты", "description": "Продукты"}
    ]
    mock_utils_functions['currency'].return_value = [
        {"currency": "USD", "rate": "91.5"}
    ]
    mock_utils_functions['stock'].return_value = [
        {"stock": "SBER", "price": 280.50}
    ]

    with patch('os.path.dirname', return_value='/fake/path/src'):
        with patch('os.path.abspath', return_value='/fake/path/src'):
            result = main_info("2024-01-15 10:30:00")

    result_dict = json.loads(result)

    # Проверяем все ключи верхнего уровня
    expected_keys = {"greeting", "cards", "top_transactions", "currency_rates", "stock_prices"}
    assert set(result_dict.keys()) == expected_keys

    # Проверяем типы данных
    assert isinstance(result_dict["cards"], list)
    assert isinstance(result_dict["top_transactions"], list)
    assert isinstance(result_dict["currency_rates"], list)
    assert isinstance(result_dict["stock_prices"], list)

    # Проверяем содержимое cards
    assert result_dict["cards"][0]["last_digits"] == "1234"
    assert result_dict["cards"][0]["cashback"] == 15

    # Проверяем содержимое top_transactions
    assert result_dict["top_transactions"][0]["amount"] == "-2500.00"
    assert result_dict["top_transactions"][0]["category"] == "Аптеки"
