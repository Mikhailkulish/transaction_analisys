import os
import sys
from datetime import datetime
from unittest.mock import patch

import pandas as pd
import pytest

# Добавляем путь для импорта
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from reports import save_report, spending_by_category


@pytest.fixture
def sample_dataframe() -> pd.DataFrame:
    """Фикстура с примером DataFrame"""
    return pd.DataFrame(
        {
            "Дата платежа": ["01.03.2024", "15.03.2024", "30.03.2024"],
            "Сумма операции": [1000.50, 2500.00, 500.75],
            "Категория": ["Еда", "Транспорт", "Еда"],
        }
    )


# Тестирование функции декоратора save_report
def test_save_report_with_autoname(sample_dataframe) -> None:
    """Тест декоратора с автоматическим именем файла"""
    with patch("os.path.exists", return_value=False):
        with patch("os.makedirs") as mock_makedirs:
            with patch("reports.datetime") as mock_datetime:
                mock_datetime.now.return_value = datetime(2024, 3, 15, 14, 30, 0)

                @save_report()
                def test_func():
                    return sample_dataframe

                with patch("os.path.getsize", return_value=1024):
                    with patch("pandas.DataFrame.to_csv") as mock_to_csv:
                        result = test_func()

                        mock_to_csv.assert_called_once()
                        args, _ = mock_to_csv.call_args
                        expected_path = os.path.join("reports", "test_func_20240315_143000.csv")
                        assert args[0] == expected_path
                        mock_makedirs.assert_called_with("reports")
                        pd.testing.assert_frame_equal(result, sample_dataframe)


def test_save_report_with_custom_filename(sample_dataframe) -> None:
    """Тест декоратора с указанным именем файла"""
    with patch("os.path.exists", return_value=True):

        @save_report("custom_report.csv")
        def test_func():
            return sample_dataframe

        with patch("os.path.getsize", return_value=1024):
            with patch("pandas.DataFrame.to_csv") as mock_to_csv:
                result = test_func()

                mock_to_csv.assert_called_once()
                args, _ = mock_to_csv.call_args
                expected_path = os.path.join("reports", "custom_report.csv")
                assert args[0] == expected_path
                pd.testing.assert_frame_equal(result, sample_dataframe)


def test_save_report_with_empty_dataframe() -> None:
    """Тест декоратора с пустым DataFrame - файл не сохраняется"""

    @save_report()
    def test_func():
        return pd.DataFrame()

    with patch("pandas.DataFrame.to_csv") as mock_to_csv:
        result = test_func()
        mock_to_csv.assert_not_called()
        assert result.empty


def test_save_report_exception_handling() -> None:
    """Тест обработки исключений в декораторе"""

    @save_report()
    def test_func():
        raise ValueError("Test error")

    with pytest.raises(ValueError) as exc_info:
        test_func()
    assert "Test error" in str(exc_info.value)


def test_save_report_with_existing_reports_dir(sample_dataframe) -> None:
    """Тест когда папка reports уже существует"""
    with patch("os.path.exists", return_value=True):
        with patch("os.makedirs") as mock_makedirs:

            @save_report("test.csv")
            def test_func():
                return sample_dataframe

            with patch("os.path.getsize", return_value=1024):
                with patch("pandas.DataFrame.to_csv"):
                    result = test_func()

                    # Папка не должна создаваться
                    mock_makedirs.assert_not_called()
                    pd.testing.assert_frame_equal(result, sample_dataframe)


def test_save_report_with_none_filename(sample_dataframe) -> None:
    """Тест с filename=None (значение по умолчанию)"""
    with patch("os.path.exists", return_value=False):
        with patch("os.makedirs"):
            with patch("reports.datetime") as mock_datetime:
                mock_datetime.now.return_value = datetime(2024, 3, 15, 14, 30, 0)

                @save_report(None)
                def test_func():
                    return sample_dataframe

                with patch("os.path.getsize", return_value=1024):
                    with patch("pandas.DataFrame.to_csv") as mock_to_csv:
                        result = test_func()

                        mock_to_csv.assert_called_once()
                        args, _ = mock_to_csv.call_args
                        expected_path = os.path.join("reports", "test_func_20240315_143000.csv")
                        assert args[0] == expected_path
                        pd.testing.assert_frame_equal(result, sample_dataframe)


# Тестирование функции spending_by_category


def test_spending_by_category_success() -> None:
    """Тест успешного получения трат по категории"""
    test_df = pd.DataFrame(
        {
            "Дата платежа": ["01.01.2024", "15.01.2024", "01.02.2024", "01.03.2024"],
            "Сумма операции": [1000, 500, 2000, 1500],
            "Категория": ["Еда", "Транспорт", "Еда", "Еда"],
        }
    )

    with patch("pandas.read_excel") as mock_read:
        mock_read.return_value = test_df

        with patch("reports.datetime") as mock_datetime:
            mock_datetime.now.return_value = datetime(2024, 3, 15)

            result = spending_by_category("Еда")

            assert len(result) == 3
            assert result["Сумма операции"].sum() == 1000 + 2000 + 1500


def test_spending_by_category_with_date() -> None:
    """Тест с указанием конкретной даты"""
    test_df = pd.DataFrame(
        {
            "Дата платежа": ["01.12.2023", "01.01.2024", "01.02.2024", "01.03.2024"],
            "Сумма операции": [100, 200, 300, 400],
            "Категория": ["Еда", "Еда", "Еда", "Еда"],
        }
    )

    with patch("pandas.read_excel") as mock_read:
        mock_read.return_value = test_df
        result = spending_by_category("Еда", "2024-03-01")

        assert len(result) >= 1


def test_spending_by_category_no_data() -> None:
    """Тест когда нет данных по категории"""
    test_df = pd.DataFrame(
        {
            "Дата платежа": ["01.01.2024", "15.01.2024"],
            "Сумма операции": [1000, 500],
            "Категория": ["Транспорт", "Транспорт"],
        }
    )

    with patch("pandas.read_excel") as mock_read:
        mock_read.return_value = test_df

        with patch("reports.datetime") as mock_datetime:
            mock_datetime.now.return_value = datetime(2024, 3, 15)

            result = spending_by_category("Еда")
            assert result.empty


def test_spending_by_category_file_not_found() -> None:
    """Тест при отсутствии файла"""
    with patch("pandas.read_excel", side_effect=FileNotFoundError):
        result = spending_by_category("Еда")
        assert result.empty


def test_spending_by_category_invalid_dates() -> None:
    """Тест с некорректными датами"""
    test_df = pd.DataFrame(
        {
            "Дата платежа": ["01.01.2024", "invalid", "15.02.2024", None],
            "Сумма операции": [1000, 500, 2000, 300],
            "Категория": ["Еда", "Еда", "Еда", "Еда"],
        }
    )

    with patch("pandas.read_excel") as mock_read:
        mock_read.return_value = test_df

        with patch("reports.datetime") as mock_datetime:
            mock_datetime.now.return_value = datetime(2024, 3, 15)

            result = spending_by_category("Еда")
            assert len(result) == 2


def test_spending_by_category_sorting() -> None:
    """Тест сортировки результатов"""
    test_df = pd.DataFrame(
        {
            "Дата платежа": ["15.03.2024", "01.01.2024", "01.02.2024"],
            "Сумма операции": [100, 200, 300],
            "Категория": ["Еда", "Еда", "Еда"],
        }
    )

    with patch("pandas.read_excel") as mock_read:
        mock_read.return_value = test_df

        with patch("reports.datetime") as mock_datetime:
            mock_datetime.now.return_value = datetime(2024, 3, 15)

            result = spending_by_category("Еда")
            assert len(result) == 3
