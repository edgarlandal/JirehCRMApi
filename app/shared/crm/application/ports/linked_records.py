"""Datos mínimos que el CRM necesita de cada recurso para validar relaciones."""

from typing import Protocol
from uuid import UUID

from app.modules.customers.domain.enums import CustomerStatus


class CustomerLink(Protocol):
    @property
    def status(self) -> CustomerStatus: ...


class ContactLink(Protocol):
    @property
    def customer_id(self) -> UUID: ...

    @property
    def is_active(self) -> bool: ...


class ActivableLink(Protocol):
    """Recurso que solo admite asociaciones nuevas mientras está activo."""

    @property
    def is_active(self) -> bool: ...


class LinkedRecord(Protocol):
    """Registro que pertenece a un cliente y puede referir a uno de sus contactos."""

    @property
    def customer_id(self) -> UUID: ...

    @property
    def contact_id(self) -> UUID | None: ...
