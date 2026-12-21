import pandas as pd

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine, make_url
from sqlalchemy.exc import ArgumentError
from sqlalchemy.orm import sessionmaker, Session

from typing import Optional

from ..settings import DatabaseSettings

# Map SQLAlchemy dialect names to pyproject.toml optional dependency groups
DRIVER_EXTRAS: dict[str, str] = {
    "postgresql": "postgres",
    "mysql": "mysql",
    "mssql": "mssql",
}


class MissingDriverError(RuntimeError):
    """Raised when a required database driver package is not installed."""


def _get_engine(connection_settings: DatabaseSettings, echo: bool = False) -> Engine:
    """Create a SQLAlchemy Engine, failing gracefully if the dialect driver is missing."""
    try:
        url = connection_settings.sqlalchemy_url
        connect_args = {"check_same_thread": False} if url.drivername.startswith("sqlite") else {}
    except ArgumentError as exc:
        raise ValueError(f"Invalid database connection URL: {connection_settings.sqlalchemy_url!r}") from exc

    backend = url.get_backend_name()

    try:
        return create_engine(url, echo=echo, connect_args=connect_args)
    except ModuleNotFoundError as exc:
        extra = DRIVER_EXTRAS.get(backend)
        if extra:
            raise MissingDriverError(
                f"Driver '{exc.name}' is required for '{backend}' connections. "
                f"Install it with: pip install 'your-package[{extra}]' "
                f"(or: uv sync --extra {extra})"
            ) from exc

        raise MissingDriverError(
            f"Missing required driver '{exc.name}' for database backend '{backend}'."
        ) from exc



def get_connection(connection_settings: DatabaseSettings, echo: bool = False):
    engine = _get_engine(connection_settings, echo=echo)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    connection = SessionLocal()
    try:
        yield connection
    finally:
        connection.close()


def execute_query(connection: Session, query: str, params: Optional[dict] = None) -> pd.DataFrame:
    """Execute a SQL query and return the results as a pandas DataFrame."""
    try:
        result = connection.execute(text(query), params if params else {})
        df = pd.DataFrame(result.fetchall(), columns=list(result.keys()))
        return df
    except Exception as exc:
        raise RuntimeError(f"Error executing query: {query}") from exc