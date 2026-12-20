from sqlalchemy import create_engine
from sqlalchemy.engine import Engine, make_url
from sqlalchemy.exc import ArgumentError

# Map SQLAlchemy dialect names to your pyproject.toml optional dependency groups
DRIVER_EXTRAS: dict[str, str] = {
    "postgresql": "postgres",
    "mysql": "mysql",
    "mssql": "mssql",
}


class MissingDriverError(RuntimeError):
    """Raised when a required database driver package is not installed."""


def get_engine(connection_url: str, *, echo: bool = False) -> Engine:
    """Create a SQLAlchemy Engine, failing gracefully if the dialect driver is missing."""
    try:
        url = make_url(connection_url)
    except ArgumentError as exc:
        raise ValueError(f"Invalid database connection URL: {connection_url!r}") from exc

    backend = url.get_backend_name()

    try:
        return create_engine(url, echo=echo)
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