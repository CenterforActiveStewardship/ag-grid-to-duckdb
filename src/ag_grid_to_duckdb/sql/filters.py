from datetime import datetime
from typing import Any, Callable

SQL_FILTER_FNC = Callable[[str, Any], str]


def _escape_sql_string(value: str) -> str:
    return value.replace("'", "''")


def contains(col: str, value: str) -> str:
    escaped = _escape_sql_string(value)
    return f"{col} ILIKE '%{escaped}%'"


def does_not_contain(col: str, value: str) -> str:
    escaped = _escape_sql_string(value)
    return f"{col} NOT ILIKE '%{escaped}%'"


def begins_with(col: str, value: str) -> str:
    escaped = _escape_sql_string(value)
    return f"{col} ILIKE '{escaped}%'"


def ends_with(col: str, value: str) -> str:
    escaped = _escape_sql_string(value)
    return f"{col} ILIKE '%{escaped}'"


def greater_than(col: str, value: float) -> str:
    return f"{col} > {value}"


def greater_than_or_equal_to(col: str, value: float) -> str:
    return f"{col} >= {value}"


def less_than(col: str, value: float) -> str:
    return f"{col} < {value}"


def less_than_or_equal_to(col: str, value: float) -> str:
    return f"{col} <= {value}"


def between_numeric_or_date(
    col: str, value: tuple[float, float] | tuple[datetime, datetime]
) -> str:
    start, end = value
    if isinstance(start, datetime) and isinstance(end, datetime):
        return f"{col} BETWEEN '{start.isoformat()}' AND '{end.isoformat()}'"
    return f"{col} BETWEEN {start} AND {end}"


def before(col: str, value: datetime) -> str:
    return f"{col} < '{value.isoformat()}'"


def after(col: str, value: datetime) -> str:
    return f"{col} > '{value.isoformat()}'"


def equals(col: str, value: str | datetime | Any) -> str:
    if isinstance(value, str):
        escaped = _escape_sql_string(value)
        return f"LOWER({col}) = LOWER('{escaped}')"
    if isinstance(value, datetime):
        return f"{col} = '{value.isoformat()}'"
    return f"{col} = {value}"


def not_equal(col: str, value: str | datetime | Any) -> str:
    if isinstance(value, str):
        escaped = _escape_sql_string(value)
        return f"LOWER({col}) <> LOWER('{escaped}')"
    if isinstance(value, datetime):
        return f"{col} <> '{value.isoformat()}'"
    return f"{col} <> {value}"


def is_blank(col: str, _=None) -> str:
    return (
        f"(({col} IS NULL) OR "
        f"(CASE WHEN typeof({col}) IN ('VARCHAR') THEN TRIM({col}) = '' ELSE FALSE END))"
    )


def is_not_blank(col: str, _=None) -> str:
    return (
        f"(({col} IS NOT NULL) AND "
        f"(CASE WHEN typeof({col}) IN ('VARCHAR') THEN TRIM({col}) <> '' ELSE TRUE END))"
    )
