from pathlib import Path

import duckdb

from .exceptions import EmptyFilterError
from .models import FilterModel


def build_parquet_query(
    *,
    filter_model: FilterModel,
    select_sql: str = "*",
    limit: int | None = None,
    offset: int = 0,
) -> str:
    """
    Build a parameterized DuckDB query against read_parquet(?).

    Notes:
    - `select_sql` is inserted verbatim and is expected to be trusted by the caller.
    - Column names referenced by `filter_model` are also treated as trusted identifiers.
    """
    if filter_model.is_empty():
        raise EmptyFilterError("At least one filter is required.")
    if limit is not None and limit < 1:
        raise ValueError("limit must be >= 1 when provided.")
    if offset < 0:
        raise ValueError("offset must be >= 0.")

    where_filter = filter_model.to_filter_expr()
    clauses = [
        "--duckdb parameterized sql",
        "SELECT",
        select_sql,
        "FROM read_parquet(?)",
        where_filter,
    ]

    if limit is not None:
        clauses.append(f"LIMIT {limit}")
    if offset:
        clauses.append(f"OFFSET {offset}")

    return "\n".join(clauses)


def query_parquet(
    *,
    conn: duckdb.DuckDBPyConnection,
    table_path: str | Path,
    filter_model: FilterModel,
    select_sql: str = "*",
    limit: int | None = None,
    offset: int = 0,
) -> duckdb.DuckDBPyRelation:
    query = build_parquet_query(
        filter_model=filter_model,
        select_sql=select_sql,
        limit=limit,
        offset=offset,
    )
    return conn.query(query, params=[str(table_path)])
