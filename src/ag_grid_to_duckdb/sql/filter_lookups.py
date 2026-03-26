from ag_grid_to_duckdb.relation_types import (
    AnyRelationType,
    DateRelationType,
    NumericRelationType,
    TextRelationType,
    _SharedRelationTypes,
)

from .filters import (
    SQL_FILTER_FNC,
    after,
    before,
    begins_with,
    between_numeric_or_date,
    contains,
    does_not_contain,
    ends_with,
    equals,
    greater_than,
    greater_than_or_equal_to,
    is_blank,
    is_not_blank,
    less_than,
    less_than_or_equal_to,
    not_equal,
)

SHARED_RELATION_TO_SQL_LOOKUP: dict[_SharedRelationTypes, SQL_FILTER_FNC] = {
    "blank": is_blank,
    "notBlank": is_not_blank,
    "equals": equals,
    "notEqual": not_equal,
}

TEXT_RELATION_TO_SQL_LOOKUP: dict[TextRelationType, SQL_FILTER_FNC] = {
    "contains": contains,
    "notContains": does_not_contain,
    "startsWith": begins_with,
    "endsWith": ends_with,
    "blank": is_blank,
    "notBlank": is_not_blank,
    "equals": equals,
    "notEqual": not_equal,
}

NUMERIC_RELATION_TO_SQL_LOOKUP: dict[NumericRelationType, SQL_FILTER_FNC] = {
    "greaterThan": greater_than,
    "greaterThanOrEqualTo": greater_than_or_equal_to,
    "lessThan": less_than,
    "lessThanOrEqualTo": less_than_or_equal_to,
    "inRange": between_numeric_or_date,
    "blank": is_blank,
    "notBlank": is_not_blank,
    "equals": equals,
    "notEqual": not_equal,
}

DATE_RELATION_TO_SQL_LOOKUP: dict[DateRelationType, SQL_FILTER_FNC] = {
    "lessThan": before,
    "greaterThan": after,
    "inRange": between_numeric_or_date,
    "blank": is_blank,
    "notBlank": is_not_blank,
    "equals": equals,
    "notEqual": not_equal,
}

ANY_RELATION_TO_SQL_LOOKUP: dict[AnyRelationType, SQL_FILTER_FNC] = {
    **SHARED_RELATION_TO_SQL_LOOKUP,
    **TEXT_RELATION_TO_SQL_LOOKUP,
    **NUMERIC_RELATION_TO_SQL_LOOKUP,
    **DATE_RELATION_TO_SQL_LOOKUP,
}
