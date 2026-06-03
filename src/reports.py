import os
from datetime import datetime

import pandas as pd

from utils import logger


def save_report(filename=None):
    """Декоратор для сохранения результатов отчета в файл."""

    def decorator(func):
        def wrapper(*args, **kwargs):
            logger.info(f"Декоратор save_report: начало выполнения функции {func.__name__}")
            logger.debug(f"Параметры декоратора: filename={filename}")

            try:
                # Выполняем декорируемую функцию
                logger.info(f"Вызов функции {func.__name__}()")
                result_df = func(*args, **kwargs)
                logger.info(f"Функция {func.__name__}() выполнилась, получен результат типа {type(result_df)}")

                # Определяем имя файла для сохранения
                if filename is None:
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    output_filename = f"{func.__name__}_{timestamp}.csv"
                    logger.info(f"Имя файла сгенерировано автоматически: {output_filename}")
                else:
                    output_filename = filename
                    logger.info(f"Используется указанное имя файла: {output_filename}")

                # Создаем папку reports, если её нет
                if not os.path.exists("reports"):
                    logger.info("Папка 'reports' не существует, создаем...")
                    os.makedirs("reports")
                    logger.info("Папка 'reports' успешно создана")
                else:
                    logger.debug("Папка 'reports' уже существует")

                file_path = os.path.join("reports", output_filename)
                logger.info(f"Полный путь к файлу отчета: {os.path.abspath(file_path)}")

                # Сохраняем результат в файл, если это непустой DataFrame
                if isinstance(result_df, pd.DataFrame) and not result_df.empty:
                    logger.info(f"Сохранение отчета в файл: {file_path}")
                    result_df.to_csv(file_path, index=False, encoding="utf-8")
                    logger.info(f"Отчет успешно сохранен. Размер файла: {os.path.getsize(file_path)} байт")
                    logger.info(f"Сохранено строк: {len(result_df)}")
                    print(f"Отчет сохранен в файл: {file_path}")
                else:
                    if result_df.empty:
                        logger.warning("DataFrame пуст, отчет не сохранен")
                    else:
                        logger.warning(f"Результат не является DataFrame (тип: {type(result_df)}), отчет не сохранен")

                logger.info(f"Декоратор save_report: завершение функции {func.__name__}")
                return result_df

            except Exception as e:
                logger.error(
                    f"Ошибка в декораторе save_report при выполнении {func.__name__}: {str(e)}", exc_info=True
                )
                raise

        return wrapper

    return decorator


@save_report()
def spending_by_category(category: str, date: str = None):
    """Возвращает траты по категориям за последние 3 месяца от переданной даты"""
    try:
        logger.info("=" * 60)
        logger.info("Функция spending_by_category() вызвана")
        logger.info(f"Параметры: category='{category}', date={date}")

        # Определяем пути к файлу
        current_dir = os.path.dirname(os.path.abspath(__file__))
        excel_path = os.path.join(current_dir, "..", "data", "operations.xlsx")
        excel_path = os.path.abspath(excel_path)
        logger.info(f"Путь к Excel файлу: {excel_path}")

        # Чтение Excel файла
        logger.info(f"Попытка чтения Excel файла: {excel_path}")
        try:
            df = pd.read_excel(excel_path, sheet_name="Отчет по операциям")
            logger.info(f"Файл успешно прочитан. Количество строк в DataFrame: {len(df)}")
            logger.debug(f"Колонки в DataFrame: {df.columns.tolist()}")
        except FileNotFoundError:
            logger.error(f"Файл не найден: {excel_path}")
            print("Файл ../data/operations.xlsx не найден")
            return pd.DataFrame()
        except Exception as e:
            logger.error(f"Ошибка при чтении Excel файла: {str(e)}", exc_info=True)
            raise

        # Преобразуем даты
        logger.info("Преобразование колонки 'Дата платежа' в формат datetime")
        df["Дата платежа"] = pd.to_datetime(df["Дата платежа"], format="%d.%m.%Y", errors="coerce")

        # Проверяем количество некорректных дат
        invalid_dates = df["Дата платежа"].isna().sum()
        if invalid_dates > 0:
            logger.warning(f"Обнаружено {invalid_dates} строк с некорректными датами, они будут исключены")

        df = df.dropna(subset=["Дата платежа"])
        logger.info(f"После удаления некорректных дат осталось строк: {len(df)}")
        logger.debug(f"Диапазон дат в данных: с {df['Дата платежа'].min()} по {df['Дата платежа'].max()}")

        # Определяем конечную дату
        if date is None:
            end_date = datetime.now()
            logger.info(f"Дата не указана, используем текущую дату: {end_date.strftime('%Y-%m-%d')}")
        else:
            end_date = pd.to_datetime(date)
            logger.info(f"Используем указанную дату: {end_date.strftime('%Y-%m-%d')}")

        # Начальная дата (3 месяца назад)
        start_date = end_date - pd.DateOffset(months=3)
        logger.info(f"Период анализа: с {start_date.strftime('%Y-%m-%d')} по {end_date.strftime('%Y-%m-%d')}")

        # Проверяем, есть ли данные за указанный период
        date_mask = (df["Дата платежа"] >= start_date) & (df["Дата платежа"] <= end_date)
        available_dates = df[date_mask]
        logger.info(f"За период найдено строк: {len(available_dates)}")

        # Фильтруем по категории и дате
        logger.info(f"Фильтрация по категории: '{category}'")
        mask = (df["Категория"] == category) & (df["Дата платежа"] >= start_date) & (df["Дата платежа"] <= end_date)

        result = df[mask].copy()
        logger.info(f"После фильтрации по категории '{category}' осталось строк: {len(result)}")

        # Сортируем по дате (от новых к старым)
        result = result.sort_values("Дата платежа", ascending=False)
        logger.debug("Данные отсортированы по дате (убывание)")

        # Выводим статистику
        if not result.empty:
            total = result["Сумма операции"].sum()
            logger.info(f"Статистика по категории '{category}':")
            logger.info(f"  Общая сумма трат: {total:.2f} ₽")
            logger.info(f"  Количество операций: {len(result)}")
            logger.info(f"  Средняя сумма операции: {total / len(result):.2f} ₽")
            logger.info(f"  Максимальная сумма: {result['Сумма операции'].max():.2f} ₽")
            logger.info(f"  Минимальная сумма: {result['Сумма операции'].min():.2f} ₽")

            print(f"Траты на '{category}' за 3 месяца: {total:.2f}")
            print(f"Период: {start_date.strftime('%Y-%m-%d')} - {end_date.strftime('%Y-%m-%d')}")
            print(f"Количество операций: {len(result)}")
        else:
            logger.warning(f"Не найдено операций по категории '{category}' за последние 3 месяца")
            print(f"Нет операций по категории '{category}' за последние 3 месяца")

        # Логируем информацию о возвращаемом DataFrame
        logger.info(
            f"Функция spending_by_category() возвращает DataFrame с "
            f"{len(result)} строками и {len(result.columns)} колонками"
        )
        logger.info("=" * 60)

        return result

    except Exception as e:
        logger.error(f"Ошибка в функции spending_by_category: {str(e)}", exc_info=True)
        print(f"Произошла ошибка при анализе трат: {e}")
        return pd.DataFrame()
