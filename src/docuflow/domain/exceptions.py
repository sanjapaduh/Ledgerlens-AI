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

class DocumentNotFound(DomainError):
    """Raised when a document is not found."""
    pass

class EmptyFile(DomainError):
    """Raised when an empty file is uploaded."""
    pass

class FileTooLarge(DomainError):
    """Raised when a file is too large."""
    pass

class UnsupportedFileType(DomainError):
    """Raised when a file type is not supported."""
    pass

class InvalidPdf(DomainError):
    """Raised when a PDF file is invalid or corrupted."""
    pass


class NoTextInDocument(DomainError):
    """Raised when a document has no text content."""
    pass

