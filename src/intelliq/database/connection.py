"""PostgreSQL connection management for INTELLIQ."""

import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine


PROJECT_ROOT = Path(__file__).resolve().parents[3]
load_dotenv(PROJECT_ROOT / ".env", override=False)


def get_engine() -> Engine:
    """Create a SQLAlchemy engine using the local DATABASE_URL."""
    database_url = os.getenv("DATABASE_URL")

    if not database_url:
        raise RuntimeError(
            "DATABASE_URL is missing. Configure it in the project .env file."
        )

    return create_engine(
        database_url,
        pool_pre_ping=True,
        future=True,
    )


def test_connection() -> dict:
    """Test the database connection and return safe connection details."""
    engine = get_engine()

    try:
        with engine.connect() as connection:
            result = connection.execute(
                text("SELECT current_database(), current_user, version()")
            ).one()

            return {
                "status": "connected",
                "database": result[0],
                "user": result[1],
                "version": result[2],
            }
    finally:
        engine.dispose()

