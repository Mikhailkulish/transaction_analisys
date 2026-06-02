import json

import pandas as pd


def anylize_cashback(file_path: str, year: int, month: int) -> str:
    """Анализирует выгодные категории повышенного кэшбэка"""
    df = pd.read_excel(file_path)
    df["Дата операции"] = pd.to_datetime(df["Дата операции"], format="%d.%m.%Y %H:%M:%S")
    filtered_data = df[
        (df["Дата операции"].dt.year == year)
        &
        (df["Дата операции"].dt.month == month)
        ]

    filtered_data = filtered_data[
        filtered_data["Кэшбэк"] > 0
        ]

    filtered_data = filtered_data[
        filtered_data["Сумма платежа"] < 0
        ]

    expenses_by_category = filtered_data.groupby('Категория')["Сумма платежа"].sum().abs()
    cashback_by_category = (expenses_by_category // 100).astype(int)
    result = cashback_by_category.to_dict()

    return json.dumps(result, ensure_ascii=False, indent=4)
