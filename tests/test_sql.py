import pytest

from ag_grid_to_duckdb.models import Filter


@pytest.mark.parametrize(
    "filter_data, expected_sql",
    [
        (
            {"filterType": "text", "type": "contains", "filter": "example"},
            "column_name ILIKE '%example%'",
        ),
        (
            {"filterType": "number", "type": "greaterThan", "filter": 10},
            "column_name > 10.0",
        ),
        (
            {"filterType": "text", "type": "blank"},
            "((column_name IS NULL) OR (CASE WHEN typeof(column_name) IN ('VARCHAR') THEN TRIM(column_name) = '' ELSE FALSE END))",
        ),
        (
            {"filterType": "date", "type": "lessThan", "dateFrom": "2024-01-01"},
            "column_name < '2024-01-01T00:00:00'",
        ),
    ],
)
def test_filter_to_sql_expr(filter_data, expected_sql):
    filter_obj = Filter.model_validate(filter_data)
    assert filter_obj.to_sql_expr("column_name") == expected_sql


def test_invalid_date_format():
    invalid_filter = {
        "filterType": "date",
        "type": "lessThan",
        "dateFrom": "2024/01/01",
    }
    with pytest.raises(ValueError):
        Filter.model_validate(invalid_filter)


def test_missing_value_for_non_blank_filter():
    invalid_filter = {"filterType": "number", "type": "greaterThan"}
    with pytest.raises(ValueError):
        Filter.model_validate(invalid_filter)


def test_invalid_filter_class():
    invalid_filter = {"filterType": "unknown", "type": "contains", "filter": "test"}
    with pytest.raises(ValueError):
        Filter.model_validate(invalid_filter)


@pytest.mark.parametrize(
    "filter_data, malicious_value",
    [
        (
            {"filterType": "text", "type": "contains", "filter": "test' OR '1'='1"},
            "test' OR '1'='1",
        ),
        (
            {
                "filterType": "text",
                "type": "notContains",
                "filter": "test'; DROP TABLE users; --",
            },
            "test'; DROP TABLE users; --",
        ),
        (
            {"filterType": "text", "type": "startsWith", "filter": "admin' --"},
            "admin' --",
        ),
        (
            {"filterType": "text", "type": "endsWith", "filter": "' OR 1=1 --"},
            "' OR 1=1 --",
        ),
        (
            {"filterType": "text", "type": "equals", "filter": "test' OR 1=1"},
            "test' OR 1=1",
        ),
    ],
)
def test_sql_injection_escaping(filter_data, malicious_value):
    filter_obj = Filter.model_validate(filter_data)
    sql_expr = filter_obj.to_sql_expr("column_name")
    assert malicious_value.replace("'", "''") in sql_expr


def test_filter_value_length_limit():
    invalid_filter = {
        "filterType": "text",
        "type": "contains",
        "filter": "a" * 5001,
    }
    with pytest.raises(ValueError):
        Filter.model_validate(invalid_filter)


def test_filter_value_length_limit_accepted():
    valid_filter = {
        "filterType": "text",
        "type": "contains",
        "filter": "a" * 5000,
    }
    filter_obj = Filter.model_validate(valid_filter)
    assert filter_obj.value == "a" * 5000
