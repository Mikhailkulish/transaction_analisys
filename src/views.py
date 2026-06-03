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
from utils import logger


def main_info(date_time: str) -> Dict[str, Any]:
    """Реализует набор функций и главную функцию, принимающую на вход строку с датой и временем в формате
    YYYY-MM-DD HH:MM:SS и возвращающую JSON-ответ с данными"""

    logger.info("=== НАЧАЛО РАБОТЫ main_info ===")  # ИСПОЛЬЗУЕМ ЛОГГЕР
    logger.info(f"Получена дата и время: {date_time}")

    try:
        # Срез из файла по диапазону дат
        logger.info("Получение диапазона дат...")
        time_period = get_data_time(date_time)
        logger.debug(f"Диапазон дат: {time_period}")

        current_dir = os.path.dirname(os.path.abspath(__file__))
        project_root = os.path.dirname(current_dir)
        excel_path = os.path.join(project_root, "data", "operations.xlsx")
        logger.info(f"Путь к Excel файлу: {excel_path}")

        logger.info("Фильтрация данных по периоду...")
        sorted_df = get_path_and_period(excel_path, time_period)
        logger.info(f"После фильтрации получено {len(sorted_df)} строк")

        # 1. Приветствие
        logger.info("Получение приветствия...")
        greeting = get_time_for_greeting()
        logger.info(f"Приветствие: {greeting}")

        # 2. По каждой карте
        logger.info("Анализ расходов по картам...")
        card = get_card_with_spend(sorted_df)
        logger.info(f"Найдено {len(card)} карт с расходами")

        # 3. Топ-5 транзакций по сумме платежа
        logger.info("Получение топ-5 транзакций...")
        top_transactions = get_top_transactions(sorted_df, 5)
        logger.info(f"Получено {len(top_transactions)} топ-транзакций")

        # 4. Курс валют
        logger.info("Получение курсов валют...")
        user_settings_path = os.path.join(project_root, "data", "user_settings.json")
        currency_rates = get_currency(user_settings_path)
        logger.info(f"Получено {len(currency_rates)} курсов валют")

        # 5. Стоимость акций
        logger.info("Получение стоимости акций...")
        stock_prices = get_stock(user_settings_path)
        logger.info(f"Получено {len(stock_prices)} котировок акций")

        data = {
            "greeting": greeting,
            "cards": card,
            "top_transactions": top_transactions,
            "currency_rates": currency_rates,
            "stock_prices": stock_prices
        }

        json_data = json.dumps(data, ensure_ascii=False, indent=4)
        logger.info("main_info успешно завершила работу")
        logger.info("=== КОНЕЦ РАБОТЫ main_info ===")

        return json_data

    except Exception as e:
        logger.error(f"Ошибка в main_info: {str(e)}", exc_info=True)
        raise
