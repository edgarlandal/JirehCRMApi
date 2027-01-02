"""Motivos por los que se rechaza una sesión, sin conocer HTTP."""


class AuthError(Exception):
    """Base de los errores de autenticación."""


class InvalidCredentials(AuthError):
    """No indica si falló el correo o la contraseña."""


class InactiveAccount(AuthError):
    pass


class IncorrectCurrentPassword(AuthError):
    """La sesión es válida, pero no se confirmó la contraseña."""


class PasswordUnchanged(AuthError):
    pass


class InvalidToken(AuthError):
    """Firma, formato, tipo o vigencia incorrectos."""


class SessionRejected(AuthError):
    """El token es auténtico, pero su sesión ya no puede renovarse."""


class UnknownSession(AuthError):
    """Se intenta cerrar una sesión que no existe."""
