"""Configuración global del servidor MCP mediante variables de entorno."""
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    DATABASE_URL: str = Field(
        default="sqlite:///./universal_mcp_test.db",
        description="Cadena de conexión estándar compatible con SQLAlchemy."
    )
    MCP_SERVER_NAME: str = Field(
        default="universal-db-mcp",
        description="Nombre del servidor MCP registrado."
    )
    MCP_TOKEN_EXPIRATION_SECONDS: int = Field(
        default=300,
        description="Tiempo de vida en segundos de los tokens de confirmación de mutaciones (TTL)."
    )
    DEFAULT_QUERY_LIMIT: int = Field(
        default=100,
        description="Límite por defecto de registros retornados en consultas de lectura."
    )
    MAX_QUERY_LIMIT: int = Field(
        default=1000,
        description="Límite máximo permitido para salvaguardar la memoria del servidor."
    )


settings = Settings()
