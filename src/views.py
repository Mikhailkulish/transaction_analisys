import json
import os
from datetime import datetime
import pandas as pd
import requests


def load_excel(filename):
    """Загрузка данных из Excel файла в папке data"""
    current_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(current_dir)
    filepath = os.path.join(project_root, "data", filename)
    return pd.read_excel(filepath)


def get_greeting(datetime_str):
    """Возвращает приветствие в зависимости от времени"""
    hour = datetime.strptime(datetime_str, "%Y-%m-%d %H:%M:%S").hour

    if 6 <= hour < 12:
        return "Доброе утро"
    elif 12 <= hour < 18:
        return "Добрый день"
    elif 18 <= hour < 24:
        return "Добрый вечер"
    else:
        return "Доброй ночи"


def get_cards_data(datetime_str):
    """Возвращает для каждой карты данные"""
    target_dt = datetime.strptime(datetime_str, "%Y-%m-%d %H:%M:%S")

    df = load_excel("operations.xlsx")

    # Преобразуем дату с правильным форматом
    df['Дата операции'] = pd.to_datetime(df['Дата операции'], dayfirst=True, format='%d.%m.%Y %H:%M:%S')
    df = df[df['Дата операции'] <= target_dt]

    # Группируем по номеру карты и суммируем сумму платежа
    expenses = df.groupby('Номер карты')['Сумма платежа'].sum()

    return [
        {
            "last4": str(card)[-4:],
            "total_expenses": round(total, 2),
            "cashback": int(total // 100)
        }
        for card, total in expenses.items()
    ]


def get_top5_transactions(datetime_str):
    """Возвращает топ-5 транзакций"""
    target_dt = datetime.strptime(datetime_str, "%Y-%m-%d %H:%M:%S")

    df = load_excel("operations.xlsx")

    # Преобразуем дату с правильным форматом
    df['Дата операции'] = pd.to_datetime(df['Дата операции'], dayfirst=True, format='%d.%m.%Y %H:%M:%S')
    df = df[df['Дата операции'] <= target_dt]

    # Берем топ-5 по сумме платежа
    df_top5 = df.nlargest(5, 'Сумма платежа')

    return [
        {
            "amount": round(row['Сумма платежа'], 2),
            "card_last4": str(row['Номер карты'])[-4:],
            "datetime": row['Дата операции'].strftime("%Y-%m-%d %H:%M:%S")
        }
        for _, row in df_top5.iterrows()
    ]


def get_exchange_rates():
    """Запрашивает курсы валют с официального сайта ЦБ РФ"""
    try:
        url = "https://www.cbr-xml-daily.ru/daily_json.js"
        response = requests.get(url, timeout=10)
        data = response.json()

        return {
            "USD": round(data["Valute"]["USD"]["Value"], 2),
            "EUR": round(data["Valute"]["EUR"]["Value"], 2),
            "CNY": round(data["Valute"]["CNY"]["Value"], 2)
        }
    except Exception as e:
        print(f"Ошибка получения курсов валют: {e}")
        return {"USD": 91.50, "EUR": 99.20, "CNY": 12.65}


def get_stock_prices():
    """Возвращает стоимость акций S&P500"""
    try:
        df = load_excel("stocks.xlsx")
        # Предполагаем, что в файле stocks.xlsx есть колонки 'symbol' и 'price'
        return dict(zip(df['symbol'], df['price']))
    except:
        # Если файла нет или нет нужных колонок, возвращаем тестовые данные
        return {
            "AAPL": 175.34,
            "GOOGL": 138.56,
            "MSFT": 420.72,
            "AMZN": 185.21,
            "TSLA": 178.90
        }


def main(datetime_str):
    """Главная функция"""
    # Проверка формата даты
    try:
        datetime.strptime(datetime_str, "%Y-%m-%d %H:%M:%S")
    except ValueError:
        return json.dumps({
            "error": "Неверный формат даты. Используйте YYYY-MM-DD HH:MM:SS"
        }, ensure_ascii=False, indent=2)

    # Формируем ответ
    response = {
        "greeting": get_greeting(datetime_str),
        "cards": get_cards_data(datetime_str),
        "top5_transactions": get_top5_transactions(datetime_str),
        "exchange_rates": get_exchange_rates(),
        "stocks_sp500": get_stock_prices()
    }

    return json.dumps(response, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    result = main("2026-05-30 14:30:00")
    print(result)