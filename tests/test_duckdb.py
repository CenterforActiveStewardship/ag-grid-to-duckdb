from pathlib import Path

import duckdb
import pytest

from ag_grid_to_duckdb.duckdb import build_parquet_query, query_parquet
from ag_grid_to_duckdb.exceptions import EmptyFilterError
from ag_grid_to_duckdb.models import FilterModel


@pytest.fixture()
def parquet_path(tmp_path: Path) -> Path:
    parquet_file = tmp_path / "sample.parquet"
    conn = duckdb.connect(":memory:")
    parquet_sql_path = str(parquet_file).replace("'", "''")
    conn.execute(
        f"""
        COPY (
            SELECT * FROM (
                VALUES
                    (1, 'Alpha Corp', 100.0, DATE '2024-01-01'),
                    (2, 'Beta Holdings', 50.0, DATE '2023-06-15'),
                    (3, 'Gamma Labs', 75.0, DATE '2024-08-20')
            ) AS t(id, issuer_name, amount, meeting_date)
        ) TO '{parquet_sql_path}' (FORMAT PARQUET)
        """,
    )
    conn.close()
    return parquet_file


def test_build_parquet_query() -> None:
    filter_model = FilterModel.model_validate(
        {
            "filters": {
                "issuer_name": {
                    "filterType": "text",
                    "type": "contains",
                    "filter": "alpha",
                }
            }
        }
    )

    query = build_parquet_query(
        filter_model=filter_model,
        select_sql="id, issuer_name",
        limit=10,
        offset=5,
    )

    assert "FROM read_parquet(?)" in query
    assert "WHERE (issuer_name ILIKE '%alpha%')" in query
    assert "LIMIT 10" in query
    assert "OFFSET 5" in query


def test_query_parquet_filters_rows(parquet_path: Path) -> None:
    conn = duckdb.connect(":memory:")
    filter_model = FilterModel.model_validate(
        {
            "filters": {
                "amount": {
                    "filterType": "number",
                    "type": "greaterThan",
                    "filter": 60,
                }
            }
        }
    )

    rows = query_parquet(
        conn=conn,
        table_path=parquet_path,
        filter_model=filter_model,
        select_sql="id, issuer_name",
    ).fetchall()

    assert rows == [(1, "Alpha Corp"), (3, "Gamma Labs")]
    conn.close()


def test_query_parquet_with_multifilter_and_pagination(parquet_path: Path) -> None:
    conn = duckdb.connect(":memory:")
    filter_model = FilterModel.model_validate(
        {
            "filters": {
                "id": {
                    "filterType": "number",
                    "type": "greaterThanOrEqualTo",
                    "filter": 1,
                },
                "issuer_name": {
                    "filterType": "text",
                    "operator": "OR",
                    "conditions": [
                        {
                            "filterType": "text",
                            "type": "contains",
                            "filter": "beta",
                        },
                        {
                            "filterType": "text",
                            "type": "contains",
                            "filter": "gamma",
                        },
                    ],
                },
            }
        }
    )

    rows = query_parquet(
        conn=conn,
        table_path=parquet_path,
        filter_model=filter_model,
        select_sql="id, issuer_name",
        limit=1,
        offset=1,
    ).fetchall()

    assert rows == [(3, "Gamma Labs")]
    conn.close()


def test_query_parquet_rejects_empty_filters(parquet_path: Path) -> None:
    conn = duckdb.connect(":memory:")
    empty_filter_model = FilterModel.model_validate({"filters": {}})

    with pytest.raises(EmptyFilterError):
        query_parquet(
            conn=conn,
            table_path=parquet_path,
            filter_model=empty_filter_model,
        )

    conn.close()
