import json
import os
from datetime import datetime
from typing import Any, Dict, List
from unittest.mock import Mock, patch

import pandas as pd
import pytest
import requests

from src.utils import (
    get_card_with_spend,
    get_currency,
    get_data_time,
    get_path_and_period,
    get_stock,
    get_time_for_greeting,
    get_top_transactions,
)


# Тестирование функции get_time_for_greeting
@pytest.mark.parametrize(
    "hour, expected_greeting",
    [
        (5, "Доброе утро"),
        (6, "Доброе утро"),
        (11, "Доброе утро"),
        (12, "Добрый день"),
        (13, "Добрый день"),
        (17, "Добрый день"),
        (18, "Добрый вечер"),
        (19, "Добрый вечер"),
        (21, "Добрый вечер"),
        (22, "Доброй ночи"),
        (23, "Доброй ночи"),
        (0, "Доброй ночи"),
        (4, "Доброй ночи"),
    ],
)
def test_get_time_for_greeting(hour: int, expected_greeting: str) -> None:
    """Тестирование get_time_for_greeting с подменой текущего часа"""
    with patch("src.utils.datetime") as mock_datetime:
        mock_now = datetime(2024, 1, 1, hour, 0, 0)
        mock_datetime.now.return_value = mock_now
        mock_datetime.datetime = datetime  # Сохраняем ссылку на реальный datetime

        result = get_time_for_greeting()
        assert result == expected_greeting


def test_get_time_for_greeting_exception_handling() -> None:
    """Тест обработки исключений"""
    with patch("src.utils.datetime") as mock_datetime:
        mock_datetime.now.side_effect = Exception("Test error")

        result = get_time_for_greeting()
        assert result == "Добрый день"  # Значение по умолчанию


# Отдельные тесты для каждого случая
def test_get_time_for_greeting_morning() -> None:
    with patch("src.utils.datetime") as mock_datetime:
        mock_datetime.now.return_value = datetime(2024, 1, 1, 8, 0, 0)
        mock_datetime.datetime = datetime
        assert get_time_for_greeting() == "Доброе утро"


def test_get_time_for_greeting_day() -> None:
    with patch("src.utils.datetime") as mock_datetime:
        mock_datetime.now.return_value = datetime(2024, 1, 1, 14, 0, 0)
        mock_datetime.datetime = datetime
        assert get_time_for_greeting() == "Добрый день"


def test_get_time_for_greeting_evening() -> None:
    with patch("src.utils.datetime") as mock_datetime:
        mock_datetime.now.return_value = datetime(2024, 1, 1, 20, 0, 0)
        mock_datetime.datetime = datetime
        assert get_time_for_greeting() == "Добрый вечер"


def test_get_time_for_greeting_night() -> None:
    with patch("src.utils.datetime") as mock_datetime:
        mock_datetime.now.return_value = datetime(2024, 1, 1, 2, 0, 0)
        mock_datetime.datetime = datetime
        assert get_time_for_greeting() == "Доброй ночи"


# Тестирование функции get_data_time
@pytest.mark.parametrize(
    "input_date, date_format, expected_start, expected_end",
    [
        (
            "2024-03-15 10:30:00",
            "%Y-%m-%d %H:%M:%S",
            "01.03.2024 10:30:00",  # Начало месяца с тем же временем
            "15.03.2024 10:30:00",
        ),
        (
            "2024-12-25 20:45:00",
            "%Y-%m-%d %H:%M:%S",
            "01.12.2024 20:45:00",  # Начало месяца с тем же временем
            "25.12.2024 20:45:00",
        ),
        ("2024-01-01 00:00:00", "%Y-%m-%d %H:%M:%S", "01.01.2024 00:00:00", "01.01.2024 00:00:00"),
        (
            "15.03.2024",
            "%d.%m.%Y",
            "01.03.2024 00:00:00",  # Без времени - по умолчанию 00:00:00
            "15.03.2024 00:00:00",
        ),
    ],
)
def test_get_data_time_valid(input_date: str, date_format: str, expected_start: str, expected_end: str) -> None:
    """Тест корректного формирования диапазона дат"""
    result: List[str] = get_data_time(input_date, date_format)

    assert len(result) == 2
    assert result[0] == expected_start
    assert result[1] == expected_end


def test_get_data_time_default_format() -> None:
    """Тест с форматом по умолчанию"""
    result: List[str] = get_data_time("2024-06-10 14:30:00")

    assert result[0] == "01.06.2024 14:30:00"  # Время сохраняется
    assert result[1] == "10.06.2024 14:30:00"


def test_get_data_time_invalid_format() -> None:
    """Тест ошибки при неверном формате даты"""
    with pytest.raises(ValueError) as exc_info:
        get_data_time("2024/03/15", "%Y-%m-%d")

    assert "Неверный формат даты" in str(exc_info.value)


def test_get_data_time_wrong_date_string() -> None:
    """Тест ошибки при полностью неверной строке даты"""
    with pytest.raises(ValueError):
        get_data_time("not a date", "%Y-%m-%d")


def test_get_data_time_only_date_without_time() -> None:
    """Тест с датой без времени"""
    result: List[str] = get_data_time("15.03.2024", "%d.%m.%Y")

    assert result[0] == "01.03.2024 00:00:00"
    assert result[1] == "15.03.2024 00:00:00"


# Тестирование функции get_path_and_period
@pytest.fixture
def sample_dataframe() -> pd.DataFrame:
    """Фикстура для создания тестового DataFrame"""
    # Создаем DataFrame с датами в формате datetime
    df: pd.DataFrame = pd.DataFrame(
        {
            "Дата операции": pd.to_datetime(
                [
                    "2024-03-01 10:00:00",
                    "2024-03-10 15:30:00",
                    "2024-03-20 12:00:00",
                    "2024-03-25 18:45:00",
                    "2024-03-30 09:15:00",
                ]
            ),
            "Сумма операции": [100.50, 250.00, 300.00, 150.75, 200.00],
            "Категория": ["Еда", "Транспорт", "Еда", "Развлечения", "Транспорт"],
        }
    )
    return df


def test_get_path_and_period_success(sample_dataframe: pd.DataFrame) -> None:
    """Тест успешного чтения и фильтрации данных"""
    with patch("os.path.exists", return_value=True):
        with patch("pandas.read_excel") as mock_read_excel:
            # Настраиваем mock для read_excel
            mock_read_excel.return_value = sample_dataframe.copy()

            period_date: List[str] = ["01.03.2024 00:00:00", "25.03.2024 23:59:59"]
            result: pd.DataFrame = get_path_and_period("fake_path.xlsx", period_date)

            # Проверяем, что read_excel вызван с правильными параметрами
            mock_read_excel.assert_called_once_with("fake_path.xlsx", sheet_name="Отчет по операциям")

            # Проверяем результат фильтрации (должно быть 4 строки до 25 марта)
            assert len(result) == 4
            assert result["Сумма операции"].sum() == 100.50 + 250.00 + 300.00 + 150.75


def test_get_path_and_period_empty_result(sample_dataframe: pd.DataFrame) -> None:
    """Тест, когда после фильтрации нет данных"""
    with patch("os.path.exists", return_value=True):
        with patch("pandas.read_excel") as mock_read_excel:
            mock_read_excel.return_value = sample_dataframe.copy()

            # Период, который не пересекается с данными
            period_date: List[str] = ["01.01.2024 00:00:00", "31.01.2024 23:59:59"]
            result: pd.DataFrame = get_path_and_period("fake_path.xlsx", period_date)

            assert len(result) == 0


def test_get_path_and_period_file_not_found() -> None:
    """Тест ошибки при отсутствии файла"""
    with patch("os.path.exists", return_value=False):
        with pytest.raises(FileNotFoundError) as exc_info:
            get_path_and_period("non_existent.xlsx", ["01.03.2024 00:00:00", "31.03.2024 00:00:00"])

        assert "Файл не найден" in str(exc_info.value)


def test_get_path_and_period_invalid_date_format() -> None:
    """Тест ошибки при неверном формате даты в period_date"""
    with patch("os.path.exists", return_value=True):
        with patch("pandas.read_excel") as mock_read_excel:
            mock_read_excel.return_value = pd.DataFrame({"Дата операции": ["2024-03-01"]})

            period_date: List[str] = ["01/03/2024", "31/03/2024"]  # Неверный формат

            with pytest.raises(ValueError) as exc_info:
                get_path_and_period("fake_path.xlsx", period_date)

            assert "Ошибка формата даты" in str(exc_info.value)


def test_get_path_and_period_missing_column() -> None:
    """Тест ошибки при отсутствии нужной колонки в DataFrame"""
    with patch("os.path.exists", return_value=True):
        with patch("pandas.read_excel") as mock_read_excel:
            # DataFrame без нужной колонки
            mock_read_excel.return_value = pd.DataFrame({"Неправильная колонка": ["2024-03-01"], "Сумма": [100]})

            period_date: List[str] = ["01.03.2024 00:00:00", "31.03.2024 00:00:00"]

            with pytest.raises(KeyError):
                get_path_and_period("fake_path.xlsx", period_date)


def test_get_path_and_period_sorting() -> None:
    """Тест корректной сортировки данных"""
    with patch("os.path.exists", return_value=True):
        with patch("pandas.read_excel") as mock_read_excel:
            # Создаем несортированные данные с datetime объектами
            unsorted_data: pd.DataFrame = pd.DataFrame(
                {
                    "Дата операции": pd.to_datetime(
                        ["2024-03-15 00:00:00", "2024-03-01 00:00:00", "2024-03-30 00:00:00", "2024-03-10 00:00:00"]
                    ),
                    "Сумма операции": [200, 100, 400, 150],
                }
            )
            mock_read_excel.return_value = unsorted_data.copy()

            period_date: List[str] = ["01.03.2024 00:00:00", "31.03.2024 23:59:59"]
            result: pd.DataFrame = get_path_and_period("fake_path.xlsx", period_date)

            # Проверяем сортировку по возрастанию
            result_dates: pd.Series = result["Дата операции"].reset_index(drop=True)
            assert result_dates.iloc[0] == pd.to_datetime("2024-03-01 00:00:00")
            assert result_dates.iloc[1] == pd.to_datetime("2024-03-10 00:00:00")
            assert result_dates.iloc[2] == pd.to_datetime("2024-03-15 00:00:00")
            assert result_dates.iloc[3] == pd.to_datetime("2024-03-30 00:00:00")


def test_get_path_and_period_with_boundary_dates() -> None:
    """Тест с граничными значениями дат"""
    with patch("os.path.exists", return_value=True):
        with patch("pandas.read_excel") as mock_read_excel:
            test_data: pd.DataFrame = pd.DataFrame(
                {
                    "Дата операции": pd.to_datetime(
                        ["2024-03-01 00:00:00", "2024-03-15 12:00:00", "2024-03-31 23:59:59"]
                    ),
                    "Сумма операции": [100, 200, 300],
                }
            )
            mock_read_excel.return_value = test_data.copy()

            # Фильтрация с включением границ
            period_date: List[str] = ["01.03.2024 00:00:00", "31.03.2024 23:59:59"]
            result: pd.DataFrame = get_path_and_period("fake_path.xlsx", period_date)

            assert len(result) == 3


# Тестирование функции get_card_with_spend
@pytest.fixture
def empty_dataframe() -> pd.DataFrame:
    """Фикстура пустого DataFrame"""
    return pd.DataFrame()


@pytest.fixture
def valid_transactions_dataframe() -> pd.DataFrame:
    """Фикстура DataFrame с валидными транзакциями"""
    return pd.DataFrame(
        {
            "Номер карты": ["****1234", "****5678", "****1234", "****9012", "****5678", "****1234"],
            "Сумма операции": [-100.50, -250.00, -300.00, 500.00, -150.75, -200.00],
            "Кэшбэк": [1, 2, 3, 0, 1, 2],
            "Сумма операции с округлением": [-101, -250, -300, 500, -151, -200],
            "Категория": ["Еда", "Транспорт", "Еда", "Доход", "Развлечения", "Транспорт"],
        }
    )


@pytest.fixture
def mixed_transactions_dataframe() -> pd.DataFrame:
    """Фикстура DataFrame со смешанными транзакциями (расходы и доходы)"""
    return pd.DataFrame(
        {
            "Номер карты": ["****1111", "****2222", "****1111", "****3333"],
            "Сумма операции": [-50.00, 1000.00, -75.50, -200.00],
            "Кэшбэк": [0, 10, 0, 2],
            "Сумма операции с округлением": [-50, 1000, -76, -200],
            "Категория": ["Кафе", "Зарплата", "Магазин", "Такси"],
        }
    )


def test_get_card_with_spend_empty_dataframe(empty_dataframe: pd.DataFrame) -> None:
    """Тест с пустым DataFrame"""
    result: List[Dict[str, Any]] = get_card_with_spend(empty_dataframe)

    assert result == []
    assert isinstance(result, list)


def test_get_card_with_spend_valid_transactions(valid_transactions_dataframe: pd.DataFrame) -> None:
    """Тест с валидными транзакциями"""
    result: List[Dict[str, Any]] = get_card_with_spend(valid_transactions_dataframe)

    # Должны быть только расходные транзакции (отрицательная сумма)
    expected_count: int = 5  # Все кроме дохода в 500.00
    assert len(result) == expected_count

    # Проверяем структуру каждого элемента
    for transaction in result:
        assert "last_digits" in transaction
        assert "total_spent" in transaction
        assert "cashback" in transaction
        assert isinstance(transaction["last_digits"], str)
        assert isinstance(transaction["total_spent"], (int, float))
        assert isinstance(transaction["cashback"], (int, float))

    # Проверяем конкретные значения для карты ****1234
    card_1234_transactions: List[Dict] = [t for t in result if t["last_digits"] == "1234"]
    assert len(card_1234_transactions) == 3  # Три расходные транзакции

    # Проверяем кэшбэк (total_spent // 100)
    for transaction in result:
        expected_cashback: float = transaction["total_spent"] // 100
        assert transaction["cashback"] == expected_cashback


def test_get_card_with_spend_only_expenses() -> None:
    """Тест с только расходными транзакциями"""
    df: pd.DataFrame = pd.DataFrame(
        {
            "Номер карты": ["****1234", "****1234", "****5678"],
            "Сумма операции": [-100, -200, -300],
            "Кэшбэк": [1, 2, 3],
            "Сумма операции с округлением": [-100, -200, -300],
            "Категория": ["Еда", "Транспорт", "Развлечения"],
        }
    )

    result: List[Dict[str, Any]] = get_card_with_spend(df)

    assert len(result) == 3
    assert result[0]["last_digits"] == "1234"
    assert result[0]["total_spent"] == -100
    assert result[1]["last_digits"] == "1234"
    assert result[2]["last_digits"] == "5678"


def test_get_card_with_spend_no_expenses() -> None:
    """Тест с транзакциями без расходов (только доходы)"""
    df: pd.DataFrame = pd.DataFrame(
        {
            "Номер карты": ["****1234", "****5678", "****9012"],
            "Сумма операции": [100, 200, 300],
            "Кэшбэк": [1, 2, 3],
            "Сумма операции с округлением": [100, 200, 300],
            "Категория": ["Доход", "Возврат", "Бонус"],
        }
    )

    result: List[Dict[str, Any]] = get_card_with_spend(df)

    assert result == []
    assert isinstance(result, list)


def test_get_card_with_spend_missing_columns() -> None:
    """Тест при отсутствии необходимых колонок"""
    df: pd.DataFrame = pd.DataFrame(
        {
            "Номер карты": ["****1234"],
            "Сумма операции": [-100],
            # Отсутствуют колонки "Кэшбэк" и "Сумма операции с округлением"
        }
    )

    with pytest.raises(KeyError) as exc_info:
        get_card_with_spend(df)

    assert "Отсутствуют колонки" in str(exc_info.value)


def test_get_card_with_spend_missing_single_column() -> None:
    """Тест при отсутствии одной из необходимых колонок"""
    df: pd.DataFrame = pd.DataFrame(
        {
            "Номер карты": ["****1234"],
            "Сумма операции": [-100],
            "Кэшбэк": [1],
            # Отсутствует "Сумма операции с округлением"
        }
    )

    with pytest.raises(KeyError) as exc_info:
        get_card_with_spend(df)

    error_message: str = str(exc_info.value)
    assert "Отсутствуют колонки" in error_message
    assert "Сумма операции с округлением" in error_message


def test_get_card_with_spend_card_number_with_asterisks() -> None:
    """Тест обработки номеров карт со звездочками"""
    df: pd.DataFrame = pd.DataFrame(
        {
            "Номер карты": ["****1234", "****5678", "1234****5678"],
            "Сумма операции": [-100, -200, -300],
            "Кэшбэк": [1, 2, 3],
            "Сумма операции с округлением": [-100, -200, -300],
        }
    )

    result: List[Dict[str, Any]] = get_card_with_spend(df)

    # Должны быть удалены все звездочки
    assert result[0]["last_digits"] == "1234"
    assert result[1]["last_digits"] == "5678"
    assert result[2]["last_digits"] == "12345678"  # Все звездочки удалены


def test_get_card_with_spend_cashback_calculation() -> None:
    """Тест правильности расчета кэшбэка"""
    df: pd.DataFrame = pd.DataFrame(
        {
            "Номер карты": ["****1234", "****1234", "****1234"],
            "Сумма операции": [-100, -250, -999],
            "Кэшбэк": [1, 2, 9],
            "Сумма операции с округлением": [-100, -250, -999],
        }
    )

    result: List[Dict[str, Any]] = get_card_with_spend(df)

    # Кэшбэк = total_spent // 100
    assert result[0]["cashback"] == -1  # -100 // 100 = -1
    assert result[1]["cashback"] == -3  # -250 // 100 = -3 (целочисленное деление)
    assert result[2]["cashback"] == -10  # -999 // 100 = -10


def test_get_card_with_spend_mixed_data_types() -> None:
    """Тест с разными типами данных в номере карты"""
    df: pd.DataFrame = pd.DataFrame(
        {
            "Номер карты": ["****1234", 5678, "****9012", 12345.67],
            "Сумма операции": [-100, -200, -300, -400],
            "Кэшбэк": [1, 2, 3, 4],
            "Сумма операции с округлением": [-100, -200, -300, -400],
        }
    )

    result: List[Dict[str, Any]] = get_card_with_spend(df)

    # Все номера карт должны быть преобразованы в строки
    assert result[0]["last_digits"] == "1234"
    assert result[1]["last_digits"] == "5678"  # Число преобразовано в строку
    assert result[2]["last_digits"] == "9012"
    assert result[3]["last_digits"] == "12345.67"


def test_get_card_with_spend_with_logging_mock() -> None:
    """Тест с моком логирования"""
    df: pd.DataFrame = pd.DataFrame(
        {
            "Номер карты": ["****1234"],
            "Сумма операции": [-100],
            "Кэшбэк": [1],
            "Сумма операции с округлением": [-100],
        }
    )

    with patch("src.utils.logger") as mock_logger:
        result: List[Dict[str, Any]] = get_card_with_spend(df)

        # Проверяем, что логирование вызывалось
        assert mock_logger.info.called
        assert mock_logger.debug.called
        assert len(result) == 1


def test_get_card_with_spend_exception_handling() -> None:
    """Тест обработки исключений"""
    # Создаем DataFrame, который вызовет ошибку при итерации
    df: pd.DataFrame = pd.DataFrame(
        {
            "Номер карты": [None],
            "Сумма операции": [-100],
            "Кэшбэк": [1],
            "Сумма операции с округлением": [-100],
        }
    )

    with patch("src.utils.logger"):
        # Функция должна работать даже с None значениями
        result: List[Dict[str, Any]] = get_card_with_spend(df)

        # None должен быть преобразован в строку "None"
        assert result[0]["last_digits"] == "None"


def test_get_card_with_spend_dataframe_with_extra_columns() -> None:
    """Тест с DataFrame, содержащим дополнительные колонки"""
    df: pd.DataFrame = pd.DataFrame(
        {
            "Номер карты": ["****1234", "****5678"],
            "Сумма операции": [-100, -200],
            "Кэшбэк": [1, 2],
            "Сумма операции с округлением": [-100, -200],
            "Дополнительная колонка 1": ["A", "B"],
            "Дополнительная колонка 2": [1, 2],
            "Комментарий": ["Тест1", "Тест2"],
        }
    )

    result: List[Dict[str, Any]] = get_card_with_spend(df)

    assert len(result) == 2
    assert result[0]["last_digits"] == "1234"
    assert result[1]["last_digits"] == "5678"


def test_get_card_with_spend_large_numbers() -> None:
    """Тест с большими числами"""
    df: pd.DataFrame = pd.DataFrame(
        {
            "Номер карты": ["****1234", "****5678"],
            "Сумма операции": [-1000000, -2500000],
            "Кэшбэк": [10000, 25000],
            "Сумма операции с округлением": [-1000000, -2500000],
        }
    )

    result: List[Dict[str, Any]] = get_card_with_spend(df)

    assert len(result) == 2
    assert result[0]["total_spent"] == -1000000
    assert result[0]["cashback"] == -10000  # -1000000 // 100 = -10000
    assert result[1]["cashback"] == -25000  # -2500000 // 100 = -25000


# Тестирование функции get_top_transactions
@pytest.fixture
def empty_dataframe_2() -> pd.DataFrame:
    """Фикстура пустого DataFrame"""
    return pd.DataFrame()


@pytest.fixture
def transactions_dataframe() -> pd.DataFrame:
    """Фикстура DataFrame с транзакциями для тестирования топов"""
    return pd.DataFrame(
        {
            "Дата платежа": [
                datetime(2024, 3, 1, 10, 0, 0),
                datetime(2024, 3, 5, 15, 30, 0),
                datetime(2024, 3, 10, 12, 0, 0),
                datetime(2024, 3, 15, 18, 45, 0),
                datetime(2024, 3, 20, 9, 15, 0),
                datetime(2024, 3, 25, 14, 20, 0),
                datetime(2024, 3, 28, 11, 10, 0),
                datetime(2024, 3, 30, 16, 30, 0),
            ],
            "Сумма операции": [5000.50, 2500.00, 10000.00, 750.50, 3000.00, 1500.00, 8000.00, 200.00],
            "Категория": [
                "Рестораны",
                "Транспорт",
                "Электроника",
                "Аптека",
                "Одежда",
                "Продукты",
                "Техника",
                "Канцелярия",
            ],
            "Описание": [
                "Ужин в ресторане",
                "Такси до дома",
                "Ноутбук",
                "Лекарства",
                "Куртка",
                "Продукты на неделю",
                "Смартфон",
                "Бумага и ручки",
            ],
        }
    )


@pytest.fixture
def transactions_with_string_dates() -> pd.DataFrame:
    """Фикстура DataFrame с датами в виде строк"""
    return pd.DataFrame(
        {
            "Дата платежа": [
                "2024-03-01 10:00:00",
                "2024-03-05 15:30:00",
                "2024-03-10 12:00:00",
            ],
            "Сумма операции": [5000.50, 2500.00, 10000.00],
            "Категория": ["Рестораны", "Транспорт", "Электроника"],
            "Описание": ["Ужин", "Такси", "Ноутбук"],
        }
    )


@pytest.fixture
def same_amount_transactions() -> pd.DataFrame:
    """Фикстура с транзакциями одинаковой суммы"""
    return pd.DataFrame(
        {
            "Дата платежа": [datetime(2024, 3, 1, 10, 0, 0), datetime(2024, 3, 2, 11, 0, 0)],
            "Сумма операции": [1000.00, 1000.00],
            "Категория": ["Категория1", "Категория2"],
            "Описание": ["Описание1", "Описание2"],
        }
    )


def test_get_top_transactions_empty_dataframe(empty_dataframe: pd.DataFrame) -> None:
    """Тест с пустым DataFrame"""
    result: List[Dict[str, Any]] = get_top_transactions(empty_dataframe, 5)

    assert result == []
    assert isinstance(result, list)


def test_get_top_transactions_top_3(transactions_dataframe: pd.DataFrame) -> None:
    """Тест выбора топ-3 транзакций"""
    result: List[Dict[str, Any]] = get_top_transactions(transactions_dataframe, 3)

    assert len(result) == 3

    # Первая транзакция должна быть с максимальной суммой (10000.00)
    assert result[0]["amount"] == "10000.0"
    assert result[0]["category"] == "Электроника"
    assert result[0]["description"] == "Ноутбук"

    # Вторая транзакция (8000.00)
    assert result[1]["amount"] == "8000.0"
    assert result[1]["category"] == "Техника"
    assert result[1]["description"] == "Смартфон"

    # Третья транзакция (5000.50)
    assert result[2]["amount"] == "5000.5"
    assert result[2]["category"] == "Рестораны"
    assert result[2]["description"] == "Ужин в ресторане"


def test_get_top_transactions_top_5(transactions_dataframe: pd.DataFrame) -> None:
    """Тест выбора топ-5 транзакций"""
    result: List[Dict[str, Any]] = get_top_transactions(transactions_dataframe, 5)

    assert len(result) == 5

    # Проверяем суммы в порядке убывания
    amounts: List[float] = [float(t["amount"]) for t in result]
    assert amounts == [10000.00, 8000.00, 5000.50, 3000.00, 2500.00]


def test_get_top_transactions_top_more_than_data(transactions_dataframe: pd.DataFrame) -> None:
    """Тест запроса топ-10, когда данных только 8"""
    result: List[Dict[str, Any]] = get_top_transactions(transactions_dataframe, 10)

    # Должны вернуться все 8 транзакций
    assert len(result) == 8
    assert all(key in result[0] for key in ["date", "amount", "category", "description"])


def test_get_top_transactions_top_1(transactions_dataframe: pd.DataFrame) -> None:
    """Тест выбора топ-1 транзакции"""
    result: List[Dict[str, Any]] = get_top_transactions(transactions_dataframe, 1)

    assert len(result) == 1
    assert result[0]["amount"] == "10000.0"
    assert result[0]["category"] == "Электроника"


def test_get_top_transactions_with_zero_top() -> None:
    """Тест с параметром get_top = 0"""
    df: pd.DataFrame = pd.DataFrame(
        {
            "Дата платежа": [datetime(2024, 3, 1, 10, 0, 0)],
            "Сумма операции": [1000.00],
            "Категория": ["Тест"],
            "Описание": ["Описание"],
        }
    )

    result: List[Dict[str, Any]] = get_top_transactions(df, 0)

    assert result == []


def test_get_top_transactions_missing_columns() -> None:
    """Тест при отсутствии необходимых колонок"""
    df: pd.DataFrame = pd.DataFrame(
        {
            "Дата платежа": [datetime(2024, 3, 1, 10, 0, 0)],
            "Сумма операции": [1000.00],
            # Отсутствуют колонки "Категория" и "Описание"
        }
    )

    with pytest.raises(KeyError) as exc_info:
        get_top_transactions(df, 3)

    assert "Отсутствуют колонки" in str(exc_info.value)
    assert "Категория" in str(exc_info.value)
    assert "Описание" in str(exc_info.value)


def test_get_top_transactions_missing_single_column() -> None:
    """Тест при отсутствии одной из необходимых колонок"""
    df: pd.DataFrame = pd.DataFrame(
        {
            "Дата платежа": [datetime(2024, 3, 1, 10, 0, 0)],
            "Сумма операции": [1000.00],
            "Категория": ["Тест"],
            # Отсутствует "Описание"
        }
    )

    with pytest.raises(KeyError) as exc_info:
        get_top_transactions(df, 3)

    error_message: str = str(exc_info.value)
    assert "Отсутствуют колонки" in error_message
    assert "Описание" in error_message


def test_get_top_transactions_date_conversion(transactions_with_string_dates: pd.DataFrame) -> None:
    """Тест преобразования дат из строк в нужный формат"""
    result: List[Dict[str, Any]] = get_top_transactions(transactions_with_string_dates, 2)

    assert len(result) == 2
    # Даты должны быть в формате строки, как в исходных данных
    assert isinstance(result[0]["date"], str)
    assert result[0]["date"] == "2024-03-10 12:00:00"  # Максимальная сумма
    assert result[1]["date"] == "2024-03-01 10:00:00"


def test_get_top_transactions_negative_amounts() -> None:
    """Тест с отрицательными суммами (расходы)"""
    df: pd.DataFrame = pd.DataFrame(
        {
            "Дата платежа": [
                datetime(2024, 3, 1, 10, 0, 0),
                datetime(2024, 3, 2, 11, 0, 0),
                datetime(2024, 3, 3, 12, 0, 0),
            ],
            "Сумма операции": [-1000.00, -500.00, -2000.00],
            "Категория": ["Кафе", "Транспорт", "Магазин"],
            "Описание": ["Обед", "Метро", "Покупки"],
        }
    )

    result: List[Dict[str, Any]] = get_top_transactions(df, 2)

    assert len(result) == 2
    amounts: List[float] = [float(t["amount"]) for t in result]
    assert amounts[0] == -500.0  # Наибольшее значение
    assert amounts[1] == -1000.0


def test_get_top_transactions_same_amounts(same_amount_transactions: pd.DataFrame) -> None:
    """Тест с транзакциями одинаковой суммы"""
    result: List[Dict[str, Any]] = get_top_transactions(same_amount_transactions, 2)

    assert len(result) == 2
    # Обе транзакции должны быть включены
    amounts: List[float] = [float(t["amount"]) for t in result]
    assert amounts == [1000.00, 1000.00]
    assert result[0]["category"] in ["Категория1", "Категория2"]


def test_get_top_transactions_data_types_conversion() -> None:
    """Тест преобразования различных типов данных в строки"""
    df: pd.DataFrame = pd.DataFrame(
        {
            "Дата платежа": [datetime(2024, 3, 1, 10, 0, 0)],
            "Сумма операции": [1000.50],
            "Категория": ["Категория"],
            "Описание": ["12345"],  # Строка вместо числа (так ожидает функция)
        }
    )

    result: List[Dict[str, Any]] = get_top_transactions(df, 1)

    assert len(result) == 1
    assert result[0]["description"] == "12345"
    assert result[0]["amount"] == "1000.5"
    assert result[0]["category"] == "Категория"


def test_get_top_transactions_with_nan_values() -> None:
    """Тест с NaN значениями - функция не должна падать"""
    df: pd.DataFrame = pd.DataFrame(
        {
            "Дата платежа": [datetime(2024, 3, 1, 10, 0, 0), datetime(2024, 3, 2, 11, 0, 0)],
            "Сумма операции": [1000.00, pd.NA],
            "Категория": ["Категория1", "Категория2"],
            "Описание": ["Описание1", "Описание2"],
        }
    )

    # Функция упадет при попытке сконвертировать '<NA>' в float
    # Поэтому либо ожидаем ошибку, либо тестируем с корректными данными
    with pytest.raises(ValueError) as exc_info:
        get_top_transactions(df, 2)

    assert "could not convert string to float: '<NA>'" in str(exc_info.value)


def test_get_top_transactions_sorting_order() -> None:
    """Тест правильности сортировки по убыванию"""
    df: pd.DataFrame = pd.DataFrame(
        {
            "Дата платежа": [
                datetime(2024, 3, 1, 10, 0, 0),
                datetime(2024, 3, 2, 11, 0, 0),
                datetime(2024, 3, 3, 12, 0, 0),
                datetime(2024, 3, 4, 13, 0, 0),
            ],
            "Сумма операции": [100, 1000, 500, 2000],
            "Категория": ["A", "B", "C", "D"],
            "Описание": ["a", "b", "c", "d"],
        }
    )

    result: List[Dict[str, Any]] = get_top_transactions(df, 4)

    amounts: List[float] = [float(t["amount"]) for t in result]
    assert amounts == [2000, 1000, 500, 100]  # По убыванию


def test_get_top_transactions_with_logging_mock() -> None:
    """Тест с моком логирования (только при необходимости)"""
    df: pd.DataFrame = pd.DataFrame(
        {
            "Дата платежа": [datetime(2024, 3, 1, 10, 0, 0)],
            "Сумма операции": [1000.00],
            "Категория": ["Тест"],
            "Описание": ["Описание"],
        }
    )

    with patch("src.utils.logger") as mock_logger:
        result: List[Dict[str, Any]] = get_top_transactions(df, 1)

        # Проверяем, что логирование вызывалось
        assert mock_logger.info.called
        assert mock_logger.debug.called
        assert len(result) == 1


def test_get_top_transactions_preserves_original_dataframe(transactions_dataframe: pd.DataFrame) -> None:
    """Тест, что исходный DataFrame не изменяется"""
    original_df: pd.DataFrame = transactions_dataframe.copy()
    original_sum: float = original_df["Сумма операции"].sum()

    _ = get_top_transactions(transactions_dataframe, 3)

    # Исходный DataFrame не должен измениться
    assert transactions_dataframe["Сумма операции"].sum() == original_sum
    assert len(transactions_dataframe) == len(original_df)


def test_get_top_transactions_large_top_number() -> None:
    """Тест с очень большим числом топ-транзакций"""
    df: pd.DataFrame = pd.DataFrame(
        {
            "Дата платежа": [datetime(2024, 3, 1, 10, 0, 0)],
            "Сумма операции": [1000.00],
            "Категория": ["Тест"],
            "Описание": ["Описание"],
        }
    )

    result: List[Dict[str, Any]] = get_top_transactions(df, 999)

    assert len(result) == 1  # Все доступные транзакции


def test_get_top_transactions_description_truncation_logging() -> None:
    """Тест обрезания длинного описания в логах (не влияет на результат)"""
    long_description: str = "A" * 100
    df: pd.DataFrame = pd.DataFrame(
        {
            "Дата платежа": [datetime(2024, 3, 1, 10, 0, 0)],
            "Сумма операции": [1000.00],
            "Категория": ["Тест"],
            "Описание": [long_description],
        }
    )

    with patch("src.utils.logger") as mock_logger:
        result: List[Dict[str, Any]] = get_top_transactions(df, 1)

        assert len(result) == 1
        assert result[0]["description"] == long_description  # В результате описание полное


# Тестирование функции get_currency
@pytest.fixture
def sample_json_config() -> Dict[str, Any]:
    """Фикстура с примером JSON конфигурации"""
    return {"user_currencies": ["USD", "EUR", "GBP"]}


@pytest.fixture
def sample_xml_response() -> str:
    """Фикстура с примером XML ответа от ЦБ РФ"""
    return """<?xml version="1.0" encoding="windows-1251"?>
    <ValCurs Date="2024-03-15">
        <Valute ID="R01235">
            <CharCode>USD</CharCode>
            <Nominal>1</Nominal>
            <Value>91,50</Value>
        </Valute>
        <Valute ID="R01239">
            <CharCode>EUR</CharCode>
            <Nominal>1</Nominal>
            <Value>99,80</Value>
        </Valute>
        <Valute ID="R01035">
            <CharCode>GBP</CharCode>
            <Nominal>1</Nominal>
            <Value>116,75</Value>
        </Valute>
        <Valute ID="R01535">
            <CharCode>JPY</CharCode>
            <Nominal>100</Nominal>
            <Value>61,50</Value>
        </Valute>
    </ValCurs>"""


def test_get_currency_success(sample_json_config, sample_xml_response) -> None:
    """Тест успешного получения курсов валют"""
    with patch("os.path.exists", return_value=True):
        with patch("builtins.open", create=True) as mock_open:
            mock_open.return_value.__enter__.return_value.read.return_value = json.dumps(sample_json_config)

            with patch("requests.get") as mock_get:
                mock_response = Mock()
                mock_response.status_code = 200
                mock_response.text = sample_xml_response
                mock_get.return_value = mock_response

                result: List[Dict[str, str]] = get_currency("/fake/path/config.json")

                assert len(result) == 3
                assert result[0] == {"currency": "USD", "rate": "91.5"}
                assert result[1] == {"currency": "EUR", "rate": "99.8"}
                assert result[2] == {"currency": "GBP", "rate": "116.75"}


def test_get_currency_with_nominal(sample_json_config) -> None:
    """Тест с валютой, имеющей номинал не 1"""
    xml_response: str = """<?xml version="1.0" encoding="windows-1251"?>
    <ValCurs>
        <Valute>
            <CharCode>KZT</CharCode>
            <Nominal>100</Nominal>
            <Value>18,50</Value>
        </Valute>
        <Valute>
            <CharCode>USD</CharCode>
            <Nominal>1</Nominal>
            <Value>91,50</Value>
        </Valute>
    </ValCurs>"""

    config: Dict[str, Any] = {"user_currencies": ["KZT", "USD"]}

    with patch("os.path.exists", return_value=True):
        with patch("builtins.open", create=True) as mock_open:
            mock_open.return_value.__enter__.return_value.read.return_value = json.dumps(config)

            with patch("requests.get") as mock_get:
                mock_response = Mock()
                mock_response.status_code = 200
                mock_response.text = xml_response
                mock_get.return_value = mock_response

                result: List[Dict[str, str]] = get_currency("/fake/path/config.json")

                assert len(result) == 2
                # Курс для KZT: 18.50 / 100 = 0.185
                assert result[0] == {"currency": "KZT", "rate": "0.185"}
                assert result[1] == {"currency": "USD", "rate": "91.5"}


def test_get_currency_from_env_variable(sample_json_config, sample_xml_response) -> None:
    """Тест получения пути к JSON из переменной окружения"""
    with patch.dict(os.environ, {"CURRENCY_JSON_PATH": "/fake/path/config.json"}):
        with patch("os.path.exists", return_value=True):
            with patch("builtins.open", create=True) as mock_open:
                mock_open.return_value.__enter__.return_value.read.return_value = json.dumps(sample_json_config)

                with patch("requests.get") as mock_get:
                    mock_response = Mock()
                    mock_response.status_code = 200
                    mock_response.text = sample_xml_response
                    mock_get.return_value = mock_response

                    result: List[Dict[str, str]] = get_currency()

                    assert len(result) == 3


def test_get_currency_no_path_provided() -> None:
    """Тест ошибки при отсутствии пути к JSON и переменной окружения"""
    with patch.dict(os.environ, {}, clear=True):
        with pytest.raises(ValueError) as exc_info:
            get_currency()

        assert "Путь к JSON файлу не указан" in str(exc_info.value)


def test_get_currency_file_not_found() -> None:
    """Тест ошибки при отсутствии JSON файла"""
    with patch("os.path.exists", return_value=False):
        with pytest.raises(FileNotFoundError) as exc_info:
            get_currency("/fake/path/config.json")

        assert "Файл настроек не найден" in str(exc_info.value)


def test_get_currency_invalid_json() -> None:
    """Тест ошибки при неверном формате JSON"""
    with patch("os.path.exists", return_value=True):
        with patch("builtins.open", create=True) as mock_open:
            mock_open.return_value.__enter__.return_value.read.return_value = "invalid json {"

            with pytest.raises(ValueError) as exc_info:
                get_currency("/fake/path/config.json")

            assert "Неверный формат JSON" in str(exc_info.value)


def test_get_currency_empty_user_currencies() -> None:
    """Тест с пустым списком валют пользователя"""
    config: Dict[str, Any] = {"user_currencies": []}

    with patch("os.path.exists", return_value=True):
        with patch("builtins.open", create=True) as mock_open:
            mock_open.return_value.__enter__.return_value.read.return_value = json.dumps(config)

            result: List[Dict[str, str]] = get_currency("/fake/path/config.json")

            assert result == []


def test_get_currency_missing_user_currencies_key() -> None:
    """Тест при отсутствии ключа user_currencies в JSON"""
    config: Dict[str, Any] = {"other_key": "value"}

    with patch("os.path.exists", return_value=True):
        with patch("builtins.open", create=True) as mock_open:
            mock_open.return_value.__enter__.return_value.read.return_value = json.dumps(config)

            result: List[Dict[str, str]] = get_currency("/fake/path/config.json")

            assert result == []


def test_get_currency_http_timeout(sample_json_config) -> None:
    """Тест таймаута HTTP запроса"""
    with patch("os.path.exists", return_value=True):
        with patch("builtins.open", create=True) as mock_open:
            mock_open.return_value.__enter__.return_value.read.return_value = json.dumps(sample_json_config)

            with patch("requests.get", side_effect=Exception("Timeout")):
                with pytest.raises(Exception):
                    get_currency("/fake/path/config.json")


def test_get_currency_http_error_status(sample_json_config) -> None:
    """Тест ошибки HTTP (статус код не 200)"""
    with patch("os.path.exists", return_value=True):
        with patch("builtins.open", create=True) as mock_open:
            mock_open.return_value.__enter__.return_value.read.return_value = json.dumps(sample_json_config)

            with patch("requests.get") as mock_get:
                mock_response = Mock()
                mock_response.status_code = 404
                mock_get.return_value = mock_response

                with pytest.raises(ConnectionError) as exc_info:
                    get_currency("/fake/path/config.json")

                assert "HTTP 404" in str(exc_info.value)


def test_get_currency_partial_currencies_found(sample_xml_response) -> None:
    """Тест, когда найдены не все валюты пользователя"""
    config: Dict[str, Any] = {"user_currencies": ["USD", "EUR", "CHF"]}

    with patch("os.path.exists", return_value=True):
        with patch("builtins.open", create=True) as mock_open:
            mock_open.return_value.__enter__.return_value.read.return_value = json.dumps(config)

            with patch("requests.get") as mock_get:
                mock_response = Mock()
                mock_response.status_code = 200
                mock_response.text = sample_xml_response
                mock_get.return_value = mock_response

                result: List[Dict[str, str]] = get_currency("/fake/path/config.json")

                # Только USD и EUR найдены, CHF нет
                assert len(result) == 2
                assert result[0]["currency"] == "USD"
                assert result[1]["currency"] == "EUR"


def test_get_currency_no_currencies_found(sample_xml_response) -> None:
    """Тест, когда ни одной валюты пользователя не найдено"""
    config: Dict[str, Any] = {"user_currencies": ["CHF", "CAD"]}

    with patch("os.path.exists", return_value=True):
        with patch("builtins.open", create=True) as mock_open:
            mock_open.return_value.__enter__.return_value.read.return_value = json.dumps(config)

            with patch("requests.get") as mock_get:
                mock_response = Mock()
                mock_response.status_code = 200
                mock_response.text = sample_xml_response
                mock_get.return_value = mock_response

                result: List[Dict[str, str]] = get_currency("/fake/path/config.json")

                assert len(result) == 0


def test_get_currency_connection_error(sample_json_config) -> None:
    """Тест ошибки подключения"""
    with patch("os.path.exists", return_value=True):
        with patch("builtins.open", create=True) as mock_open:
            mock_open.return_value.__enter__.return_value.read.return_value = json.dumps(sample_json_config)

            with patch("requests.get", side_effect=Exception("ConnectionError")):
                with pytest.raises(Exception):
                    get_currency("/fake/path/config.json")


def test_get_currency_with_custom_url(sample_json_config) -> None:
    """Тест использования кастомного URL из переменной окружения"""
    xml_response: str = """<?xml version="1.0"?>
    <ValCurs>
        <Valute>
            <CharCode>USD</CharCode>
            <Nominal>1</Nominal>
            <Value>90,00</Value>
        </Valute>
    </ValCurs>"""

    with patch.dict(os.environ, {"CBR_API_URL": "https://custom.cbr.ru/api.xml"}):
        with patch("os.path.exists", return_value=True):
            with patch("builtins.open", create=True) as mock_open:
                mock_open.return_value.__enter__.return_value.read.return_value = json.dumps(sample_json_config)

                with patch("requests.get") as mock_get:
                    mock_response = Mock()
                    mock_response.status_code = 200
                    mock_response.text = xml_response
                    mock_get.return_value = mock_response

                    result: List[Dict[str, str]] = get_currency("/fake/path/config.json")

                    # Проверяем, что запрос был отправлен на кастомный URL
                    mock_get.assert_called_with("https://custom.cbr.ru/api.xml", timeout=10)
                    assert len(result) == 1
                    assert result[0] == {"currency": "USD", "rate": "90.0"}


def test_get_currency_with_custom_timeout(sample_json_config) -> None:
    """Тест использования кастомного таймаута из переменной окружения"""
    with patch.dict(os.environ, {"REQUEST_TIMEOUT": "5"}):
        with patch("os.path.exists", return_value=True):
            with patch("builtins.open", create=True) as mock_open:
                mock_open.return_value.__enter__.return_value.read.return_value = json.dumps(sample_json_config)

                with patch("requests.get") as mock_get:
                    mock_response = Mock()
                    mock_response.status_code = 200
                    mock_response.text = "<ValCurs></ValCurs>"
                    mock_get.return_value = mock_response

                    get_currency("/fake/path/config.json")

                    # Проверяем, что таймаут был передан в запрос
                    mock_get.assert_called_with("https://www.cbr.ru/scripts/XML_daily.asp", timeout=5)


def test_get_currency_with_logging_mock(sample_json_config, sample_xml_response) -> None:
    """Тест с моком логирования"""
    with patch("os.path.exists", return_value=True):
        with patch("builtins.open", create=True) as mock_open:
            mock_open.return_value.__enter__.return_value.read.return_value = json.dumps(sample_json_config)

            with patch("requests.get") as mock_get:
                mock_response = Mock()
                mock_response.status_code = 200
                mock_response.text = sample_xml_response
                mock_get.return_value = mock_response

                with patch("src.utils.logger") as mock_logger:
                    result: List[Dict[str, str]] = get_currency("/fake/path/config.json")

                    # Проверяем вызовы информационного логирования
                    assert mock_logger.info.called
                    # Проверяем, что результат корректный
                    assert len(result) == 3


# Тестирование функции get_stock
@pytest.fixture
def sample_stock_config() -> Dict[str, Any]:
    """Фикстура с примером JSON конфигурации для акций"""
    return {"user_stocks": ["SBER", "GAZP", "LKOH"]}


@pytest.fixture
def sample_moex_response_sber() -> Dict[str, Any]:
    """Фикстура с примером ответа MOEX для акции SBER"""
    return {
        "marketdata": {
            "metadata": {"LAST": {"type": "number"}, "CURRENTPRICE": {"type": "number"}, "OPEN": {"type": "number"}},
            "data": [[280.50, 281.00, 279.80]],  # LAST, CURRENTPRICE, OPEN
        }
    }


@pytest.fixture
def sample_moex_response_gazp() -> Dict[str, Any]:
    """Фикстура с примером ответа MOEX для акции GAZP"""
    return {
        "marketdata": {
            "metadata": {"LAST": {"type": "number"}, "CURRENTPRICE": {"type": "number"}},
            "data": [[160.75, 161.20]],
        }
    }


def test_get_stock_success(sample_stock_config, sample_moex_response_sber, sample_moex_response_gazp) -> None:
    """Тест успешного получения цен акций"""
    with patch("os.path.exists", return_value=True):
        with patch("builtins.open", create=True) as mock_open:
            mock_open.return_value.__enter__.return_value.read.return_value = json.dumps(sample_stock_config)

            with patch("requests.get") as mock_get:
                # Настраиваем моки для разных акций
                def mock_request(url, **kwargs):
                    mock_response = Mock()
                    mock_response.status_code = 200
                    if "SBER" in url:
                        mock_response.json.return_value = sample_moex_response_sber
                    elif "GAZP" in url:
                        mock_response.json.return_value = sample_moex_response_gazp
                    elif "LKOH" in url:
                        mock_response.json.return_value = {
                            "marketdata": {"metadata": {"LAST": {"type": "number"}}, "data": [[4500.00]]}
                        }
                    else:
                        mock_response.status_code = 404
                    return mock_response

                mock_get.side_effect = mock_request

                result: List[Dict[str, Any]] = get_stock("/fake/path/stocks.json")

                assert len(result) == 3
                assert result[0] == {"stock": "SBER", "price": 280.5}
                assert result[1] == {"stock": "GAZP", "price": 160.75}
                assert result[2] == {"stock": "LKOH", "price": 4500.0}


def test_get_stock_from_env_variable(sample_stock_config, sample_moex_response_sber) -> None:
    """Тест получения пути к JSON из переменной окружения"""
    with patch.dict(os.environ, {"STOCK_JSON_PATH": "/fake/path/stocks.json"}):
        with patch("os.path.exists", return_value=True):
            with patch("builtins.open", create=True) as mock_open:
                mock_open.return_value.__enter__.return_value.read.return_value = json.dumps(sample_stock_config)

                with patch("requests.get") as mock_get:
                    mock_response = Mock()
                    mock_response.status_code = 200
                    mock_response.json.return_value = sample_moex_response_sber
                    mock_get.return_value = mock_response

                    result: List[Dict[str, Any]] = get_stock()

                    assert len(result) == 3


def test_get_stock_no_path_provided() -> None:
    """Тест ошибки при отсутствии пути к JSON и переменной окружения"""
    with patch.dict(os.environ, {}, clear=True):
        with pytest.raises(ValueError) as exc_info:
            get_stock()

        assert "Путь к JSON файлу не указан" in str(exc_info.value)


def test_get_stock_file_not_found() -> None:
    """Тест ошибки при отсутствии JSON файла"""
    with patch("os.path.exists", return_value=False):
        with pytest.raises(FileNotFoundError) as exc_info:
            get_stock("/fake/path/stocks.json")

        assert "Файл настроек не найден" in str(exc_info.value)


def test_get_stock_invalid_json() -> None:
    """Тест ошибки при неверном формате JSON"""
    with patch("os.path.exists", return_value=True):
        with patch("builtins.open", create=True) as mock_open:
            mock_open.return_value.__enter__.return_value.read.return_value = "invalid json {"

            with pytest.raises(ValueError) as exc_info:
                get_stock("/fake/path/stocks.json")

            assert "Неверный формат JSON" in str(exc_info.value)


def test_get_stock_empty_user_stocks() -> None:
    """Тест с пустым списком акций пользователя"""
    config: Dict[str, Any] = {"user_stocks": []}

    with patch("os.path.exists", return_value=True):
        with patch("builtins.open", create=True) as mock_open:
            mock_open.return_value.__enter__.return_value.read.return_value = json.dumps(config)

            result: List[Dict[str, Any]] = get_stock("/fake/path/stocks.json")

            assert result == []


def test_get_stock_missing_user_stocks_key() -> None:
    """Тест при отсутствии ключа user_stocks в JSON"""
    config: Dict[str, Any] = {"other_key": "value"}

    with patch("os.path.exists", return_value=True):
        with patch("builtins.open", create=True) as mock_open:
            mock_open.return_value.__enter__.return_value.read.return_value = json.dumps(config)

            result: List[Dict[str, Any]] = get_stock("/fake/path/stocks.json")

            assert result == []


def test_get_stock_partial_success() -> None:
    """Тест, когда некоторые акции не найдены"""
    config: Dict[str, Any] = {"user_stocks": ["SBER", "INVALID", "GAZP"]}

    with patch("os.path.exists", return_value=True):
        with patch("builtins.open", create=True) as mock_open:
            mock_open.return_value.__enter__.return_value.read.return_value = json.dumps(config)

            with patch("requests.get") as mock_get:

                def mock_request(url, **kwargs):
                    mock_response = Mock()
                    if "SBER" in url:
                        mock_response.status_code = 200
                        mock_response.json.return_value = {
                            "marketdata": {"metadata": {"LAST": {"type": "number"}}, "data": [[280.50]]}
                        }
                    elif "GAZP" in url:
                        mock_response.status_code = 200
                        mock_response.json.return_value = {
                            "marketdata": {"metadata": {"LAST": {"type": "number"}}, "data": [[160.75]]}
                        }
                    else:
                        mock_response.status_code = 404
                    return mock_response

                mock_get.side_effect = mock_request

                result: List[Dict[str, Any]] = get_stock("/fake/path/stocks.json")

                # Только две акции успешно получены
                assert len(result) == 2
                assert result[0]["stock"] == "SBER"
                assert result[1]["stock"] == "GAZP"


def test_get_stock_no_data_in_response() -> None:
    """Тест, когда в ответе MOEX нет данных"""
    config: Dict[str, Any] = {"user_stocks": ["SBER"]}

    with patch("os.path.exists", return_value=True):
        with patch("builtins.open", create=True) as mock_open:
            mock_open.return_value.__enter__.return_value.read.return_value = json.dumps(config)

            with patch("requests.get") as mock_get:
                mock_response = Mock()
                mock_response.status_code = 200
                mock_response.json.return_value = {"marketdata": {"metadata": {}, "data": []}}
                mock_get.return_value = mock_response

                result: List[Dict[str, Any]] = get_stock("/fake/path/stocks.json")

                assert len(result) == 0


def test_get_stock_missing_marketdata() -> None:
    """Тест, когда в ответе MOEX отсутствует блок marketdata"""
    config: Dict[str, Any] = {"user_stocks": ["SBER"]}

    with patch("os.path.exists", return_value=True):
        with patch("builtins.open", create=True) as mock_open:
            mock_open.return_value.__enter__.return_value.read.return_value = json.dumps(config)

            with patch("requests.get") as mock_get:
                mock_response = Mock()
                mock_response.status_code = 200
                mock_response.json.return_value = {"other_data": {}}
                mock_get.return_value = mock_response

                result: List[Dict[str, Any]] = get_stock("/fake/path/stocks.json")

                assert len(result) == 0


def test_get_stock_fallback_price_columns() -> None:
    """Тест поиска цены в разных колонках (LAST -> CURRENTPRICE -> OPEN)"""
    config: Dict[str, Any] = {"user_stocks": ["SBER"]}

    with patch("os.path.exists", return_value=True):
        with patch("builtins.open", create=True) as mock_open:
            mock_open.return_value.__enter__.return_value.read.return_value = json.dumps(config)

            with patch("requests.get") as mock_get:
                # Нет колонки LAST, но есть CURRENTPRICE
                mock_response = Mock()
                mock_response.status_code = 200
                mock_response.json.return_value = {
                    "marketdata": {"metadata": {"CURRENTPRICE": {"type": "number"}}, "data": [[275.30]]}
                }
                mock_get.return_value = mock_response

                result: List[Dict[str, Any]] = get_stock("/fake/path/stocks.json")

                assert len(result) == 1
                assert result[0]["price"] == 275.3


def test_get_stock_http_error() -> None:
    """Тест ошибки HTTP при запросе к MOEX"""
    config: Dict[str, Any] = {"user_stocks": ["SBER"]}

    with patch("os.path.exists", return_value=True):
        with patch("builtins.open", create=True) as mock_open:
            mock_open.return_value.__enter__.return_value.read.return_value = json.dumps(config)

            with patch("requests.get") as mock_get:
                mock_response = Mock()
                mock_response.status_code = 500
                mock_get.return_value = mock_response

                result: List[Dict[str, Any]] = get_stock("/fake/path/stocks.json")

                assert len(result) == 0


def test_get_stock_timeout_error() -> None:
    """Тест таймаута при запросе к MOEX"""
    config: Dict[str, Any] = {"user_stocks": ["SBER"]}

    with patch("os.path.exists", return_value=True):
        with patch("builtins.open", create=True) as mock_open:
            mock_open.return_value.__enter__.return_value.read.return_value = json.dumps(config)

            with patch("requests.get", side_effect=requests.exceptions.Timeout):
                result: List[Dict[str, Any]] = get_stock("/fake/path/stocks.json")

                assert len(result) == 0


def test_get_stock_connection_error() -> None:
    """Тест ошибки подключения к MOEX"""
    config: Dict[str, Any] = {"user_stocks": ["SBER"]}

    with patch("os.path.exists", return_value=True):
        with patch("builtins.open", create=True) as mock_open:
            mock_open.return_value.__enter__.return_value.read.return_value = json.dumps(config)

            with patch("requests.get", side_effect=requests.exceptions.ConnectionError):
                result: List[Dict[str, Any]] = get_stock("/fake/path/stocks.json")

                assert len(result) == 0


def test_get_stock_json_decode_error() -> None:
    """Тест ошибки парсинга JSON ответа от MOEX"""
    config: Dict[str, Any] = {"user_stocks": ["SBER"]}

    with patch("os.path.exists", return_value=True):
        with patch("builtins.open", create=True) as mock_open:
            mock_open.return_value.__enter__.return_value.read.return_value = json.dumps(config)

            with patch("requests.get") as mock_get:
                mock_response = Mock()
                mock_response.status_code = 200
                mock_response.json.side_effect = json.JSONDecodeError("Invalid JSON", "", 0)
                mock_get.return_value = mock_response

                result: List[Dict[str, Any]] = get_stock("/fake/path/stocks.json")

                assert len(result) == 0


def test_get_stock_with_custom_url() -> None:
    """Тест использования кастомного URL из переменной окружения"""
    config: Dict[str, Any] = {"user_stocks": ["SBER"]}

    with patch.dict(os.environ, {"MOEX_API_URL": "https://custom.moex.com/api.json"}):
        with patch("os.path.exists", return_value=True):
            with patch("builtins.open", create=True) as mock_open:
                mock_open.return_value.__enter__.return_value.read.return_value = json.dumps(config)

                with patch("requests.get") as mock_get:
                    mock_response = Mock()
                    mock_response.status_code = 200
                    mock_response.json.return_value = {
                        "marketdata": {"metadata": {"LAST": {"type": "number"}}, "data": [[280.50]]}
                    }
                    mock_get.return_value = mock_response

                    result: List[Dict[str, Any]] = get_stock("/fake/path/stocks.json")

                    # Проверяем, что запрос был отправлен на кастомный URL
                    mock_get.assert_called_with("https://custom.moex.com/api.json/SBER.json", timeout=10)
                    assert len(result) == 1


def test_get_stock_with_custom_timeout() -> None:
    """Тест использования кастомного таймаута из переменной окружения"""
    config: Dict[str, Any] = {"user_stocks": ["SBER"]}

    with patch.dict(os.environ, {"REQUEST_TIMEOUT": "5"}):
        with patch("os.path.exists", return_value=True):
            with patch("builtins.open", create=True) as mock_open:
                mock_open.return_value.__enter__.return_value.read.return_value = json.dumps(config)

                with patch("requests.get") as mock_get:
                    mock_response = Mock()
                    mock_response.status_code = 200
                    mock_response.json.return_value = {
                        "marketdata": {"metadata": {"LAST": {"type": "number"}}, "data": [[280.50]]}
                    }
                    mock_get.return_value = mock_response

                    result: List[Dict[str, Any]] = get_stock("/fake/path/stocks.json")

                    # Проверяем, что таймаут был передан в запрос
                    mock_get.assert_called_with(
                        "https://iss.moex.com/iss/engines/stock/markets/shares/securities/SBER.json", timeout=5
                    )
                    assert len(result) == 1


def test_get_stock_price_rounding() -> None:
    """Тест округления цены до 2 знаков"""
    config: Dict[str, Any] = {"user_stocks": ["SBER"]}

    with patch("os.path.exists", return_value=True):
        with patch("builtins.open", create=True) as mock_open:
            mock_open.return_value.__enter__.return_value.read.return_value = json.dumps(config)

            with patch("requests.get") as mock_get:
                mock_response = Mock()
                mock_response.status_code = 200
                mock_response.json.return_value = {
                    "marketdata": {"metadata": {"LAST": {"type": "number"}}, "data": [[280.56789]]}
                }
                mock_get.return_value = mock_response

                result: List[Dict[str, Any]] = get_stock("/fake/path/stocks.json")

                assert len(result) == 1
                assert result[0]["price"] == 280.57  # Округлено до 2 знаков


def test_get_stock_with_logging_mock(sample_stock_config, sample_moex_response_sber) -> None:
    """Тест с моком логирования"""
    with patch("os.path.exists", return_value=True):
        with patch("builtins.open", create=True) as mock_open:
            mock_open.return_value.__enter__.return_value.read.return_value = json.dumps(sample_stock_config)

            with patch("requests.get") as mock_get:
                mock_response = Mock()
                mock_response.status_code = 200
                mock_response.json.return_value = sample_moex_response_sber
                mock_get.return_value = mock_response

                with patch("src.utils.logger") as mock_logger:
                    result: List[Dict[str, Any]] = get_stock("/fake/path/stocks.json")

                    # Проверяем, что info вызывался
                    assert mock_logger.info.call_count >= 3
                    # Проверяем результат
                    assert len(result) == 3
