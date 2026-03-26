from typing import Literal

_SharedRelationTypes = Literal["blank", "notBlank", "equals", "notEqual"]

TextRelationType = (
    _SharedRelationTypes | Literal["contains", "notContains", "startsWith", "endsWith"]
)

NumericRelationType = (
    _SharedRelationTypes
    | Literal[
        "greaterThan",
        "greaterThanOrEqualTo",
        "lessThan",
        "lessThanOrEqualTo",
        "inRange",
    ]
)

DateRelationType = _SharedRelationTypes | Literal["lessThan", "greaterThan", "inRange"]

AnyRelationType = TextRelationType | NumericRelationType | DateRelationType
