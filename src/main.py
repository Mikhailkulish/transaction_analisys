import os
import sys
import json
from typing import Dict, Any
from datetime import datetime
import pandas as pd

from reports import spending_by_category
from services import anylize_cashback
from views import main_info
from utils import logger


def main():
    """Главная функция для запуска приложения"""
    logger.info("=" * 60)
    logger.info("ЗАПУСК ПРИЛОЖЕНИЯ")
    logger.info("=" * 60)

    print("=" * 60)
    print("Добро пожаловать в приложение для анализа банковских операций!")
    print("=" * 60)

    # Определяем пути
    current_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(current_dir)
    data_dir = os.path.join(project_root, "data")
    excel_path = os.path.join(data_dir, "operations.xlsx")

    while True:
        print("\nВыберите раздел для работы:")
        print("1. Основная информация (приветствие, курс валют, акции)")
        print("2. Анализ кэшбэка за месяц")
        print("3. Анализ трат по категории за 3 месяца (с сохранением отчета)")
        print("4. Выход")

        choice = input("\nВведите номер раздела (1-4): ").strip()
        logger.info(f"Пользователь выбрал раздел {choice}")

        if choice == "1":
            print("\n--- Раздел 1: Основная информация ---")
            date_time_str = input("Введите дату и время (YYYY-MM-DD HH:MM:SS) или нажмите Enter: ").strip()

            if not date_time_str:
                date_time_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                print(f"Используем текущее время: {date_time_str}")

            logger.info(f"Запрос основной информации для даты: {date_time_str}")

            try:
                result = main_info(date_time_str)
                print("\nРезультат (JSON):")
                print(result)
                logger.info("Основная информация успешно получена")

            except Exception as e:
                logger.error(f"Ошибка при получении основной информации: {e}")
                print(f"Ошибка: {e}")

        elif choice == "2":
            print("\n--- Раздел 2: Анализ кэшбэка ---")

            if not os.path.exists(excel_path):
                print(f"Ошибка: файл не найден - {excel_path}")
                logger.error(f"Файл не найден: {excel_path}")
                continue

            try:
                year = int(input("Введите год (например, 2023): ").strip())
                month = int(input("Введите месяц (1-12): ").strip())

                if month < 1 or month > 12:
                    print("Месяц должен быть от 1 до 12!")
                    logger.warning(f"Введен неверный месяц: {month}")
                    continue

                logger.info(f"Запрос анализа кэшбэка за {month}.{year}")

                result_json = anylize_cashback(excel_path, year, month)

                print("\n" + "=" * 60)
                print("ВЫГОДНЫЕ КАТЕГОРИИ КЭШБЭКА:")
                print("=" * 60)
                print(result_json)

                cashback_data = json.loads(result_json)

                if cashback_data:
                    print("\n" + "-" * 60)
                    print("Детализация по категориям:")
                    print("-" * 60)
                    for category, cashback in cashback_data.items():
                        print(f"  {category}: {cashback} ₽ (кэшбэк)")

                    total_cashback = sum(cashback_data.values())
                    print("-" * 60)
                    print(f"  ИТОГО кэшбэк: {total_cashback} ₽")
                    print("-" * 60)
                else:
                    print("\nНет транзакций с кэшбэком за указанный период")

                logger.info("Анализ кэшбэка успешно завершен")

            except ValueError as e:
                print(f"Ошибка: введите корректные числовые значения! - {e}")
                logger.error(f"Ошибка ввода: {e}")

            except Exception as e:
                logger.error(f"Ошибка при анализе кэшбэка: {e}", exc_info=True)
                print(f"Ошибка: {e}")

        elif choice == "3":
            print("\n--- Раздел 3: Анализ трат по категории за 3 месяца ---")

            if not os.path.exists(excel_path):
                print(f"Ошибка: файл не найден - {excel_path}")
                logger.error(f"Файл не найден: {excel_path}")
                continue

            try:
                category = input("Введите категорию для анализа (например, 'Супермаркеты'): ").strip()

                if not category:
                    print("Категория не может быть пустой!")
                    logger.warning("Пользователь не ввел категорию")
                    continue

                date_str = input("Введите дату (YYYY-MM-DD) или нажмите Enter для текущей даты: ").strip()

                if not date_str:
                    date_str = None
                    logger.info("Дата не указана, будет использована текущая дата")
                else:
                    logger.info(f"Указана дата: {date_str}")

                logger.info(f"Запрос анализа трат по категории '{category}'")

                # Вызываем функцию с декоратором
                result_df = spending_by_category(category, date_str)

                if isinstance(result_df, pd.DataFrame) and not result_df.empty:
                    print("\n" + "=" * 60)
                    print(f"РЕЗУЛЬТАТЫ АНАЛИЗА ПО КАТЕГОРИИ '{category.upper()}':")
                    print("=" * 60)

                    # Выводим первые 10 операций
                    print("\nПоследние 10 операций:")
                    print("-" * 60)
                    print(result_df.head(10).to_string(index=False))

                    # Статистика
                    total = result_df['Сумма операции'].sum()
                    print("-" * 60)
                    print(f"Общая сумма трат: {total:.2f} ₽")
                    print(f"Количество операций: {len(result_df)}")
                    print(f"Средний чек: {total / len(result_df):.2f} ₽")
                    print("=" * 60)

                    logger.info(f"Анализ трат по категории '{category}' успешно завершен")
                else:
                    print(f"\nНет операций по категории '{category}' за последние 3 месяца")
                    logger.warning(f"Не найдено операций по категории '{category}'")

            except Exception as e:
                logger.error(f"Ошибка при анализе трат: {e}", exc_info=True)
                print(f"Ошибка: {e}")

        elif choice == "4":
            logger.info("Пользователь завершил работу приложения")
            print("\nСпасибо за использование приложения! До свидания!")
            break

        else:
            logger.warning(f"Пользователь ввел неверный выбор: {choice}")
            print("\nОшибка: неверный выбор. Пожалуйста, введите число от 1 до 4.")


if __name__ == "__main__":
    main()
