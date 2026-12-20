"""Database integration for INTELLIQ."""

from intelliq.database.connection import get_engine, test_connection

__all__ = ["get_engine", "test_connection"]
