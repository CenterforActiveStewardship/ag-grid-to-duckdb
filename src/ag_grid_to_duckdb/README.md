# ag_grid_to_sql

Standalone extraction of the ag-grid filter-to-SQL binding from this repo.

Contents:
- Typed ag-grid filter models
- DuckDB-oriented SQL `WHERE` generation
- A small `read_parquet(...)` query helper that returns a DuckDB relation
- Local tests for the extracted behavior

Not included:
- FastAPI request parsing
- Polars helpers
- Repo-specific schema constants or join templates
