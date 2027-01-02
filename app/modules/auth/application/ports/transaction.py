from contextlib import AbstractAsyncContextManager
from typing import Protocol


class Transaction(Protocol):
    def begin(self) -> AbstractAsyncContextManager[None]:
        """Confirma todo lo escrito en el bloque, o lo revierte si algo falla."""
        ...
