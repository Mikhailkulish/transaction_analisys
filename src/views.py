import json
import os
from typing import Dict, Any
from utils import (
    get_time_for_greeting,
    get_data_time, get_path_and_period,
    get_card_with_spend,
    get_top_transactions,
    get_currency,
    get_stock
)


def main_info(date_time: str) -> Dict[str, Any]:
    """Реализует набор функций и главную функцию, принимающую на вход строку с датой и временем в формате
    YYYY-MM-DD HH:MM:SS и возвращающую JSON-ответ с данными"""

    # Срез из файла по диапазону дат
    time_period = get_data_time(date_time)
    current_dir = os.path.dirname(os.path.abspath(__file__))  # папка src
    project_root = os.path.dirname(current_dir)  # корень проекта
    excel_path = os.path.join(project_root, "data", "operations.xlsx")
    sorted_df = get_path_and_period(excel_path, time_period)

    # 1. Приветствие
    greeting = get_time_for_greeting()

    # 2. По каждой карте
    card = get_card_with_spend(sorted_df)

    # 3. Топ-5 транзакций по сумме платежа
    top_transactions = get_top_transactions(sorted_df, 5)

    # 4. Курс валют
    currency_rates = get_currency("../data/user_settings.json")

    # 5. Стоимость акций
    stock_prices = get_stock("../data/user_settings.json")


    data = {
        "greeting": greeting,
        #"cards": card,
        #"top_transactions": top_transactions,
        "currency_rates": currency_rates,
        "stock_prices": stock_prices
    }

    json_data = json.dumps(data, ensure_ascii=False, indent=4)

    return json_data

