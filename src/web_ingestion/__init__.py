"""Web Ingest Gate public Python API."""

from .contracts import (
    ExtractedPage,
    HttpFetch,
    IngestionError,
    IngestionOutcome,
    IngestionRequest,
    RawHttpResponse,
)
from .controller import IngestionController
from .transport import SafeHttpClient

__all__ = [
    "ExtractedPage",
    "HttpFetch",
    "IngestionController",
    "IngestionError",
    "IngestionOutcome",
    "IngestionRequest",
    "RawHttpResponse",
    "SafeHttpClient",
]
