"""Nombres de registros relacionados, calculados en la misma consulta del recurso."""

from typing import Any

from sqlalchemy import ColumnElement, func, literal, select
from sqlalchemy.orm import MappedColumn, MappedSQLExpression, column_property


def person_name(person: type[Any]) -> ColumnElement[str]:
    """Nombre y apellido; en los contactos el apellido es opcional."""
    return person.firstname + func.coalesce(literal(" ") + person.lastname, "")


def related_name(
    name: ColumnElement[str], model: type[Any], foreign_key: MappedColumn[Any]
) -> MappedSQLExpression[Any]:
    # correlate_except evita confundirlo con el mismo modelo en la consulta externa.
    return column_property(
        select(name)
        .where(model.id == foreign_key)
        .correlate_except(model)
        .scalar_subquery()
    )
