from datetime import datetime
from idlelib.iomenu import encoding

import pandas as pd
from typing import List
from pandas import DataFrame
import json
from pandas.core.interchange.dataframe_protocol import DataFrame
import requests
import re


def get_time_for_greeting():
    """Возвращает  приветствие, в зависимости от времени суток"""
    user_datetime_hour = datetime.now().hour
    if 5 <= user_datetime_hour < 12:
        return "Доброе утро"
    elif 12 <= user_datetime_hour < 18:
        return "Добрый день"
    elif 18 <= user_datetime_hour < 22:
        return "Добрый вечер"
    else:
        return "Доброй ночи"


def get_data_time(date_time: str, date_format: str = "%Y-%m-%d %H:%M:%S") -> List[str]:
    """Возвращает диапазон дат от начала месяца"""
    dt = datetime.strptime(date_time, date_format)
    start_of_month = dt.replace(day=1)
    return [
        start_of_month.strftime("%d.%m.%Y %H:%M:%S"),
        dt.strftime("%d.%m.%Y %H:%M:%S")
    ]

def get_path_and_period(path_to_file: str, period_date: list) -> DataFrame:
    """Возвращает DataFrame с данными в диапазоне от начала месяца до текущей даты"""
    df = pd.read_excel(path_to_file, sheet_name="Отчет по операциям")
    df["Дата операции"] = pd.to_datetime(df["Дата операции"], dayfirst=True)
    start_date = datetime.strptime(period_date[0], "%d.%m.%Y %H:%M:%S")
    end_date = datetime.strptime(period_date[1], "%d.%m.%Y %H:%M:%S")

    filtered_df = df[
        (df["Дата операции"] >= start_date) &
        (df["Дата операции"] <= end_date)
    ]
    sorted_df = filtered_df.sort_values(by="Дата операции", ascending=True)

    return sorted_df


def get_card_with_spend(sorted_df: DataFrame) -> list[dict]:
    """Возвращает данные с расходами по каждой карте"""
    card_spent_transactions = []
    card_sorted = sorted_df[
        [
            "Номер карты",
            "Сумма операции",
            "Кэшбэк",
            "Сумма операции с округлением"
        ]
    ]
    for index, row in card_sorted.iterrows():
        if row["Сумма операции"] < 0:
            last_digits = str(row["Номер карты"]).replace("*", "")
            total_spent = row["Сумма операции с округлением"]
            cashback = total_spent // 100
            row = {
                "last_digits": last_digits,
                "total_spent": total_spent,
                "cashback": cashback
            }
            card_spent_transactions.append(row)

    return card_spent_transactions


def get_top_transactions(sorted_df: DataFrame, get_top: int) -> list[dict]:
    """Возвращает данные по топ-транзакциям"""
    top_pay_transactions = []
    sorted_pay_df = sorted_df.sort_values(by="Сумма операции", ascending=False)
    top_transactions = sorted_pay_df.head(get_top)
    top_transactions_sorted = top_transactions[
        [
            "Дата платежа",
            "Сумма операции",
            "Категория",
            "Описание"
        ]
    ]
    for index, row in top_transactions_sorted.iterrows():
        transaction = {
            "date": f"{row['Дата платежа']}",
            "amount": f"{row['Сумма операции']}",
            "category": f"{row['Категория']}",
            "description": f"{row['Описание']}"
        }
        top_pay_transactions.append(transaction)

    return top_pay_transactions


def get_currency(path_to_json: str) -> List[Dict[str, str]]:
    """
    Получает курсы валют с официального сайта ЦБ РФ.
    Возвращает список словарей с кодами валют и их курсами к рублю.
    """
    currency_rates = []

    # Читаем список валют пользователя из JSON-файла
    with open(path_to_json, "r", encoding="utf-8") as file:
        data = json.load(file)
        user_currencies = data['user_currencies']

    # URL для получения ежедневных курсов с сайта ЦБ РФ (XML)
    cbr_url = "https://www.cbr.ru/scripts/XML_daily.asp"

    # Делаем запрос к серверу ЦБ РФ
    response = requests.get(cbr_url)

    if response.status_code == 200:
        # Получаем текст XML-ответа
        xml_content = response.text

        # Ищем все блоки валют в XML
        # Каждый блок Valute имеет вид: <Valute ID="..."> ... </Valute>
        valute_pattern = r'<Valute[^>]*>(.*?)</Valute>'
        valute_blocks = re.findall(valute_pattern, xml_content, re.DOTALL)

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

                # Проверяем, нужна ли эта валюта пользователю
                if currency_code in user_currencies:
                    currency_rates.append({
                        "currency": currency_code,
                        "rate": str(rate_per_one)
                    })

    return currency_rates

def get_stock(path_to_json: str) -> list[dict]:
    """Возвращает стоимость акций"""

    stock_prices = []

    with open(path_to_json, "r", encoding="utf-8") as file:
        data = json.load(file)
        stocks = data.get('user_stocks', [])

    for stock in stocks:
        # MOEX ISS URL для получения рыночных данных по конкретной акции
        url = f"https://iss.moex.com/iss/engines/stock/markets/shares/securities/{stock}.json"

        try:
            response = requests.get(url, timeout=10)

            if response.status_code == 200:
                result = response.json()
                price = None

                # Данные находятся в блоке 'marketdata' [citation:5]
                if 'marketdata' in result and 'data' in result['marketdata']:
                    if result['marketdata']['data'] and len(result['marketdata']['data']) > 0:
                        # Получаем список колонок из metadata
                        columns = list(result['marketdata']['metadata'].keys())
                        data_row = result['marketdata']['data'][0]

                        # Ищем цену последней сделки (LAST) или текущую цену (CURRENTPRICE)
                        for col_name in ['LAST', 'CURRENTPRICE', 'OPEN']:
                            if col_name in columns:
                                idx = columns.index(col_name)
                                if idx < len(data_row) and data_row[idx] is not None:
                                    price = data_row[idx]
                                    break

                if price is not None:
                    stock_prices.append({
                        "stock": stock,
                        "price": round(float(price), 2)
                    })
                else:
                    print(f"Цена для {stock} не найдена (возможно, торги не идут или тикер неверный)")

        except Exception as e:
            print(f"Ошибка при получении {stock}: {e}")

    return stock_prices