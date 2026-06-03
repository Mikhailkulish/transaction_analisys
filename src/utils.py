import os
import json
import re
import logging
import requests
import pandas as pd
from datetime import datetime
from typing import List, Dict, Any
from pandas import DataFrame
from dotenv import load_dotenv

# Определяем путь к корню проекта и файлу лога
current_dir = os.path.dirname(os.path.abspath(__file__))  # папка src
project_root = os.path.dirname(current_dir)  # корень проекта
log_file_path = os.path.join(project_root, "logs", "app.log")

# Создаем директорию logs, если её нет (на всякий случай, даже если вы создали вручную)
os.makedirs(os.path.dirname(log_file_path), exist_ok=True)

# Настройка логгера
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S',
    handlers=[
        logging.FileHandler(log_file_path, encoding='utf-8'),
    ]
)

logger = logging.getLogger('app_logger')


def get_time_for_greeting() -> str:
    """Возвращает приветствие, в зависимости от времени суток с логированием"""
    try:
        logger.info("Функция get_time_for_greeting() вызвана")

        user_datetime_hour = datetime.now().hour
        logger.debug(f"Текущий час: {user_datetime_hour}")

        if 5 <= user_datetime_hour < 12:
            greeting = "Доброе утро"
        elif 12 <= user_datetime_hour < 18:
            greeting = "Добрый день"
        elif 18 <= user_datetime_hour < 22:
            greeting = "Добрый вечер"
        else:
            greeting = "Доброй ночи"

        logger.info(f"Возвращено приветствие: '{greeting}' (час: {user_datetime_hour})")

        return greeting

    except Exception as e:
        logger.error(f"Ошибка: {str(e)}", exc_info=True)
        return "Добрый день"


def get_data_time(date_time: str, date_format: str = "%Y-%m-%d %H:%M:%S") -> List[str]:
    """Возвращает диапазон дат от начала месяца"""
    try:
        logger.info(
            f"Функция get_data_time() вызвана с параметрами: date_time='{date_time}', date_format='{date_format}'")

        # Парсим входную дату
        dt = datetime.strptime(date_time, date_format)
        logger.debug(f"Преобразованная дата: {dt}")

        # Получаем начало месяца
        start_of_month = dt.replace(day=1)
        logger.debug(f"Начало месяца: {start_of_month}")

        # Формируем результат
        result = [
            start_of_month.strftime("%d.%m.%Y %H:%M:%S"),
            dt.strftime("%d.%m.%Y %H:%M:%S")
        ]

        logger.info(f"Сформирован диапазон дат: с '{result[0]}' по '{result[1]}'")

        return result

    except ValueError as e:
        logger.error(f"Ошибка формата даты: {str(e)}. Получена дата: '{date_time}', формат: '{date_format}'")
        raise ValueError(f"Неверный формат даты. Ожидается: {date_format}, получено: {date_time}")

    except Exception as e:
        logger.error(f"Непредвиденная ошибка в функции get_data_time: {str(e)}", exc_info=True)
        raise

def get_path_and_period(path_to_file: str, period_date: list) -> DataFrame:
    """Возвращает DataFrame с данными в диапазоне от начала месяца до текущей даты"""
    try:
        logger.info(
            f"Функция get_path_and_period() вызвана с параметрами: path_to_file='{path_to_file}', period_date={period_date}")

        # Проверка существования файла
        if not os.path.exists(path_to_file):
            logger.error(f"Файл не найден: {path_to_file}")
            raise FileNotFoundError(f"Файл не найден: {path_to_file}")

        # Чтение Excel файла
        logger.info(f"Чтение файла Excel: {path_to_file}")
        df = pd.read_excel(path_to_file, sheet_name="Отчет по операциям")
        logger.info(f"Файл успешно прочитан. Количество строк в DataFrame: {len(df)}")
        logger.debug(f"Колонки в DataFrame: {df.columns.tolist()}")

        # Преобразование дат
        logger.info("Преобразование колонки 'Дата операции' в формат datetime")
        df["Дата операции"] = pd.to_datetime(df["Дата операции"], dayfirst=True)
        logger.debug(f"Диапазон дат в данных: с {df['Дата операции'].min()} по {df['Дата операции'].max()}")

        # Парсинг начальной и конечной дат
        start_date = datetime.strptime(period_date[0], "%d.%m.%Y %H:%M:%S")
        end_date = datetime.strptime(period_date[1], "%d.%m.%Y %H:%M:%S")
        logger.info(f"Период фильтрации: с '{start_date}' по '{end_date}'")

        # Фильтрация данных
        logger.info("Применение фильтрации по диапазону дат")
        filtered_df = df[
            (df["Дата операции"] >= start_date) &
            (df["Дата операции"] <= end_date)
            ]
        logger.info(f"После фильтрации осталось строк: {len(filtered_df)} (было: {len(df)})")

        # Сортировка данных
        logger.info("Сортировка данных по дате операции (по возрастанию)")
        sorted_df = filtered_df.sort_values(by="Дата операции", ascending=True)

        # Логируем первые и последние несколько записей для контроля
        if len(sorted_df) > 0:
            logger.debug(f"Первая дата в отфильтрованных данных: {sorted_df['Дата операции'].iloc[0]}")
            logger.debug(f"Последняя дата в отфильтрованных данных: {sorted_df['Дата операции'].iloc[-1]}")
            logger.debug(
                f"Общая сумма операций: {sorted_df['Сумма операции'].sum() if 'Сумма операции' in sorted_df.columns else 'N/A'}")
        else:
            logger.warning("После фильтрации не осталось ни одной строки данных")

        logger.info(f"Функция get_path_and_period() успешно завершена. Возвращен DataFrame с {len(sorted_df)} строками")

        return sorted_df

    except FileNotFoundError as e:
        logger.error(f"Ошибка: файл не найден - {str(e)}")
        raise

    except ValueError as e:
        logger.error(f"Ошибка преобразования даты: {str(e)}. period_date={period_date}")
        raise ValueError(
            f"Ошибка формата даты в period_date. Ожидается формат '%d.%m.%Y %H:%M:%S', получено: {period_date}")

    except KeyError as e:
        logger.error(f"Ошибка: в Excel файле отсутствует необходимая колонка - {str(e)}")
        logger.error(f"Доступные колонки: {df.columns.tolist() if 'df' in locals() else 'DataFrame не загружен'}")
        raise KeyError(f"В файле отсутствует колонка: {e}")

    except Exception as e:
        logger.error(f"Непредвиденная ошибка в функции get_path_and_period: {str(e)}", exc_info=True)
        raise


def get_card_with_spend(sorted_df: DataFrame) -> list[dict]:
    """Возвращает данные с расходами по каждой карте"""
    try:
        logger.info("Функция get_card_with_spend() вызвана")
        logger.debug(f"Тип входного DataFrame: {type(sorted_df)}")
        logger.debug(f"Размер входного DataFrame: {sorted_df.shape if hasattr(sorted_df, 'shape') else 'N/A'}")

        # Проверка, что входной DataFrame не пустой
        if sorted_df.empty:
            logger.warning("Входной DataFrame пустой. Возвращаем пустой список.")
            return []

        # Проверка наличия необходимых колонок
        required_columns = ["Номер карты", "Сумма операции", "Кэшбэк", "Сумма операции с округлением"]
        missing_columns = [col for col in required_columns if col not in sorted_df.columns]

        if missing_columns:
            logger.error(f"В DataFrame отсутствуют необходимые колонки: {missing_columns}")
            logger.error(f"Доступные колонки: {sorted_df.columns.tolist()}")
            raise KeyError(f"Отсутствуют колонки: {missing_columns}")

        logger.debug(f"Необходимые колонки присутствуют: {required_columns}")

        # Выборка необходимых колонок
        logger.info("Выборка необходимых колонок: Номер карты, Сумма операции, Кэшбэк, Сумма операции с округлением")
        card_sorted = sorted_df[
            [
                "Номер карты",
                "Сумма операции",
                "Кэшбэк",
                "Сумма операции с округлением"
            ]
        ]
        logger.debug(f"Размер выбранного DataFrame: {card_sorted.shape}")

        card_spent_transactions = []
        processed_cards = set()  # Для отслеживания уникальных карт
        transaction_count = 0

        logger.info("Начинаем обработку транзакций по картам")

        for index, row in card_sorted.iterrows():
            transaction_count += 1

            # Проверка на отрицательную сумму операции (расход)
            if row["Сумма операции"] < 0:
                logger.debug(
                    f"Обработка транзакции #{transaction_count}: сумма операции = {row['Сумма операции']} (расход)")

                # Получаем последние цифры карты (удаляем звездочки)
                last_digits = str(row["Номер карты"]).replace("*", "")
                total_spent = row["Сумма операции с округлением"]
                cashback = total_spent // 100

                logger.debug(f"  Номер карты (последние цифры): {last_digits}")
                logger.debug(f"  Сумма с округлением: {total_spent}")
                logger.debug(f"  Кэшбэк: {cashback}")

                row_dict = {
                    "last_digits": last_digits,
                    "total_spent": total_spent,
                    "cashback": cashback
                }
                card_spent_transactions.append(row_dict)
                processed_cards.add(last_digits)

            else:
                logger.debug(
                    f"Пропуск транзакции #{transaction_count}: сумма операции = {row['Сумма операции']} (не расход)")

        # Логируем результаты обработки
        logger.info(f"Обработано всего транзакций: {transaction_count}")
        logger.info(f"Найдено расходных транзакций: {len(card_spent_transactions)}")
        logger.info(f"Уникальные карты с расходами: {len(processed_cards)}")

        if card_spent_transactions:
            # Логируем сумму по каждой карте
            card_summary = {}
            for card_data in card_spent_transactions:
                card_num = card_data["last_digits"]
                spent = card_data["total_spent"]
                if card_num in card_summary:
                    card_summary[card_num] += spent
                else:
                    card_summary[card_num] = spent

            logger.info("Сводка по расходам на картах:")
            for card_num, total in card_summary.items():
                logger.info(f"  Карта ****{card_num}: {total:.2f} ₽")
        else:
            logger.warning("Не найдено ни одной расходной транзакции")

        logger.info(
            f"Функция get_card_with_spend() успешно завершена. Возвращен список из {len(card_spent_transactions)} транзакций")

        return card_spent_transactions

    except KeyError as e:
        logger.error(f"Ошибка доступа к колонке DataFrame: {str(e)}")
        raise

    except Exception as e:
        logger.error(f"Непредвиденная ошибка в функции get_card_with_spend: {str(e)}", exc_info=True)
        raise

def get_top_transactions(sorted_df: DataFrame, get_top: int) -> list[dict]:
    """Возвращает данные по топ-транзакциям"""
    try:
        logger.info(f"Функция get_top_transactions() вызвана с параметром get_top={get_top}")
        logger.debug(f"Размер входного DataFrame: {sorted_df.shape if hasattr(sorted_df, 'shape') else 'N/A'}")

        # Проверка, что входной DataFrame не пустой
        if sorted_df.empty:
            logger.warning("Входной DataFrame пустой. Возвращаем пустой список.")
            return []

        # Проверка наличия необходимых колонок
        required_columns = ["Дата платежа", "Сумма операции", "Категория", "Описание"]
        missing_columns = [col for col in required_columns if col not in sorted_df.columns]

        if missing_columns:
            logger.error(f"В DataFrame отсутствуют необходимые колонки: {missing_columns}")
            logger.error(f"Доступные колонки: {sorted_df.columns.tolist()}")
            raise KeyError(f"Отсутствуют колонки: {missing_columns}")

        # Сортировка по сумме операции (по убыванию)
        logger.info("Сортировка DataFrame по сумме операции (по убыванию)")
        sorted_pay_df = sorted_df.sort_values(by="Сумма операции", ascending=False)
        logger.debug(
            f"Первые 3 суммы после сортировки: {sorted_pay_df['Сумма операции'].head(3).tolist() if len(sorted_pay_df) > 0 else 'N/A'}")

        # Выбор топ-N транзакций
        logger.info(f"Выбор топ-{get_top} транзакций")
        top_transactions = sorted_pay_df.head(get_top)
        logger.info(f"Выбрано {len(top_transactions)} транзакций")

        # Выборка необходимых колонок
        logger.info("Выборка необходимых колонок: Дата платежа, Сумма операции, Категория, Описание")
        top_transactions_sorted = top_transactions[
            [
                "Дата платежа",
                "Сумма операции",
                "Категория",
                "Описание"
            ]
        ]
        logger.debug(f"Размер выбранного DataFrame: {top_transactions_sorted.shape}")

        top_pay_transactions = []
        transaction_count = 0

        logger.info("Начинаем формирование списка топ-транзакций")

        for index, row in top_transactions_sorted.iterrows():
            transaction_count += 1

            # Преобразование даты в строку, если это datetime объект
            date_value = row['Дата платежа']
            if hasattr(date_value, 'strftime'):
                date_str = date_value.strftime("%Y-%m-%d %H:%M:%S")
            else:
                date_str = str(date_value)

            amount = row['Сумма операции']
            category = row['Категория']
            description = row['Описание']

            logger.debug(f"Транзакция #{transaction_count}:")
            logger.debug(f"  Дата: {date_str}")
            logger.debug(f"  Сумма: {amount} ₽")
            logger.debug(f"  Категория: {category}")
            logger.debug(
                f"  Описание: {description[:50] if len(description) > 50 else description}")  # Обрезаем длинное описание

            transaction = {
                "date": date_str,
                "amount": str(amount),
                "category": str(category),
                "description": str(description)
            }
            top_pay_transactions.append(transaction)

        # Логируем итоговую информацию
        logger.info(f"Сформировано {len(top_pay_transactions)} топ-транзакций")

        if top_pay_transactions:
            # Логируем общую сумму топ-транзакций
            total_amount = sum(float(t['amount']) for t in top_pay_transactions)
            logger.info(f"Общая сумма топ-{len(top_pay_transactions)} транзакций: {total_amount:.2f} ₽")

            # Логируем максимальную и минимальную сумму в топе
            amounts = [float(t['amount']) for t in top_pay_transactions]
            logger.info(f"Максимальная сумма в топе: {max(amounts):.2f} ₽")
            logger.info(f"Минимальная сумма в топе: {min(amounts):.2f} ₽")

            # Логируем категории топ-транзакций
            categories = [t['category'] for t in top_pay_transactions]
            from collections import Counter
            category_counts = Counter(categories)
            logger.info("Распределение по категориям в топе:")
            for cat, count in category_counts.most_common():
                logger.info(f"  {cat}: {count} раз(а)")
        else:
            logger.warning("Не удалось сформировать ни одной топ-транзакции")

        logger.info(
            f"Функция get_top_transactions() успешно завершена. Возвращен список из {len(top_pay_transactions)} транзакций")

        return top_pay_transactions

    except KeyError as e:
        logger.error(f"Ошибка доступа к колонке DataFrame: {str(e)}")
        raise

    except Exception as e:
        logger.error(f"Непредвиденная ошибка в функции get_top_transactions: {str(e)}", exc_info=True)
        raise


load_dotenv()


def get_currency(path_to_json: str = None) -> List[Dict[str, str]]:
    """
    Получает курсы валют с официального сайта ЦБ РФ.
    Возвращает список словарей с кодами валют и их курсами к рублю.
    """
    try:
        # Используем path_to_json или значение из переменной окружения
        if path_to_json is None:
            path_to_json = os.getenv('CURRENCY_JSON_PATH')

        if not path_to_json:
            raise ValueError("Путь к JSON файлу не указан")

        logger.info(f"Функция get_currency() вызвана с параметром path_to_json='{path_to_json}'")

        currency_rates = []

        # Проверка существования JSON файла
        if not os.path.exists(path_to_json):
            logger.error(f"JSON файл не найден: {path_to_json}")
            raise FileNotFoundError(f"Файл настроек не найден: {path_to_json}")

        # Читаем список валют пользователя из JSON-файла
        try:
            with open(path_to_json, "r", encoding="utf-8") as file:
                data = json.load(file)
                user_currencies = data.get('user_currencies', [])
                logger.info(f"Загружен список валют пользователя: {user_currencies}")

                if not user_currencies:
                    logger.warning("Список валют пользователя пуст. Возвращаем пустой список.")
                    return []

        except json.JSONDecodeError as e:
            logger.error(f"Ошибка парсинга JSON файла: {str(e)}")
            raise ValueError(f"Неверный формат JSON в файле: {path_to_json}")

        # URL для получения курсов (из .env или значение по умолчанию)
        cbr_url = os.getenv('CBR_API_URL', 'https://www.cbr.ru/scripts/XML_daily.asp')
        timeout = int(os.getenv('REQUEST_TIMEOUT', '10'))

        logger.info(f"Отправка запроса к ЦБ РФ: {cbr_url}")

        # Делаем запрос к серверу ЦБ РФ
        try:
            response = requests.get(cbr_url, timeout=timeout)
            logger.info(f"Получен ответ от сервера. Статус код: {response.status_code}")

        except requests.exceptions.Timeout:
            logger.error("Таймаут при подключении к серверу ЦБ РФ")
            raise ConnectionError("Превышено время ожидания ответа от сервера ЦБ РФ")

        except requests.exceptions.ConnectionError as e:
            logger.error(f"Ошибка подключения к серверу ЦБ РФ: {str(e)}")
            raise ConnectionError(f"Не удалось подключиться к серверу ЦБ РФ: {e}")

        if response.status_code == 200:
            logger.info("Успешное получение данных от ЦБ РФ")

            # Получаем текст XML-ответа
            xml_content = response.text

            # Ищем все блоки валют в XML
            valute_pattern = r'<Valute[^>]*>(.*?)</Valute>'
            valute_blocks = re.findall(valute_pattern, xml_content, re.DOTALL)
            logger.info(f"Найдено блоков с валютами в XML: {len(valute_blocks)}")

            processed_currencies = 0
            matched_currencies = 0

            for block in valute_blocks:
                # Извлекаем код валюты
                charcode_match = re.search(r'<CharCode>(.*?)</CharCode>', block)
                # Извлекаем номинал
                nominal_match = re.search(r'<Nominal>(.*?)</Nominal>', block)
                # Извлекаем курс
                value_match = re.search(r'<Value>(.*?)</Value>', block)

                if charcode_match and nominal_match and value_match:
                    currency_code = charcode_match.group(1)
                    nominal = int(nominal_match.group(1))
                    value = value_match.group(1).replace(',', '.')
                    rate_value = float(value)

                    # Рассчитываем курс за 1 единицу валюты
                    rate_per_one = round(rate_value / nominal, 4)
                    processed_currencies += 1

                    # Проверяем, нужна ли эта валюта пользователю
                    if currency_code in user_currencies:
                        currency_rates.append({
                            "currency": currency_code,
                            "rate": str(rate_per_one)
                        })
                        matched_currencies += 1
                        logger.info(f"Добавлена валюта пользователя: {currency_code} = {rate_per_one} ₽")

            logger.info(f"Обработано валют: {processed_currencies}")
            logger.info(f"Найдено валют пользователя: {matched_currencies} из {len(user_currencies)}")

            # Проверяем, все ли валюты пользователя найдены
            found_currencies = [item['currency'] for item in currency_rates]
            missing_currencies = [cur for cur in user_currencies if cur not in found_currencies]

            if missing_currencies:
                logger.warning(f"Не удалось найти курсы для следующих валют: {missing_currencies}")

        else:
            logger.error(f"Ошибка при запросе к ЦБ РФ. Статус код: {response.status_code}")
            raise ConnectionError(f"Сервер ЦБ РФ вернул ошибку: HTTP {response.status_code}")

        logger.info(f"Функция get_currency() успешно завершена. Возвращено {len(currency_rates)} курсов валют")

        return currency_rates

    except FileNotFoundError as e:
        logger.error(f"Ошибка: файл не найден - {str(e)}")
        raise

    except json.JSONDecodeError as e:
        logger.error(f"Ошибка парсинга JSON: {str(e)}")
        raise ValueError(f"Неверный формат JSON файла: {path_to_json}")

    except ConnectionError as e:
        logger.error(f"Ошибка подключения: {str(e)}")
        raise

    except Exception as e:
        logger.error(f"Непредвиденная ошибка в функции get_currency: {str(e)}", exc_info=True)
        raise


def get_stock(path_to_json: str = None) -> list[dict]:
    """Возвращает стоимость акций"""
    try:
        # Используем path_to_json или значение из переменной окружения
        if path_to_json is None:
            path_to_json = os.getenv('STOCK_JSON_PATH')

        if not path_to_json:
            raise ValueError("Путь к JSON файлу не указан")

        logger.info(f"Функция get_stock() вызвана с параметром path_to_json='{path_to_json}'")

        stock_prices = []

        # Проверка существования JSON файла
        logger.info(f"Проверка существования файла: {path_to_json}")
        if not os.path.exists(path_to_json):
            logger.error(f"JSON файл не найден: {path_to_json}")
            raise FileNotFoundError(f"Файл настроек не найден: {path_to_json}")

        # Читаем список акций пользователя из JSON-файла
        logger.info("Чтение списка акций пользователя из JSON-файла")
        try:
            with open(path_to_json, "r", encoding="utf-8") as file:
                data = json.load(file)
                stocks = data.get('user_stocks', [])
                logger.info(f"Загружен список акций пользователя: {stocks}")

                if not stocks:
                    logger.warning("Список акций пользователя пуст. Возвращаем пустой список.")
                    return []

        except json.JSONDecodeError as e:
            logger.error(f"Ошибка парсинга JSON файла: {str(e)}")
            raise ValueError(f"Неверный формат JSON в файле: {path_to_json}")

        logger.info(f"Начинаем обработку {len(stocks)} акций")

        # Получаем настройки из .env
        moex_base_url = os.getenv('MOEX_API_URL', 'https://iss.moex.com/iss/engines/stock/markets/shares/securities')
        request_timeout = int(os.getenv('REQUEST_TIMEOUT', '10'))

        successful_requests = 0
        failed_requests = 0

        for idx, stock in enumerate(stocks, 1):
            logger.info(f"Обработка акции {idx}/{len(stocks)}: {stock}")

            # MOEX ISS URL для получения рыночных данных по конкретной акции
            url = f"{moex_base_url}/{stock}.json"
            logger.debug(f"URL запроса для {stock}: {url}")

            try:
                logger.debug(f"Отправка запроса к MOEX для {stock}")
                response = requests.get(url, timeout=request_timeout)
                logger.debug(f"Получен ответ для {stock}. Статус код: {response.status_code}")

                if response.status_code == 200:
                    logger.debug(f"Успешный ответ для {stock}")
                    result = response.json()
                    price = None

                    # Данные находятся в блоке 'marketdata'
                    logger.debug(f"Поиск данных в блоке 'marketdata' для {stock}")
                    if 'marketdata' in result and 'data' in result['marketdata']:
                        if result['marketdata']['data'] and len(result['marketdata']['data']) > 0:
                            # Получаем список колонок из metadata
                            columns = list(result['marketdata']['metadata'].keys())
                            data_row = result['marketdata']['data'][0]
                            logger.debug(f"Доступные колонки для {stock}: {columns}")
                            logger.debug(f"Данные для {stock}: {data_row}")

                            # Ищем цену последней сделки (LAST) или текущую цену (CURRENTPRICE)
                            for col_name in ['LAST', 'CURRENTPRICE', 'OPEN']:
                                if col_name in columns:
                                    idx_col = columns.index(col_name)
                                    if idx_col < len(data_row) and data_row[idx_col] is not None:
                                        price = data_row[idx_col]
                                        logger.debug(f"Найдена цена для {stock} в колонке '{col_name}': {price}")
                                        break

                            if price is None:
                                logger.warning(
                                    f"Не найдена цена в доступных колонках для {stock}. Доступные колонки: {columns}")
                        else:
                            logger.warning(f"Блок 'data' пуст для {stock}. Возможно, торги по акции не идут")
                    else:
                        logger.warning(f"Блок 'marketdata' отсутствует в ответе для {stock}")
                        logger.debug(f"Доступные блоки в ответе: {list(result.keys())}")

                    if price is not None:
                        stock_prices.append({
                            "stock": stock,
                            "price": round(float(price), 2)
                        })
                        successful_requests += 1
                        logger.info(f"Акция {stock}: цена = {round(float(price), 2)} ₽")
                    else:
                        failed_requests += 1
                        logger.warning(f"Цена для {stock} не найдена (возможно, торги не идут или тикер неверный)")

                else:
                    failed_requests += 1
                    logger.error(f"Ошибка при запросе к MOEX для {stock}. Статус код: {response.status_code}")

            except requests.exceptions.Timeout:
                failed_requests += 1
                logger.error(f"Таймаут при запросе к MOEX для {stock}")

            except requests.exceptions.ConnectionError as e:
                failed_requests += 1
                logger.error(f"Ошибка подключения к MOEX для {stock}: {str(e)}")

            except json.JSONDecodeError as e:
                failed_requests += 1
                logger.error(f"Ошибка парсинга JSON ответа для {stock}: {str(e)}")

            except Exception as e:
                failed_requests += 1
                logger.error(f"Неожиданная ошибка при обработке {stock}: {str(e)}", exc_info=True)

        # Логируем итоговую статистику
        logger.info("=" * 60)
        logger.info("ИТОГОВАЯ СТАТИСТИКА ПОЛУЧЕНИЯ КОТИРОВОК:")
        logger.info(f"  Всего акций в списке: {len(stocks)}")
        logger.info(f"  Успешно получено: {successful_requests}")
        logger.info(f"  Не удалось получить: {failed_requests}")

        if stock_prices:
            logger.info("Успешно полученные котировки:")
            for stock_info in stock_prices:
                logger.info(f"  {stock_info['stock']}: {stock_info['price']} ₽")
        else:
            logger.warning("Не удалось получить котировки ни по одной акции")

        logger.info("=" * 60)
        logger.info(f"Функция get_stock() успешно завершена. Возвращено {len(stock_prices)} котировок")

        return stock_prices

    except FileNotFoundError as e:
        logger.error(f"Ошибка: файл не найден - {str(e)}")
        raise

    except json.JSONDecodeError as e:
        logger.error(f"Ошибка парсинга JSON: {str(e)}")
        raise ValueError(f"Неверный формат JSON файла: {path_to_json}")

    except Exception as e:
        logger.error(f"Непредвиденная ошибка в функции get_stock: {str(e)}", exc_info=True)
        raise
