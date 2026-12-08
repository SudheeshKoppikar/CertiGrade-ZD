"""Request-local correlation identifiers; never store answer text in logs."""
from contextvars import ContextVar

correlation_id = ContextVar('certigrade_correlation_id', default=None)
