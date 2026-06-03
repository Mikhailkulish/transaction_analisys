import json
import os
import pandas as pd
from utils import logger


def anylize_cashback(file_path: str, year: int, month: int) -> str:
    """Анализирует выгодные категории повышенного кэшбэка"""
    try:
        logger.info("=" * 60)
        logger.info(f"Функция anylize_cashback() вызвана")
        logger.info(f"Параметры: file_path='{file_path}', year={year}, month={month}")

        # Проверка существования файла
        if not os.path.exists(file_path):
            logger.error(f"Файл не найден: {file_path}")
            raise FileNotFoundError(f"Файл не найден: {file_path}")

        # Чтение Excel файла
        logger.info(f"Чтение Excel файла: {file_path}")
        df = pd.read_excel(file_path)
        logger.info(f"Файл успешно прочитан. Количество строк: {len(df)}")

        # Преобразование дат
        df["Дата операции"] = pd.to_datetime(df["Дата операции"], format="%d.%m.%Y %H:%M:%S")

        # Фильтрация по году и месяцу
        filtered_data = df[
            (df["Дата операции"].dt.year == year) &
            (df["Дата операции"].dt.month == month) &
            (df["Кэшбэк"] > 0) &
            (df["Сумма платежа"] < 0)
            ]
        logger.info(f"После фильтрации осталось строк: {len(filtered_data)}")

        if filtered_data.empty:
            logger.warning(f"Нет данных для анализа за {month}.{year}")
            return json.dumps({}, ensure_ascii=False, indent=4)

        # Группировка и расчет
        expenses_by_category = filtered_data.groupby('Категория')["Сумма платежа"].sum().abs()
        cashback_by_category = (expenses_by_category // 100).astype(int)

        # Логируем результаты
        for category, cashback in cashback_by_category.items():
            expenses = expenses_by_category[category]
            logger.info(f"  {category}: расход = {expenses:.2f} ₽, кэшбэк = {cashback} ₽")

        # Формируем результат (преобразуем в обычный словарь Python)
        result = {}
        for category, cashback in cashback_by_category.items():
            result[category] = int(cashback)  # Явно преобразуем в int

        total_cashback = sum(result.values())
        logger.info(f"Общая сумма кэшбэка: {total_cashback} ₽")
        logger.info("Функция anylize_cashback() успешно завершена")
        logger.info("=" * 60)

        return json.dumps(result, ensure_ascii=False, indent=4)

    except Exception as e:
        logger.error(f"Ошибка: {str(e)}", exc_info=True)
        raise
