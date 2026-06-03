import json
import os
import sys
from unittest.mock import patch
import pandas as pd
import pytest

# Добавляем путь для импорта
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from services import anylize_cashback


@pytest.fixture
def sample_transactions_df() -> pd.DataFrame:
    """Фикстура с примером транзакций"""
    return pd.DataFrame(
        {
            "Дата операции": ["15.01.2024 10:30:00", "20.01.2024 15:45:00", "25.01.2024 12:00:00"],
            "Сумма платежа": [-1000.50, -2500.00, 5000.00],  # Отрицательные - расходы
            "Кэшбэк": [10, 25, 0],
            "Категория": ["Супермаркеты", "Аптеки", "Переводы"],
        }
    )


@pytest.fixture
def sample_transactions_multiple_categories() -> pd.DataFrame:
    """Фикстура с транзакциями по разным категориям"""
    return pd.DataFrame(
        {
            "Дата операции": [
                "15.01.2024 10:30:00",
                "20.01.2024 15:45:00",
                "25.01.2024 12:00:00",
                "30.01.2024 18:30:00",
            ],
            "Сумма платежа": [-1000.50, -2500.00, -3000.00, -500.00],
            "Кэшбэк": [10, 25, 30, 5],
            "Категория": ["Супермаркеты", "Аптеки", "Супермаркеты", "Аптеки"],
        }
    )


def test_anylize_cashback_success(sample_transactions_df) -> None:
    """Тест успешного анализа кэшбэка"""
    with patch("os.path.exists", return_value=True):
        with patch("pandas.read_excel") as mock_read:
            mock_read.return_value = sample_transactions_df

            result = anylize_cashback("fake_path.xlsx", 2024, 1)

            # Проверяем, что результат - валидный JSON
            result_dict = json.loads(result)
            assert isinstance(result_dict, dict)
            # Кэшбэк = расход // 100
            # Супермаркеты: 1000.50 // 100 = 10
            assert result_dict.get("Супермаркеты") == 10
            # Аптеки: 2500 // 100 = 25
            assert result_dict.get("Аптеки") == 25


def test_anylize_cashback_with_multiple_categories(sample_transactions_multiple_categories) -> None:
    """Тест с несколькими транзакциями в одной категории"""
    with patch("os.path.exists", return_value=True):
        with patch("pandas.read_excel") as mock_read:
            mock_read.return_value = sample_transactions_multiple_categories

            result = anylize_cashback("fake_path.xlsx", 2024, 1)
            result_dict = json.loads(result)

            # Супермаркеты: 1000.50 + 3000 = 4000.50 // 100 = 40
            assert result_dict.get("Супермаркеты") == 40
            # Аптеки: 2500 + 500 = 3000 // 100 = 30
            assert result_dict.get("Аптеки") == 30


def test_anylize_cashback_no_data() -> None:
    """Тест когда нет данных за указанный месяц"""
    df = pd.DataFrame(
        {
            "Дата операции": ["15.02.2024 10:30:00"],
            "Сумма платежа": [-1000.50],
            "Кэшбэк": [10],
            "Категория": ["Супермаркеты"],
        }
    )

    with patch("os.path.exists", return_value=True):
        with patch("pandas.read_excel") as mock_read:
            mock_read.return_value = df

            result = anylize_cashback("fake_path.xlsx", 2024, 1)
            result_dict = json.loads(result)

            # Нет данных за январь 2024
            assert result_dict == {}


def test_anylize_cashback_no_cashback_transactions() -> None:
    """Тест когда нет транзакций с кэшбэком"""
    df = pd.DataFrame(
        {
            "Дата операции": ["15.01.2024 10:30:00"],
            "Сумма платежа": [-1000.50],
            "Кэшбэк": [0],  # Кэшбэк = 0
            "Категория": ["Супермаркеты"],
        }
    )

    with patch("os.path.exists", return_value=True):
        with patch("pandas.read_excel") as mock_read:
            mock_read.return_value = df

            result = anylize_cashback("fake_path.xlsx", 2024, 1)
            result_dict = json.loads(result)

            assert result_dict == {}


def test_anylize_cashback_file_not_found() -> None:
    """Тест при отсутствии файла"""
    with patch("os.path.exists", return_value=False):
        with pytest.raises(FileNotFoundError) as exc_info:
            anylize_cashback("fake_path.xlsx", 2024, 1)

        assert "Файл не найден" in str(exc_info.value)


def test_anylize_cashback_only_positive_payments() -> None:
    """Тест с положительными платежами (доходы) - они не учитываются"""
    df = pd.DataFrame(
        {
            "Дата операции": ["15.01.2024 10:30:00", "20.01.2024 15:45:00"],
            "Сумма платежа": [1000.50, 500.00],  # Положительные - доходы
            "Кэшбэк": [10, 5],
            "Категория": ["Зарплата", "Возврат"],
        }
    )

    with patch("os.path.exists", return_value=True):
        with patch("pandas.read_excel") as mock_read:
            mock_read.return_value = df

            result = anylize_cashback("fake_path.xlsx", 2024, 1)
            result_dict = json.loads(result)

            # Доходы не учитываются
            assert result_dict == {}


def test_anylize_cashback_different_month() -> None:
    """Тест с данными за другой месяц"""
    df = pd.DataFrame(
        {
            "Дата операции": ["15.01.2024 10:30:00", "15.02.2024 10:30:00"],
            "Сумма платежа": [-1000.50, -2000.00],
            "Кэшбэк": [10, 20],
            "Категория": ["Супермаркеты", "Аптеки"],
        }
    )

    with patch("os.path.exists", return_value=True):
        with patch("pandas.read_excel") as mock_read:
            mock_read.return_value = df

            # Запрашиваем февраль
            result = anylize_cashback("fake_path.xlsx", 2024, 2)
            result_dict = json.loads(result)

            # Только транзакция за февраль
            assert result_dict.get("Аптеки") == 20
            assert "Супермаркеты" not in result_dict


def test_anylize_cashback_different_year() -> None:
    """Тест с данными за другой год"""
    df = pd.DataFrame(
        {
            "Дата операции": ["15.01.2023 10:30:00", "15.01.2024 10:30:00"],
            "Сумма платежа": [-1000.50, -2000.00],
            "Кэшбэк": [10, 20],
            "Категория": ["Супермаркеты", "Аптеки"],
        }
    )

    with patch("os.path.exists", return_value=True):
        with patch("pandas.read_excel") as mock_read:
            mock_read.return_value = df

            # Запрашиваем 2023 год
            result = anylize_cashback("fake_path.xlsx", 2023, 1)
            result_dict = json.loads(result)

            # Только транзакция за 2023 год
            assert result_dict.get("Супермаркеты") == 10
            assert "Аптеки" not in result_dict


def test_anylize_cashback_with_logging_mock(sample_transactions_df) -> None:
    """Тест с моком логирования"""
    with patch("os.path.exists", return_value=True):
        with patch("pandas.read_excel") as mock_read:
            mock_read.return_value = sample_transactions_df

            with patch("services.logger") as mock_logger:
                result = anylize_cashback("fake_path.xlsx", 2024, 1)

                # Проверяем вызовы логирования
                assert mock_logger.info.call_count >= 3
                result_dict = json.loads(result)
                assert len(result_dict) == 2


def test_anylize_cashback_json_format(sample_transactions_df) -> None:
    """Тест правильности формата JSON"""
    with patch("os.path.exists", return_value=True):
        with patch("pandas.read_excel") as mock_read:
            mock_read.return_value = sample_transactions_df

            result = anylize_cashback("fake_path.xlsx", 2024, 1)

            # Проверяем, что результат - строка JSON
            assert isinstance(result, str)
            # Проверяем, что можно декодировать
            result_dict = json.loads(result)
            assert isinstance(result_dict, dict)
            # Проверяем, что значения - целые числа
            for value in result_dict.values():
                assert isinstance(value, int)
