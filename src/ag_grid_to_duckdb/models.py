from datetime import datetime
from typing import Annotated, Literal, cast

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from .relation_types import (
    AnyRelationType,
    DateRelationType,
    NumericRelationType,
    TextRelationType,
)
from .sql.filter_lookups import (
    DATE_RELATION_TO_SQL_LOOKUP,
    NUMERIC_RELATION_TO_SQL_LOOKUP,
    TEXT_RELATION_TO_SQL_LOOKUP,
)

ConstrainedString = Annotated[str, StringConstraints(max_length=5000)]


class Filter(BaseModel):
    filter_class: Literal["text", "date", "number"] = Field(alias="filterType")
    relation: AnyRelationType = Field(alias="type")
    value: (
        ConstrainedString
        | float
        | datetime
        | list[float | datetime]
        | tuple[datetime | None, datetime | None]
        | None
    ) = Field(alias="filter", default=None)
    date_from: str | None = Field(alias="dateFrom", default=None)
    date_to: str | None = Field(alias="dateTo", default=None)

    model_config = ConfigDict(populate_by_name=True)

    @model_validator(mode="after")
    def parse_value(self) -> "Filter":
        value = self.value

        if (
            value is None
            and self.relation not in ["blank", "notBlank"]
            and self.filter_class != "date"
        ):
            raise ValueError(
                "`value==None` is not allowed unless the relation is blank/notBlank."
            )

        if self.filter_class == "text":
            return self

        if self.filter_class == "date":
            match self.relation:
                case "equals" | "notEqual" | "lessThan" | "greaterThan":
                    if self.date_from is None:
                        raise ValueError("dateFrom is required for unary date filters.")
                    value = datetime.fromisoformat(self.date_from)
                case "inRange":
                    if self.date_from is None or self.date_to is None:
                        raise ValueError(
                            "dateFrom and dateTo are required for inRange date filters."
                        )
                    value = (
                        datetime.fromisoformat(self.date_from),
                        datetime.fromisoformat(self.date_to),
                    )
                case "blank" | "notBlank":
                    value = None
                case _:
                    raise ValueError(self.relation)
        elif self.filter_class == "number":
            if isinstance(self.value, int | float):
                value = float(self.value)
            elif isinstance(self.value, list):
                value = [float(item) for item in self.value]
            else:
                raise ValueError(
                    f"{self.value} (type={type(self.value)}) is not numeric."
                )
        else:
            raise ValueError(f"Unknown filter class: {self.filter_class}")

        self.value = value
        return self

    def to_sql_expr(self, colname: str) -> str:
        relation = self.relation

        if self.filter_class == "text":
            func = TEXT_RELATION_TO_SQL_LOOKUP.get(cast(TextRelationType, relation))
        elif self.filter_class == "number":
            func = NUMERIC_RELATION_TO_SQL_LOOKUP.get(
                cast(NumericRelationType, relation)
            )
        elif self.filter_class == "date":
            func = DATE_RELATION_TO_SQL_LOOKUP.get(cast(DateRelationType, relation))
        else:
            raise ValueError(f"Unknown filter class: {self.filter_class}")

        if func is None:
            raise ValueError(
                f"Unsupported relation type: {relation} for filter class {self.filter_class}"
            )

        return func(colname, self.value)


class MultiFilter(BaseModel):
    filter_class: Literal["text", "date", "number"] = Field(alias="filterType")
    operator: Literal["OR", "AND"]
    conditions: list[Filter]

    model_config = ConfigDict(populate_by_name=True)

    def to_joined_where_expr(self, colname: str) -> str:
        if not self.conditions:
            return "1=1"

        exprs = [condition.to_sql_expr(colname) for condition in self.conditions]
        wrapped_exprs = [f"({expr})" for expr in exprs]
        return f" {self.operator} ".join(wrapped_exprs)


def chain_sql_exprs(exprs: list[str]) -> str | None:
    if not exprs:
        return None
    wrapped_exprs = [f"({expr})" for expr in exprs]
    return " AND ".join(wrapped_exprs)


class FilterModel(BaseModel):
    filters: dict[str, Filter | MultiFilter]

    model_config = ConfigDict(populate_by_name=True)

    def _to_filter_exprs(self) -> list[str]:
        exprs: list[str] = []
        for colname, filter_obj in self.filters.items():
            if isinstance(filter_obj, Filter):
                expr = filter_obj.to_sql_expr(colname)
            elif isinstance(filter_obj, MultiFilter):
                expr = filter_obj.to_joined_where_expr(colname)
            else:
                raise ValueError(
                    f"Unsupported filter object type for column '{colname}'"
                )
            exprs.append(expr)
        return exprs

    def to_filter_expr(self) -> str:
        exprs = self._to_filter_exprs()
        if not exprs:
            return "WHERE 1=1"

        combined_expr = chain_sql_exprs(exprs)
        if combined_expr is None:
            return "WHERE 1=1"
        return f"WHERE {combined_expr}"

    def is_empty(self) -> bool:
        return len(self.filters) == 0
