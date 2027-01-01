class UserDomainError(Exception):
    """Base exception for user domain failures."""


class UserNotFound(UserDomainError):
    pass


class DuplicateUserEmail(UserDomainError):
    pass


class UserHasHistory(UserDomainError):
    pass


class LastActiveAdmin(UserDomainError):
    pass
