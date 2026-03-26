import pytest

from ag_grid_to_duckdb.models import FilterModel


def test_to_filter_expr_or_and_mix() -> None:
    filter_model = FilterModel.model_validate(
        {
            "filters": {
                "filer_name": {
                    "filterType": "text",
                    "operator": "OR",
                    "conditions": [
                        {"filterType": "text", "type": "contains", "filter": "ab"},
                        {"filterType": "text", "type": "contains", "filter": "to"},
                    ],
                },
                "issuer_name": {
                    "filterType": "text",
                    "type": "contains",
                    "filter": "c",
                },
            }
        }
    )
    assert (
        filter_model.to_filter_expr()
        == "WHERE ((filer_name ILIKE '%ab%') OR (filer_name ILIKE '%to%')) AND (issuer_name ILIKE '%c%')"
    )


def test_to_filter_expr_multiple_multifilters() -> None:
    filter_model = FilterModel.model_validate(
        {
            "filters": {
                "filer_name": {
                    "filterType": "text",
                    "operator": "OR",
                    "conditions": [
                        {"filterType": "text", "type": "contains", "filter": "xyz"},
                        {"filterType": "text", "type": "contains", "filter": "123"},
                    ],
                },
                "issuer_name": {
                    "filterType": "text",
                    "operator": "AND",
                    "conditions": [
                        {
                            "filterType": "text",
                            "type": "contains",
                            "filter": "alpha",
                        },
                        {
                            "filterType": "text",
                            "type": "contains",
                            "filter": "active",
                        },
                    ],
                },
            }
        }
    )
    expected_sql = (
        "WHERE ((filer_name ILIKE '%xyz%') OR (filer_name ILIKE '%123%')) "
        "AND ((issuer_name ILIKE '%alpha%') AND (issuer_name ILIKE '%active%'))"
    )
    assert filter_model.to_filter_expr() == expected_sql


def test_to_filter_expr_numeric_filters() -> None:
    filter_model = FilterModel.model_validate(
        {
            "filters": {
                "amount": {
                    "filterType": "number",
                    "type": "greaterThan",
                    "filter": 1000,
                },
                "quantity": {
                    "filterType": "number",
                    "type": "lessThan",
                    "filter": 50,
                },
            }
        }
    )
    assert (
        filter_model.to_filter_expr() == "WHERE (amount > 1000.0) AND (quantity < 50.0)"
    )


@pytest.mark.parametrize(
    "filter_input, expected_sql",
    [
        (
            {
                "meeting_date": {
                    "dateFrom": "2024-01-01 00:00:00",
                    "dateTo": None,
                    "filterType": "date",
                    "type": "equals",
                }
            },
            "WHERE (meeting_date = '2024-01-01T00:00:00')",
        ),
        (
            {
                "meeting_date": {
                    "dateFrom": "2020-01-01 00:00:00",
                    "dateTo": None,
                    "filterType": "date",
                    "type": "notEqual",
                }
            },
            "WHERE (meeting_date <> '2020-01-01T00:00:00')",
        ),
        (
            {
                "meeting_date": {
                    "dateFrom": "2020-01-01 00:00:00",
                    "dateTo": None,
                    "filterType": "date",
                    "type": "lessThan",
                }
            },
            "WHERE (meeting_date < '2020-01-01T00:00:00')",
        ),
        (
            {
                "meeting_date": {
                    "dateFrom": "2020-01-01 00:00:00",
                    "dateTo": None,
                    "filterType": "date",
                    "type": "greaterThan",
                }
            },
            "WHERE (meeting_date > '2020-01-01T00:00:00')",
        ),
        (
            {
                "meeting_date": {
                    "dateFrom": "2020-01-01 00:00:00",
                    "dateTo": "2025-01-01 00:00:00",
                    "filterType": "date",
                    "type": "inRange",
                }
            },
            "WHERE (meeting_date BETWEEN '2020-01-01T00:00:00' AND '2025-01-01T00:00:00')",
        ),
        (
            {
                "meeting_date": {
                    "dateFrom": None,
                    "dateTo": None,
                    "filterType": "date",
                    "type": "blank",
                }
            },
            "WHERE (((meeting_date IS NULL) OR (CASE WHEN typeof(meeting_date) IN ('VARCHAR') THEN TRIM(meeting_date) = '' ELSE FALSE END)))",
        ),
        (
            {
                "meeting_date": {
                    "dateFrom": None,
                    "dateTo": None,
                    "filterType": "date",
                    "type": "notBlank",
                }
            },
            "WHERE (((meeting_date IS NOT NULL) AND (CASE WHEN typeof(meeting_date) IN ('VARCHAR') THEN TRIM(meeting_date) <> '' ELSE TRUE END)))",
        ),
    ],
)
def test_date_filter_parsing(filter_input: dict, expected_sql: str) -> None:
    validated_model = FilterModel.model_validate({"filters": filter_input})
    assert validated_model.to_filter_expr() == expected_sql
