from typing import Optional
from pydantic import BaseModel, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL


class DatabaseSettings(BaseModel):
    db_type: str
    db_driver: Optional[str] = None
    user: Optional[str] = None
    password: Optional[SecretStr] = None
    database: str
    host: Optional[str] = None
    port: Optional[int] = None

    @property
    def sqlalchemy_url(self) -> URL:
        drivername = f"{self.db_type}+{self.db_driver}" if self.db_driver else self.db_type
        return URL.create(
            drivername=drivername,
            username=self.user,
            password=self.password.get_secret_value() if self.password else None,
            host=self.host,
            port=self.port,
            database=self.database,
        )


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_nested_delimiter="__",
    )
    databases: dict[str, DatabaseSettings] = {} # e.g. DATABASES__SALES__DB_TYPE