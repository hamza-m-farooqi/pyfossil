class PyFossilError(Exception):
    """Base error for pyfossil."""


class CorruptRecordError(PyFossilError):
    """Raised when a record is corrupt or truncated."""


class DatabaseClosedError(PyFossilError):
    """Raised when an operation is attempted on a closed database."""


class KeyNotFoundError(KeyError, PyFossilError):
    """Raised when a key does not exist."""
