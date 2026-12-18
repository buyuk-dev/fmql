from __future__ import annotations

from fmql.errors import ConfigError, FmqlError
from fmql.search.errors import BackendUnavailableError

__all__ = ["ConfigError", "FmqlError", "IndexNotFoundError"]


class IndexNotFoundError(BackendUnavailableError, FileNotFoundError):
    """The index file does not exist. An fmql error, so the CLI prints it on one line."""
