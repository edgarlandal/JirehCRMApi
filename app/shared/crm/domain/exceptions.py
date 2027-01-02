"""Errores de negocio comunes a los recursos CRM, sin conocer HTTP."""


class CRMError(Exception):
    """Base de los errores de negocio del CRM."""


class CRMAccessDenied(CRMError):
    pass


class CRMRecordNotFound(CRMError):
    """El registro no existe o el usuario no puede verlo; no se distingue."""


class CRMConflict(CRMError):
    """El estado actual de los datos impide la operación."""


class CRMRecordModified(CRMConflict):
    """Otra petición cambió el registro después de leerlo."""


class CRMInvalidOperation(CRMError):
    """Los datos son válidos por separado, pero incumplen una regla."""
