"""Gestión agnóstica de conexión a bases de datos relacionales mediante SQLAlchemy."""
import logging
from typing import Optional
from sqlalchemy import create_engine, Engine, text
from sqlalchemy.exc import SQLAlchemyError

from src.config import settings

logger = logging.getLogger(__name__)


class DatabaseConnectionManager:
    """Maneja la inicialización, pooling y ciclo de vida de la conexión a la base de datos."""

    def __init__(self, database_url: Optional[str] = None):
        self.database_url = database_url or settings.DATABASE_URL
        self._engine: Optional[Engine] = None

    @property
    def engine(self) -> Engine:
        """Obtiene la instancia única de Engine (Singleton lazy), o genera una nueva si no existe."""
        if self._engine is None:
            self._engine = self._create_engine()
        return self._engine

    def _create_engine(self) -> Engine:
        """Crea el engine configurado adecuadamente según el dialecto SQL."""
        try:
            # Configuración para SQLite vs otros motores
            is_sqlite = self.database_url.startswith("sqlite")
            connect_args = {"check_same_thread": False} if is_sqlite else {}

            engine = create_engine(
                self.database_url,
                connect_args=connect_args,
                pool_pre_ping=True,  # Reconexión automática si la conexión se cae
                future=True
            )
            # Verificar conexión inmediata
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            
            logger.info("Conexión a la base de datos establecida correctamente con dialecto: %s", engine.dialect.name)
            return engine
        except SQLAlchemyError as exc:
            dialect_hint = self.database_url.split("://")[0] if "://" in self.database_url else "desconocido"
            error_msg = (
                f"Error crítico al conectar a la base de datos ({dialect_hint}): {str(exc)}\n"
                f"Verifica que el servicio de BD esté activo, las credenciales sean correctas "
                f"y los drivers correspondientes estén instalados (psycopg2 para PostgreSQL, pymysql para MySQL, pyodbc para SQL Server)."
            )
            logger.error(error_msg)
            raise ConnectionError(error_msg) from exc

    def test_connection(self) -> dict:
        """Realiza un chequeo de salud de la conexión y retorna metadatos del motor."""
        try:
            with self.engine.connect() as conn:
                result = conn.execute(text("SELECT 1")).scalar()
                dialect_name = self.engine.dialect.name
                driver = self.engine.dialect.driver
                return {
                    "status": "connected" if result == 1 else "unhealthy",
                    "dialect": dialect_name,
                    "driver": driver,
                    "url_masked": self._mask_url(self.database_url)
                }
        except Exception as e:
            return {
                "status": "error",
                "message": str(e),
                "url_masked": self._mask_url(self.database_url)
            }

    @staticmethod
    def _mask_url(url: str) -> str:
        """Enmascara contraseñas en URLs de conexión para reportes y logs seguros."""
        if "@" in url and "://" in url:
            prefix, rest = url.split("://", 1)
            auth, host_db = rest.split("@", 1)
            if ":" in auth:
                user, _ = auth.split(":", 1)
                return f"{prefix}://{user}:***@{host_db}"
        return url


# Instancia compartida global
db_manager = DatabaseConnectionManager()
