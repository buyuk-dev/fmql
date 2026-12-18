from __future__ import annotations

from fmql.errors import FmqlError
from fmql.search.errors import BackendUnavailableError

__all__ = ["ConfigError", "FmqlError", "IndexNotFoundError"]


class ConfigError(FmqlError):
    """Invalid or missing semantic backend configuration.

    Defined here, not imported from `fmql.errors`: fmql 0.3.0 has no such class.
    """


class IndexNotFoundError(BackendUnavailableError, FileNotFoundError):
    """The index file does not exist. An fmql error, so the CLI prints it on one line."""
