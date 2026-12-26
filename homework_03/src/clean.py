
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[1]
INPUT_PATH = BASE_DIR / "data" / "raw" / "byn_cbr_2026_raw.csv"
OUTPUT_DIR = BASE_DIR / "data" / "processed"

REQUIRED_COLUMNS = ["date", "nominal", "value"]

def log_step(
    journal: list[dict],
    step: str,
    before: int,
    after: int,
    decision: str,
) -> None:
    """Добавляет информацию об этапе в журнал очистки."""
    journal.append({
        "step": step,
        "rows_before": before,
        "rows_after": after,
        "rows_removed": before - after,
        "decision": decision,
    })

def load_data(path: Path) -> pd.DataFrame:
    """Загружает исходный CSV без изменения файла."""
    if not path.exists():
        raise FileNotFoundError(f"Исходный файл не найден: {path}")

    df = pd.read_csv(path)

    missing_columns = set(REQUIRED_COLUMNS) - set(df.columns)
    if missing_columns:
        raise ValueError(
            f"В исходном файле отсутствуют столбцы: {missing_columns}"
        )

    return df

def convert_types(
    df: pd.DataFrame,
    journal: list[dict],
) -> pd.DataFrame:
    """Преобразует исходные поля в необходимые типы."""
    before = len(df)
    out = df.copy()

    original_dates = out["date"].copy()
    out["date"] = pd.to_datetime(
        original_dates,
        format="%d.%m.%Y",
        errors="coerce",
    )

    if (original_dates.notna() & out["date"].isna()).any():
        raise ValueError("Обнаружены даты с некорректным форматом.")

    original_nominal = out["nominal"].copy()
    nominal_numeric = pd.to_numeric(
        original_nominal,
        errors="coerce",
    )

    if (original_nominal.notna() & nominal_numeric.isna()).any():
        raise ValueError("Обнаружены некорректные значения nominal.")

    if nominal_numeric.dropna().mod(1).ne(0).any():
        raise ValueError("Номинал должен быть целым числом.")

    out["nominal"] = nominal_numeric.astype("Int64")

    original_value = out["value"].copy()
    out["value"] = pd.to_numeric(
        original_value,
        errors="coerce",
    )

    if (original_value.notna() & out["value"].isna()).any():
        raise ValueError("Обнаружены некорректные значения курса.")

    log_step(
        journal,
        "01_convert_types",
        before,
        len(out),
        "date -> datetime; nominal -> Int64; value -> numeric.",
    )

    return out

def remove_exact_duplicates(
    df: pd.DataFrame,
    journal: list[dict],
) -> pd.DataFrame:
    """Удаляет только полностью одинаковые строки."""
    before = len(df)
    out = df.drop_duplicates().copy()

    log_step(
        journal,
        "02_remove_exact_duplicates",
        before,
        len(out),
        "Удалены только полные дубликаты. Повторы даты с разными "
        "значениями не удаляются автоматически.",
    )

    return out

def validate_values(
    df: pd.DataFrame,
    journal: list[dict],
) -> pd.DataFrame:
    """Проверяет пропуски и допустимые значения."""
    before = len(df)
    out = df.copy()

    # Критические поля должны быть заполнены.
    assert out[REQUIRED_COLUMNS].notna().all().all(), (
        "Обнаружены пропуски в критических полях."
    )

    assert (out["value"] > 0).all(), (
        "Обнаружены неположительные значения курса."
    )

    assert (out["nominal"] > 0).all(), (
        "Обнаружены неположительные значения номинала."
    )

    assert (out["nominal"] == 1).all(), (
        "Обнаружен неожиданный номинал. "
        "Необходимо проверить исходные данные."
    )

    # Проверяем уникальность бизнес-ключа.
    assert out["date"].is_unique, (
        "Обнаружены повторяющиеся даты. "
        "Необходимо проверить конфликтующие записи."
    )

    # Проверяем хронологическую последовательность.
    out = out.sort_values("date").reset_index(drop=True)

    log_step(
        journal,
        "03_validate_values",
        before,
        len(out),
        "Проверены пропуски, положительность курса и номинала, "
        "значение номинала и уникальность дат.",
    )

    return out

def add_features(
    df: pd.DataFrame,
    journal: list[dict],
) -> pd.DataFrame:
    """Добавляет признаки для дальнейшего анализа курса."""
    before = len(df)
    out = df.copy()

    out["year_month"] = out["date"].dt.strftime("%Y-%m")

    out["change_from_previous"] = out["value"].diff()

    log_step(
        journal,
        "04_add_features",
        before,
        len(out),
        "Добавлены year_month и change_from_previous. "
        "Изменение рассчитывается относительно предыдущего "
        "доступного наблюдения.",
    )

    return out

def validate_final(
    df: pd.DataFrame,
    journal: list[dict],
) -> pd.DataFrame:
    """Выполняет итоговые проверки очищенного набора."""
    before = len(df)

    assert not df.empty, "После очистки датасет пуст."
    assert df["date"].notna().all(), "Есть пустые даты."
    assert df["date"].is_unique, "Даты не уникальны."
    assert (df["value"] > 0).all(), "Есть неположительный курс."
    assert df["nominal"].eq(1).all(), "Номинал отличается от 1."
    assert df["date"].is_monotonic_increasing, (
        "Данные не отсортированы по дате."
    )

    log_step(
        journal,
        "05_validate_final",
        before,
        len(df),
        "Все итоговые проверки пройдены.",
    )

    return df

def clean_dataframe(
    raw: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Запускает полный конвейер очистки."""
    journal: list[dict] = []

    clean = (
        raw.copy()
        .pipe(convert_types, journal)
        .pipe(remove_exact_duplicates, journal)
        .pipe(validate_values, journal)
        .pipe(add_features, journal)
        .pipe(validate_final, journal)
    )

    return clean, pd.DataFrame(journal)

def build_quality_report(
    raw: pd.DataFrame,
    clean: pd.DataFrame,
) -> dict:
    """Формирует отчёт о качестве данных."""
    return {
        "input_rows": int(len(raw)),
        "output_rows": int(len(clean)),
        "exact_duplicates_removed": int(raw.duplicated().sum()),
        "missing_values_after_cleaning": {
            column: int(clean[column].isna().sum())
            for column in REQUIRED_COLUMNS
        },
        "date_unique": bool(clean["date"].is_unique),
        "nominal_values": [
            int(value) for value in clean["nominal"].unique()
        ],
        "date_min": clean["date"].min().strftime("%Y-%m-%d"),
        "date_max": clean["date"].max().strftime("%Y-%m-%d"),
        "value_min": round(float(clean["value"].min()), 4),
        "value_max": round(float(clean["value"].max()), 4),
        "value_mean": round(float(clean["value"].mean()), 4),
        "value_median": round(float(clean["value"].median()), 4),
        "checks_passed": True,
    }

def main() -> None:
    """Запускает очистку и сохраняет результаты."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    raw = load_data(INPUT_PATH)

    clean, journal = clean_dataframe(raw)

    clean_path = OUTPUT_DIR / "byn_cbr_2026_clean.csv"
    journal_path = OUTPUT_DIR / "cleaning_journal.csv"
    report_path = OUTPUT_DIR / "quality_report.json"

    clean.to_csv(clean_path, index=False, date_format="%Y-%m-%d")
    journal.to_csv(journal_path, index=False)

    report = build_quality_report(raw, clean)

    report_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=4),
        encoding="utf-8",
    )

    print(journal.to_string(index=False))
    print("\nВсе проверки пройдены.")
    print(f"Строк: {len(raw)} -> {len(clean)}")
    print(f"Очищенные данные: {clean_path}")
    print(f"Журнал очистки: {journal_path}")
    print(f"Отчёт о качестве: {report_path}")

if __name__ == "__main__":
    main()