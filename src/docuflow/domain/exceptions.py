class DomainError(Exception):
     """Base class for domain errors."""


class EmailAlreadyExistsError(DomainError):
    """Raised when an email already exists in the system."""
    pass


class InvalidCredentialsError(DomainError):
    """Raised when provided credentials are invalid."""
    pass

class OranizationNotFoundError(DomainError):
    """Raised when an organization is not found."""
    pass