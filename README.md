# ag_grid_to_duckdb

Small Python package for turning ag-grid filter payloads into DuckDB SQL.

It provides:
- Typed models for ag-grid text, number, date, and multi-filter payloads
- SQL `WHERE` clause generation
- A thin DuckDB helper for `read_parquet(?)` queries

It does not provide:
- FastAPI request parsing
- AG Grid `sortModel`, grouping, pivoting, or advanced filters
- Polars helpers
- Repo-specific table schemas or join templates

## Public API

```python
from ag_grid_to_duckdb import (
    EmptyFilterError,
    Filter,
    FilterModel,
    MultiFilter,
    build_parquet_query,
    query_parquet,
)
```

## Usage

### 1. Build a typed filter model

The package expects a payload shaped like ag-grid's `filterModel`, wrapped in a
top-level `filters` object.

```python
from ag_grid_to_duckdb import FilterModel

filter_model = FilterModel.model_validate(
    {
        "filters": {
            "issuer_name": {
                "filterType": "text",
                "type": "contains",
                "filter": "amazon",
            },
            "meeting_date": {
                "filterType": "date",
                "type": "greaterThan",
                "dateFrom": "2024-01-01 00:00:00",
            },
        }
    }
)
```

### 2. Generate a `WHERE` clause

```python
where_sql = filter_model.to_filter_expr()
print(where_sql)
```

Example output:

```sql
WHERE (issuer_name ILIKE '%amazon%') AND (meeting_date > '2024-01-01T00:00:00')
```

### 3. Build a DuckDB parquet query

```python
from ag_grid_to_duckdb import build_parquet_query

query = build_parquet_query(
    filter_model=filter_model,
    select_sql="issuer_name, meeting_date",
    limit=100,
    offset=0,
)

print(query)
```

This produces a parameterized query of the form:

```sql
--duckdb parameterized sql
SELECT
issuer_name, meeting_date
FROM read_parquet(?)
WHERE (issuer_name ILIKE '%amazon%') AND (meeting_date > '2024-01-01T00:00:00')
LIMIT 100
```

### 4. Execute the query with DuckDB

`query_parquet(...)` returns a `duckdb.DuckDBPyRelation`.

```python
from pathlib import Path

import duckdb

from ag_grid_to_duckdb import query_parquet

conn = duckdb.connect(":memory:")
table_path = Path("votes.parquet")

relation = query_parquet(
    conn=conn,
    table_path=table_path,
    filter_model=filter_model,
    select_sql="issuer_name, meeting_date",
    limit=100,
    offset=0,
)

rows = relation.fetchall()
print(rows)
```

## Supported filter payloads

### Text filters

```python
{"filterType": "text", "type": "contains", "filter": "amazon"}
{"filterType": "text", "type": "notContains", "filter": "amazon"}
{"filterType": "text", "type": "startsWith", "filter": "ama"}
{"filterType": "text", "type": "endsWith", "filter": "zon"}
{"filterType": "text", "type": "equals", "filter": "Amazon"}
{"filterType": "text", "type": "notEqual", "filter": "Amazon"}
{"filterType": "text", "type": "blank"}
{"filterType": "text", "type": "notBlank"}
```

### Number filters

```python
{"filterType": "number", "type": "greaterThan", "filter": 10}
{"filterType": "number", "type": "greaterThanOrEqualTo", "filter": 10}
{"filterType": "number", "type": "lessThan", "filter": 10}
{"filterType": "number", "type": "lessThanOrEqualTo", "filter": 10}
{"filterType": "number", "type": "equals", "filter": 10}
{"filterType": "number", "type": "notEqual", "filter": 10}
{"filterType": "number", "type": "inRange", "filter": [10, 20]}
{"filterType": "number", "type": "blank"}
{"filterType": "number", "type": "notBlank"}
```

### Date filters

```python
{
    "filterType": "date",
    "type": "equals",
    "dateFrom": "2024-01-01 00:00:00",
}
{
    "filterType": "date",
    "type": "greaterThan",
    "dateFrom": "2024-01-01 00:00:00",
}
{
    "filterType": "date",
    "type": "lessThan",
    "dateFrom": "2024-01-01 00:00:00",
}
{
    "filterType": "date",
    "type": "inRange",
    "dateFrom": "2024-01-01 00:00:00",
    "dateTo": "2024-12-31 00:00:00",
}
{"filterType": "date", "type": "blank"}
{"filterType": "date", "type": "notBlank"}
```

### Multi-filters

Each column can also use a multi-filter with `AND` or `OR`:

```python
{
    "filterType": "text",
    "operator": "OR",
    "conditions": [
        {"filterType": "text", "type": "contains", "filter": "alpha"},
        {"filterType": "text", "type": "contains", "filter": "beta"},
    ],
}
```

## Notes

- Empty filter sets are allowed at the model layer, but `build_parquet_query(...)`
  and `query_parquet(...)` raise `EmptyFilterError`.
- Text values are escaped for embedded single quotes.
- String filter values are capped at 5000 characters.
- `select_sql` is inserted verbatim and column names are treated as trusted
  identifiers. This package does not quote or validate identifiers for you.
